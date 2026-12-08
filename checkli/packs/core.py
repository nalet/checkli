"""The core pack: what every project has. Roles and teams own things; goals say why;
capabilities say what, in levels; processes say how, in up to four levels; components do
the work and contracts say what one promises another; changes are the differences
between what is built and the target."""
from ..kinds import Kind, choice, obj, ref, refs, text, whole

NAME = 'core'
ABOUT = 'roles and teams, goals, capabilities, processes, components, contracts and changes'
NEEDS = []

KINDS = [
    Kind('Role', 'roles', NAME, 'business', 'A role: who decides, owns or does something. A role, never a person.',
         {}, owner='none', archimate='BusinessRole', title='Roles'),
    Kind('Team', 'teams', NAME, 'business', 'A team: people who own and build things together.',
         {'group': text('the group of its members at the identity provider'),
          'roles': refs('Role', 'the roles its members have')},
         owner='optional', archimate='BusinessActor', title='Teams'),
    Kind('Goal', 'goals', NAME, 'strategy', 'Why the project or the business exists: a goal, refining a parent goal.',
         {'parent': ref('Goal', 'the goal it refines'), 'why': text('why it matters')},
         archimate='Goal', parent='parent', title='Goals'),
    Kind('Capability', 'capabilities', NAME, 'strategy',
         'What the project or the business can do, in levels: built, partly or not, serving goals.',
         {'parent': ref('Capability', 'the capability it is part of'),
          'level': whole('1 for the top; one more than its parent', 1, 6),
          'depth': choice(['deep', 'working', 'stub'], 'how deeply it is modelled'),
          'goals': refs('Goal', 'the goals it serves'),
          'status': choice(['built', 'partial', 'no'], 'how far it is built'),
          'changes': refs('change', 'the changes that build it'),
          'spec': ref('heading', 'where it is specified: a page and its heading'),
          'scope': obj({'answer': choice(['later', 'plugin', 'out'], 'what becomes of it'),
                        'why': text('the reason, with the date it was decided')},
                       'the answer for a capability that no change builds', ['answer', 'why'])},
         archimate='Capability', parent='parent', title='Capabilities'),
    Kind('Process', 'processes', NAME, 'business', 'How the work is done, in up to four levels.',
         {'parent': ref('Process', 'the process it is a step of'),
          'level': whole('1 to 4; one more than its parent', 1, 4),
          'order': whole('its place among its siblings', 0),
          'capabilities': refs('Capability', 'the capabilities this step needs'),
          'spec': ref('heading', 'where it is specified')},
         archimate='BusinessProcess', parent='parent', title='Processes'),
    Kind('Component', 'components', NAME, 'application', 'A part that does the work, inside the project or outside it.',
         {'type': text('library, service, cli, data, ci …'),
          'status': choice(['planned', 'active', 'retired', 'external'], 'where it stands'),
          'sourcing': choice(['build', 'buy', 'open-source', 'saas'], 'built here, bought, taken as open source, or rented'),
          'code': ref('file', 'its code: a file or folder of the repository')},
         owner='optional', archimate='ApplicationComponent', title='Components'),
    Kind('Contract', 'contracts', NAME, 'application',
         'What one part promises another: an interface, a format, an event, a service level, an agreement.',
         {'type': choice(['api', 'event', 'schema', 'file', 'cli', 'service-level', 'agreement'], 'what kind of promise'),
          'provider': ref('Component', 'the component that keeps the promise'),
          'consumers': refs('Component', 'the components it is made to'),
          'version': text('its version'),
          'definition': ref('file', 'the file that defines it: OpenAPI, AsyncAPI, a schema, a page'),
          'status': choice(['proposed', 'active', 'deprecated', 'retired'], 'where it stands'),
          'changes': refs('change', 'the changes that build or change it'),
          'spec': ref('heading', 'where it is specified')},
         required=('provider',), archimate='ApplicationInterface', title='Contracts'),
    Kind('Change', 'changes', NAME, 'governance',
         'A numbered difference between what is built and the target, with its status.',
         {'where': text('where it applies'), 'today': text('what is there today'),
          'target': text('what is to be there: the text an approval covers'),
          'status': text('where it stands'), 'home': ref('heading', 'the section it belongs to')},
         required=('target', 'status'), owner='none', archimate='Gap', key='change', title='Changes'),
]

VIEWS = [
    ('overview', 'Overview'), ('goals', 'Goals'), ('capabilities', 'Capabilities'), ('processes', 'Processes'),
    ('contracts', 'Contracts'), ('components', 'Components'), ('owners', 'Owners'), ('changes', 'Changes'),
    ('records', 'Records'), ('problems', 'Problems'), ('pages', 'Pages'),
]

WORDS = {
    'capability': 'What a project or a business can do, whatever does it. Capabilities come in levels.',
    'change': 'A numbered difference between what is built and the target. Only an approved change is built.',
    'contract': 'What one component promises others: its provider keeps it, its consumers rely on it.',
    'owner': 'The one role or team accountable for an item (A). Others are responsible (R), consulted (C) or informed (I).',
    'record': 'A decision on record: who decided (a role), what, when, where, and for which text.',
    'waiver': 'A known problem accepted until a date, on record.',
}

SPEC = '.checkli/spec/start.md#11-checks-in-ci'
TEMPLATE = [
    ('Role', 'owner', 'Owner', None, {}, {'description': 'decides: approves, withdraws and verifies changes'}),
    ('Role', 'reviewer', 'Reviewer', None, {}, {'description': 'reviews a pull request against the change it builds'}),
    ('Role', 'builder', 'Builder', None, {}, {'description': 'builds an approved change: a person or an agent'}),
    ('Goal', 'in-step', 'The specification and the code in step', 'owner',
     {'why': 'what the project says it does is what it does'}, {}),
    ('Capability', 'delivery', 'Delivery', 'owner', {'level': 1, 'depth': 'working', 'spec': SPEC}, {}),
    ('Capability', 'checks-in-ci', 'Check the specification on every push', 'owner',
     {'parent': 'delivery', 'level': 2, 'goals': ['in-step'], 'status': 'no', 'changes': ['1.C1'], 'spec': SPEC}, {}),
    ('Process', 'deliver', 'Deliver a change', 'owner', {'level': 1, 'order': 1, 'spec': SPEC}, {}),
    ('Process', 'build-change', 'Build an approved change', 'builder',
     {'parent': 'deliver', 'level': 2, 'order': 1, 'capabilities': ['checks-in-ci'], 'spec': SPEC}, {'consulted': ['reviewer']}),
    ('Component', 'repository', 'The repository', 'owner', {'type': 'data', 'status': 'active'}, {}),
    ('Component', 'ci', 'CI', 'owner', {'type': 'ci', 'status': 'active'}, {}),
    ('Contract', 'spec-format', "The specification's format", 'owner',
     {'type': 'file', 'provider': 'repository', 'consumers': ['ci'], 'version': '1', 'definition': '.checkli/config.toml',
      'status': 'active', 'changes': ['1.C1'], 'spec': SPEC}, {}),
]


# ----------------------------------------------------------------------- rules
def rules(m, p):
    """levels, cycles, owners named once, contracts with someone on both ends, steps that
    need a capability, goals served, and the answer rule for capabilities"""
    for kind in m.registry.kinds.values():
        if not kind.parent:
            continue
        for e in m.all(kind.name):
            seen, cur = {e.key}, e.get(kind.parent)
            while cur and m.get(kind.name, cur):
                if cur in seen:
                    m.problem(e, kind.parent, 'CK-META-002', f'it is its own ancestor, by way of {kind.parent}')
                    break
                seen.add(cur)
                cur = m.get(kind.name, cur).get(kind.parent)
            level = e.get('level')
            if isinstance(level, int) and 'level' in kind.spec:
                par = m.get(kind.name, e.get(kind.parent) or '')
                want = par.get('level') + 1 if par and isinstance(par.get('level'), int) else (1 if not e.get(kind.parent) else None)
                if want is not None and level != want:
                    m.problem(e, 'level', 'CK-META-001', f'it is at level {level}; '
                              + (f'its parent {par.key} is at {par.get("level")}' if par else 'one without a parent is at 1'))
    for e in m.entities():
        named = set(e.meta.get('responsible', []) + e.meta.get('consulted', []) + e.meta.get('informed', []))
        if e.owner and e.owner in named:
            m.problem(e, 'owner', 'CK-META-004', f'{e.owner} owns it already: the owner is accountable, and is not '
                                                 'listed again as responsible, consulted or informed')
    from ..exchange import definition_version
    for c in m.all('Contract'):
        if not c.list('consumers') and c.lifecycle != 'retired':
            m.problem(c, 'provider', 'CK-META-005', 'it has no consumer: a contract is a promise to someone')
        v = definition_version(p, c.get('definition'))
        if v is not None and c.get('version') and v != str(c.get('version')):
            m.problem(c, 'version', 'CK-META-010', f'its version is {c.get("version")}, and {c.get("definition")} says {v}')
    for pr in m.all('Process'):
        if not m.children(pr) and not pr.list('capabilities'):
            m.problem(pr, 'capabilities', 'CK-META-007', 'a step no other process refines, and it requires no capability')
    caps, goals = m.all('Capability'), m.all('Goal')
    for c in caps:
        if not c.list('goals') and not any(a.list('goals') for a in m.ancestors(c)) and not m.children(c):
            m.problem(c, 'goals', 'CK-META-008', 'it serves no goal, and no capability above it does')
    if caps:
        served = {g for c in caps for g in c.list('goals')}
        refined = {g.get('parent') for g in goals}
        for g in goals:
            if g.key not in served and g.key not in refined:
                m.problem(g, 'name', 'CK-META-009', 'no capability serves it and no goal refines it')
    for c in caps:
        if m.children(c):
            continue
        live = [x for x in c.list('changes') if x in p.changes and p.changes[x].status != 'withdrawn']
        scope = c.get('scope')
        if c.get('status') == 'built':
            open_ = [x for x in live if p.changes[x].status not in ('built', 'verified')]
            if open_:
                m.problem(c, 'status', 'CK-MOD-010', f'it is built, and {", ".join(open_)} is not')
            if scope:
                m.problem(c, 'scope', 'CK-MOD-012', 'it is built: its scope can go')
        elif not live and not scope:
            m.problem(c, 'status', 'CK-MOD-011', 'it is not built, no change names it and it has no scope: '
                                                 'nothing says what becomes of it')
