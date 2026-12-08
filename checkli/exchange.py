"""The model in the formats of other tools.

- **ArchiMate**, the Open Group's exchange format (3.1): every entity an element of its
  kind's ArchiMate type, every reference a relationship, the work packages and the
  changes too; read back, by the key and kind it carries or by the element's type.
- **BPMN 2.0**: each process of level 1 a process with its steps as tasks in their
  order, a lane for each owner, and a diagram to open it in a modeller; read back as
  processes of levels 1 and 2.
- **The Context Mapper language (CML)**: domains, subdomains, bounded contexts and the
  context map; read back as contexts, a component for each, and the contracts between them.
- **OpenAPI and AsyncAPI**: a contract from its definition, its name and version taken
  from it.
"""
import json
import re
import xml.etree.ElementTree as ET

from . import yamlite
from .kinds import API_VERSION

AX = 'http://www.opengroup.org/xsd/archimate/3.0/'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
BPMN = 'http://www.omg.org/spec/BPMN/20100524/MODEL'
BPMNDI = 'http://www.omg.org/spec/BPMN/20100524/DI'
DC = 'http://www.omg.org/spec/DD/20100524/DC'
DI = 'http://www.omg.org/spec/DD/20100524/DI'

# a field -> (the relationship, whether it runs from what is named to the entity)
RELATION = {
    'parent': ('Composition', True), 'goals': ('Realization', False), 'goal': ('Realization', False),
    'capabilities': ('Realization', False), 'provider': ('Composition', True), 'consumers': ('Serving', False),
    'technologies': ('Serving', True), 'components': ('Aggregation', False), 'models': ('Realization', False),
    'kpis': ('Realization', True), 'unit': ('Composition', True), 'roles': ('Assignment', False),
    'domain': ('Composition', True), 'after': ('Triggering', True), 'inputs': ('Access', False), 'outputs': ('Access', False),
}


def slug(text):
    s = re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-')
    return s or 'x'


def xid(kind, key):
    return 'id-' + re.sub(r'[^A-Za-z0-9_.-]', '_', f'{kind}-{key}')


def _el(parent, tag, text=None, **attrs):
    e = ET.SubElement(parent, tag, {k: v for k, v in attrs.items() if v is not None})
    if text is not None:
        e.text = text
    return e


def _pretty(root):
    ET.indent(root, '  ')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'


# -------------------------------------------------------------------- ArchiMate
def archimate_out(p):
    m = p.model
    ET.register_namespace('', AX)
    ET.register_namespace('xsi', XSI)
    root = ET.Element(f'{{{AX}}}model', {'identifier': xid('model', slug(p.config.get('project', {}).get('name', 'model'))),
                                          f'{{{XSI}}}schemaLocation': f'{AX} http://www.opengroup.org/xsd/archimate/3.1/archimate3_Model.xsd'})
    _el(root, f'{{{AX}}}name', p.config.get('project', {}).get('name', 'model'), **{'xml:lang': 'en'})
    props = {'kind': 'pd-kind', 'key': 'pd-key', 'owner': 'pd-owner', 'lifecycle': 'pd-lifecycle', 'field': 'pd-field'}
    elements = _el(root, f'{{{AX}}}elements')
    ids = set()

    def plain(e):
        """the spec fields that are no reference to an entity: they travel as properties"""
        kind = m.registry.get(e.kind)
        out = {}
        for f, v in e.spec.items():
            s = kind.spec.get(f, {})
            target = s.get('x-ref') or s.get('items', {}).get('x-ref')
            if target and target not in ('change', 'heading', 'file', 'package'):
                continue
            out[f'spec.{f}'] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            props.setdefault(f'spec.{f}', f'pd-spec-{slug(f)}')
        return out

    def element(kind, key, name, archimate, doc='', **extra):
        i = xid(kind, key)
        ids.add(i)
        e = _el(elements, f'{{{AX}}}element', identifier=i, **{f'{{{XSI}}}type': archimate})
        _el(e, f'{{{AX}}}name', name, **{'xml:lang': 'en'})
        if doc:
            _el(e, f'{{{AX}}}documentation', doc, **{'xml:lang': 'en'})
        ps = _el(e, f'{{{AX}}}properties')
        for k, v in dict({'kind': kind, 'key': key}, **extra.pop('fields', {}), **extra).items():
            if v:
                pr = _el(ps, f'{{{AX}}}property', propertyDefinitionRef=props[k])
                _el(pr, f'{{{AX}}}value', str(v), **{'xml:lang': 'en'})
    for e in m.entities():
        if e.kind == 'Change':
            continue
        k = m.registry.get(e.kind)
        element(e.kind, e.key, e.name, k.archimate or 'Grouping', e.meta.get('description', ''), owner=e.owner,
                lifecycle=e.meta.get('lifecycle'), fields=plain(e))
    for c in p.changes.values():
        element('Change', c.id, f'{c.id} {c.title}', 'Gap', c.target, lifecycle=c.status)
    for pk in p.packages or []:
        element('Package', pk['key'], pk.get('package') or pk['key'], 'WorkPackage', pk.get('note', ''))
    rels = _el(root, f'{{{AX}}}relationships')
    n = 0

    def relate(src, dst, typ, field, **attrs):
        nonlocal n
        if src not in ids or dst not in ids or src == dst:
            return
        n += 1
        r = _el(rels, f'{{{AX}}}relationship', identifier=f'id-r{n}', source=src, target=dst, **{f'{{{XSI}}}type': typ}, **attrs)
        ps = _el(r, f'{{{AX}}}properties')
        pr = _el(ps, f'{{{AX}}}property', propertyDefinitionRef=props['field'])
        _el(pr, f'{{{AX}}}value', field, **{'xml:lang': 'en'})
    for e, fld, to in m.relations():
        typ, backwards = RELATION.get(fld, ('Association', False))
        if fld == 'traces' and to.kind == 'Principle':
            typ = 'Influence'
        extra = {}
        if typ == 'Access':
            extra['accessType'] = 'Read' if fld == 'inputs' else 'Write'
        a, b = xid(e.kind, e.key), xid(to.kind, to.key)
        relate(b, a, typ, fld, **extra) if backwards else relate(a, b, typ, fld, **extra)
    for e, path, target, value in m.refs:
        fld = '.'.join(x for x in path[1:] if isinstance(x, str))
        if target == 'change':
            relate(xid(e.kind, e.key), xid('Change', value), 'Association', fld)
        elif target == 'package':
            relate(xid('Package', value), xid(e.kind, e.key), 'Realization' if e.kind == 'Transition' else 'Association', 'packages')
    if not len(rels):
        root.remove(rels)
    defs = _el(root, f'{{{AX}}}propertyDefinitions')
    for name, i in props.items():
        d = _el(defs, f'{{{AX}}}propertyDefinition', identifier=i, type='string')
        _el(d, f'{{{AX}}}name', f'checkli {name}', **{'xml:lang': 'en'})
    return _pretty(root)


def archimate_in(p, text, owner=None):
    """-> [entity docs]: the elements whose kind this project has, their references from the relationships"""
    m = p.model
    root = ET.fromstring(text)
    ns = {'a': AX}
    names = {d.get('identifier'): (d.findtext('a:name', '', ns) or '').replace('checkli ', '') for d in root.iterfind('.//a:propertyDefinition', ns)}

    def props(node):
        return {names.get(pr.get('propertyDefinitionRef'), ''): pr.findtext('a:value', '', ns) for pr in node.iterfind('a:properties/a:property', ns)}
    by_type = {}
    for k in m.registry.ordered():
        if k.archimate:
            by_type.setdefault(k.archimate, k.name)
    docs, index = [], {}
    for el in root.iterfind('a:elements/a:element', ns):
        pr = props(el)
        if pr.get('kind') and pr['kind'] not in m.registry.kinds:
            continue                     # a work package or a change of Checkli's: not an entity
        kind = pr.get('kind') or by_type.get(el.get(f'{{{XSI}}}type'))
        if not kind or kind == 'Change':
            continue
        name = el.findtext('a:name', '', ns)
        key = pr.get('key') or slug(name)
        md = {'key': key, 'name': name}
        if m.registry.get(kind).owner != 'none' and (pr.get('owner') or owner):
            md['owner'] = pr.get('owner') or owner
        if pr.get('lifecycle') in ('baseline', 'transition', 'target', 'retired'):
            md['lifecycle'] = pr['lifecycle']
        doc_text = el.findtext('a:documentation', '', ns)
        if doc_text:
            md['description'] = doc_text
        spec = {}
        for name_, v in pr.items():
            if name_.startswith('spec.'):
                if v[:1] in ('[', '{') or v in ('true', 'false') or re.fullmatch(r'-?\d+(\.\d+)?', v or ''):
                    try:
                        v = json.loads(v)
                    except json.JSONDecodeError:
                        pass
                spec[name_[5:]] = v
        d = {'apiVersion': API_VERSION, 'kind': kind, 'metadata': md, 'spec': spec}
        docs.append(d)
        index[el.get('identifier')] = d
    for r in root.iterfind('a:relationships/a:relationship', ns):
        fld = props(r).get('field')
        typ = r.get(f'{{{XSI}}}type')
        src, dst = index.get(r.get('source')), index.get(r.get('target'))
        if not src or not dst or not fld:
            continue
        backwards = RELATION.get(fld, (typ, False))[1]
        e, to = (dst, src) if backwards else (src, dst)
        if fld in ('responsible', 'consulted', 'informed', 'traces'):
            e['metadata'].setdefault(fld, []).append(to['metadata']['key'])
            continue
        kind = m.registry.get(e['kind'])
        s = kind.spec.get(fld)
        if s is None:
            continue
        if s.get('type') == 'array':
            e['spec'].setdefault(fld, []).append(to['metadata']['key'])
        else:
            e['spec'][fld] = to['metadata']['key']
    for d in docs:
        if not d['spec']:
            del d['spec']
    return docs


# ------------------------------------------------------------------------ BPMN
def bpmn_out(p):
    m = p.model
    ET.register_namespace('bpmn', BPMN)
    ET.register_namespace('bpmndi', BPMNDI)
    ET.register_namespace('dc', DC)
    ET.register_namespace('di', DI)
    root = ET.Element(f'{{{BPMN}}}definitions', {'id': 'Definitions_checkli', 'targetNamespace': 'https://nalet.github.io/checkli/bpmn',
                                                  'exporter': 'checkli'})
    procs = m.all('Process')
    kids = lambda k: sorted([x for x in procs if (x.get('parent') or '') == k], key=lambda x: (x.get('order') or 0, x.key))  # noqa: E731
    tops = kids('')
    collab = _el(root, f'{{{BPMN}}}collaboration', id='Collaboration_checkli')
    diagram = ET.Element(f'{{{BPMNDI}}}BPMNDiagram', id='Diagram_checkli')
    plane = _el(diagram, f'{{{BPMNDI}}}BPMNPlane', id='Plane_checkli', bpmnElement='Collaboration_checkli')
    y0 = 40
    for top in tops:
        pid = f'Process_{slug(top.key).replace("-", "_")}'
        _el(collab, f'{{{BPMN}}}participant', id=f'Participant_{pid}', name=top.name, processRef=pid)
        proc = _el(root, f'{{{BPMN}}}process', id=pid, name=top.name, isExecutable='false')
        steps = kids(top.key)
        owners = list(dict.fromkeys([s.owner or top.owner for s in steps] or [top.owner]))
        lane_h, x = 140, 200
        laneset = _el(proc, f'{{{BPMN}}}laneSet', id=f'LaneSet_{pid}')
        lanes = {o: _el(laneset, f'{{{BPMN}}}lane', id=f'Lane_{pid}_{slug(o).replace("-", "_")}', name=o) for o in owners}
        width = 260 + 170 * (len(steps) + 1)
        height = lane_h * len(owners)
        shape = _el(plane, f'{{{BPMNDI}}}BPMNShape', id=f'Participant_{pid}_di', bpmnElement=f'Participant_{pid}', isHorizontal='true')
        _el(shape, f'{{{DC}}}Bounds', x='100', y=str(y0), width=str(width), height=str(height))
        for i, o in enumerate(owners):
            ls = _el(plane, f'{{{BPMNDI}}}BPMNShape', id=f'{lanes[o].get("id")}_di', bpmnElement=lanes[o].get('id'), isHorizontal='true')
            _el(ls, f'{{{DC}}}Bounds', x='130', y=str(y0 + i * lane_h), width=str(width - 30), height=str(lane_h))
        row = lambda o: y0 + owners.index(o) * lane_h + lane_h // 2  # noqa: E731
        nodes = []
        start = _el(proc, f'{{{BPMN}}}startEvent', id=f'Start_{pid}')
        nodes.append((start.get('id'), x, row(owners[0]), 36, 36))
        _el(lanes[owners[0]], f'{{{BPMN}}}flowNodeRef', start.get('id'))
        for s in steps:
            x += 170
            sid = f'Activity_{slug(s.key).replace("-", "_")}'
            tag = 'subProcess' if kids(s.key) else 'task'
            t = _el(proc, f'{{{BPMN}}}{tag}', id=sid, name=s.name)
            if tag == 'subProcess':
                for sub in kids(s.key):
                    _el(t, f'{{{BPMN}}}task', id=f'Activity_{slug(sub.key).replace("-", "_")}', name=sub.name)
            if s.list('capabilities'):
                _el(t, f'{{{BPMN}}}documentation', 'needs: ' + ', '.join(s.list('capabilities')))
            o = s.owner or top.owner
            _el(lanes[o], f'{{{BPMN}}}flowNodeRef', sid)
            nodes.append((sid, x - 15, row(o), 120, 80))
        x += 170
        end = _el(proc, f'{{{BPMN}}}endEvent', id=f'End_{pid}')
        last_owner = (steps[-1].owner or top.owner) if steps else owners[0]
        _el(lanes[last_owner], f'{{{BPMN}}}flowNodeRef', end.get('id'))
        nodes.append((end.get('id'), x, row(last_owner), 36, 36))
        for i in range(len(nodes) - 1):
            a, b = nodes[i], nodes[i + 1]
            fid = f'Flow_{pid}_{i + 1}'
            flow = _el(proc, f'{{{BPMN}}}sequenceFlow', id=fid, sourceRef=a[0], targetRef=b[0])
            proc.remove(flow)
            proc.append(flow)
            edge = _el(plane, f'{{{BPMNDI}}}BPMNEdge', id=f'{fid}_di', bpmnElement=fid)
            _el(edge, f'{{{DI}}}waypoint', x=str(a[1] + a[3]), y=str(a[2]))
            _el(edge, f'{{{DI}}}waypoint', x=str(b[1]), y=str(b[2]))
        for nid, nx, ny, w, h in nodes:
            sh = _el(plane, f'{{{BPMNDI}}}BPMNShape', id=f'{nid}_di', bpmnElement=nid)
            _el(sh, f'{{{DC}}}Bounds', x=str(nx), y=str(ny - h // 2), width=str(w), height=str(h))
        y0 += height + 60
    root.append(diagram)
    return _pretty(root)


def bpmn_in(p, text, owner=None):
    """-> [Process docs]: each process level 1, its tasks and subprocesses level 2 in the order of the flow"""
    root = ET.fromstring(text)
    ns = {'b': BPMN}
    roles = {e.key for e in p.model.all('Role')} | {e.key for e in p.model.all('Team')}
    docs = []
    for proc in root.iterfind('b:process', ns):
        top_key = slug(proc.get('name') or proc.get('id'))
        lane_of = {}
        for lane in proc.iterfind('.//b:lane', ns):
            for ref in lane.iterfind('b:flowNodeRef', ns):
                lane_of[ref.text] = slug(lane.get('name') or '')
        acts = {a.get('id'): a for tag in ('task', 'userTask', 'serviceTask', 'manualTask', 'scriptTask', 'businessRuleTask',
                                            'sendTask', 'receiveTask', 'subProcess', 'callActivity') for a in proc.iterfind(f'b:{tag}', ns)}
        nxt = {}
        for f in proc.iterfind('b:sequenceFlow', ns):
            nxt.setdefault(f.get('sourceRef'), []).append(f.get('targetRef'))
        order, seen = [], set()
        frontier = [s.get('id') for s in proc.iterfind('b:startEvent', ns)]
        while frontier:
            cur = frontier.pop(0)
            if cur in seen:
                continue
            seen.add(cur)
            if cur in acts:
                order.append(cur)
            frontier += nxt.get(cur, [])
        order += [a for a in acts if a not in order]
        own = owner if owner in roles else None
        docs.append({'apiVersion': API_VERSION, 'kind': 'Process', 'metadata': {'key': top_key, 'name': proc.get('name') or top_key,
                     **({'owner': own} if own else {})}, 'spec': {'level': 1, 'order': len(docs) + 1}})
        for i, aid in enumerate(order, 1):
            a = acts[aid]
            o = lane_of.get(aid) if lane_of.get(aid) in roles else own
            docs.append({'apiVersion': API_VERSION, 'kind': 'Process',
                         'metadata': {'key': slug(a.get('name') or aid), 'name': a.get('name') or aid, **({'owner': o} if o else {})},
                         'spec': {'parent': top_key, 'level': 2, 'order': i}})
    return docs


# ------------------------------------------------------------------------- CML
CML_TYPE = {'core': 'CORE_DOMAIN', 'supporting': 'SUPPORTING_DOMAIN', 'generic': 'GENERIC_SUBDOMAIN'}
CML_SHORT = {'open-host-service': 'OHS', 'published-language': 'PL', 'conformist': 'CF', 'anticorruption-layer': 'ACL'}


def cml_name(key):
    return re.sub(r'[^A-Za-z0-9_]', '_', key)


def cml_out(p):
    from .packs.ddd import context_of
    m = p.model
    out = [f'/* {p.config.get("project", {}).get("name", "model")}: written by checkli export --format cml */', '']
    ctx = m.all('BoundedContext')
    of = context_of(m)
    lines = []
    for c in m.all('Contract'):
        up = of.get(c.get('provider'))
        pats = c.list('pattern')
        downs = [of[x] for x in c.list('consumers') if x in of and of[x] is not up]
        downs = list({d.key: d for d in downs}.values())
        for down in downs if up else []:
            a, b = cml_name(up.key), cml_name(down.key)
            name = f' : {cml_name(c.key)}' + (f'_{b}' if len(downs) > 1 else '')     # a relation's name is unique
            if 'shared-kernel' in pats:
                lines.append(f'  {a} [SK]<->[SK] {b}{name}')
            elif 'partnership' in pats:
                lines.append(f'  {a} [P]<->[P] {b}{name}')
            elif 'separate-ways' in pats:
                lines.append(f'  /* {a} and {b}: separate ways ({c.key}) */')
            else:
                u = ['U'] + (['S'] if 'customer-supplier' in pats else []) + [CML_SHORT[x] for x in pats if x in ('open-host-service', 'published-language')]
                d = ['D'] + (['C'] if 'customer-supplier' in pats else []) + [CML_SHORT[x] for x in pats if x in ('conformist', 'anticorruption-layer')]
                lines.append(f'  {a} [{",".join(u)}]->[{",".join(d)}] {b}{name}')
    if ctx:
        out.append(f'ContextMap {cml_name(slug(p.config.get("project", {}).get("name", "model")))}_map {{')
        out.append('  contains ' + ', '.join(cml_name(b.key) for b in ctx))
        out += lines
        out += ['}', '']
    for d in m.all('Domain'):
        out.append(f'Domain {cml_name(d.key)} {{')
        if d.meta.get('description'):
            out.append(f'  domainVisionStatement = {json.dumps(d.meta["description"])}')
        for s in m.all('Subdomain'):
            if s.get('domain') == d.key:
                out.append(f'  Subdomain {cml_name(s.key)} {{')
                if s.get('type'):
                    out.append(f'    type = {CML_TYPE[s.get("type")]}')
                out.append(f'    domainVisionStatement = {json.dumps(s.name)}')
                out.append('  }')
        out += ['}', '']
    for b in ctx:
        impl = f' implements {cml_name(b.get("subdomain"))}' if b.get('subdomain') else ''
        out.append(f'BoundedContext {cml_name(b.key)}{impl} {{')
        out.append(f'  domainVisionStatement = {json.dumps(b.name)}')
        if b.owner:
            out.append(f'  responsibilities = {json.dumps("owned by " + b.owner)}')
        out += ['}', '']
    return '\n'.join(out)


def cml_in(p, text, owner=None):
    """-> [entity docs]: domains, subdomains, contexts (each with a component of its own) and a contract for each relation"""
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    text = re.sub(r'//[^\n]*', '', text)
    docs = []

    def doc(kind, key, name, spec=None, own=True):
        md = {'key': key, 'name': name}
        if own and owner:
            md['owner'] = owner
        d = {'apiVersion': API_VERSION, 'kind': kind, 'metadata': md}
        if spec:
            d['spec'] = spec
        docs.append(d)
        return d
    types = {v: k for k, v in CML_TYPE.items()}
    for dm in re.finditer(r'\bDomain\s+(\w+)\s*\{', text):
        body = _block(text, dm.end() - 1)
        dkey = slug(dm.group(1))
        doc('Domain', dkey, dm.group(1).replace('_', ' '))
        for sm in re.finditer(r'\bSubdomain\s+(\w+)\s*(\{)?', body):
            sbody = _block(body, sm.end() - 1) if sm.group(2) else ''
            t = re.search(r'type\s*=\s*(\w+)', sbody)
            spec = {'domain': dkey}
            if t and t.group(1) in types:
                spec['type'] = types[t.group(1)]
            else:
                spec['type'] = 'supporting'
            doc('Subdomain', slug(sm.group(1)), sm.group(1).replace('_', ' '), spec)
    contexts = {}
    for bm in re.finditer(r'\bBoundedContext\s+(\w+)(?:\s+implements\s+([\w\s,]+?))?\s*(?=\{|\n|$)', text):
        key = slug(bm.group(1))
        subs = [slug(x) for x in (bm.group(2) or '').split(',') if x.strip()]
        spec = {'components': [key]}
        if subs:
            spec['subdomain'] = subs[0]
        contexts[bm.group(1)] = key
        doc('Component', key, bm.group(1).replace('_', ' '), {'status': 'active'})
        doc('BoundedContext', key, bm.group(1).replace('_', ' '), spec)
    for mm in re.finditer(r'\bContextMap\b[^{]*\{', text):
        body = _block(text, mm.end() - 1)
        n = 0
        for r in re.finditer(r'(\w+)\s*\[([^\]]*)\]\s*(<->|->|<-)\s*\[([^\]]*)\]\s*(\w+)(?:\s*:\s*(\w+))?', body):
            left, lr, arrow, rr, right, name = r.groups()
            lroles = {x.strip() for x in lr.split(',')}
            rroles = {x.strip() for x in rr.split(',')}
            if arrow == '<-' or ('D' in lroles and 'U' in rroles):
                left, right, lroles, rroles = right, left, rroles, lroles
            pats = []
            both = lroles | rroles
            if 'SK' in both:
                pats.append('shared-kernel')
            elif 'P' in both:
                pats.append('partnership')
            elif 'S' in lroles or 'C' in rroles:
                pats.append('customer-supplier')
            pats += [k for k, v in CML_SHORT.items() if v in lroles and k in ('open-host-service', 'published-language')]
            pats += [k for k, v in CML_SHORT.items() if v in rroles and k in ('conformist', 'anticorruption-layer')]
            n += 1
            up, down = contexts.get(left, slug(left)), contexts.get(right, slug(right))
            key = slug(name) if name else f'{up}-to-{down}'
            doc('Contract', key, (name or f'{left} to {right}').replace('_', ' '),
                {'type': 'api', 'provider': up, 'consumers': [down], 'status': 'active', 'pattern': pats})
    return docs


def _block(text, brace):
    """the text inside the braces that open at brace"""
    depth = 0
    for i in range(brace, len(text)):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return text[brace + 1:i]
    return text[brace + 1:]


# ---------------------------------------------------------- OpenAPI and AsyncAPI
def read_definition(text, name=''):
    """an OpenAPI or AsyncAPI document, JSON or the YAML subset -> dict"""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    try:
        return yamlite.load(text)
    except yamlite.YamlError as e:
        raise SystemExit(f'checkli: {name} is neither JSON nor in the YAML Checkli reads ({e}); give its JSON form')


def contract_in(p, path, rel, owner=None, provider=None, consumers=(), key=None):
    with open(path, encoding='utf-8') as f:
        d = read_definition(f.read(), rel)
    if not isinstance(d, dict) or not ('openapi' in d or 'swagger' in d or 'asyncapi' in d):
        raise SystemExit(f'checkli: {rel} is no OpenAPI or AsyncAPI document')
    info = d.get('info') or {}
    title = info.get('title') or rel
    spec = {'type': 'event' if 'asyncapi' in d else 'api', 'version': str(info.get('version', '')), 'definition': rel,
            'status': 'active'}
    if provider:
        spec['provider'] = provider
    if consumers:
        spec['consumers'] = list(consumers)
    md = {'key': key or slug(title), 'name': title}
    if owner:
        md['owner'] = owner
    if info.get('description'):
        md['description'] = str(info['description']).strip()
    return [{'apiVersion': API_VERSION, 'kind': 'Contract', 'metadata': md, 'spec': spec}]


def definition_version(p, rel):
    """the info.version of an OpenAPI or AsyncAPI file, or None"""
    if not re.search(r'\.(json|ya?ml)$', rel or ''):
        return None
    try:
        with open(p.path(rel), encoding='utf-8') as f:
            text = f.read()
        d = json.loads(text) if rel.endswith('.json') else yamlite.load(text)
    except (OSError, ValueError):
        return None
    if isinstance(d, dict) and ('openapi' in d or 'swagger' in d or 'asyncapi' in d):
        return str((d.get('info') or {}).get('version', ''))
    return None
