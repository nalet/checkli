"""The meta model every Checkli project can use: why (goals), what (areas and
capabilities), how (processes), with what (components and the contracts between them),
and who (roles, each item's one accountable owner, and who else is responsible,
consulted or informed). Each part is a CSV file in the model folder (`[model] dir`,
by default .checkli/model); a part whose file is not there is a part the project does
not use. A project's own [[table]] of the same name replaces the built-in one."""
import os

from .core import split

ROLE = {'refs': 'table:roles'}

TABLES = [
    ('roles', {'role': {'required': True}}),
    ('goals', {'goal': {'required': True}, 'parent': {'refs': 'table:goals'},
               'owner': dict(ROLE, required=True)}),
    ('areas', {'name': {'required': True}, 'depth': {'values': ['deep', 'working', 'stub']},
               'owner': ROLE, 'spec': {'refs': 'heading'}}),
    ('capabilities', {'capability': {'required': True}, 'area': {'refs': 'table:areas'},
                      'goal': {'refs': 'table:goals'}, 'owner': dict(ROLE, required=True),
                      'status': {'values': ['built', 'partial', 'no']},
                      'changes': {'refs': 'change', 'many': ';'}, 'spec': {'refs': 'heading'}}),
    ('processes', {'process': {'required': True}, 'parent': {'refs': 'table:processes'},
                   'level': {'values': ['1', '2', '3', '4']}, 'order': {'pattern': r'\d+', 'what': 'a whole number'},
                   'owner': dict(ROLE, required=True), 'capabilities': {'refs': 'table:capabilities', 'many': ';'},
                   'spec': {'refs': 'heading'}}),
    ('components', {'component': {'required': True}, 'owner': ROLE,
                    'status': {'values': ['planned', 'active', 'retired', 'external']}, 'code': {'refs': 'file'}}),
    ('contracts', {'contract': {'required': True},
                   'kind': {'values': ['api', 'event', 'schema', 'file', 'cli', 'service-level', 'agreement']},
                   'provider': {'refs': 'table:components', 'required': True},
                   'consumers': {'refs': 'table:components', 'many': ';'},
                   'definition': {'refs': 'file'}, 'owner': dict(ROLE, required=True),
                   'status': {'values': ['proposed', 'active', 'deprecated', 'retired']},
                   'changes': {'refs': 'change', 'many': ';'}, 'spec': {'refs': 'heading'}}),
    ('responsibilities', {'item': {'required': True}, 'role': dict(ROLE, required=True),
                          'raci': {'values': ['R', 'C', 'I'], 'required': True}}),
    ('scope', {'scope': {'values': ['later', 'plugin', 'out']}, 'why': {'required': True}}),
]
KINDS = ['goal', 'area', 'capability', 'process', 'component', 'contract']
TABLE_OF = {'goal': 'goals', 'area': 'areas', 'capability': 'capabilities', 'process': 'processes',
            'component': 'components', 'contract': 'contracts'}
KEYLESS = {'responsibilities'}


def tables_for(config, root):
    """the built-in tables whose files exist, as [[table]] entries"""
    m = config.get('model', {})
    folder = m.get('dir')
    if not folder:
        return []
    mine = {t['name'] for t in config.get('table', [])}
    out = []
    for name, columns in TABLES:
        path = f'{folder.rstrip("/")}/{name}.csv'
        if name in mine or not os.path.exists(os.path.join(root, path)):
            continue
        t = {'name': name, 'path': path, 'key': 'key', 'columns': columns, 'builtin': True}
        if name in KEYLESS:
            t['key'] = None
        if name == 'capabilities':
            t['answer'] = {'status': 'status', 'built': ['built'], 'changes': 'changes', 'scope': 'scope'}
        out.append(t)
    return out


def rows(p, name):
    return p.tables.get(name, [])


def by_key(p, name):
    return {r.get('key'): r for r in rows(p, name)}


def check(p):
    """what only the meta model knows: levels, cycles, owners and the rest of RACI,
    contracts with someone on both ends, goals that something serves"""
    tables = {t['name']: t for t in p.config.get('table', [])}
    goals, procs, caps = by_key(p, 'goals'), by_key(p, 'processes'), rows(p, 'capabilities')
    for name, parent in (('goals', 'parent'), ('processes', 'parent')):
        if name not in tables:
            continue
        rel, keys = tables[name]['path'], by_key(p, name)
        for k, r in keys.items():
            seen, cur = {k}, r.get(parent)
            while cur and cur in keys:
                if cur in seen:
                    p.problem(rel, r['_line'], 'CK-META-002', f'{k} is its own ancestor, by way of {parent}', k)
                    break
                seen.add(cur)
                cur = keys[cur].get(parent)
    if 'processes' in tables:
        rel = tables['processes']['path']
        children = {}
        for k, r in procs.items():
            if r.get('parent'):
                children.setdefault(r['parent'], []).append(k)
        for k, r in procs.items():
            lvl, par = r.get('level', ''), procs.get(r.get('parent', ''))
            if lvl.isdigit():
                want = int(par['level']) + 1 if par and par.get('level', '').isdigit() else 1
                if int(lvl) != want:
                    p.problem(rel, r['_line'], 'CK-META-001', f'{k} is at level {lvl}; '
                              + (f'its parent {r["parent"]} is at {par["level"]}' if par else 'a process without a parent is at 1'), k)
            if k not in children and not split(r.get('capabilities')):
                p.problem(rel, r['_line'], 'CK-META-007', f'{k} is a step no other process refines, and requires no capability', k)
    if 'responsibilities' in tables:
        rel = tables['responsibilities']['path']
        for r in rows(p, 'responsibilities'):
            kind, _, key = r.get('item', '').partition(':')
            t = TABLE_OF.get(kind)
            if not t or not key:
                p.problem(rel, r['_line'], 'CK-META-003', f'item "{r.get("item")}" is not KIND:KEY with KIND one of {", ".join(KINDS)}')
            elif t not in tables or key not in by_key(p, t):
                p.problem(rel, r['_line'], 'CK-META-003', f'item {r["item"]}: no {kind} {key}', r['item'])
            elif r.get('role') and by_key(p, t)[key].get('owner') == r.get('role'):
                p.problem(rel, r['_line'], 'CK-META-004', f'{r["role"]} owns {r["item"]} already: the owner is accountable, '
                                                          'and is not listed again', r['item'])
    if 'contracts' in tables:
        rel = tables['contracts']['path']
        for r in rows(p, 'contracts'):
            if not split(r.get('consumers')):
                p.problem(rel, r['_line'], 'CK-META-005', f'{r.get("key")} has no consumer: a contract is a promise to someone', r.get('key'))
    if 'goals' in tables and goals:
        rel = tables['capabilities']['path'] if 'capabilities' in tables else ''
        served = {c.get('goal') for c in caps}
        parents = {g.get('parent') for g in goals.values()}
        for c in caps:
            if not c.get('goal'):
                p.problem(rel, c['_line'], 'CK-META-008', f'{c.get("key")} serves no goal', c.get('key'))
        if 'capabilities' in tables:
            for k, g in goals.items():
                if k not in served and k not in parents:
                    p.problem(tables['goals']['path'], g['_line'], 'CK-META-009',
                              f'{k}: no capability serves it and no goal refines it', k)


def raci(p):
    """[(kind, key, name, {role: letter})] for every item with an owner or a responsibility"""
    names = {'goals': 'goal', 'areas': 'name', 'capabilities': 'capability', 'processes': 'process',
             'components': 'component', 'contracts': 'contract'}
    out, index = [], {}
    for kind in KINDS:
        t = TABLE_OF[kind]
        for r in rows(p, t):
            cells = {}
            if r.get('owner'):
                cells[r['owner']] = 'A'
            index[f'{kind}:{r.get("key")}'] = cells
            out.append((kind, r.get('key'), r.get(names[t], ''), cells))
    for r in rows(p, 'responsibilities'):
        if r.get('item') in index and r.get('role'):
            index[r['item']].setdefault(r['role'], r.get('raci', ''))
    return out
