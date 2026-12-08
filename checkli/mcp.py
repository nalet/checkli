"""checkli mcp: Checkli as a Model Context Protocol server over stdio, for agents.

One JSON-RPC 2.0 message a line on stdin and stdout. The tools read the project anew on
every call, so they see the files as they are. They check and report, and `checkli_write`
rewrites the generated blocks; no tool writes a record: a record is written by the role
it names, never by an agent on its own."""
import json
import sys

from . import __version__
from .codes import explain
from .core import Project, blocks, next_changes, run_checks

PROTOCOL = '2025-06-18'
ROOT = {'root': {'type': 'string', 'description': 'The project folder (with checkli.toml) or a folder below it. '
                                                   'By default the folder the server was started in.'}}


def tool(name, description, props=None, required=None):
    schema = {'type': 'object', 'properties': dict(ROOT, **(props or {}))}
    if required:
        schema['required'] = required
    return {'name': name, 'description': description, 'inputSchema': schema}


TOOLS = [
    tool('checkli_check', 'Run every check on the project. Returns the problems, each with file, line, a stable code, '
                          'what is wrong and how to fix it. No problems means the specification holds together.'),
    tool('checkli_next', 'The approved changes that may be built now, in order. Build only these, one at a time.'),
    tool('checkli_show', 'One change: its row (title, where, today, target, status), its home in the specification, '
                         'its package, the rows that name it and its records. Read it before building the change.',
         {'number': {'type': 'string', 'description': 'The change number, for example 2.C3'}}, ['number']),
    tool('checkli_status', 'The register in numbers: changes by status, approved and not built, built and not verified, '
                           'approvals that cover an older text.'),
    tool('checkli_explain', 'What a problem code means and how to fix it.',
         {'code': {'type': 'string', 'description': 'A problem code, for example CK-REC-002'}}, ['code']),
    tool('checkli_kinds', 'The kinds of the model (Goal, Capability, Process, Contract, BoundedContext …): their pack, '
                          'layer, folder and how many entities each has.'),
    tool('checkli_model', 'The entities of one kind, each as its envelope: apiVersion, kind, metadata (key, name, owner, '
                          'lifecycle, responsible …) and spec. Name the kind (Capability) or its folder (capabilities).',
         {'kind': {'type': 'string', 'description': 'a kind, as checkli_kinds lists them'}}, ['kind']),
    tool('checkli_entity', 'One entity: its envelope, its etag, what it names, what names it, and its problems.',
         {'kind': {'type': 'string'}, 'key': {'type': 'string'}}, ['kind', 'key']),
    tool('checkli_search', 'Search the entities and changes by words.', {'q': {'type': 'string'}}, ['q']),
    tool('checkli_write', 'Rewrite the generated blocks of the pages from the model. Run it after changing the '
                          'register or a model table; never edit a generated block by hand.'),
]


def call(name, args, start):
    p = Project(args.get('root') or start)
    if name == 'checkli_check':
        stand, held = run_checks(p)
        return {'problems': [dict(x.as_dict(), fix=(explain(x.code) or {}).get('fix', '')) for x in stand],
                'held_by_waiver': len(held), 'changes': len(p.changes)}
    if name == 'checkli_next':
        return {'next': [dict(c.as_dict(), package=k) for k, c in next_changes(p)]}
    if name == 'checkli_show':
        c = p.changes.get(args.get('number', ''))
        if not c:
            raise ValueError(f'{args.get("number")} is no change of the register')
        ap = p.approvals(c.id)
        return dict(c.as_dict(), package=p.package_of().get(c.id, ''),
                    records=[{k: v for k, v in r.items() if k != '_line'} for r in p.records if r.get('change') == c.id],
                    approval='' if not ap else ('current' if ap[-1].get('target') == c.fingerprint else 'older text'))
    if name == 'checkli_status':
        counts = {}
        for c in p.changes.values():
            counts[c.status] = counts.get(c.status, 0) + 1
        stale = [c.id for c in p.changes.values() if p.approvals(c.id) and p.approvals(c.id)[-1].get('target') != c.fingerprint]
        return {'counts': counts,
                'approved_not_built': [c.id for c in p.changes.values() if c.status == 'approved'],
                'built_not_verified': [c.id for c in p.changes.values() if c.status == 'built'],
                'approved_for_an_older_text': stale}
    if name == 'checkli_explain':
        e = explain(args.get('code', ''))
        if not e:
            raise ValueError(f'{args.get("code")} is no problem code of Checkli')
        return e
    if name in ('checkli_kinds', 'checkli_model', 'checkli_entity', 'checkli_search'):
        from .api import API
        api = API(p, 'live')
        if name == 'checkli_kinds':
            return api.kinds()
        if name == 'checkli_search':
            return api.search(args.get('q', ''))
        kind = p.model.registry.get(args.get('kind', '')) or p.model.registry.by_folder.get(args.get('kind', ''))
        if not kind:
            raise ValueError(f'{args.get("kind")} is no kind of this project; checkli_kinds lists them')
        if name == 'checkli_model':
            return {'kind': kind.name, 'items': [api.entity_json(e) for e in p.model.all(kind.name)]}
        e = api.entity(kind.name, args.get('key', ''))
        if e is None:
            raise ValueError(f'no {kind.name} {args.get("key")}')
        return e
    if name == 'checkli_write':
        return {'written': blocks(p, write=True)}
    raise ValueError(f'no tool {name}')


def handle(msg, start):
    method, mid = msg.get('method'), msg.get('id')
    if mid is None:
        return None          # a notification: nothing to answer
    if method == 'initialize':
        asked = (msg.get('params') or {}).get('protocolVersion')
        result = {'protocolVersion': asked or PROTOCOL, 'capabilities': {'tools': {}},
                  'serverInfo': {'name': 'checkli', 'version': __version__},
                  'instructions': 'Checkli keeps a specification and its code in step. Build only approved changes, '
                                  'one at a time: checkli_next, then checkli_show NUMBER, build, name each test with '
                                  'the change number, then checkli_check until it reports no problems.'}
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': TOOLS}
    elif method == 'tools/call':
        params = msg.get('params') or {}
        try:
            data = call(params.get('name'), params.get('arguments') or {}, start)
            result = {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False, indent=1)}],
                      'structuredContent': data, 'isError': False}
        except (ValueError, SystemExit) as e:
            result = {'content': [{'type': 'text', 'text': str(e)}], 'isError': True}
    else:
        return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': f'no method {method}'}}
    return {'jsonrpc': '2.0', 'id': mid, 'result': result}


def serve(start, inp=None, out=None):
    inp, out = inp or sys.stdin, out or sys.stdout
    for line in inp:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            reply = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'not JSON'}}
        else:
            reply = handle(msg, start)
        if reply is not None:
            out.write(json.dumps(reply, ensure_ascii=False) + '\n')
            out.flush()
