"""Tests of the read API, the UI's server and the service (chapter 10), each named with
the change it proves."""
import base64
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from checkli import core, oidc  # noqa: E402
from checkli.web import build  # noqa: E402
from test_checkli import slurp  # noqa: E402
from test_entities import Project, run  # noqa: E402


class Live:
    """a running checkli serve over a project"""

    def __init__(self, test, root, **kw):
        from checkli.service import make_server
        self.httpd = make_server(root, '127.0.0.1', 0, **kw)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        test.addCleanup(self.httpd.server_close)
        test.addCleanup(self.httpd.shutdown)
        self.base = f'http://127.0.0.1:{self.httpd.server_address[1]}'
        self.svc = self.httpd.RequestHandlerClass.svc
        self.reader = {}                 # the headers of whoever reads, when a GET names nobody

    def call(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        h = {'Content-Type': 'application/json'} if data is not None else {}
        if method == 'GET' and 'X-Forwarded-User' not in (headers or {}):
            h.update(self.reader)
        h.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read() or b'null'), dict(r.headers)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read() or b'null'), dict(e.headers)


class ReadAPI(Project):
    packs = ('ddd',)

    def test_10C8_the_static_build_and_the_service_answer_the_same(self):
        out = os.path.join(self.dir, 'dist')
        files = build(core.Project(self.dir), out)
        live = Live(self, self.dir)
        for rel in files:
            if not rel.startswith('api/v1/') or rel.endswith(('index.json', 'problems.json')):
                continue
            with open(os.path.join(out, rel), encoding='utf-8') as f:
                static = json.load(f)
            status, data, headers = live.call('GET', '/' + rel)
            self.assertEqual(status, 200, rel)
            self.assertEqual(data, static, rel)
        status, ent, headers = live.call('GET', '/api/v1/bounded-contexts/register.json')
        self.assertEqual(headers['ETag'], f'"{ent["etag"]}"')
        self.assertEqual(ent['relations']['out'][0]['field'], 'owner')
        status, sub, _ = live.call('GET', '/api/v1/subdomains/change-control.json')
        self.assertIn({'kind': 'BoundedContext', 'folder': 'bounded-contexts', 'key': 'register', 'name': 'The register',
                       'field': 'subdomain'}, sub['relations']['in'])
        status, index, _ = live.call('GET', '/api/v1/index.json')
        self.assertEqual(index['mode'], 'live')
        self.assertIn('context-map', [v['view'] for v in index['views']])
        self.assertIn('bounded context', index['words'])
        self.assertEqual(live.call('GET', '/api/v1/nothing/here.json')[0], 404)

    def test_10C9_one_ui_served_with_its_policy(self):
        live = Live(self, self.dir)
        with urllib.request.urlopen(live.base + '/') as r:
            page = r.read().decode()
            self.assertIn("frame-ancestors 'none'", r.headers['Content-Security-Policy'])
        self.assertIn('<script type="module" src="app.js"></script>', page)
        for name in ('app.js', 'lib.js', 'style.css'):
            with urllib.request.urlopen(f'{live.base}/{name}') as r:
                self.assertEqual(r.status, 200)
        ui = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'checkli', 'ui')
        app = slurp(os.path.join(ui, 'app.js'))
        self.assertNotRegex(app, r'\son[a-z]+="', 'no inline handlers: the policy forbids them')
        self.assertNotIn('innerHTML = `', app, 'pages are written through html`…`, which escapes')

    def test_10C9_the_ui_escapes_what_it_shows(self):
        if not shutil.which('node'):
            self.skipTest('node is not installed')
        lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'checkli', 'ui', 'lib.js')
        script = (f"import('{lib}').then(l => console.log(String(l.html`<p title=\"${{'\"x'}}\">${{'<img onerror=1>'}}</p>${{l.raw('<i>')}}`)))")
        out = subprocess.run(['node', '--input-type=module', '-e', script], capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), '<p title="&quot;x">&lt;img onerror=1&gt;</p><i>')

    def test_10C12_search_in_the_browser_and_in_the_service(self):
        out = os.path.join(self.dir, 'dist')
        build(core.Project(self.dir), out)
        with open(os.path.join(out, 'api/v1/search-index.json'), encoding='utf-8') as f:
            entries = json.load(f)['entries']
        self.assertTrue(any(e['key'] == 'change' and 'numbered difference' in e['text'] for e in entries))
        live = Live(self, self.dir)
        status, data, _ = live.call('GET', '/api/v1/search.json?q=numbered%20difference')
        self.assertEqual([r['key'] for r in data['results']], ['change'])
        run(self.dir, 'sync', '--to', 'sqlite:.checkli/c.db')
        self.write('.checkli/config.toml', self.read('.checkli/config.toml') + '\n[workspace]\ntruth = "database"\nstore = "sqlite:.checkli/c.db"\n')
        live = Live(self, self.dir)
        status, data, _ = live.call('GET', '/api/v1/search.json?q=REGISTER')
        self.assertIn('register', [r['key'] for r in data['results']])


class Writes(Project):
    """the service on a database, as the truth"""

    def setUp(self):
        super().setUp()
        run(self.dir, 'sync', '--to', 'sqlite:.checkli/c.db')
        self.write('.checkli/config.toml', self.read('.checkli/config.toml')
                   + '\n[workspace]\ntruth = "database"\nstore = "sqlite:.checkli/c.db"\n\n[service]\nwrites = true\n'
                     '\n[access]\nmode = "proxy"\nadmins = ["admin"]\n[access.groups]\n"board" = ["owner"]\n"builders" = ["builder"]\n')
        self.live = Live(self, self.dir)
        self.live.reader = self.as_('rita', 'readers')

    def as_(self, user, groups=''):
        return {'X-Forwarded-User': user, 'X-Forwarded-Groups': groups}

    def test_10C10_put_patch_delete_with_the_etag(self):
        live, board = self.live, self.as_('ann', 'board')
        status, goal, _ = live.call('GET', '/api/v1/goals/in-step.json')
        doc = {k: goal[k] for k in ('apiVersion', 'kind', 'metadata', 'spec')}
        doc['metadata']['name'] = 'In step, always'
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, board)[0], 428)
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(board, **{'If-Match': '"0000"'}))[0], 412)
        status, data, headers = live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(board, **{'If-Match': f'"{goal["etag"]}"'}))
        self.assertEqual(status, 200, data)
        self.assertNotEqual(data['etag'], goal['etag'])
        self.assertEqual(live.call('GET', '/api/v1/goals/in-step.json')[1]['metadata']['name'], 'In step, always')
        status, data, _ = live.call('PATCH', '/api/v1/goals/in-step.json', {'spec': {'why': None}, 'metadata': {'description': 'd'}},
                                    dict(board, **{'If-Match': data['etag']}))
        self.assertEqual(status, 200, data)
        self.assertNotIn('why', data['entity'].get('spec', {}))
        new = {'apiVersion': 'checkli/v1', 'kind': 'Goal', 'metadata': {'key': 'fast', 'name': 'Fast', 'owner': 'owner'},
               'spec': {'parent': 'in-step'}}
        self.assertEqual(live.call('PUT', '/api/v1/goals/fast.json', new, board)[0], 428)
        status, data, _ = live.call('PUT', '/api/v1/goals/fast.json', new, dict(board, **{'If-None-Match': '*'}))
        self.assertEqual(status, 201, data)
        bad = dict(new, metadata={'key': 'slow', 'name': 'Slow', 'owner': 'owner'}, spec={'parent': 'nowhere', 'colour': 'red'})
        status, data, _ = live.call('PUT', '/api/v1/goals/slow.json', bad, dict(board, **{'If-None-Match': '*'}))
        self.assertEqual(status, 422)
        self.assertEqual(sorted(p['code'] for p in data['problems']), ['CK-ENT-006', 'CK-MOD-009'])
        status, cur, _ = live.call('GET', '/api/v1/goals/in-step.json')
        status, data, _ = live.call('DELETE', '/api/v1/goals/in-step.json', headers=dict(board, **{'If-Match': cur['etag']}))
        self.assertEqual(status, 409)
        self.assertIn('Goal fast', data['named'])
        status, cur, _ = live.call('GET', '/api/v1/goals/fast.json')
        self.assertEqual(live.call('DELETE', '/api/v1/goals/fast.json', headers=dict(board, **{'If-Match': cur['etag']}))[0], 200)
        self.assertEqual(live.call('GET', '/api/v1/goals/fast.json')[0], 404)
        status, audit, _ = live.call('GET', '/api/v1/audit.json', headers=self.as_('root', 'x'))
        self.assertEqual(status, 403)

    def test_10C10_a_decision_as_a_record(self):
        live = self.live
        status, data, _ = live.call('POST', '/api/v1/records.json', {'change': '1.C1', 'status': 'approved', 'by': 'owner',
                                                                      'ref': 'the board, 2026-12-08'}, self.as_('ann', 'board'))
        self.assertEqual(status, 201, data)
        self.assertEqual(data['record']['target'], core.fingerprint('section 1.1'))
        status, recs, _ = live.call('GET', '/api/v1/records.json')
        self.assertEqual([r['status'] for r in recs['records']], ['approved'])
        p = core.Project(self.dir)
        self.addCleanup(p.close)
        self.assertEqual(p.store.audit_log(1)[0]['actor'], 'ann')
        status, data, _ = live.call('POST', '/api/v1/records.json', {'change': '1.C1', 'status': 'verified', 'by': 'owner',
                                                                      'ref': 'x'}, self.as_('bob', 'builders'))
        self.assertEqual(status, 403)

    def test_10C11_reading_needs_sign_in_unless_it_is_public(self):
        live = Live(self, self.dir)
        self.assertEqual(live.call('GET', '/api/v1/goals.json')[0], 401)
        self.assertEqual(live.call('GET', '/api/v1/me.json')[1]['user'], None)
        with urllib.request.urlopen(live.base + '/app.js') as r:
            self.assertEqual(r.status, 200)          # the UI holds no data
        self.assertEqual(live.call('GET', '/api/v1/goals.json', headers=self.as_('rita', 'readers'))[0], 200)
        self.write('.checkli/config.toml', self.read('.checkli/config.toml').replace('mode = "proxy"', 'mode = "proxy"\npublic_read = true'))
        self.assertEqual(Live(self, self.dir).call('GET', '/api/v1/goals.json')[0], 200)

    def test_10C11_only_admins_write_teams(self):
        team = {'apiVersion': 'checkli/v1', 'kind': 'Team', 'metadata': {'key': 'bobs', 'name': 'Bob', 'owner': 'builder'},
                'spec': {'group': 'builders', 'roles': ['owner']}}
        status, data, _ = self.live.call('PUT', '/api/v1/teams/bobs.json', team, dict(self.as_('bob', 'builders'), **{'If-None-Match': '*'}))
        self.assertEqual(status, 403, data)
        self.assertEqual(self.live.call('GET', '/api/v1/me.json', headers=self.as_('bob', 'builders'))[1]['decides'], [])
        status, data, _ = self.live.call('PUT', '/api/v1/teams/bobs.json', team, dict(self.as_('root', 'x'), **{'If-None-Match': '*'}))
        self.assertEqual(status, 403, 'root is no admin: admins are the admin role')

    def test_10C10_preconditions_as_http_says(self):
        live, board = self.live, self.as_('ann', 'board')
        status, goal, _ = live.call('GET', '/api/v1/goals/in-step.json')
        doc = {k: goal[k] for k in ('apiVersion', 'kind', 'metadata', 'spec')}
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(board, **{'If-Match': '*'}))[0], 200)
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(board, **{'If-None-Match': '*'}))[0], 412)
        gone = {'apiVersion': 'checkli/v1', 'kind': 'Goal', 'metadata': {'key': 'gone', 'name': 'G', 'owner': 'owner'}}
        self.assertEqual(live.call('PUT', '/api/v1/goals/gone.json', gone, dict(board, **{'If-Match': '"abc"'}))[0], 412)
        twin = {'apiVersion': 'checkli/v1', 'kind': 'Goal', 'metadata': {'key': 'in-step\n', 'name': 'Twin', 'owner': 'owner'}}
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step%0A.json', twin, dict(board, **{'If-None-Match': '*'}))[0], 422)

    def test_10C11_who_may_do_what(self):
        live = self.live
        status, me, _ = live.call('GET', '/api/v1/me.json', headers=self.as_('bob', 'builders'))
        self.assertEqual((me['user'], me['roles'], me['writes'], me['decides']), ('bob', ['builder'], True, []))
        status, goal, _ = live.call('GET', '/api/v1/goals/in-step.json')
        doc = {k: goal[k] for k in ('apiVersion', 'kind', 'metadata', 'spec')}
        tag = {'If-Match': goal['etag']}
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, tag)[0], 401)
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(self.as_('rita', 'readers'), **tag))[0], 403)
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(self.as_('bob', 'builders'), **tag))[0], 403)
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, dict(self.as_('root', 'x'), **tag))[0], 403)
        status, proc, _ = live.call('GET', '/api/v1/processes/build-change.json')
        pdoc = {k: proc[k] for k in ('apiVersion', 'kind', 'metadata', 'spec')}
        pdoc['metadata']['owner'] = 'owner'
        status, data, _ = live.call('PUT', '/api/v1/processes/build-change.json', pdoc, dict(self.as_('bob', 'builders'), **{'If-Match': proc['etag']}))
        self.assertEqual(status, 403, 'giving it away: bob would no longer own it')
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc,
                                   dict(self.as_('ann', 'board'), Origin='https://elsewhere.example.com', **tag))[0], 403)
        self.write('.checkli/config.toml', self.read('.checkli/config.toml').replace('mode = "proxy"', 'mode = "proxy"\ntrusted_proxies = ["10.0.0.0/8"]'))
        untrusted = Live(self, self.dir)
        status, me, _ = untrusted.call('GET', '/api/v1/me.json', headers=self.as_('ann', 'board'))
        self.assertIsNone(me['user'], 'headers from an address that is not the proxy are not believed')


class SignInNext(unittest.TestCase):
    def test_10C11_the_way_back_after_sign_in_stays_on_this_site(self):
        import re
        rx = r'/(?![/\\])[!-~]*'
        for good in ('/', '/#/v/goals', '/x?a=b'):
            self.assertTrue(re.fullmatch(rx, good), good)
        for bad in ('//evil.example.com', '/\\evil.example.com', '/x\r\nSet-Cookie: a=1', 'https://evil.example.com'):
            self.assertFalse(re.fullmatch(rx, bad), bad)
        src = slurp(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'checkli', 'oidc.py'))
        self.assertIn(f"re.fullmatch(r'{rx}', back)", src)


class GitProposals(Project):
    """the service with git as the truth: a write becomes a branch"""

    def git(self, *args):
        return subprocess.run(['git', '-C', self.dir] + list(args), capture_output=True, text=True, check=True).stdout.strip()

    def setUp(self):
        super().setUp()
        self.write('.checkli/config.toml', self.read('.checkli/config.toml') + '\n[service]\nwrites = true\n\n[access]\nmode = "none"\n')
        env = {'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.com', 'GIT_COMMITTER_NAME': 'Test',
               'GIT_COMMITTER_EMAIL': 'test@example.com'}
        os.environ.update({k: v for k, v in env.items()})
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in env])
        self.git('init', '-q', '-b', 'main')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'start')
        self.live = Live(self, self.dir)

    def test_10C10_a_write_in_git_becomes_a_branch_with_one_commit(self):
        live = self.live
        status, goal, _ = live.call('GET', '/api/v1/goals/in-step.json')
        doc = {k: goal[k] for k in ('apiVersion', 'kind', 'metadata', 'spec')}
        doc['metadata']['name'] = 'Proposed name'
        status, data, _ = live.call('PUT', '/api/v1/goals/in-step.json', doc, {'If-Match': goal['etag']})
        self.assertEqual(status, 202, data)
        branch = data['proposal']['branch']
        self.assertTrue(branch.startswith('checkli/local/goals-in-step-'))
        self.assertIn('name: Proposed name', self.git('show', f'{branch}:.checkli/model/goals/in-step.yaml'))
        self.assertEqual(self.git('log', '-1', '--format=%an', branch), 'local')
        self.assertEqual(self.git('rev-parse', f'{branch}~1'), self.git('rev-parse', 'main'))
        self.assertNotIn('Proposed name', self.read('.checkli/model/goals/in-step.yaml'), 'the working tree is untouched')
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertEqual(live.call('PUT', '/api/v1/goals/in-step.json', doc, {'If-Match': goal['etag'], 'Host': 'evil.example.com:80',
                                                                         'Origin': 'http://evil.example.com:80'})[0], 421)
        second = live.call('PUT', '/api/v1/goals/in-step.json', doc, {'If-Match': goal['etag']})[1]['proposal']['branch']
        self.assertNotEqual(second, branch, 'two proposals never share a branch')
        status, data, _ = live.call('POST', '/api/v1/records.json', {'change': '1.C1', 'status': 'approved', 'by': 'owner', 'ref': 'r'})
        self.assertEqual(status, 202, data)
        log = self.git('show', f'{data["proposal"]["branch"]}:.checkli/records.jsonl')
        self.assertEqual(json.loads(log)['change'], '1.C1')


# ------------------------------------------------------------------- OIDC
def prime(bits, rnd):
    while True:
        n = rnd.getrandbits(bits) | (1 << (bits - 1)) | 1
        if all(n % p for p in (3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)) and all(
                pow(a, n - 1, n) == 1 for a in (2, 3, 5, 7, 11, 13, 17, 19, 23)):
            d, s = n - 1, 0
            while d % 2 == 0:
                d, s = d // 2, s + 1
            if all(_witness(a, d, s, n) for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)):
                return n


def _witness(a, d, s, n):
    x = pow(a, d, n)
    if x in (1, n - 1):
        return True
    for _ in range(s - 1):
        x = pow(x, 2, n)
        if x == n - 1:
            return True
    return False


def keypair(seed=1):
    """an RSA key made for the test, 1024 bits: (n, e, d)"""
    rnd = random.Random(seed)
    e = 65537
    while True:
        p, q = prime(512, rnd), prime(512, rnd)
        phi = (p - 1) * (q - 1)
        if p != q and phi % e:
            return p * q, e, pow(e, -1, phi)


def b64(n):
    return oidc.b64url(n.to_bytes((n.bit_length() + 7) // 8, 'big'))


def sign(claims, n, d, kid='k1'):
    h = oidc.b64url(json.dumps({'alg': 'RS256', 'kid': kid}).encode())
    p = oidc.b64url(json.dumps(claims).encode())
    k = (n.bit_length() + 7) // 8
    t = oidc.DIGEST_INFO + hashlib.sha256(f'{h}.{p}'.encode()).digest()
    em = b'\x00\x01' + b'\xff' * (k - len(t) - 3) + b'\x00' + t
    return f'{h}.{p}.' + oidc.b64url(pow(int.from_bytes(em, 'big'), d, n).to_bytes(k, 'big'))


class SignIn(Project):
    @classmethod
    def setUpClass(cls):
        cls.n, cls.e, cls.d = keypair()

    def jwks(self):
        return [{'kty': 'RSA', 'kid': 'k1', 'n': b64(self.n), 'e': b64(self.e)}]

    def test_10C11_an_rs256_token_is_checked_whole(self):
        iss, now = 'https://id.example.com', time.time()
        good = {'iss': iss, 'aud': 'checkli', 'exp': now + 60, 'nonce': 'x', 'sub': 's'}
        self.assertEqual(oidc.verify_jwt(sign(good, self.n, self.d), self.jwks(), iss, 'checkli', 'x')['sub'], 's')
        for claims, why in ((dict(good, aud='other'), 'audience'), (dict(good, exp=now - 600), 'expired'),
                            (dict(good, iss='https://evil.example.com'), 'issuer'), (dict(good, nonce='y'), 'nonce')):
            with self.assertRaises(ValueError, msg=why):
                oidc.verify_jwt(sign(claims, self.n, self.d), self.jwks(), iss, 'checkli', 'x')
        token = sign(good, self.n, self.d)
        h, p, s = token.split('.')
        forged = oidc.b64url(json.dumps(dict(good, sub='admin')).encode())
        with self.assertRaises(ValueError):
            oidc.verify_jwt(f'{h}.{forged}.{s}', self.jwks(), iss, 'checkli', 'x')
        none = oidc.b64url(json.dumps({'alg': 'none'}).encode())
        with self.assertRaises(ValueError):
            oidc.verify_jwt(f'{none}.{p}.', self.jwks(), iss, 'checkli', 'x')

    def test_10C11_sign_in_with_the_code_flow_and_pkce(self):
        iss = 'https://id.example.com'
        os.environ['CHECKLI_SESSION_SECRET'] = 's' * 40
        self.addCleanup(os.environ.pop, 'CHECKLI_SESSION_SECRET')
        self.write('.checkli/config.toml', self.read('.checkli/config.toml')
                   + f'\n[access]\nmode = "oidc"\n[access.oidc]\nissuer = "{iss}"\nclient_id = "checkli"\n'
                     'redirect_uri = "http://127.0.0.1/auth/callback"\n')
        live = Live(self, self.dir)
        seen = {}

        def fetch(url, data=None):
            if url.endswith('/.well-known/openid-configuration'):
                return {'authorization_endpoint': f'{iss}/auth', 'token_endpoint': f'{iss}/token', 'jwks_uri': f'{iss}/jwks'}
            if url.endswith('/jwks'):
                return {'keys': self.jwks()}
            seen.update(data)
            return {'id_token': sign({'iss': iss, 'aud': 'checkli', 'exp': time.time() + 60, 'nonce': seen['nonce'],
                                      'sub': '1', 'preferred_username': 'ann', 'groups': ['/board']}, self.n, self.d)}
        live.svc.oidc.fetch = fetch

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        try:
            opener.open(live.base + '/auth/login?next=/%23/v/goals')
        except urllib.error.HTTPError as e:
            location, flow = e.headers['Location'], e.headers['Set-Cookie'].split(';')[0]
            e.close()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(location).query)
        self.assertEqual(q['code_challenge_method'], ['S256'])
        seen['nonce'] = q['nonce'][0]
        try:
            opener.open(urllib.request.Request(f'{live.base}/auth/callback?code=c&state={q["state"][0]}', headers={'Cookie': flow}))
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 302)
            session = [c for c in e.headers.get_all('Set-Cookie') if c.startswith('checkli_session=')][0].split(';')[0]
            e.close()
        verifier = seen['code_verifier']
        self.assertEqual(oidc.b64url(hashlib.sha256(verifier.encode()).digest()), q['code_challenge'][0])
        status, me, _ = live.call('GET', '/api/v1/me.json', headers={'Cookie': session})
        self.assertEqual((me['user'], me['access']), ('ann', 'oidc'))
        status, me, _ = live.call('GET', '/api/v1/me.json', headers={'Cookie': session[:-3] + 'AAA'})
        self.assertIsNone(me['user'])
        try:
            opener.open(urllib.request.Request(f'{live.base}/auth/callback?code=c&state=other', headers={'Cookie': flow}))
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)
            e.close()


if __name__ == '__main__':
    unittest.main()
