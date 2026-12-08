"""The read API: every read a GET of a path ending in `.json` under /api/v1/, so a
static build writes each as a file (`checkli build`) and the service answers it live
(`checkli serve`). The UI, the CLI's JSON and the MCP tools read the same data.

  index.json                    the project, its packs, kinds, views and counts
  kinds.json                    every kind: pack, layer, folder, count
  schemas/<Kind>.json           a kind's JSON Schema
  <folder>.json                 a kind's entities (the first 1000; then <folder>-page-2.json …)
  <folder>/<key>.json           one entity, its etag, its relations both ways, its problems
  changes.json                  the register: every change, its package and its approval
  changes/<number>.json         one change: its row, home, package, records, what names it
  records.json                  the decisions, and the head of the log
  packages.json                 the work packages and how far each is built
  problems.json                 what checkli check finds
  pages.json, pages/<id>.json   the specification's pages, rendered
  search-index.json             every entity and change, for search in the browser
"""
import datetime
import os
import re

from . import __version__, markdown
from .core import next_changes, run_checks, split
from .records import head
from .store import canonical, etag

PAGE = 1000


def page_id(rel):
    """a page's id in the API and the UI: .checkli/spec/register.md -> spec/register"""
    rel = re.sub(r'^\.checkli/', '', rel)
    return re.sub(r'\.md$', '', rel)


class API:
    def __init__(self, p, mode='static'):
        self.p = p
        self.m = p.model
        self.mode = mode
        self.problems, self.held = run_checks(p)
        self.ran = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        cfg = p.config.get('project', {})
        self.name = cfg.get('name', 'checkli')
        self.repo = cfg.get('repository', '')
        self.pages_ = self.find_pages()
        self._rel = None
        self._members = None

    # -- helpers
    def find_pages(self):
        site = self.p.config.get('site', {})
        pats = site.get('pages') or self.p.config.get('changes', {}).get('files', [])
        return {self.p.rel(f): page_id(self.p.rel(f)) for f in self.p.files(pats) if f.endswith('.md')}

    def relations(self):
        if self._rel is None:
            out, inn = {}, {}
            for e, fld, to in self.m.relations():
                out.setdefault(e.id, []).append(self.link(to, fld))
                inn.setdefault(to.id, []).append(self.link(e, fld))
            self._rel = (out, inn)
        return self._rel

    def link(self, e, fld=None):
        k = self.m.registry.get(e.kind)
        d = {'kind': e.kind, 'folder': k.folder, 'key': e.key, 'name': e.name}
        if fld:
            d['field'] = fld
        return d

    def entity_json(self, e):
        doc = canonical(e.doc, self.m.registry)
        return dict(doc, etag=etag(doc), file=e.file)

    def packages_of(self):
        if self._members is None:
            of = self.p.package_of()
            members = {}
            for cid, k in of.items():
                if cid in self.p.changes:
                    members.setdefault(k, []).append(cid)
            for cid in self.p.changes:
                chapter = cid.partition('.C')[0]
                for pk in self.p.packages or []:
                    if cid not in of and f'{chapter}.*' in split(pk.get('changes')):
                        members.setdefault(pk['key'], []).append(cid)
                        of[cid] = pk['key']
            self._members = (of, members)
        return self._members

    def approval(self, cid):
        ap = self.p.approvals(cid)
        if not ap:
            return None
        r = ap[-1]
        return {'date': r.get('date'), 'by': r.get('by'), 'ref': r.get('ref'),
                'current': r.get('target') == self.p.changes[cid].fingerprint}

    # -- the resources
    def index(self):
        from .packs import PACKS
        n = {s: 0 for s in self.p.statuses}
        for c in self.p.changes.values():
            n[c.status] = n.get(c.status, 0) + 1
        views = []
        for name in self.m.pack_names:
            for v, title in PACKS[name].VIEWS:
                views.append({'view': v, 'title': title, 'pack': name})
        words = {}
        for name in self.m.pack_names:
            for w, d in PACKS[name].WORDS.items():
                words[w] = {'definition': d, 'pack': name}
        truth, _ = self.p.workspace()
        return {'name': self.name, 'about': self.p.config.get('project', {}).get('about', ''), 'repository': self.repo,
                'version': __version__, 'ran': self.ran, 'mode': self.mode, 'truth': truth, 'store': self.p.store.name,
                'packs': [{'pack': x, 'about': PACKS[x].ABOUT} for x in self.m.pack_names],
                'kinds': self.kinds()['kinds'], 'views': views, 'words': words, 'statuses': self.p.statuses,
                'roles': self.p.roles, 'columns': self.p.columns,
                'counts': {'changes': n, 'entities': self.m.count(), 'records': len(self.p.records),
                           'problems': len(self.problems), 'held': len(self.held)},
                'next': [dict(c.as_dict(), package=k) for k, c in next_changes(self.p)]}

    def kinds(self):
        return {'kinds': [{'kind': k.name, 'folder': k.folder, 'pack': k.pack, 'layer': k.layer, 'title': k.plural(),
                           'about': k.about, 'archimate': k.archimate, 'parent': k.parent,
                           'count': len(self.m.by_kind[k.name])} for k in self.m.registry.ordered()]}

    def kind_items(self, kname, page=1):
        k = self.m.registry.get(kname)
        items = self.m.all(kname)
        pages = max(1, (len(items) + PAGE - 1) // PAGE)
        chunk = items[(page - 1) * PAGE:page * PAGE]
        out = {'kind': k.name, 'folder': k.folder, 'count': len(items), 'page': page, 'pages': pages,
               'items': [self.entity_json(e) for e in chunk]}
        if page < pages:
            out['next'] = f'{k.folder}-page-{page + 1}.json'
        return out

    def entity(self, kname, key):
        e = self.m.get(kname, key)
        if not e:
            return None
        out, inn = self.relations()
        d = self.entity_json(e)
        d['relations'] = {'out': out.get(e.id, []), 'in': inn.get(e.id, [])}
        d['problems'] = [x.as_dict() for x in self.problems if x.file == e.file and (x.subject in ('', e.key))]
        kids = self.m.children(e)
        if kids:
            d['children'] = [self.link(c) for c in kids]
        return d

    def change_json(self, c):
        of, _ = self.packages_of()
        d = c.as_dict()
        d['package'] = of.get(c.id, '')
        d['approval'] = self.approval(c.id)
        d['page'] = self.pages_.get(c.home.partition('#')[0] if c.home else c.file, '')
        return d

    def changes(self):
        return {'changes': [self.change_json(c) for c in sorted(self.p.changes.values(), key=lambda c: self.p.number_key(c.id))]}

    def change(self, cid):
        c = self.p.changes.get(cid)
        if not c:
            return None
        d = self.change_json(c)
        d['records'] = [{k: v for k, v in r.items() if k != '_line'} for r in self.p.records if r.get('change') == cid]
        d['named_by'] = sorted({(e.kind, e.key) for e, path, target, value in self.m.refs if target == 'change' and value == cid})
        d['named_by'] = [self.link(self.m.get(k, key)) for k, key in d['named_by'] if self.m.get(k, key)]
        if c.entity:
            e = self.m.get('Change', cid)
            if e:
                d['entity'] = self.entity_json(e)
        return d

    def records(self):
        rel = self.p.records_file or ''
        return {'records': [{k: v for k, v in r.items() if k != '_line'} for r in self.p.records],
                'head': head(self.p, rel) if rel else ''}

    def packages(self):
        of, members = self.packages_of()
        out = []
        for pk in self.p.packages or []:
            ids = [c for c in members.get(pk['key'], []) if self.p.changes[c].status != 'withdrawn']
            out.append({'key': pk['key'], 'name': pk.get('package', ''), 'needs': split(pk.get('needs')),
                        'changes': sorted(ids, key=self.p.number_key), 'note': pk.get('note', ''),
                        'built': sum(1 for c in ids if self.p.changes[c].status in ('built', 'verified')), 'total': len(ids)})
        return {'packages': out}

    def problems_json(self):
        from .codes import explain
        return {'ran': self.ran, 'problems': [dict(x.as_dict(), fix=(explain(x.code) or {}).get('fix', '')) for x in self.problems],
                'held': [x.as_dict() for x in self.held]}

    def pages(self):
        out = []
        for src, pid in sorted(self.pages_.items()):
            title = src
            try:
                with open(self.p.path(src), encoding='utf-8') as f:
                    first = next((ln for ln in f if ln.startswith('# ')), '')
                title = first[2:].strip() or src
            except OSError:
                pass
            out.append({'id': pid, 'source': src, 'title': title})
        return {'pages': out}

    def page(self, pid):
        src = next((s for s, i in self.pages_.items() if i == pid), None)
        if not src:
            return None
        with open(self.p.path(src), encoding='utf-8') as f:
            text = f.read()
        body, mermaid, toc = markdown.render(text, lambda h: self.href(src, h))
        title = next((t for lvl, t, a in toc if lvl == 1), src)
        return {'id': pid, 'source': src, 'title': title, 'html': body, 'mermaid': mermaid,
                'toc': [{'level': lvl, 'text': t, 'anchor': a} for lvl, t, a in toc]}

    def href(self, src, target):
        """a link written in a page, as a link of the UI"""
        if re.match(r'^[a-z][a-z0-9+.-]*:', target):
            return target
        if target.startswith('#'):
            return f'#/p/{self.pages_.get(src, "")}{target}'
        file, _, anchor = target.partition('#')
        path = os.path.normpath(os.path.join(os.path.dirname(src), file)).replace(os.sep, '/')
        if path in self.pages_:
            return f'#/p/{self.pages_[path]}' + (f'#{anchor}' if anchor else '')
        folder = self.m.folder
        if path == folder or path.startswith(folder + '/'):
            rest = path[len(folder):].strip('/')
            parts = rest.split('/')
            kind = self.m.registry.by_folder.get(parts[0]) if parts[0] else None
            if kind and len(parts) == 2 and re.sub(r'\.(ya?ml|json)$', '', parts[1]):
                return f'#/k/{kind.folder}/{re.sub(r"[.](ya?ml|json)$", "", parts[1])}'
            if kind:
                return f'#/k/{kind.folder}'
            return '#/kinds'
        if path == self.p.records_file:
            return '#/v/records'
        if self.repo:
            return f'{self.repo}/blob/main/{path}' + (f'#{anchor}' if anchor else '')
        return target

    def search_index(self):
        out = []
        for e in self.m.entities():
            words = [e.name, e.key, e.meta.get('description', '')]
            for v in e.spec.values():
                if isinstance(v, str):
                    words.append(v)
                elif isinstance(v, list):
                    words += [x for x in v if isinstance(x, str)]
            out.append({'kind': e.kind, 'folder': self.m.registry.get(e.kind).folder, 'key': e.key, 'name': e.name,
                        'text': ' '.join(w for w in words if w).lower()[:600]})
        for c in self.p.changes.values():
            out.append({'kind': 'Change', 'folder': 'changes', 'key': c.id, 'name': c.title,
                        'text': f'{c.id} {c.title} {c.where} {c.target}'.lower()[:600]})
        return {'entries': out}

    def search(self, q, limit=50):
        words = [w for w in q.lower().split() if w]
        if not words:
            return {'q': q, 'results': []}
        hits = [x for x in self.search_index()['entries'] if all(w in x['text'] or w in x['key'].lower() for w in words)]
        hits.sort(key=lambda x: (0 if all(w in x['name'].lower() for w in words) else 1, x['kind'], x['key']))
        return {'q': q, 'results': [{k: v for k, v in x.items() if k != 'text'} for x in hits[:limit]]}

    # -- one path, or all of them
    def get(self, path):
        """'/api/v1/…json' -> the data, or None"""
        m = re.fullmatch(r'/api/v1/(.+)\.json', path)
        if not m:
            return None
        rest = m.group(1)
        fixed = {'index': self.index, 'kinds': self.kinds, 'changes': self.changes, 'records': self.records,
                 'packages': self.packages, 'problems': self.problems_json, 'pages': self.pages,
                 'search-index': self.search_index}
        if rest in fixed:
            return fixed[rest]()
        if rest.startswith('schemas/'):
            k = rest[len('schemas/'):]
            return self.m.registry.schema(k) if k in self.m.registry.kinds else None
        if rest.startswith('pages/'):
            return self.page(rest[len('pages/'):])
        if rest.startswith('changes/'):
            return self.change(rest[len('changes/'):])
        pm = re.fullmatch(r'([a-z0-9-]+)-page-(\d+)', rest)
        if pm and pm.group(1) in self.m.registry.by_folder:
            return self.kind_items(self.m.registry.by_folder[pm.group(1)].name, int(pm.group(2)))
        if rest in self.m.registry.by_folder:
            return self.kind_items(self.m.registry.by_folder[rest].name)
        folder, _, key = rest.partition('/')
        if folder in self.m.registry.by_folder and key:
            return self.entity(self.m.registry.by_folder[folder].name, key)
        return None

    def files(self):
        """every path of the API, for the static build"""
        out = {}
        for name in ('index', 'kinds', 'changes', 'records', 'packages', 'problems', 'pages', 'search-index'):
            out[f'api/v1/{name}.json'] = self.get(f'/api/v1/{name}.json')
        for k in self.m.registry.ordered():
            out[f'api/v1/schemas/{k.name}.json'] = self.m.registry.schema(k.name)
            if k.name == 'Change':
                continue
            first = self.kind_items(k.name)
            out[f'api/v1/{k.folder}.json'] = first
            for n in range(2, first['pages'] + 1):
                out[f'api/v1/{k.folder}-page-{n}.json'] = self.kind_items(k.name, n)
            for e in self.m.all(k.name):
                out[f'api/v1/{k.folder}/{e.key}.json'] = self.entity(k.name, e.key)
        for cid in self.p.changes:
            out[f'api/v1/changes/{cid}.json'] = self.change(cid)
        for pid in self.pages_.values():
            out[f'api/v1/pages/{pid}.json'] = self.page(pid)
        return out
