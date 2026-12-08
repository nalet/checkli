"""Kinds: what an entity can be, each with a JSON Schema.

Every entity has one envelope: `apiVersion`, `kind`, `metadata` and `spec`. The
metadata is the same for every kind (key, name, owner, lifecycle, labels, description,
who is responsible, consulted and informed, what it traces to); the spec is the kind's
own. A kind comes from a pack (core, enterprise, ddd, togaf) or from the project
(`.checkli/kinds/<Kind>.schema.json`). A reference to another entity is a field with
`x-ref`: the kinds it may point at, or `change`, `heading`, `file` or `package`."""
import json
import os
import re
from dataclasses import dataclass, field

API_VERSION = 'checkli/v1'
SCHEMA_BASE = 'https://nalet.github.io/checkli/schemas/v1/'
LAYERS = ['strategy', 'business', 'application', 'technology', 'governance']
LIFECYCLE = ['baseline', 'transition', 'target', 'retired']
KEBAB = r'^[a-z0-9]+(?:-[a-z0-9]+)*$'


# ------------------------------------------------------------- field helpers
def text(about, **kw):
    return dict({'type': 'string', 'description': about}, **kw)


def choice(values, about, **kw):
    return dict({'type': 'string', 'enum': list(values), 'description': about}, **kw)


def whole(about, lo=None, hi=None):
    s = {'type': 'integer', 'description': about}
    if lo is not None:
        s['minimum'] = lo
    if hi is not None:
        s['maximum'] = hi
    return s


def date(about):
    return {'type': 'string', 'format': 'date', 'description': about}


def ref(target, about):
    return {'type': 'string', 'x-ref': target, 'description': about}


def refs(target, about):
    return {'type': 'array', 'items': {'type': 'string', 'x-ref': target}, 'description': about}


def texts(about):
    return {'type': 'array', 'items': {'type': 'string'}, 'description': about}


def obj(props, about, required=()):
    s = {'type': 'object', 'properties': props, 'additionalProperties': False, 'description': about}
    if required:
        s['required'] = list(required)
    return s


def items(props, about, required=()):
    return {'type': 'array', 'items': obj(props, '', required), 'description': about}


OWNERS = ['Role', 'Team']


@dataclass
class Kind:
    name: str                 # Capability
    folder: str               # capabilities: the folder of its files, the path of its API
    pack: str
    layer: str
    about: str
    spec: dict
    required: tuple = ()
    owner: str = 'required'   # required | optional | none
    archimate: str = ''       # the ArchiMate element it is exchanged as
    key: str = 'kebab'        # kebab | change
    parent: str = ''          # the field that names a parent of the same kind
    title: str = ''           # its plural for people: Capabilities
    extended_by: list = field(default_factory=list)

    def plural(self):
        return self.title or self.folder.replace('-', ' ').capitalize()


def metadata_schema(kind, id_pattern=None):
    key = {'type': 'string', 'description': 'unique within the kind; the file is <key>.yaml'}
    key['pattern'] = (f'^(?:{id_pattern})$' if kind.key == 'change' and id_pattern else KEBAB)
    props = {
        'key': key,
        'name': text('the name people read'),
        'owner': ref(OWNERS, 'the one role or team accountable for it'),
        'lifecycle': choice(LIFECYCLE, 'in which landscape it is: baseline (today), transition, target or retired; '
                                       'baseline when not given'),
        'labels': {'type': 'object', 'additionalProperties': {'type': 'string'}, 'description': 'free labels, text to text'},
        'description': text('what it is, in a few sentences'),
        'responsible': refs(OWNERS, 'who does the work (R)'),
        'consulted': refs(OWNERS, 'who is asked first (C)'),
        'informed': refs(OWNERS, 'who is told (I)'),
        'traces': refs(['Goal', 'Requirement', 'Principle'], 'what it answers: a goal, a requirement or a principle'),
    }
    if kind.owner == 'none':
        props.pop('owner')
    required = ['key', 'name'] + (['owner'] if kind.owner == 'required' else [])
    return obj(props, 'the same for every kind', required)


def schema(kind, id_pattern=None, statuses=None):
    """the kind's JSON Schema (draft 2020-12, with x-ref for references)"""
    spec = dict(kind.spec)
    if kind.name == 'Change' and statuses:
        spec['status'] = choice(statuses, 'where the change stands')
    s = {
        '$schema': 'https://json-schema.org/draft/2020-12/schema',
        '$id': f'{SCHEMA_BASE}{kind.name}.json',
        'title': kind.name,
        'description': kind.about,
        'type': 'object',
        'required': ['apiVersion', 'kind', 'metadata'],
        'additionalProperties': False,
        'properties': {
            'apiVersion': {'const': API_VERSION},
            'kind': {'const': kind.name},
            'metadata': metadata_schema(kind, id_pattern),
            'spec': obj(spec, f'what only a {kind.name} has', kind.required),
        },
        'x-checkli': {'pack': kind.pack, 'layer': kind.layer, 'folder': kind.folder, 'archimate': kind.archimate,
                      'parent': kind.parent},
    }
    if kind.required:
        s['required'].append('spec')
    return s


# --------------------------------------------------------------- the registry
class Registry:
    """the kinds of a project: those of its packs and its own"""

    def __init__(self, packs, own=(), id_pattern=None, statuses=None):
        self.packs = packs
        self.kinds = {}
        self.id_pattern = id_pattern
        self.statuses = statuses
        for pk in packs:
            for k in pk.KINDS:
                self.kinds[k.name] = Kind(**{**k.__dict__, 'spec': dict(k.spec), 'extended_by': []})
        for pk in packs:
            for kname, fields in getattr(pk, 'EXTEND', {}).items():
                if kname in self.kinds:
                    self.kinds[kname].spec.update(fields)
                    self.kinds[kname].extended_by.append(pk.NAME)
        self.problems = []
        for k in own:
            self.kinds[k.name] = k
        self.by_folder = {k.folder: k for k in self.kinds.values()}

    def get(self, name):
        return self.kinds.get(name)

    def schema(self, name):
        return schema(self.kinds[name], self.id_pattern, self.statuses)

    def ordered(self):
        order = {l: i for i, l in enumerate(LAYERS)}
        return sorted(self.kinds.values(), key=lambda k: (order.get(k.layer, 9), k.name))


def own_kinds(root, folder='.checkli/kinds'):
    """a project's own kinds: <Kind>.schema.json, its spec's properties and x-checkli"""
    out, problems = [], []
    d = os.path.join(root, folder)
    if not os.path.isdir(d):
        return out, problems
    for name in sorted(os.listdir(d)):
        if not name.endswith('.schema.json'):
            continue
        rel = f'{folder}/{name}'
        try:
            with open(os.path.join(d, name), encoding='utf-8') as f:
                s = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            problems.append((rel, 1, f'not JSON: {e}'))
            continue
        kname = name[:-len('.schema.json')]
        x = s.get('x-checkli', {})
        spec = s.get('properties', {}).get('spec', s)
        if not re.fullmatch(r'[A-Z][A-Za-z0-9]*', kname):
            problems.append((rel, 1, f'"{kname}" is no kind name: UpperCamelCase'))
            continue
        out.append(Kind(name=kname, folder=x.get('folder') or re.sub(r'(?<!^)(?=[A-Z])', '-', kname).lower() + 's',
                        pack='project', layer=x.get('layer', 'business'), about=s.get('description', ''),
                        spec=spec.get('properties', {}), required=tuple(spec.get('required', ())),
                        owner=x.get('owner', 'optional'), archimate=x.get('archimate', ''), parent=x.get('parent', '')))
    return out, problems
