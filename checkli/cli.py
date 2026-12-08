"""checkli: keeps a project's specification and its code in step.

  checkli check [--format text|github|json]   every check; exit 1 on a problem
  checkli write                               write the generated blocks
  checkli status [--csv|--json]               the register in numbers, with the time it ran
  checkli show NUMBER [--json]                a change: its row, its home, its records, its package
  checkli next [--json]                       the approved changes that may be built now
  checkli record NUMBER STATUS --by ROLE --ref REF [--note T] [--date D] [--code C --until D]
                                              write a record; an approval keeps the target's fingerprint
  checkli build [--out dist]                  the model as a website: goals, capabilities, processes, contracts,
                                              owners, changes, records, problems and the specification's pages
  checkli serve [--port 8000] [--writes] [--access none|proxy|oidc]
                                              the same website with the API live; with writes, the service
  checkli init [--ci github] [--pages] [--pack P]  start Checkli in a project (.checkli/); overwrites nothing
  checkli explain CODE [--json]               what a problem code means and how to fix it
  checkli mcp                                 serve the commands to an agent (Model Context Protocol, stdio)
  checkli kinds [--json]                      the kinds of the project's packs, by layer, with their counts
  checkli schema [KIND] [--out DIR]           a kind's JSON Schema, or every kind's into a folder
  checkli migrate [--keep]                    the CSV model to one YAML file an entity, records.csv to the log
  checkli export KIND [--out F]               a kind's entities as CSV
  checkli export --format archimate|bpmn|cml  the model in the exchange format of other tools
  checkli import KIND FILE                    entities of a kind from a CSV file
  checkli import FILE --format archimate|bpmn|cml|openapi|asyncapi [--owner R] [--provider C]
  checkli sync --to STORE | --from STORE      the files into a database (SQLite, Postgres), or back

Exit status: 0 nothing wrong, 1 problems found, 2 a command that cannot run.
"""
import argparse
import csv
import datetime
import json
import os
import sys

from . import __version__
from .core import Project, blocks, next_changes, record_row, run_checks


def cmd_check(p, a):
    problems, held = run_checks(p)
    if a.format == 'json':
        from .codes import explain
        print(json.dumps({'problems': [dict(x.as_dict(), fix=(explain(x.code) or {}).get('fix', '')) for x in problems],
                          'waived': [x.as_dict() for x in held]}, indent=1, ensure_ascii=False))
    else:
        for x in problems:
            if a.format == 'github':
                loc = f'file={x.file}' + (f',line={x.line}' if x.line else '')
                print(f'::error {loc},title={x.code}::{x.message}')
            else:
                print(x.text())
        live = sum(1 for c in p.changes.values() if c.status != 'withdrawn')
        used = sum(1 for v in p.model.by_kind.values() if v)
        tables = f'; {sum(len(t) for t in p.tables.values())} rows in {len(p.tables)} tables' if p.tables else ''
        print(f'{len(problems)} problem{"" if len(problems) == 1 else "s"}{f" ({len(held)} held by a waiver)" if held else ""}; '
              f'{len(p.changes)} changes, {live} live; {len(p.records)} records; '
              f'{p.model.count()} entities of {used} kinds{tables}')
    return 1 if problems else 0


def cmd_write(p, a):
    written = blocks(p, write=True)
    for f in written:
        print(f'wrote {f}')
    if not written:
        print('every generated block is what the model says')
    return 0


def cmd_status(p, a):
    ran = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    of = p.package_of()
    last = {}
    for r in p.records:
        if r.get('status') in ('approved', 'reopened'):
            last[r['change']] = r
    rows = []
    for c in sorted(p.changes.values(), key=lambda c: p.number_key(c.id)):
        r = last.get(c.id, {})
        rows.append({'change': c.id, 'title': c.title, 'status': c.status, 'package': of.get(c.id, ''),
                     'approved': r.get('date', ''), 'by': r.get('by', ''),
                     'approval': '' if not r else ('current' if r.get('target') == c.fingerprint else 'older text'),
                     'file': c.file, 'line': c.line})
    if a.csv:
        w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]) + ['ran'] if rows else ['ran'], lineterminator='\n')
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, ran=ran))
        return 0
    if a.json:
        print(json.dumps({'ran': ran, 'changes': rows}, indent=1, ensure_ascii=False))
        return 0
    counts = {}
    for r in rows:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    print(f'ran {ran}')
    print('  '.join(f'{s} {counts.get(s, 0)}' for s in p.statuses))
    groups = [('approved, not built', [r for r in rows if r['status'] == 'approved']),
              ('built, not verified', [r for r in rows if r['status'] == 'built']),
              ('approved for an older text', [r for r in rows if r['approval'] == 'older text'])]
    for title, rs in groups:
        print(f'\n{title}: {len(rs)}')
        for r in rs:
            print(f'  {r["change"]:<8} {r["title"]}')
    waivers = [r for r in p.records if r.get('status') == 'waived']
    if waivers:
        print(f'\nwaivers: {len(waivers)}')
        for r in waivers:
            print(f'  {r.get("code")} on {r.get("change")} until {r.get("until")}')
    return 0


def cmd_show(p, a):
    c = p.changes.get(a.number)
    if not c:
        print(f'checkli: {a.number} is no change of the register', file=sys.stderr)
        return 2
    recs = [{k: v for k, v in r.items() if k != '_line'} for r in p.records if r.get('change') == c.id]
    ap = p.approvals(c.id)
    named_by = [f'{n}: {r.get(t.get("key", "key"))}' for t in p.config.get('table', []) for n in [t['name']]
                for r in p.tables[n] for col, spec in t.get('columns', {}).items()
                if spec.get('refs') == 'change' and c.id in [x.strip() for x in r.get(col, '').split(spec.get('many', ';'))]]
    named_by += sorted({f'{e.kind} {e.key}' for e, path, target, value in p.model.refs if target == 'change' and value == c.id})
    data = dict(c.as_dict(), package=p.package_of().get(c.id, ''), records=recs, named_by=named_by,
                approval='' if not ap else ('current' if ap[-1].get('target') == c.fingerprint else 'older text'))
    if a.json:
        print(json.dumps(data, indent=1, ensure_ascii=False))
        return 0
    print(f'{c.id}  {c.title}')
    print(f'  status   {c.status}' + (f'  (approved for an older text)' if data['approval'] == 'older text' else ''))
    print(f'  package  {data["package"] or "—"}')
    print(f'  home     {c.file}:{c.line}  {c.heading}')
    print(f'  where    {c.where}')
    print(f'  today    {c.today}')
    print(f'  target   {c.target}')
    if named_by:
        print('  named by ' + '; '.join(named_by))
    for r in recs:
        print(f'  record   {r.get("date")} {r.get("status")} by {r.get("by")}, {r.get("ref")}'
              + (f' ({r.get("note")})' if r.get('note') else ''))
    return 0


def cmd_next(p, a):
    nx = next_changes(p)
    if a.json:
        print(json.dumps([dict(c.as_dict(), package=k) for k, c in nx], indent=1, ensure_ascii=False))
        return 0
    if not nx:
        print('nothing: no approved change whose earlier packages are built')
    for k, c in nx:
        print(f'{c.id:<8} {c.title}  [{k}]')
    return 0


def cmd_record(p, a):
    row = record_row(p, a.number, a.status, a.by, a.ref, note=a.note or '', date=a.date, code=a.code or '',
                     until=a.until or '')
    print(f'recorded {row["change"]} {row["status"]} on {row["date"]} by {row["by"]}'
          + (f', target {row["target"]}' if row['target'] else ''))
    return 0


def cmd_build(p, a):
    from .web import build
    files = build(p, a.out)
    print(f'wrote {len(files)} files into {a.out}/ (index.html, the API under api/v1/, checkli.json)')
    return 0


def cmd_kinds(p, a):
    m = p.model
    rows = [{'kind': k.name, 'folder': k.folder, 'pack': k.pack, 'layer': k.layer, 'count': len(m.by_kind[k.name]),
             'about': k.about} for k in m.registry.ordered()]
    if a.json:
        print(json.dumps({'packs': m.pack_names, 'kinds': rows}, indent=1, ensure_ascii=False))
        return 0
    print('packs: ' + ', '.join(m.pack_names))
    for r in rows:
        print(f'  {r["layer"]:<12} {r["kind"]:<17} {r["count"]:>4}  {m.folder}/{r["folder"]}/  [{r["pack"]}]')
    return 0


def cmd_schema(p, a):
    from .interchange import write_schemas
    m = p.model
    if a.out:
        files = write_schemas(m, a.out)
        print(f'wrote {len(files)} schemas into {a.out}/')
        return 0
    if not a.kind:
        print(json.dumps({k.name: m.registry.schema(k.name) for k in m.registry.ordered()}, indent=1, ensure_ascii=False))
        return 0
    if a.kind not in m.registry.kinds:
        print(f'checkli: {a.kind} is no kind; the kinds are {", ".join(sorted(m.registry.kinds))}', file=sys.stderr)
        return 2
    print(json.dumps(m.registry.schema(a.kind), indent=1, ensure_ascii=False))
    return 0


def cmd_migrate(p, a):
    from .interchange import migrate
    written, removed, notes = migrate(p, keep=a.keep)
    print(f'wrote {len(written)} files' + (f', removed {len(removed)}' if removed else ''))
    for r in removed:
        print(f'  removed {r}')
    for n in notes:
        print(f'  note: {n}')
    if not written and not removed:
        print('nothing to move: the model is entity files and the records a log already')
    return 0


def cmd_export(p, a):
    from . import exchange
    from .interchange import export_csv
    if a.format == 'csv':
        if not a.kind:
            print('checkli: export as CSV names a kind: checkli export Capability', file=sys.stderr)
            return 2
        text = export_csv(p.model, a.kind)
    else:
        text = {'archimate': exchange.archimate_out, 'bpmn': exchange.bpmn_out, 'cml': exchange.cml_out}[a.format](p)
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print(f'wrote {a.out}')
    else:
        sys.stdout.write(text)
    return 0


def cmd_import(p, a):
    from . import exchange
    from .interchange import import_csv
    from .store import FileStore
    if a.format == 'csv':
        if len(a.what) != 2:
            print('checkli: import KIND FILE (CSV), or import FILE --format archimate|bpmn|cml|openapi|asyncapi', file=sys.stderr)
            return 2
        with open(a.what[1], encoding='utf-8-sig', newline='') as f:
            written = import_csv(p, a.what[0], f.read())
    else:
        path = a.what[-1]
        if a.format in ('openapi', 'asyncapi'):
            rel = p.rel(os.path.abspath(path))
            docs = exchange.contract_in(p, path, rel, a.owner, a.provider, [x for x in (a.consumers or '').split(',') if x], a.key)
        else:
            with open(path, encoding='utf-8') as f:
                text = f.read()
            docs = {'archimate': exchange.archimate_in, 'bpmn': exchange.bpmn_in, 'cml': exchange.cml_in}[a.format](p, text, a.owner)
        store = FileStore(p)
        written = []
        for d in docs:
            old = p.model.get(d['kind'], d['metadata']['key'])
            if old:                         # what the file says wins; what it does not say stays
                from .service import merge_patch
                d = merge_patch(old.doc, d)
            written.append(store.write(d, p.model.registry))
    print(f'wrote {len(written)} files; checkli check says what they still need')
    return 0


def cmd_sync(p, a):
    from .store import open_store, sync_from, sync_to
    truth, url = p.workspace()
    target = a.to or a.frm or url
    if not target:
        print('checkli: name a store: --to sqlite:PATH or postgresql://…, or [workspace] store', file=sys.stderr)
        return 2
    db = open_store(target, p.root)
    if a.frm or (not a.to and truth == 'database'):
        written, removed, lines, dbp = sync_from(p, db)
        print(f'wrote {written} entity files and {lines} records from {db.name}' + (f'; removed {len(removed)}' if removed else ''))
    else:
        if truth == 'database' and a.to is None:
            print('checkli: the workspace\'s truth is the database; sync --to would overwrite it', file=sys.stderr)
            return 2
        n, lines = sync_to(p, db)
        print(f'{db.name} now holds {n} entities and {lines} records, as the files do')
    db.close()
    return 0


def cmd_explain(p, a):
    from .codes import explain
    e = explain(a.code)
    if not e:
        print(f'checkli: {a.code} is no problem code of Checkli', file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(e, indent=1, ensure_ascii=False))
    else:
        print(f'{e["code"]}  {e["what"]}\n  fix: {e["fix"]}')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='checkli', description=__doc__.split('\n')[0])
    ap.add_argument('--version', action='version', version=f'checkli {__version__}')
    ap.add_argument('-C', dest='root', help='the project (a folder with checkli.toml, or below one)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('check', help='every check; exit 1 on a problem')
    s.add_argument('--format', choices=['text', 'github', 'json'], default='text')
    sub.add_parser('write', help='write the generated blocks')
    s = sub.add_parser('status', help='the register in numbers')
    s.add_argument('--csv', action='store_true')
    s.add_argument('--json', action='store_true')
    s = sub.add_parser('show', help='one change')
    s.add_argument('number')
    s.add_argument('--json', action='store_true')
    s = sub.add_parser('next', help='what may be built now')
    s.add_argument('--json', action='store_true')
    s = sub.add_parser('record', help='write a record')
    s.add_argument('number')
    s.add_argument('status')
    s.add_argument('--by', required=True)
    s.add_argument('--ref', required=True)
    s.add_argument('--note')
    s.add_argument('--date')
    s.add_argument('--code')
    s.add_argument('--until')
    s = sub.add_parser('build', help='the model as a website, into a folder (dist by default)')
    s.add_argument('--out', default='dist')
    s = sub.add_parser('site', help='the same as build, into OUT')
    s.add_argument('out')
    s.add_argument('--json', action='store_true', help='kept for older calls: build always writes checkli.json')
    s = sub.add_parser('serve', help='the website with the API live; with writes, the service')
    s.add_argument('--host', default='127.0.0.1')
    s.add_argument('--port', type=int, default=8000)
    s.add_argument('--writes', action='store_true', default=None, help='take writes ([service] writes)')
    s.add_argument('--access', choices=['none', 'proxy', 'oidc'], help='who the user is ([access] mode)')
    s = sub.add_parser('init', help='start Checkli in a project; overwrites nothing')
    s.add_argument('--name')
    s.add_argument('--ci', choices=['github'], help='also a workflow that checks every push')
    s.add_argument('--pages', action='store_true', help='also a workflow that publishes the website on GitHub Pages')
    s.add_argument('--pack', action='append', default=[], choices=['enterprise', 'ddd', 'togaf'],
                   help='a method pack beyond the core, with its example entities; as often as needed')
    s = sub.add_parser('explain', help='what a problem code means and how to fix it')
    s.add_argument('code')
    s.add_argument('--json', action='store_true')
    sub.add_parser('mcp', help='serve the commands to an agent over stdio (Model Context Protocol)')
    s = sub.add_parser('sync', help='copy between the files and a database: --to fills the database, --from writes the files')
    g = s.add_mutually_exclusive_group()
    g.add_argument('--to', help='sqlite:PATH or postgresql://…: the database the files are copied into')
    g.add_argument('--from', dest='frm', help='the database the files are written from')
    s = sub.add_parser('kinds', help='the kinds of this project: their packs, layers, folders and counts')
    s.add_argument('--json', action='store_true')
    s = sub.add_parser('schema', help="a kind's JSON Schema, or all of them into a folder")
    s.add_argument('kind', nargs='?')
    s.add_argument('--out')
    s = sub.add_parser('migrate', help='move the CSV model to entity files and records.csv to the log')
    s.add_argument('--keep', action='store_true', help='leave the CSV files where they are')
    s = sub.add_parser('export', help='a kind as CSV, or the model as ArchiMate, BPMN or CML')
    s.add_argument('kind', nargs='?')
    s.add_argument('--format', choices=['csv', 'archimate', 'bpmn', 'cml'], default='csv')
    s.add_argument('--out')
    s = sub.add_parser('import', help='entities from CSV (KIND FILE), ArchiMate, BPMN, CML, OpenAPI or AsyncAPI (FILE)')
    s.add_argument('what', nargs='+', metavar='KIND FILE | FILE')
    s.add_argument('--format', choices=['csv', 'archimate', 'bpmn', 'cml', 'openapi', 'asyncapi'], default='csv')
    s.add_argument('--owner', help='the owner of what is imported without one: a role or a team')
    s.add_argument('--provider', help='openapi, asyncapi: the component that provides the contract')
    s.add_argument('--consumers', help='openapi, asyncapi: the components it is made to, a,b')
    s.add_argument('--key', help='openapi, asyncapi: the contract\'s key, if not from its title')
    a = ap.parse_args(argv)
    if a.cmd == 'init':
        from .init import init
        written, kept = init(a.root or '.', a.name, a.ci, a.pages, a.pack)
        for f in written:
            print(f'wrote {f}')
        for f in kept:
            print(f'kept  {f} (it exists)')
        print('next: checkli check, then checkli serve to see the model as a website')
        return 0
    if a.cmd == 'explain':
        return cmd_explain(None, a)
    if a.cmd == 'serve':
        from .core import find_root
        from .web import serve
        serve(find_root(a.root or os.getcwd()), a.host, a.port, writes=a.writes, access=a.access)
        return 0
    if a.cmd == 'mcp':
        from .mcp import serve
        serve(a.root or os.getcwd())
        return 0
    p = Project(a.root)
    try:
        return run_command(p, a)
    finally:
        p.close()


def run_command(p, a):
    return {'check': cmd_check, 'write': cmd_write, 'status': cmd_status, 'show': cmd_show, 'next': cmd_next,
            'record': cmd_record, 'build': cmd_build, 'site': cmd_build, 'kinds': cmd_kinds, 'schema': cmd_schema,
            'migrate': cmd_migrate, 'export': cmd_export, 'import': cmd_import, 'sync': cmd_sync}[a.cmd](p, a)
