"""The model in and out: CSV for spreadsheets, `migrate` from the earlier CSV tables to
entity files, the kinds' JSON Schemas, and the exchange formats of other tools
(ArchiMate, BPMN, the Context Mapper language, OpenAPI and AsyncAPI) in exchange.py."""
import csv
import io
import json
import os
import re

from . import records as recordlog
from .entities import TABLES
from .kinds import API_VERSION
from .store import FileStore, canonical

RACI = ['responsible', 'consulted', 'informed']


def columns(kind):
    return ['key', 'name', 'owner', 'lifecycle', 'description'] + list(kind.spec) + RACI + ['traces']


def export_csv(m, kind_name):
    kind = m.registry.get(kind_name)
    if not kind:
        raise SystemExit(f'checkli: {kind_name} is no kind; the kinds are {", ".join(sorted(m.registry.kinds))}')
    cols = columns(kind)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(cols)
    for e in m.all(kind.name):
        row = []
        for c in cols:
            v = e.meta.get(c) if c in ('key', 'name', 'owner', 'lifecycle', 'description', 'traces') or c in RACI else e.spec.get(c)
            if isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v):
                v = '; '.join(str(x) for x in v)
            elif isinstance(v, (dict, list)):
                v = json.dumps(v, ensure_ascii=False)
            elif isinstance(v, bool):
                v = 'true' if v else 'false'
            row.append('' if v is None else str(v))
        w.writerow(row)
    return buf.getvalue()


def import_csv(p, kind_name, text):
    """rows of a CSV (with a header of the kind's fields) -> entity files; -> the files written"""
    m = p.model
    kind = m.registry.get(kind_name)
    if not kind:
        raise SystemExit(f'checkli: {kind_name} is no kind; the kinds are {", ".join(sorted(m.registry.kinds))}')
    reader = csv.DictReader(io.StringIO(text))
    unknown = [c for c in reader.fieldnames or [] if c not in columns(kind)]
    if unknown:
        raise SystemExit(f'checkli: the columns {", ".join(unknown)} are no fields of {kind.name}; '
                         f'its fields: {", ".join(columns(kind))}')
    store = FileStore(p)
    written = []
    for r in reader:
        key = (r.get('key') or '').strip()
        if not key:
            continue
        md, spec = {'key': key, 'name': (r.get('name') or key).strip()}, {}
        for c, v in r.items():
            v = (v or '').strip()
            if not v or c in ('key', 'name'):
                continue
            if c in RACI or c == 'traces':
                md[c] = [x.strip() for x in v.split(';') if x.strip()]
            elif c in ('owner', 'lifecycle', 'description'):
                md[c] = v
            else:
                s = kind.spec.get(c, {})
                if s.get('type') == 'array' and s.get('items', {}).get('type') != 'object':
                    spec[c] = [x.strip() for x in v.split(';') if x.strip()]
                elif s.get('type') in ('object', 'array'):
                    try:
                        spec[c] = json.loads(v)
                    except json.JSONDecodeError:
                        raise SystemExit(f'checkli: {key}: {c} is to be JSON')
                else:
                    spec[c] = v
        doc = {'apiVersion': API_VERSION, 'kind': kind.name, 'metadata': md}
        if spec:
            doc['spec'] = spec
        written.append(store.write(doc, m.registry))
    return written


def migrate(p, keep=False):
    """the meta model's CSV tables -> one YAML file an entity; records.csv -> records.jsonl.
    -> (what was written, what was removed, notes)"""
    m = p.model
    store = FileStore(p)
    written, removed, notes = [], [], []
    for e in m.entities():
        if e.source == 'csv':
            written.append(store.write(e.doc, m.registry))
    for name in TABLES:
        rel = f'{m.folder}/{name}.csv'
        if os.path.exists(p.path(rel)) and not keep:
            os.remove(p.path(rel))
            removed.append(rel)
    rel = p.records_file
    if rel and rel.endswith('.csv') and os.path.exists(p.path(rel)):
        new = rel[:-4] + '.jsonl'
        rows = [{k: v for k, v in r.items() if k != '_line'} for r in p.records]
        recordlog.write_log(p.path(new), rows)
        written.append(new)
        with open(p.path(p.config_file), encoding='utf-8') as f:
            cfg = f.read()
        cfg2 = re.sub(r'^(records\s*=\s*)(["\'])' + re.escape(rel) + r'\2', lambda mm: f'{mm.group(1)}{mm.group(2)}{new}{mm.group(2)}', cfg, flags=re.M)
        if cfg2 != cfg:
            with open(p.path(p.config_file), 'w', encoding='utf-8') as f:
                f.write(cfg2)
            written.append(p.config_file)
        else:
            notes.append(f'set [changes] records = "{new}" in {p.config_file}')
        if not keep:
            os.remove(p.path(rel))
            removed.append(rel)
    for b in p.config.get('block', []):
        if b.get('render') == 'table' and b.get('table') in TABLES:
            notes.append(f'the block "{b["name"]}" in {b["file"]} shows the table {b["table"]}: '
                         f'write it as render = "entities", kind = "…" (docs/format.md)')
    return written, removed, notes


def write_schemas(m, out):
    os.makedirs(out, exist_ok=True)
    files = []
    for k in m.registry.ordered():
        path = os.path.join(out, f'{k.name}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(m.registry.schema(k.name), f, indent=1, ensure_ascii=False)
            f.write('\n')
        files.append(path)
    return files


def template_docs(packs):
    """the entities `checkli init --pack` writes, for the packs named"""
    out = []
    for pk in packs:
        for kind, key, name, owner, spec, meta in getattr(pk, 'TEMPLATE', []):
            md = {'key': key, 'name': name}
            if owner:
                md['owner'] = owner
            md.update(meta)
            doc = {'apiVersion': API_VERSION, 'kind': kind, 'metadata': md}
            if spec:
                doc['spec'] = spec
            out.append(doc)
    return out


def dump_doc(doc, registry):
    from . import yamlite
    return yamlite.dump(canonical(doc, registry))
