"""checkli serve: the UI with the read API answered live, and with `[service] writes`
the service that edits the model.

Reads: every path of api.py, plus `search.json?q=` and `me.json`. Writes, for a signed-in
user with the right:

  PUT    /api/v1/<folder>/<key>.json   an entity, whole; If-Match: its etag, or If-None-Match: * to create
  PATCH  /api/v1/<folder>/<key>.json   a JSON merge patch of it; If-Match
  DELETE /api/v1/<folder>/<key>.json   If-Match; refused while something names it
  POST   /api/v1/records.json          a decision: change, status, by (a role of the user), ref, note

In `database` the write is kept in the database and audited there. In `git` it becomes a
branch with one commit (author: the user), pushed when `[service] push` is set, and the
answer is 202 with the branch and a link to open the pull request.

Who the user is comes from `[access] mode`: `proxy` (the user and groups in headers,
believed only from `trusted_proxies`), `oidc` (signed in here, oidc.py) or `none` (on this
machine only: the user is `local`, with `local_roles`). Groups map to roles and teams
(`[access.groups]`, and each team's `group`). Members of an entity's owner, of those
responsible for it, and of `admins` edit it; only the decision roles decide."""
import http.server
import ipaddress
import json
import os
import re
import secrets
import subprocess
import tempfile
import threading
import time
import urllib.parse

from . import schema as jsonschema
from .api import API
from .store import Conflict, NotFound, canonical, etag
from .web import UI, UI_FILES

CSP = ("default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' "
       "https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.json': 'application/json; charset=utf-8'}
MAX_BODY = 1_000_000


class HTTPError(Exception):
    def __init__(self, status, error, **extra):
        super().__init__(error)
        self.status, self.error, self.extra = status, error, extra


class User:
    def __init__(self, uid, name='', groups=()):
        self.id, self.name, self.groups = uid, name or uid, list(groups)
        self.roles = set()


# ---------------------------------------------------------------------- state
class Service:
    def __init__(self, root, host='127.0.0.1', writes=None, access=None):
        from .core import Project
        self.root = root
        self.host = host
        self.lock = threading.RLock()
        self.state = {'key': None, 'api': None, 'at': 0.0}
        self.retired = []
        p = Project(root)
        self.config = p.config
        p.close()
        svc = self.config.get('service', {})
        self.writes = svc.get('writes', False) if writes is None else writes
        acc = dict(self.config.get('access', {}))
        if access:
            acc['mode'] = access
        self.access = acc
        self.mode = acc.get('mode', 'none')
        if self.mode not in ('none', 'proxy', 'oidc'):
            raise SystemExit(f'checkli: [access] mode "{self.mode}" is none of none, proxy, oidc')
        if self.mode == 'none' and self.writes and not _loopback(host):
            raise SystemExit('checkli: writes without sign-in only on this machine: bind to 127.0.0.1, '
                             'or set [access] mode = "proxy" or "oidc"')
        self.trusted = [ipaddress.ip_network(x, strict=False) for x in acc.get('trusted_proxies', ['127.0.0.1/32', '::1/128'])]
        self.oidc = None
        if self.mode == 'oidc':
            from .oidc import OIDC
            self.oidc = OIDC(acc.get('oidc', {}))
        self.git = Git(root, svc, self.config.get('project', {}).get('repository', ''))

    # -- the model, read anew when it changed
    def api(self):
        from .core import Project
        with self.lock:
            truth = self.config.get('workspace', {}).get('truth', 'git')
            if truth == 'database':
                key = ('db', self.state.get('generation', 0))
                fresh = time.time() - self.state['at'] > float(self.config.get('service', {}).get('refresh', 2))
            else:
                key = ('files', self.latest())
                fresh = False
            if self.state['api'] is None or key != self.state['key'] or fresh:
                if self.state.get('project'):     # a request may still read it: closed a minute later
                    self.retired.append((time.time(), self.state['project']))
                while self.retired and time.time() - self.retired[0][0] > 60:
                    self.retired.pop(0)[1].close()
                p = Project(self.root)
                self.state.update(key=key, api=API(p, 'live'), at=time.time(), project=p)
            return self.state['api']

    def latest(self):
        """the newest time a file the model is read from changed"""
        import glob
        m, ch = self.config.get('model', {}), self.config.get('changes', {})
        pats = ['.checkli/**/*', 'checkli.toml', m.get('dir', '.checkli/model') + '/**/*', m.get('kinds', '.checkli/kinds') + '/*',
                ch.get('records', ''), ch.get('packages', '')]
        pats += self.config.get('changes', {}).get('files', []) + self.config.get('site', {}).get('pages', [])
        pats += self.config.get('project', {}).get('docs', [])
        pats += [t.get('path', '') for t in self.config.get('table', [])]
        newest = 0.0
        for pat in pats:
            for f in glob.glob(os.path.join(self.root, pat), recursive=True) if pat else []:
                try:
                    newest = max(newest, os.path.getmtime(f))
                except OSError:
                    pass
        return newest

    def changed(self):
        with self.lock:
            self.state['generation'] = self.state.get('generation', 0) + 1
            self.state['key'] = None

    # -- who is asking
    def user(self, h):
        if self.mode == 'none':
            if not _loopback(h.client_address[0]):
                return None
            u = User('local')
            u.roles = set(self.access.get('local_roles', [])) or None
            return u
        if self.mode == 'proxy':
            ip = ipaddress.ip_address(h.client_address[0])
            if not any(ip in n for n in self.trusted):
                return None
            uid = h.headers.get(self.access.get('user_header', 'X-Forwarded-User'), '').strip()
            if not uid:
                return None
            raw = h.headers.get(self.access.get('groups_header', 'X-Forwarded-Groups'), '')
            sep = self.access.get('groups_separator', ',')
            u = User(uid, h.headers.get(self.access.get('name_header', 'X-Forwarded-Preferred-Username'), ''),
                     [g.strip() for g in raw.split(sep) if g.strip()])
            return u
        return self.oidc.user(h)

    def roles(self, u, p):
        """the roles and teams a user acts as: from their groups, and the teams whose group they are in"""
        if u is None:
            return set()
        if u.roles is None:            # local, with every role and team
            return {e.key for e in p.model.all('Role')} | {e.key for e in p.model.all('Team')} | set(p.roles)
        out = set(u.roles)
        groups = self.access.get('groups', {})
        for g in u.groups:
            out |= set(groups.get(g, []))
        for t in p.model.all('Team'):
            if t.get('group') and t.get('group') in u.groups:
                out.add(t.key)
                out |= set(t.list('roles'))
        return out

    def admin(self, roles):
        return bool(roles & set(self.access.get('admins', [])))

    def me(self, h):
        api = self.api()
        u = self.user(h)
        roles = self.roles(u, api.p)
        d = {'user': u.id if u else None, 'name': u.name if u else None, 'roles': sorted(roles),
             'admin': self.admin(roles), 'writes': bool(self.writes and u), 'decides': sorted(roles & set(api.p.roles)) if u else [],
             'truth': self.config.get('workspace', {}).get('truth', 'git'), 'access': self.mode}
        if self.oidc:
            d['login'], d['logout'] = '/auth/login', '/auth/logout'
        return d


def _loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == 'localhost'


# ------------------------------------------------------------------------ git
class Git:
    """a write in `git`: a branch with one commit, made without touching the working tree"""

    def __init__(self, root, svc, repository):
        self.root = root
        self.base = svc.get('base', '')
        self.remote = svc.get('remote', 'origin')
        self.push = svc.get('push', False)
        self.email = svc.get('author_email', '{user}@users.checkli.invalid')
        self.repository = repository.rstrip('/')

    def run(self, *args, env=None, data=None):
        r = subprocess.run(['git', '-C', self.root] + list(args), capture_output=True, input=data,
                           env=dict(os.environ, **(env or {})))
        if r.returncode:
            raise HTTPError(500, f'git {args[0]} failed: {r.stderr.decode("utf-8", "replace").strip()[:300]}')
        return r.stdout.decode('utf-8').strip()

    def propose(self, user, files, message, what):
        """files: {path from the root: text, or None to remove} -> {branch, commit, open}"""
        base = self.base or self.run('rev-parse', '--abbrev-ref', 'HEAD')
        head = self.run('rev-parse', base)
        slug = re.sub(r'[^a-z0-9]+', '-', user.id.lower()).strip('-') or 'someone'
        branch = (f'checkli/{slug}/{re.sub(r"[^A-Za-z0-9._-]+", "-", what)}-{time.strftime("%Y%m%d%H%M%S", time.gmtime())}'
                  f'-{secrets.token_hex(3)}')
        fd, index = tempfile.mkstemp(prefix='checkli-index-')
        os.close(fd)
        os.remove(index)
        env = {'GIT_INDEX_FILE': index}
        try:
            self.run('read-tree', head, env=env)
            for rel, text in files.items():
                if text is None:
                    self.run('update-index', '--force-remove', rel, env=env)
                else:
                    blob = self.run('hash-object', '-w', '--stdin', data=text.encode('utf-8'))
                    self.run('update-index', '--add', '--cacheinfo', f'100644,{blob},{rel}', env=env)
            tree = self.run('write-tree', env=env)
        finally:
            if os.path.exists(index):
                os.remove(index)
        author = {'GIT_AUTHOR_NAME': user.name or user.id, 'GIT_AUTHOR_EMAIL': self.email.format(user=slug)}
        commit = self.run('commit-tree', tree, '-p', head, '-m', message, env=author)
        self.run('update-ref', f'refs/heads/{branch}', commit, '')     # '': fails if the branch exists
        if self.push:
            self.run('push', self.remote, f'{branch}:{branch}')
        out = {'branch': branch, 'commit': commit, 'base': base}
        if self.repository and self.push:
            if 'github.com' in self.repository:
                out['open'] = f'{self.repository}/compare/{base}...{urllib.parse.quote(branch)}?expand=1'
            elif 'gitlab' in self.repository:
                out['open'] = (f'{self.repository}/-/merge_requests/new?merge_request%5Bsource_branch%5D={urllib.parse.quote(branch)}'
                               f'&merge_request%5Btarget_branch%5D={urllib.parse.quote(base)}')
        return out


# --------------------------------------------------------------------- writing
def merge_patch(target, patch):
    """RFC 7386"""
    if not isinstance(patch, dict):
        return patch
    out = dict(target) if isinstance(target, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = merge_patch(out.get(k), v)
    return out


def relations_of(api, refs):
    """the references of a written entity that name entities: (field, kind, key)"""
    out = []
    for path, target, value in refs:
        to = api.m.find(target, value) if target not in ('change', 'heading', 'file', 'package') else None
        if to:
            out.append(('.'.join(x for x in path[1:] if isinstance(x, str)), to.kind, to.key))
    return out


def may_edit(svc, roles, e_meta):
    if svc.admin(roles):
        return True
    return e_meta.get('owner') in roles or any(r in roles for r in e_meta.get('responsible', []))


def validate(api, kind, doc):
    """-> the typed document, or HTTPError 422 with the problems"""
    m = api.m
    typed, problems, refs = jsonschema.validate(doc, m.registry.schema(kind.name))
    out = [{'code': {'required': 'CK-MOD-013', 'enum': 'CK-MOD-004', 'pattern': 'CK-MOD-005', 'unknown': 'CK-ENT-006',
                     'const': 'CK-ENT-002', 'twice': 'CK-MOD-002'}.get(w, 'CK-ENT-005'), 'message': msg} for _, w, msg in problems]
    for path, target, value in refs:
        name = jsonschema.label(path)
        if target == 'change':
            if value not in api.p.changes:
                out.append({'code': 'CK-MOD-006', 'message': f'{name} names {value}, which is no change'})
        elif target == 'package':
            if value not in {r.get('key') for r in api.p.packages or []}:
                out.append({'code': 'CK-MOD-009', 'message': f'{name} "{value}" is no work package'})
        elif target in ('heading', 'file'):
            continue
        elif not m.find(target, value) and not (doc['kind'] in (target if isinstance(target, list) else [target])
                                                 and value == doc['metadata'].get('key')):
            out.append({'code': 'CK-MOD-009', 'message': f'{name} "{value}" is no {" or ".join(target) if isinstance(target, list) else target}'})
    if out:
        raise HTTPError(422, 'the entity does not hold', problems=out)
    return canonical(typed, m.registry), refs


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = 'checkli'
    svc = None

    def log_message(self, *a):
        pass

    # -- answers
    def send(self, status, data=None, headers=None, body=None, ctype=None):
        if body is None:
            body = json.dumps(data, ensure_ascii=False).encode('utf-8')
            ctype = ctype or TYPES['.json']
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', CSP)
        self.send_header('Cache-Control', 'no-store' if ctype.startswith('application/json') else 'no-cache')
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def fail(self, e):
        self.send(e.status, dict({'error': e.error}, **e.extra))

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n > MAX_BODY:
            raise HTTPError(413, 'too large')
        ctype = self.headers.get('Content-Type', '')
        if not ctype.startswith(('application/json', 'application/merge-patch+json')):
            raise HTTPError(415, 'send JSON (Content-Type: application/json)')
        try:
            return json.loads(self.rfile.read(n) or b'null')
        except json.JSONDecodeError as e:
            raise HTTPError(400, f'not JSON: {e.msg}')

    def guard(self):
        """before anything: on this machine only this machine's names; with sign-in, nobody reads unseen"""
        if self.svc.mode == 'none':
            host = (self.headers.get('Host') or '').lower()
            name = host.rsplit(':', 1)[0] if not host.startswith('[') else host.split(']')[0] + ']'
            if name not in ('localhost', '127.0.0.1', '[::1]'):
                raise HTTPError(421, 'on this machine only: open it as localhost or 127.0.0.1')

    def reader(self):
        if self.svc.mode != 'none' and not self.svc.access.get('public_read', False) and not self.svc.user(self):
            raise HTTPError(401, 'sign in first', login='/auth/login' if self.svc.oidc else None)

    def same_origin(self):
        origin = self.headers.get('Origin')
        if origin and urllib.parse.urlparse(origin).netloc != self.headers.get('Host'):
            raise HTTPError(403, 'a write from another origin')

    # -- reading
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        try:
            self.guard()
            url = urllib.parse.urlparse(self.path)
            path = url.path
            if path.startswith('/auth/') and self.svc.oidc:
                return self.svc.oidc.route(self, path, url.query)
            if path in ('/', ''):
                path = '/index.html'
            name = path.lstrip('/')
            if name in UI_FILES:
                with open(os.path.join(UI, name), 'rb') as f:
                    return self.send(200, body=f.read(), ctype=TYPES[os.path.splitext(name)[1]])
            if path == '/api/v1/me.json':
                return self.send(200, self.svc.me(self))
            self.reader()
            api = self.svc.api()
            if path == '/api/v1/search.json':
                q = urllib.parse.parse_qs(url.query).get('q', [''])[0]
                if hasattr(api.p.store, 'search'):
                    return self.send(200, {'q': q, 'results': [dict(r, folder=api.m.registry.get(r['kind']).folder)
                                                              for r in api.p.store.search(q)]})
                return self.send(200, api.search(q))
            if path == '/api/v1/audit.json' and hasattr(api.p.store, 'audit_log'):
                u = self.svc.user(self)
                if not u or not self.svc.admin(self.svc.roles(u, api.p)):
                    raise HTTPError(403, 'the audit is for admins')
                return self.send(200, {'audit': api.p.store.audit_log()})
            data = api.get(path)
            if data is None:
                raise HTTPError(404, f'nothing at {path}')
            headers = {'ETag': f'"{data["etag"]}"'} if isinstance(data, dict) and 'etag' in data else None
            self.send(200, data, headers)
        except HTTPError as e:
            self.fail(e)

    # -- writing
    def writer(self):
        self.guard()
        if not self.svc.writes:
            raise HTTPError(405, 'this service only reads: [service] writes = true')
        self.same_origin()
        u = self.svc.user(self)
        if not u:
            raise HTTPError(401, 'sign in first')
        api = self.svc.api()
        return u, api, self.svc.roles(u, api.p)

    def entity_path(self, api):
        m = re.fullmatch(r'/api/v1/([a-z0-9-]+)/([^/]+)\.json', urllib.parse.urlparse(self.path).path)
        kind = api.m.registry.by_folder.get(m.group(1)) if m else None
        if not kind:
            raise HTTPError(404, 'no such kind')
        return kind, urllib.parse.unquote(m.group(2))

    def precondition(self, current_tag):
        """RFC 9110: If-None-Match: * creates, If-Match names the etag changed (or * for any) -> (etag, create)"""
        im, inm = (self.headers.get('If-Match') or '').strip(), (self.headers.get('If-None-Match') or '').strip()
        if inm == '*':
            if current_tag:
                raise HTTPError(412, 'it exists already', etag=current_tag)
            return None, True
        if not im:
            raise HTTPError(428, 'creating needs If-None-Match: *' if current_tag is None
                            else 'changing needs If-Match with the etag you read')
        if current_tag is None:
            raise HTTPError(412, 'it does not exist')
        if im == '*':
            return current_tag, False
        tags = [t.strip().removeprefix('W/').strip('"') for t in im.split(',')]
        if current_tag not in tags:
            raise HTTPError(412, 'it changed since you read it', etag=current_tag)
        return current_tag, False

    def do_PUT(self, patch=False):
        try:
            u, api, roles = self.writer()
            kind, key = self.entity_path(api)
            cur = api.m.get(kind.name, key)
            cur_doc = canonical(cur.doc, api.m.registry) if cur else None
            cur_tag = etag(cur_doc) if cur_doc else None
            tag, create = self.precondition(cur_tag)
            if patch and create:
                raise HTTPError(412, 'a patch changes what exists: PUT creates')
            body = self.body()
            doc = merge_patch(cur_doc, body) if patch else body
            if not isinstance(doc, dict) or doc.get('kind') != kind.name or (doc.get('metadata') or {}).get('key') != key:
                raise HTTPError(400, f'the body is a {kind.name} with metadata.key {key}')
            if kind.name == 'Team' and not self.svc.admin(roles):
                raise HTTPError(403, 'a team says who acts as whom: only admins write teams')
            if cur and not may_edit(self.svc, roles, cur_doc['metadata']):
                raise HTTPError(403, f'{kind.name} {key} is not yours to edit: its owner and those responsible edit it')
            if not may_edit(self.svc, roles, doc['metadata']):
                raise HTTPError(403, 'you would not own it: make a role or team of yours its owner or responsible')
            typed, refs = validate(api, kind, doc)
            self.commit(u, api, kind, key, typed, tag, create, refs)
        except HTTPError as e:
            self.fail(e)

    def do_PATCH(self):
        self.do_PUT(patch=True)

    def commit(self, u, api, kind, key, typed, tag, create, refs):
        store = api.p.store
        if hasattr(store, 'put'):
            rels = relations_of(api, refs)
            try:
                new = store.put(typed, if_match=tag, create=create, actor=u.id, relations=rels)
            except Conflict as c:
                raise HTTPError(412, 'it changed since you read it', etag=c.current)
            self.svc.changed()
            return self.send(201 if create else 200, {'etag': new, 'entity': typed}, {'ETag': f'"{new}"'})
        from .interchange import dump_doc
        rel = f'{api.m.folder}/{kind.folder}/{key}.yaml'
        files = {rel: dump_doc(typed, api.m.registry)}
        cur = api.m.get(kind.name, key)
        if cur and cur.source == 'csv':
            raise HTTPError(409, f'{kind.name} {key} is a row of {cur.file}: move the model to entity files first (checkli migrate)')
        if cur and cur.file != rel:
            files[cur.file] = None            # the entity moves to its file: one file, never two
        proposal = self.svc.git.propose(u, files,
                                        f'{"Add" if create else "Change"} {kind.name} {key}\n\nProposed in checkli serve by {u.id}.',
                                        f'{kind.folder}-{key}')
        self.send(202, {'proposal': proposal, 'entity': typed})

    def do_DELETE(self):
        try:
            u, api, roles = self.writer()
            kind, key = self.entity_path(api)
            cur = api.m.get(kind.name, key)
            cur_doc = canonical(cur.doc, api.m.registry) if cur else None
            if (self.headers.get('If-None-Match') or '').strip() == '*':
                raise HTTPError(412, 'deleting names the etag in If-Match')
            tag, _ = self.precondition(etag(cur_doc) if cur_doc else None)
            if kind.name == 'Team' and not self.svc.admin(roles):
                raise HTTPError(403, 'a team says who acts as whom: only admins write teams')
            if not may_edit(self.svc, roles, cur_doc['metadata']):
                raise HTTPError(403, f'{kind.name} {key} is not yours to delete')
            named = [f'{e.kind} {e.key}' for e, f, to in api.m.relations() if to is cur]
            if named:
                raise HTTPError(409, f'{", ".join(sorted(set(named)))} still names it', named=sorted(set(named)))
            store = api.p.store
            if hasattr(store, 'delete') and hasattr(store, 'put'):
                try:
                    store.delete(kind.name, key, if_match=tag, actor=u.id)
                except Conflict as c:
                    raise HTTPError(412, 'it changed since you read it', etag=c.current)
                except NotFound:
                    raise HTTPError(404, 'it does not exist')
                self.svc.changed()
                return self.send(200, {'deleted': f'{kind.name}/{key}'})
            if cur.source == 'csv':
                raise HTTPError(409, f'{kind.name} {key} is a row of {cur.file}: move the model to entity files first (checkli migrate)')
            proposal = self.svc.git.propose(u, {cur.file: None}, f'Remove {kind.name} {key}\n\nProposed in checkli serve by {u.id}.',
                                            f'{kind.folder}-{key}-remove')
            self.send(202, {'proposal': proposal})
        except HTTPError as e:
            self.fail(e)

    def do_POST(self):
        try:
            if urllib.parse.urlparse(self.path).path != '/api/v1/records.json':
                raise HTTPError(404, 'POST goes to /api/v1/records.json')
            u, api, roles = self.writer()
            b = self.body() or {}
            from .core import RECORD_STATUSES
            cid, status, by = b.get('change', ''), b.get('status', ''), b.get('by', '')
            if by not in api.p.roles:
                raise HTTPError(422, f'by is a decision role: {", ".join(api.p.roles)}')
            if by not in roles:
                raise HTTPError(403, f'you do not act as {by}')
            if status not in RECORD_STATUSES:
                raise HTTPError(422, f'status is one of {", ".join(RECORD_STATUSES)}')
            if status != 'waived' and cid not in api.p.changes:
                raise HTTPError(422, f'{cid} is no change of the register')
            if not b.get('ref'):
                raise HTTPError(422, 'ref says where it was decided')
            p = api.p
            if hasattr(p.store, 'append_record'):
                from .core import today
                row = {'change': cid, 'status': status, 'date': today(), 'by': by, 'ref': b['ref'],
                       'target': p.changes[cid].fingerprint if status in ('approved', 'reopened') else '',
                       'code': b.get('code', ''), 'until': b.get('until', ''), 'note': b.get('note', '')}
                c = p.changes.get(cid)
                to = {'approved': 'approved', 'reopened': 'approved', 'verified': 'verified', 'withdrawn': 'withdrawn'}.get(status)
                doc = tag = rels = None
                if c and c.entity and to and c.status != to:
                    e = p.model.get('Change', cid)
                    doc = canonical(e.doc, p.model.registry)
                    tag = etag(doc)
                    doc['spec']['status'] = to
                    doc, refs = validate(api, p.model.registry.get('Change'), doc)
                    rels = relations_of(api, refs)
                try:
                    p.store.decide(row, doc, if_match=tag, actor=u.id, relations=rels or ())
                except Conflict as conflict:
                    raise HTTPError(412, f'{cid} changed meanwhile: read it again', etag=conflict.current)
                self.svc.changed()
                return self.send(201, {'record': row})
            from . import records as recordlog
            from .core import today
            rel = p.records_file
            if not rel or not rel.endswith('.jsonl'):
                raise HTTPError(409, 'proposing a record needs the records log (.jsonl): checkli migrate')
            row = {'change': cid, 'status': status, 'date': today(), 'by': by, 'ref': b['ref'],
                   'target': p.changes[cid].fingerprint if status in ('approved', 'reopened') else '',
                   'code': b.get('code', ''), 'until': b.get('until', ''), 'note': b.get('note', '')}
            base = self.svc.git.base or self.svc.git.run('rev-parse', '--abbrev-ref', 'HEAD')
            try:
                text = self.svc.git.run('show', f'{base}:{rel}') + '\n'
            except HTTPError:
                text = ''
            lines = [ln for ln in text.split('\n') if ln.strip()]
            prev = recordlog.digest(lines[-1]) if lines else ''
            text = ''.join(ln + '\n' for ln in lines) + recordlog.line_of(row, len(lines) + 1, prev) + '\n'
            proposal = self.svc.git.propose(u, {rel: text}, f'Record {cid} {status} by {by}\n\n{b["ref"]}', f'record-{cid}-{status}')
            self.send(202, {'proposal': proposal, 'record': row})
        except HTTPError as e:
            self.fail(e)


# ---------------------------------------------------------------------- server
class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def server_close(self):
        super().server_close()
        svc = self.RequestHandlerClass.svc
        with svc.lock:
            for _, old in svc.retired:
                old.close()
            svc.retired = []
            if svc.state.get('project'):
                svc.state['project'].close()
                svc.state['project'] = None


def make_server(root, host='127.0.0.1', port=8000, writes=None, access=None):
    svc = Service(root, host, writes, access)
    handler = type('BoundHandler', (Handler,), {'svc': svc})
    return Server((host, port), handler)


def run(root, host='127.0.0.1', port=8000, writes=None, access=None):
    httpd = make_server(root, host, port, writes, access)
    svc = httpd.RequestHandlerClass.svc
    what = 'reads and writes' if svc.writes else 'reads'
    print(f'checkli serve: http://{host}:{httpd.server_address[1]}/  ({what}; access {svc.mode}; '
          f'the model read anew when it changes; Ctrl-C stops it)', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
