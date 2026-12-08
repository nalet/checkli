"""The model as entities: every item one envelope, typed by its kind's schema, its
references resolved, and the rules of the project's packs run over all of it.

The entities come from a store (`store.py`): by default the files of the model folder,
one YAML or JSON file an entity in the folder of its kind. A project that still keeps the
meta model as CSV tables (roles.csv, goals.csv …) has them read as entities as well, until
`checkli migrate` moves them."""
import csv
import os
import re
from dataclasses import dataclass, field

from . import schema as jsonschema
from .kinds import API_VERSION, Registry, own_kinds

PROBLEM_OF = {'required': 'CK-MOD-013', 'enum': 'CK-MOD-004', 'pattern': 'CK-MOD-005', 'type': 'CK-ENT-005',
              'range': 'CK-ENT-005', 'unknown': 'CK-ENT-006', 'const': 'CK-ENT-002', 'twice': 'CK-MOD-002'}


@dataclass
class Entity:
    kind: str
    key: str
    doc: dict                      # the envelope, typed
    file: str                      # where it was read: a path from the root, or db:Kind/key
    pos: dict = field(default_factory=dict)   # (path …) -> line
    source: str = 'yaml'

    @property
    def meta(self):
        return self.doc.get('metadata') or {}

    @property
    def spec(self):
        return self.doc.get('spec') or {}

    @property
    def name(self):
        return self.meta.get('name') or self.key

    @property
    def owner(self):
        return self.meta.get('owner', '')

    @property
    def lifecycle(self):
        return self.meta.get('lifecycle') or 'baseline'

    @property
    def id(self):
        return f'{self.kind}/{self.key}'

    def get(self, name, default=None):
        """a field by name: metadata first (key, name, owner …), else spec; dotted for nested"""
        if name in ('key', 'name', 'owner', 'lifecycle'):
            return getattr(self, name)
        head, _, rest = name.partition('.')
        v = self.meta.get(head) if head in self.meta else self.spec.get(head)
        for part in rest.split('.') if rest else []:
            v = v.get(part) if isinstance(v, dict) else None
        return default if v is None else v

    def list(self, name):
        v = self.get(name)
        return v if isinstance(v, list) else ([v] if v not in (None, '') else [])

    def line(self, *path):
        for p in (('spec',) + path, ('metadata',) + path, path):
            if p in self.pos:
                return self.pos[p]
        return self.pos.get(('metadata', 'key'), 1 if self.source != 'db' else 0)

    def as_dict(self):
        return self.doc


class Model:
    def __init__(self, p, loaded=None):
        from .packs import load_packs
        self.p = p
        m = p.config.get('model', {})
        from .store import model_folder
        self.folder = model_folder(p.config)
        self.pack_names, self.packs, pack_problems = load_packs(m.get('packs', []))
        own, own_problems = own_kinds(p.root, m.get('kinds', '.checkli/kinds'))
        ch = p.config.get('changes', {})
        self.registry = Registry(self.packs, own, ch.get('id', r'(?:\d+|[A-Z])\.C\d+'), p.statuses)
        self.by_kind = {k: {} for k in self.registry.kinds}
        self.load_problems = [(rel, line, 'CK-ENT-007', msg) for rel, line, msg in own_problems]
        self.load_problems += [(p.config_file, 0, 'CK-ENT-008', msg) for msg in pack_problems]
        self.refs = []            # (entity, path, target, value)
        self.typing = []          # (entity, path, what, message)
        if loaded is None:
            from .store import FileStore
            loaded = FileStore(p).load()
        docs, problems = loaded
        self.load_problems += problems
        for doc, rel, pos, source in docs:
            self.add(doc, rel, pos, source)
        self.add_tables()

    # -- reading
    def add(self, doc, rel, pos, source='yaml'):
        if not isinstance(doc, dict):
            self.load_problems.append((rel, 1, 'CK-ENT-002', 'the file holds no entity: a mapping with apiVersion, kind, metadata and spec'))
            return None
        kname = doc.get('kind')
        meta = doc.get('metadata') if isinstance(doc.get('metadata'), dict) else {}
        key = meta.get('key')
        if doc.get('apiVersion') != API_VERSION:
            self.load_problems.append((rel, pos.get(('apiVersion',), 1), 'CK-ENT-002',
                                       f'apiVersion is "{doc.get("apiVersion")}", and must be "{API_VERSION}"'))
        kind = self.registry.get(kname) if isinstance(kname, str) else None
        if not kind:
            hint = '' if kname else ': the file names no kind'
            self.load_problems.append((rel, pos.get(('kind',), 1), 'CK-ENT-003',
                                       f'"{kname}" is no kind of this project{hint}; the kinds come from the packs '
                                       f'{", ".join(self.pack_names)} and .checkli/kinds/'))
            return None
        if not isinstance(key, str) or not key:
            self.load_problems.append((rel, pos.get(('metadata',), 1), 'CK-ENT-002', 'metadata.key is empty'))
            return None
        if source in ('yaml', 'json'):
            folder = rel.rsplit('/', 2)
            stem = re.sub(r'\.(ya?ml|json)$', '', folder[-1])
            if len(folder) >= 2 and folder[-2] != kind.folder:
                self.load_problems.append((rel, pos.get(('kind',), 1), 'CK-ENT-004',
                                           f'a {kname} is kept in {self.folder}/{kind.folder}/, not in {folder[-2]}/'))
            if stem != key:
                self.load_problems.append((rel, pos.get(('metadata', 'key'), 1), 'CK-ENT-004',
                                           f'the file is {stem}, and its key {key}: the file is named by its key'))
        typed, problems, references = jsonschema.validate(doc, self.registry.schema(kname))
        e = Entity(kname, key, typed, rel, pos, source)
        for path, what, msg in problems:
            self.typing.append((e, path, what, msg))
        for path, target, value in references:
            self.refs.append((e, path, target, value))
        if key in self.by_kind[kname]:
            other = self.by_kind[kname][key]
            self.typing.append((e, ('metadata', 'key'), 'twice',
                                f'{kname} {key} twice: also {other.file}' + (f':{other.line()}' if other.line() else '')))
            return e
        self.by_kind[kname][key] = e
        return e

    def add_tables(self):
        """the meta model's CSV tables (roles.csv, goals.csv …), read as entities"""
        tables = legacy_tables(self.p.root, self.folder)
        if not tables:
            return
        docs, problems = from_tables(tables)
        self.load_problems += problems
        for doc, rel, line in docs:
            self.add(doc, rel, {(): line, ('metadata', 'key'): line}, 'csv')

    # -- asking
    def all(self, kind):
        return sorted(self.by_kind.get(kind, {}).values(), key=lambda e: e.key)

    def get(self, kind, key):
        return self.by_kind.get(kind, {}).get(key)

    def find(self, target, key):
        kinds = target if isinstance(target, list) else [target]
        if kinds == ['*']:
            kname, _, k = key.partition('/')
            return self.get(kname, k)
        for k in kinds:
            e = self.get(k, key)
            if e:
                return e
        return None

    def entities(self):
        for kind in self.registry.ordered():
            yield from self.all(kind.name)

    def count(self):
        return sum(len(v) for v in self.by_kind.values())

    def children(self, e):
        kind = self.registry.get(e.kind)
        if not kind.parent:
            return []
        return [x for x in self.all(e.kind) if x.get(kind.parent) == e.key]

    def ancestors(self, e):
        kind = self.registry.get(e.kind)
        out, seen, cur = [], {e.key}, e
        while kind.parent and cur.get(kind.parent):
            nxt = self.get(e.kind, cur.get(kind.parent))
            if not nxt or nxt.key in seen:
                break
            out.append(nxt)
            seen.add(nxt.key)
            cur = nxt
        return out

    def relations(self):
        """every resolved reference: (from entity, field, to entity)"""
        out = []
        for e, path, target, value in self.refs:
            if target in ('change', 'heading', 'file', 'package'):
                continue
            to = self.find(target, value)
            if to and to is not e and self.get(e.kind, e.key) is e:
                out.append((e, _field(path), to))
        return out

    def problem(self, e, path, code, message):
        if isinstance(path, str):
            path = tuple(path.split('.'))
        self.p.problem(e.file, e.line(*path) if path else e.line(), code, f'{e.kind} {e.key}: {message}', e.key)


def _field(path):
    """('spec', 'consumers', 2) -> 'consumers'"""
    names = [p for p in path if isinstance(p, str)]
    return names[-1] if names[0:1] == ['metadata'] else '.'.join(names[1:]) or names[-1]


# ---------------------------------------------------------------------- checks
def check(p):
    from .core import heading_ref
    m = p.model
    for rel, line, code, msg in m.load_problems:
        p.problem(rel, line, code, msg)
    for e, path, what, msg in m.typing:
        p.problem(e.file, e.line(*path[1:]) if path and path[0] in ('spec', 'metadata') else e.line(),
                  PROBLEM_OF.get(what, 'CK-ENT-005'), f'{e.kind} {e.key}: {msg}', e.key)
    packages = {r.get('key') for r in p.packages or []}
    for e, path, target, value in m.refs:
        if m.get(e.kind, e.key) is not e:
            continue
        name = jsonschema.label(path)
        line = e.line(*path[1:])
        if target == 'change':
            if value not in p.changes:
                p.problem(e.file, line, 'CK-MOD-006', f'{e.kind} {e.key}: {name} names {value}, which is no change', e.key)
            elif p.changes[value].status == 'withdrawn':
                p.problem(e.file, line, 'CK-MOD-007', f'{e.kind} {e.key}: {name} names {value}, which is withdrawn', e.key)
        elif target == 'heading':
            why = heading_ref(p, value)
            if why:
                p.problem(e.file, line, 'CK-MOD-008', f'{e.kind} {e.key}: {name}: {why}', e.key)
        elif target == 'file':
            if not os.path.exists(p.path(value.partition('#')[0])):
                p.problem(e.file, line, 'CK-MOD-014', f'{e.kind} {e.key}: {name}: {value} does not exist', e.key)
        elif target == 'package':
            if value not in packages:
                p.problem(e.file, line, 'CK-MOD-009', f'{e.kind} {e.key}: {name} "{value}" is no work package', e.key)
        else:
            kinds = target if isinstance(target, list) else [target]
            if kinds == ['*']:
                kname = value.partition('/')[0]
                if kname not in m.registry.kinds:
                    p.problem(e.file, line, 'CK-MOD-009', f'{e.kind} {e.key}: {name} "{value}" is not KIND/KEY with a kind of this project', e.key)
                    continue
            if not m.find(kinds, value):
                known = [k for k in kinds if k in m.registry.kinds or k == '*']
                what = ' or '.join(known) if known else ' or '.join(kinds) + ' (no kind of this project: add its pack)'
                p.problem(e.file, line, 'CK-MOD-009', f'{e.kind} {e.key}: {name} "{value}" is no {what}', e.key)
    for pk in m.packs:
        rules = getattr(pk, 'rules', None)
        if rules:
            rules(m, p)


# ----------------------------------------------------------- the CSV meta model
TABLES = ['roles', 'goals', 'areas', 'capabilities', 'processes', 'components', 'contracts', 'responsibilities', 'scope']
ITEM_KIND = {'goal': 'Goal', 'area': 'Capability', 'capability': 'Capability', 'process': 'Process',
             'component': 'Component', 'contract': 'Contract'}


def legacy_tables(root, folder):
    """{name: (rel, [row])} for the meta model's CSV files in the model folder"""
    out = {}
    for name in TABLES:
        rel = f'{folder}/{name}.csv'
        path = os.path.join(root, rel)
        if os.path.exists(path):
            with open(path, encoding='utf-8', newline='') as f:
                rows = []
                for i, r in enumerate(csv.DictReader(f), 2):
                    r = {k: (v or '').strip() for k, v in r.items() if k is not None}
                    r['_line'] = i
                    rows.append(r)
            out[name] = (rel, rows)
    return out


def _split(v):
    return [x.strip() for x in (v or '').split(';') if x.strip()]


def _doc(kind, key, name, owner=None, spec=None, **meta):
    md = {'key': key, 'name': name}
    if owner:
        md['owner'] = owner
    md.update({k: v for k, v in meta.items() if v not in (None, '', [], {})})
    d = {'apiVersion': API_VERSION, 'kind': kind, 'metadata': md}
    spec = {k: v for k, v in (spec or {}).items() if v not in (None, '', [], {})}
    if spec:
        d['spec'] = spec
    return d


def from_tables(tables):
    """the CSV meta model -> ([(entity doc, rel, line)], problems): areas become capabilities
    of level 1, the scope a capability's `scope`, the responsibilities the items' R, C and I"""
    docs, problems, index = [], [], {}

    def put(kind, d, rel, line):
        docs.append((d, rel, line))
        index.setdefault((kind, d['metadata']['key']), d)

    for name, (rel, rows) in tables.items():
        for r in rows:
            k, line = r.get('key', ''), r['_line']
            if name == 'roles':
                put('Role', _doc('Role', k, r.get('role') or k, description=r.get('description')), rel, line)
            elif name == 'goals':
                put('Goal', _doc('Goal', k, r.get('goal') or k, r.get('owner'), {'parent': r.get('parent'), 'why': r.get('why')}), rel, line)
            elif name == 'areas':
                put('Capability', _doc('Capability', k, r.get('name') or k, r.get('owner'),
                                       {'level': '1', 'depth': r.get('depth'), 'spec': r.get('spec')}), rel, line)
            elif name == 'capabilities':
                put('Capability', _doc('Capability', k, r.get('capability') or k, r.get('owner'),
                                       {'parent': r.get('area'), 'level': '2' if r.get('area') else '1',
                                        'goals': _split(r.get('goal')), 'status': r.get('status'),
                                        'changes': _split(r.get('changes')), 'spec': r.get('spec')}), rel, line)
            elif name == 'processes':
                put('Process', _doc('Process', k, r.get('process') or k, r.get('owner'),
                                    {'parent': r.get('parent'), 'level': r.get('level'), 'order': r.get('order'),
                                     'capabilities': _split(r.get('capabilities')), 'spec': r.get('spec')}), rel, line)
            elif name == 'components':
                put('Component', _doc('Component', k, r.get('component') or k, r.get('owner'),
                                      {'type': r.get('kind'), 'status': r.get('status'), 'code': r.get('code')}), rel, line)
            elif name == 'contracts':
                put('Contract', _doc('Contract', k, r.get('contract') or k, r.get('owner'),
                                     {'type': r.get('kind'), 'provider': r.get('provider'), 'consumers': _split(r.get('consumers')),
                                      'version': r.get('version'), 'definition': r.get('definition'), 'status': r.get('status'),
                                      'changes': _split(r.get('changes')), 'spec': r.get('spec')}), rel, line)
    for name, (rel, rows) in tables.items():
        for r in rows:
            if name == 'scope':
                d = index.get(('Capability', r.get('key')))
                if not d:
                    problems.append((rel, r['_line'], 'CK-MOD-009', f'scope: "{r.get("key")}" is no capability'))
                    continue
                d.setdefault('spec', {})['scope'] = {'answer': r.get('scope'), 'why': r.get('why')}
            elif name == 'responsibilities':
                kind, _, key = r.get('item', '').partition(':')
                d = index.get((ITEM_KIND.get(kind), key))
                letter = {'R': 'responsible', 'C': 'consulted', 'I': 'informed'}.get(r.get('raci'))
                if not d:
                    problems.append((rel, r['_line'], 'CK-META-003', f'item "{r.get("item")}" is not KIND:KEY of an item that exists '
                                                                    f'(KIND one of {", ".join(ITEM_KIND)})'))
                elif not letter:
                    problems.append((rel, r['_line'], 'CK-MOD-004', f'raci "{r.get("raci")}" is none of R, C, I'))
                else:
                    d['metadata'].setdefault(letter, []).append(r.get('role'))
    return docs, problems
