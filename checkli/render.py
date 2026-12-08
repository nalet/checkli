"""The generated blocks: tables and counts written from the model into the pages.
Generated tables inside written prose, never generated prose: every word a block
shows is a word somebody wrote in a row, a column name or the configuration."""
import os

from .core import split


def cell(v):
    return (v or '').replace('|', '\\|').replace('\n', ' ')


def table(header, rows):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    out += ['| ' + ' | '.join(cell(c) for c in r) + ' |' for r in rows]
    return '\n'.join(out) + '\n'


def link(p, ref, here, text):
    """a reference from the root (spec/x.md#anchor), as a link from the block's folder"""
    file, _, anchor = ref.partition('#')
    rel = os.path.relpath(p.path(file), p.path(here or '.')).replace(os.sep, '/')
    return f'[{text}]({rel}{"#" + anchor if anchor else ""})'


def change_link(p, cid, here):
    c = p.changes.get(cid)
    if not c:
        return cid
    if c.home:
        return link(p, c.home, here, cid)
    return link(p, f'{c.file}#{c.anchor}' if c.anchor else c.file, here, cid)


def counts(p):
    out = {s: 0 for s in p.statuses}
    for c in p.changes.values():
        out[c.status] = out.get(c.status, 0) + 1
    return out


def block(p, b, here):
    kind = b.get('render', b['name'])
    return RENDER[kind](p, b, here)          # a LookupError: the block names something there is not


def render_status(p, b, here):
    n = counts(p)
    rows = [[s, str(n.get(s, 0))] for s in p.statuses]
    rows.append(['all', str(sum(n.values()))])
    return table(['Status', 'Changes'], rows)


def render_table(p, b, here):
    t = next((t for t in p.config.get('table', []) if t['name'] == b['table']), None)
    if t is None:
        raise LookupError(b['table'])
    cols = b.get('columns') or list(t.get('columns', {}))
    titles = b.get('titles', cols)
    specs = t.get('columns', {})
    rows = p.tables[b['table']]

    def show(r, c):
        v = r.get(c, '')
        spec = specs.get(c, {})
        if spec.get('refs') == 'change':
            return ', '.join(change_link(p, x, here) for x in split(v, spec.get('many', ';')))
        if spec.get('refs') == 'heading' and v:
            return link(p, v, here, b.get('link_text', 'spec'))
        return v
    group = b.get('group')
    if not group:
        return table(titles, [[show(r, c) for c in cols] for r in rows])
    names = {}
    gt = b.get('group_table')
    if gt:
        gspec = next(t for t in p.config.get('table', []) if t['name'] == gt)
        names = {r.get(gspec.get('key', 'key')): r.get(b.get('group_name', 'name')) for r in p.tables[gt]}
    out, order = [], []
    for r in rows:
        if r.get(group) not in order:
            order.append(r.get(group))
    for g in order:
        out.append(f'{b.get("group_level", "###")} {names.get(g) or g}\n')
        out.append(table(titles, [[show(r, c) for c in cols] for r in rows if r.get(group) == g]))
    return '\n'.join(out)


def render_entities(p, b, here):
    """a kind's entities as a table: columns are fields (name, owner, status, spec.x …);
    group by a reference field (its entity's name heads each group); only those that
    have a field (has = "scope") or no children (leaves = true)"""
    m = p.model
    kind = m.registry.kinds[b['kind']]
    cols = b.get('columns') or ['key', 'name', 'owner']
    titles = b.get('titles', cols)
    rows = m.all(kind.name)
    if b.get('has'):
        rows = [e for e in rows if e.get(b['has']) not in (None, '', [], {})]
    if b.get('leaves'):
        rows = [e for e in rows if not m.children(e)]
    spec = kind.spec

    def show(e, c):
        v = e.get(c)
        target = (spec.get(c, {}).get('items') or spec.get(c, {})).get('x-ref') if c in spec else None
        vals = v if isinstance(v, list) else ([v] if v not in (None, '') else [])
        if target == 'change':
            return ', '.join(change_link(p, x, here) for x in vals)
        if target == 'heading' and vals:
            return link(p, vals[0], here, b.get('link_text', 'spec'))
        return ', '.join(str(x) for x in vals)
    group = b.get('group')
    if not group:
        return table(titles, [[show(e, c) for c in cols] for e in rows])
    out, order = [], []
    for e in rows:
        if e.get(group) not in order:
            order.append(e.get(group))
    target = (spec.get(group, {}).get('x-ref')) if group in spec else None
    for g in order:
        ge = m.find(target, g) if target and g else None
        out.append(f'{b.get("group_level", "###")} {ge.name if ge else (g or "—")}\n')
        out.append(table(titles, [[show(e, c) for c in cols] for e in rows if e.get(group) == g]))
    return '\n'.join(out)


def render_changes_table(p, b, here):
    """the Changes table of a chapter, written from the changes kept as entities"""
    chapter = str(b.get('chapter', ''))
    rows = [c for c in sorted(p.changes.values(), key=lambda c: p.number_key(c.id))
            if getattr(c, 'entity', False) and c.id.partition('.C')[0] == chapter]
    return table(p.columns, [[c.id, c.title, c.where, c.today, c.target, c.status] for c in rows])


def render_packages(p, b, here):
    of = p.package_of()
    rows = []
    for pk in p.packages or []:
        mine = [c for c, k in of.items() if k == pk['key'] and c in p.changes and p.changes[c].status != 'withdrawn']
        built = [c for c in mine if p.changes[c].status in ('built', 'verified')]
        rows.append([pk.get('package', ''), ', '.join(split(pk.get('needs'))) or '—',
                     f'{len(built)} of {len(mine)}', pk.get('note', '')])
    return table(['Package', 'Needs', 'Built', 'What it is for'], rows)


def render_changes(p, b, here):
    want = b.get('statuses')
    rows = [[change_link(p, c.id, here), c.title, c.status]
            for c in sorted(p.changes.values(), key=lambda c: p.number_key(c.id)) if not want or c.status in want]
    return table(['No.', 'Change', 'Status'], rows) if rows else '_none_\n'


def render_next(p, b, here):
    from .core import next_changes
    rows = [[change_link(p, c.id, here), c.title, k] for k, c in next_changes(p)]
    return table(['No.', 'Change', 'Package'], rows) if rows else '_none: every approved change waits for a package before it_\n'


def render_agents(p, b, here):
    """the rules a builder follows, from the configuration: what the checks hold"""
    ch = p.config.get('changes', {})
    rules = [
        f'Build only a change whose status is `approved`. Every difference between what is built and the target is '
        f'a numbered change ({", ".join("`" + c + "`" for c in sorted(p.changes, key=p.number_key)[:2]) or "`1.C1`"}) in a Changes table; '
        f'its status is one of {", ".join("`" + s + "`" for s in p.statuses)}.',
        'One change at a time, in the order of the work packages (`checkli next`). Anything no change names stays as it is.',
        'Read the change first: `checkli show <number>`.',
        'If the target is unclear, contradicts another change or cannot be built as written, stop and say so. '
        'The specification changes first, then the code.',
        'Give each test a name that carries the change\'s number; a name that cannot hold a dot drops it (`1C1`).',
        'Never edit the text between `<!-- generated: … -->` and `<!-- end: … -->`: `checkli write` writes it.',
        f'A record says who decided, by role ({", ".join("`" + r + "`" for r in p.roles)}), in '
        f'`{ch.get("records", "records.csv")}`: write one (`checkli record`) only on the word of the role it names, '
        f'and never set `verified` yourself.',
        'Never write a mail address, a key, a token, or a name of a real installation or a private person into the repository.',
        'When the change is built: its status `built`, its tests pass, and `checkli check` passes.',
    ]
    rules += p.config.get('agents', {}).get('rules', [])
    return '\n'.join(f'{i}. {r}' for i, r in enumerate(rules, 1)) + '\n'


def render_codes(p, b, here):
    from .codes import CODES
    return table(['Code', 'What it means', 'How to fix it'], [[f'`{k}`', w, f] for k, (w, f) in CODES.items()])


RENDER = {'codes': render_codes, 'status': render_status, 'table': render_table, 'packages': render_packages,
          'changes': render_changes, 'next': render_next, 'agents': render_agents, 'entities': render_entities,
          'changes-table': render_changes_table}
