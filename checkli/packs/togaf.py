"""The TOGAF pack: principles, the standards with their lifecycle, transition
architectures over the work packages, stakeholders with their concerns and the
viewpoints that answer them, and the ADM as a template of processes. With it, every
entity's `lifecycle` (baseline, transition, target, retired) gives the baseline and
target landscapes and the gap between them."""
import datetime

from ..kinds import Kind, choice, date, ref, refs, text, texts

NAME = 'togaf'
ABOUT = 'principles, standards, transition architectures, stakeholders and viewpoints, the ADM; baseline and target'
NEEDS = ['enterprise']

RINGS = ['adopt', 'trial', 'assess', 'hold', 'retire']

KINDS = [
    Kind('Principle', 'principles', NAME, 'governance', 'A rule the architecture follows: its statement, why, and what it implies.',
         {'statement': text('the principle in one sentence'), 'rationale': text('why it holds'),
          'implications': texts('what follows from it')},
         required=('statement',), archimate='Principle', title='Principles'),
    Kind('Standard', 'standards', NAME, 'technology', 'A standard of the Standards Information Base, and where it stands.',
         {'ring': choice(RINGS, 'adopt, trial, assess, hold or retire'), 'category': text('what it is a standard for'),
          'technology': ref('Technology', 'the technology it is about')},
         required=('ring',), archimate='Constraint', title='Standards'),
    Kind('Transition', 'transitions', NAME, 'governance',
         'A transition architecture: a plateau, reached when its work packages are built.',
         {'date': date('when it is to be reached'), 'packages': refs('package', 'the work packages that reach it'),
          'after': ref('Transition', 'the plateau before it')},
         required=('packages',), archimate='Plateau', title='Transitions'),
    Kind('Stakeholder', 'stakeholders', NAME, 'governance', 'Someone with a stake in the architecture, by role, and their concerns.',
         {'represents': refs(['Role', 'Team', 'OrganisationUnit'], 'who it stands for'),
          'concerns': texts('what they need to know or decide')},
         required=('concerns',), archimate='Stakeholder', title='Stakeholders'),
    Kind('Viewpoint', 'viewpoints', NAME, 'governance', 'Which kinds and views answer which concerns, for which stakeholders.',
         {'stakeholders': refs('Stakeholder', 'for whom'), 'concerns': texts('the concerns it answers'),
          'kinds': texts('the kinds it shows'), 'views': texts('the views of the site it shows')},
         required=('concerns',), archimate='Grouping', title='Viewpoints'),
]

EXTEND = {
    'Component': {'standards': refs('Standard', 'the standards it uses')},
    'Technology': {'standards': refs('Standard', 'the standards it follows')},
    'Decision': {'applies': refs('Principle', 'the principles it applies'),
                 'departs': refs('Principle', 'the principles it departs from, and says why')},
}

VIEWS = [('landscape', 'Landscape'), ('roadmap', 'Roadmap'), ('principles', 'Principles'),
         ('standards', 'Standards'), ('viewpoints', 'Viewpoints')]

WORDS = {
    'baseline': 'The architecture as it is today.',
    'target': 'The architecture as it is meant to be.',
    'gap': 'A difference between baseline and target. In Checkli every gap is a numbered change.',
    'transition architecture': 'A plateau on the way from baseline to target, reached when its work packages are built.',
    'principle': 'A rule the architecture follows, with its rationale and implications.',
    'standards information base': 'The standards in use, each with where it stands: adopt, trial, assess, hold or retire.',
    'viewpoint': 'Which views answer which concerns of which stakeholders.',
    'dispensation': 'A known deviation accepted until a date. In Checkli a waiver.',
    'architecture board': 'Who decides on the architecture. In Checkli the decision roles.',
    'ADM': 'The Architecture Development Method: Preliminary, phases A to H, and Requirements Management.',
}

ADM = [
    ('adm-preliminary', 'Preliminary', 'the framework and the principles: the .checkli folder, the configuration, the packs, the principles'),
    ('adm-a-vision', 'A. Architecture vision', 'the goals and the stakeholders with their concerns'),
    ('adm-b-business', 'B. Business architecture', 'capabilities, value streams, processes, organisation, business objects'),
    ('adm-c-information-systems', 'C. Information systems architectures', 'components, contracts, bounded contexts, aggregates'),
    ('adm-d-technology', 'D. Technology architecture', 'technologies, locations and the standards'),
    ('adm-e-opportunities', 'E. Opportunities and solutions', 'the gaps as numbered changes, grouped into work packages'),
    ('adm-f-migration', 'F. Migration planning', 'transitions over the work packages, in the order of the work'),
    ('adm-g-governance', 'G. Implementation governance', 'checkli check in CI, records, waivers as dispensations'),
    ('adm-h-change', 'H. Architecture change management', 'the change lifecycle: proposed, approved, built, verified, withdrawn'),
    ('adm-requirements', 'Requirements management', 'requirements and the controls that hold them'),
]
SCOPE = {'answer': 'later', 'why': 'from the TOGAF template: decide whether this project needs it'}
TEMPLATE = [
    ('Capability', 'architecture-development', 'Architecture development', 'owner',
     {'level': 1, 'goals': ['in-step'], 'status': 'no', 'scope': SCOPE}, {}),
    ('Capability', 'architecture-governance', 'Architecture governance', 'owner',
     {'level': 1, 'goals': ['in-step'], 'status': 'partial', 'scope': SCOPE}, {}),
    ('Process', 'adm', 'The Architecture Development Method', 'owner', {'level': 1, 'order': 2}, {}),
] + [
    ('Process', key, name, 'owner',
     {'parent': 'adm', 'level': 2, 'order': i,
      'capabilities': ['architecture-governance' if key in ('adm-g-governance', 'adm-h-change', 'adm-requirements', 'adm-preliminary')
                       else 'architecture-development']},
     {'description': f'In Checkli: {served}.'})
    for i, (key, name, served) in enumerate(ADM, 1)
] + [
    ('Principle', 'decisions-on-record', 'Decisions on record', 'owner',
     {'statement': 'Every architecture decision is on record, with who took it and for which text.',
      'rationale': 'a decision nobody can find is taken again, or never',
      'implications': ['a decision record for each decision', 'approvals as records with a fingerprint']}, {}),
    ('Stakeholder', 'owners', 'The owners', 'owner',
     {'represents': ['owner'], 'concerns': ['what is decided', 'what is built']}, {}),
    ('Viewpoint', 'decisions', 'Decisions and their state', 'owner',
     {'stakeholders': ['owners'], 'concerns': ['what is decided', 'what is built'], 'kinds': ['Change', 'Decision'],
      'views': ['changes', 'records']}, {}),
]


def package_members(p):
    """{package key: [change ids]}"""
    of = p.package_of()
    out = {}
    for cid, k in of.items():
        if cid in p.changes:
            out.setdefault(k, []).append(cid)
    for cid in p.changes:
        chapter = cid.partition('.C')[0]
        for pk in p.packages or []:
            if cid not in of and f'{chapter}.*' in [x.strip() for x in pk.get('changes', '').split(';')]:
                out.setdefault(pk['key'], []).append(cid)
    return out


def reached(p, t, members=None):
    members = members if members is not None else package_members(p)
    ids = [c for k in t.list('packages') for c in members.get(k, []) if p.changes[c].status != 'withdrawn']
    return bool(ids) and all(p.changes[c].status in ('built', 'verified') for c in ids)


def rules(m, p):
    for e in m.entities():
        if e.lifecycle in ('target', 'transition') and not e.meta.get('traces'):
            m.problem(e, 'lifecycle', 'CK-TOGAF-001', f'it is in the {e.lifecycle}, and traces to no goal, requirement or principle')
    if m.all('Principle'):
        for d in m.all('Decision'):
            if d.get('status') == 'accepted' and not d.list('applies') and not d.list('departs'):
                m.problem(d, 'status', 'CK-TOGAF-002', 'an accepted decision that names no principle it applies or departs from')
    order = {pk.get('key'): i for i, pk in enumerate(p.packages or [])}
    members = package_members(p)
    last, last_t = -1, None
    for t in sorted(m.all('Transition'), key=lambda t: (t.get('date') or '9999', t.key)):
        idx = [order[k] for k in t.list('packages') if k in order]
        if idx and min(idx) < last:
            m.problem(t, 'packages', 'CK-TOGAF-003', f'its packages come before those of {last_t.key}, which is reached earlier: '
                                                     'the transitions follow the order of the work')
        if idx:
            last, last_t = max(last, max(idx)), t
        if t.get('date') and t.get('date') < datetime.date.today().isoformat() and not reached(p, t, members):
            m.problem(t, 'date', 'CK-TOGAF-006', f'it was to be reached on {t.get("date")}, and its packages are not built')
    for c in m.all('Component'):
        if c.get('status') != 'active' or c.lifecycle == 'retired':
            continue
        for s in c.list('standards'):
            st = m.get('Standard', s)
            if st and st.get('ring') in ('hold', 'retire'):
                m.problem(c, 'standards', 'CK-TOGAF-004', f'it is active and uses {st.key}, a standard on {st.get("ring")}: '
                                                          'move off it, or a waiver holds it (a dispensation)')
    answered = {x.strip().lower() for v in m.all('Viewpoint') for x in v.list('concerns')}
    for s in m.all('Stakeholder'):
        for x in s.list('concerns'):
            if x.strip().lower() not in answered:
                m.problem(s, 'concerns', 'CK-TOGAF-005', f'no viewpoint answers the concern "{x}"')
    kinds = set(m.registry.kinds)
    from . import PACKS
    views = {v for pk in PACKS.values() for v, _ in pk.VIEWS}
    for v in m.all('Viewpoint'):
        for k in v.list('kinds'):
            if k not in kinds:
                m.problem(v, 'kinds', 'CK-TOGAF-008', f'"{k}" is no kind of this project')
        for k in v.list('views'):
            if k not in views:
                m.problem(v, 'views', 'CK-TOGAF-008', f'"{k}" is no view; the views are {", ".join(sorted(views))}')
    for e, fld, to in m.relations():
        if to.lifecycle == 'retired' and e.lifecycle != 'retired' and fld not in ('supersedes', 'after', 'traces'):
            m.problem(e, fld, 'CK-TOGAF-007', f'{fld} names {to.kind} {to.key}, which is retired')
