"""The enterprise pack: a whole company, by the layers of ArchiMate. Value streams and
KPIs in the strategy; organisation units and business objects in the business;
technologies and locations below the applications; requirements, risks, controls,
decisions and initiatives to govern all of it."""
from ..kinds import Kind, choice, date, items, ref, refs, text, whole

NAME = 'enterprise'
ABOUT = 'a whole company by the layers of ArchiMate: strategy, business, application, technology, governance'
NEEDS = []

KINDS = [
    Kind('ValueStream', 'value-streams', NAME, 'strategy', 'How value reaches a customer, stage by stage, and the capabilities each stage needs.',
         {'customer': text('who receives the value'), 'goal': ref('Goal', 'the goal it serves'),
          'stages': items({'name': text('the stage'), 'capabilities': refs('Capability', 'what the stage needs')},
                          'its stages, in order', ['name'])},
         archimate='ValueStream', title='Value streams'),
    Kind('KPI', 'kpis', NAME, 'strategy', 'A measure of how well something goes: what it measures, its target and its value now.',
         {'measures': ref(['Goal', 'Capability', 'Process', 'ValueStream'], 'what it measures'),
          'unit': text('its unit'), 'target': text('the value aimed for'), 'current': text('the value now'),
          'source': text('where the value comes from')},
         required=('measures',), archimate='Outcome', title='KPIs'),
    Kind('OrganisationUnit', 'organisation-units', NAME, 'business', 'A part of the organisation: the company, a division, a department.',
         {'parent': ref('OrganisationUnit', 'the unit it is part of'),
          'type': choice(['company', 'division', 'department', 'unit'], 'what kind of unit')},
         owner='optional', archimate='BusinessActor', parent='parent', title='Organisation units'),
    Kind('BusinessObject', 'business-objects', NAME, 'business', 'A concept the business works with: an order, a customer, a contract.',
         {'parent': ref('BusinessObject', 'the concept it specialises')},
         archimate='BusinessObject', parent='parent', title='Business objects'),
    Kind('Technology', 'technologies', NAME, 'technology', 'A technology the components run on or are built with.',
         {'type': choice(['platform', 'runtime', 'language', 'framework', 'database', 'messaging', 'network', 'tool', 'service'],
                         'what kind of technology'),
          'version': text('the version in use'), 'vendor': text('who makes it')},
         owner='optional', archimate='SystemSoftware', title='Technologies'),
    Kind('Location', 'locations', NAME, 'technology', 'Where something runs or happens: a site, a region, a data centre, a cloud region.',
         {'parent': ref('Location', 'the location it is in'),
          'type': choice(['site', 'region', 'data-centre', 'cloud-region', 'office'], 'what kind of place')},
         owner='optional', archimate='Location', parent='parent', title='Locations'),
    Kind('Requirement', 'requirements', NAME, 'governance', 'Something that must hold: of the business, a function, a quality, a law or a constraint.',
         {'type': choice(['business', 'functional', 'quality', 'regulatory', 'constraint'], 'what kind of requirement'),
          'source': text('where it comes from: a law, a contract, a stakeholder'),
          'changes': refs('change', 'the changes that meet it')},
         archimate='Requirement', title='Requirements'),
    Kind('Risk', 'risks', NAME, 'governance', 'What could go wrong, how likely and how bad, and what controls it.',
         {'likelihood': whole('1 (rare) to 5 (almost certain)', 1, 5), 'impact': whole('1 (minor) to 5 (severe)', 1, 5),
          'affects': refs('*', 'what it threatens, as KIND/KEY'), 'controls': refs('Control', 'what keeps it in check')},
         required=('likelihood', 'impact'), archimate='Assessment', title='Risks'),
    Kind('Control', 'controls', NAME, 'governance', 'A rule that is held, and how: enforced by a check, recorded, or only described.',
         {'requirement': ref('Requirement', 'the requirement it holds'),
          'how': choice(['enforced', 'recorded', 'described'], 'enforced: a check fails; recorded: a record shows it; described: only written'),
          'evidence': text('what shows it holds: a check, a record, a report')},
         required=('how',), archimate='Constraint', title='Controls'),
    Kind('Decision', 'decisions', NAME, 'governance', 'An architecture decision, with its record.',
         {'status': choice(['proposed', 'accepted', 'superseded', 'rejected'], 'where it stands'),
          'date': date('when it was taken'), 'record': ref('file', 'its decision record'),
          'supersedes': ref('Decision', 'the decision it replaces'), 'affects': refs('*', 'what it decides about, as KIND/KEY')},
         required=('status',), archimate='Meaning', title='Decisions'),
    Kind('Initiative', 'initiatives', NAME, 'governance', 'A funded piece of work that delivers changes: a project, a programme, an epic.',
         {'packages': refs('package', 'the work packages it delivers'), 'changes': refs('change', 'the changes it delivers'),
          'start': date('when it starts'), 'end': date('when it ends'),
          'status': choice(['planned', 'running', 'done', 'stopped'], 'where it stands')},
         archimate='WorkPackage', title='Initiatives'),
]

EXTEND = {
    'Team': {'unit': ref('OrganisationUnit', 'the organisation unit it belongs to')},
    'Goal': {'kpis': refs('KPI', 'the measures that show it is reached')},
    'Process': {'inputs': refs('BusinessObject', 'what it takes'), 'outputs': refs('BusinessObject', 'what it makes'),
                'locations': refs('Location', 'where it happens')},
    'Component': {'technologies': refs('Technology', 'what it runs on or is built with'),
                  'locations': refs('Location', 'where it runs'),
                  'objects': refs('BusinessObject', 'the business objects it keeps')},
}

VIEWS = [('layers', 'Layers'), ('value-streams', 'Value streams'), ('organisation', 'Organisation'), ('risks', 'Risks')]

WORDS = {
    'value stream': 'The stages by which value reaches a customer; each stage needs capabilities.',
    'business object': 'A concept the business works with, the same for the whole company.',
    'control': 'A rule and how it is held: enforced (a check fails), recorded (a record shows it), or only described.',
    'layer': 'Strategy, business, application, technology and governance: the layers of ArchiMate a model is kept in.',
}

TEMPLATE = [
    ('OrganisationUnit', 'company', 'The company', 'owner', {'type': 'company'}, {}),
    ('BusinessObject', 'order', 'Order', 'owner', {}, {'description': 'what a customer asks for and pays'}),
    ('ValueStream', 'deliver-a-change', 'Deliver a change', 'owner',
     {'customer': 'the people who use the project', 'goal': 'in-step',
      'stages': [{'name': 'Build and check', 'capabilities': ['checks-in-ci']}]}, {}),
    ('Requirement', 'checked-on-push', 'Every push is checked', 'owner', {'type': 'quality', 'changes': ['1.C1']}, {}),
    ('Control', 'check-in-ci', 'checkli check in CI', 'owner', {'requirement': 'checked-on-push', 'how': 'enforced',
                                                                 'evidence': 'the CI job checkli'}, {}),
]


def rules(m, p):
    for r in m.all('Risk'):
        score = (r.get('likelihood') or 0) * (r.get('impact') or 0) if all(isinstance(r.get(x), int) for x in ('likelihood', 'impact')) else 0
        if score >= 15 and not r.list('controls') and r.lifecycle != 'retired':
            m.problem(r, 'controls', 'CK-EA-001', f'a high risk ({r.get("likelihood")} × {r.get("impact")}) and no control')
    answered = {t for e in m.entities() for t in e.meta.get('traces', [])}
    answered |= {c.get('requirement') for c in m.all('Control')}
    for q in m.all('Requirement'):
        if q.key not in answered and not q.list('changes') and q.lifecycle != 'retired':
            m.problem(q, 'name', 'CK-EA-002', 'nothing answers it: no change, no control, and nothing traces to it')
    for v in m.all('ValueStream'):
        for i, s in enumerate(v.get('stages') or []):
            if isinstance(s, dict) and not s.get('capabilities'):
                m.problem(v, ('stages', i), 'CK-EA-003', f'the stage "{s.get("name")}" needs no capability')
