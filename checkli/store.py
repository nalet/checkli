"""The stores: where the entities and the records are kept, behind one interface.

- `FileStore`: the files of the repository, one YAML (or JSON) file an entity in the
  folder of its kind, and the records log. The default, and what git reviews.
- `SQLStore`: SQLite (the standard library) or Postgres (with the `postgres` extra,
  psycopg 3), one schema for both: `entity` (kind, key, name, owner, lifecycle, metadata
  and spec as JSON, an etag, a version, who changed it and when), `relation` (every
  reference, for graph queries), `record` (the lines of the records log, so the chain
  still holds) and `audit` (every write: who, when, what, the etag before and after).

An entity's etag is the SHA-256 of its canonical JSON, the same in every store, so a
write names the version it changes (`If-Match`) wherever the entity is kept."""
import datetime
import glob
import hashlib
import json
import os
import re
import threading

from . import records as recordlog
from . import yamlite

META_ORDER = ['key', 'name', 'owner', 'lifecycle', 'description', 'labels', 'responsible', 'consulted', 'informed', 'traces']


def model_folder(config):
    """[model] dir as a path from the root, normalised: './.checkli/model/' is '.checkli/model'"""
    return os.path.normpath(config.get('model', {}).get('dir', '.checkli/model')).replace(os.sep, '/')


class Conflict(Exception):
    def __init__(self, current):
        super().__init__(f'the entity changed: its etag is now {current}')
        self.current = current


class NotFound(Exception):
    pass


def canonical(doc, registry=None):
    """the envelope with its keys in a fixed order: apiVersion, kind, metadata, spec"""
    kind = registry.get(doc.get('kind')) if registry else None
    md = doc.get('metadata') or {}
    out = {'apiVersion': doc.get('apiVersion'), 'kind': doc.get('kind'),
           'metadata': {k: md[k] for k in META_ORDER if k in md} | {k: v for k, v in md.items() if k not in META_ORDER}}
    spec = doc.get('spec') or {}
    if spec:
        order = list(kind.spec) if kind else []
        out['spec'] = {k: spec[k] for k in order if k in spec} | {k: v for k, v in spec.items() if k not in order}
    return out


def etag(doc):
    text = json.dumps(doc, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ------------------------------------------------------------------------ files
class FileStore:
    name = 'files'

    def __init__(self, p):
        self.p = p
        self.folder = model_folder(p.config)

    def load(self):
        """-> ([(doc, rel, positions, source)], [(rel, line, code, message)])"""
        docs, problems = [], []
        base = self.p.path(self.folder)
        if not os.path.isdir(base):
            return docs, problems
        files = sorted(glob.glob(os.path.join(base, '*', '*.y*ml')) + glob.glob(os.path.join(base, '*', '*.json'))
                       + glob.glob(os.path.join(base, '*.y*ml')))
        for path in files:
            rel = self.p.rel(path)
            if not re.search(r'\.(ya?ml|json)$', rel):
                continue
            with open(path, encoding='utf-8') as f:
                text = f.read()
            try:
                if rel.endswith('.json'):
                    doc, pos = json.loads(text), {}
                    source = 'json'
                else:
                    doc, pos = yamlite.load(text, positions=True)
                    source = 'yaml'
            except yamlite.YamlError as e:
                problems.append((rel, e.line, 'CK-ENT-001', e.message))
                continue
            except json.JSONDecodeError as e:
                problems.append((rel, e.lineno, 'CK-ENT-001', f'not JSON: {e.msg}'))
                continue
            docs.append((doc, rel, pos, source))
        return docs, problems

    def rel_of(self, kind, key):
        return f'{self.folder}/{kind.folder}/{key}.yaml'

    def write(self, doc, registry):
        kind = registry.get(doc['kind'])
        rel = self.rel_of(kind, doc['metadata']['key'])
        path = self.p.path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for old in (path[:-5] + '.json', path[:-5] + '.yml'):
            if os.path.exists(old):
                os.remove(old)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(yamlite.dump(canonical(doc, registry)))
        return rel

    def delete(self, kind_name, key, registry):
        kind = registry.get(kind_name)
        gone = []
        for ext in ('.yaml', '.yml', '.json'):
            rel = f'{self.folder}/{kind.folder}/{key}{ext}'
            if os.path.exists(self.p.path(rel)):
                os.remove(self.p.path(rel))
                gone.append(rel)
        return gone


# -------------------------------------------------------------------- databases
SCHEMA = {
    'sqlite': [
        'CREATE TABLE IF NOT EXISTS entity (kind TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL, owner TEXT, '
        'lifecycle TEXT, metadata TEXT NOT NULL, spec TEXT NOT NULL, etag TEXT NOT NULL, version INTEGER NOT NULL, '
        'changed_by TEXT, changed_at TEXT, PRIMARY KEY (kind, key))',
        'CREATE TABLE IF NOT EXISTS relation (from_kind TEXT NOT NULL, from_key TEXT NOT NULL, field TEXT NOT NULL, '
        'to_kind TEXT NOT NULL, to_key TEXT NOT NULL)',
        'CREATE INDEX IF NOT EXISTS relation_from ON relation (from_kind, from_key)',
        'CREATE INDEX IF NOT EXISTS relation_to ON relation (to_kind, to_key)',
        'CREATE TABLE IF NOT EXISTS record (seq INTEGER PRIMARY KEY, line TEXT NOT NULL, actor TEXT)',
        'CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, actor TEXT, '
        'action TEXT NOT NULL, kind TEXT, key TEXT, before TEXT, after TEXT, note TEXT)',
        'CREATE TABLE IF NOT EXISTS workspace (name TEXT PRIMARY KEY, value TEXT)',
    ],
    'postgres': [
        'CREATE TABLE IF NOT EXISTS entity (kind TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL, owner TEXT, '
        'lifecycle TEXT, metadata JSONB NOT NULL, spec JSONB NOT NULL, etag TEXT NOT NULL, version INTEGER NOT NULL, '
        'changed_by TEXT, changed_at TEXT, PRIMARY KEY (kind, key))',
        'CREATE TABLE IF NOT EXISTS relation (from_kind TEXT NOT NULL, from_key TEXT NOT NULL, field TEXT NOT NULL, '
        'to_kind TEXT NOT NULL, to_key TEXT NOT NULL)',
        'CREATE INDEX IF NOT EXISTS relation_from ON relation (from_kind, from_key)',
        'CREATE INDEX IF NOT EXISTS relation_to ON relation (to_kind, to_key)',
        'CREATE TABLE IF NOT EXISTS record (seq INTEGER PRIMARY KEY, line TEXT NOT NULL, actor TEXT)',
        'CREATE TABLE IF NOT EXISTS audit (id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, at TEXT NOT NULL, actor TEXT, '
        'action TEXT NOT NULL, kind TEXT, key TEXT, before TEXT, after TEXT, note TEXT)',
        'CREATE TABLE IF NOT EXISTS workspace (name TEXT PRIMARY KEY, value TEXT)',
    ],
}
SCHEMA_VERSION = '1'


def open_store(url, root=None):
    """'sqlite:path' (from the root) or 'postgresql://…' -> an SQLStore"""
    if url.startswith('sqlite:'):
        path = url[len('sqlite:'):]
        if path.startswith('///'):
            path = path[2:]
        if root and not os.path.isabs(path) and path != ':memory:':
            path = os.path.join(root, path)
        return SQLStore('sqlite', path)
    if url.startswith(('postgres://', 'postgresql://')):
        return SQLStore('postgres', url)
    raise SystemExit(f'checkli: "{url}" is no store: sqlite:PATH or postgresql://…')


class SQLStore:
    def __init__(self, dialect, target):
        self.dialect = dialect
        self.name = dialect
        self.lock = threading.RLock()
        if dialect == 'sqlite':
            import sqlite3
            if target != ':memory:':
                os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
            self.db = sqlite3.connect(target, check_same_thread=False, isolation_level=None)
            self.db.execute('PRAGMA journal_mode=WAL' if target != ':memory:' else 'PRAGMA journal_mode=MEMORY')
            self.db.execute('PRAGMA foreign_keys=ON')
        else:
            try:
                import psycopg
            except ImportError:
                raise SystemExit('checkli: Postgres needs psycopg: pip install "checkli[postgres]"')
            self.db = psycopg.connect(target, autocommit=True)
        with self.lock:
            for stmt in SCHEMA[dialect]:
                self.db.execute(stmt)
            if not self.query('SELECT value FROM workspace WHERE name = ?', ('schema',)):
                self.run('INSERT INTO workspace (name, value) VALUES (?, ?)', ('schema', SCHEMA_VERSION))

    # -- SQL
    def sql(self, q):
        return q.replace('?', '%s') if self.dialect == 'postgres' else q

    def run(self, q, args=()):
        with self.lock:
            return self.db.execute(self.sql(q), args)

    def query(self, q, args=()):
        with self.lock:
            return list(self.db.execute(self.sql(q), args).fetchall())

    def transaction(self):
        store = self

        class Tx:
            def __enter__(self):
                store.lock.acquire()
                if store.dialect == 'sqlite':
                    store.db.execute('BEGIN IMMEDIATE')
                    self.ctx = None
                else:
                    self.ctx = store.db.transaction()
                    self.ctx.__enter__()
                return store

            def __exit__(self, et, ev, tb):
                try:
                    if store.dialect == 'sqlite':
                        store.db.execute('ROLLBACK' if et else 'COMMIT')
                    else:
                        self.ctx.__exit__(et, ev, tb)
                finally:
                    store.lock.release()
                return False
        return Tx()

    def json_in(self, v):
        return json.dumps(v, ensure_ascii=False, sort_keys=False)

    def json_out(self, v):
        return json.loads(v) if isinstance(v, str) else (v or {})

    def close(self):
        self.db.close()

    # -- entities
    def doc_of(self, row):
        kind, key, metadata, spec = row
        doc = {'apiVersion': 'checkli/v1', 'kind': kind, 'metadata': self.json_out(metadata)}
        s = self.json_out(spec)
        if s:
            doc['spec'] = s
        return doc

    def load(self):
        rows = self.query('SELECT kind, key, metadata, spec FROM entity ORDER BY kind, key')
        return [(self.doc_of(r), f'db:{r[0]}/{r[1]}', {}, 'db') for r in rows], []

    def get(self, kind, key):
        rows = self.query('SELECT kind, key, metadata, spec FROM entity WHERE kind = ? AND key = ?', (kind, key))
        return self.doc_of(rows[0]) if rows else None

    def etag_of(self, kind, key):
        rows = self.query('SELECT etag FROM entity WHERE kind = ? AND key = ?', (kind, key))
        return rows[0][0] if rows else None

    def _write(self, doc, actor, version=None):
        md = doc['metadata']
        tag = etag(doc)
        row = (doc['kind'], md['key'], md.get('name') or md['key'], md.get('owner'), md.get('lifecycle'),
               self.json_in(md), self.json_in(doc.get('spec') or {}), tag)
        cur = self.query('SELECT version FROM entity WHERE kind = ? AND key = ?', (doc['kind'], md['key']))
        if cur:
            self.run('UPDATE entity SET name = ?, owner = ?, lifecycle = ?, metadata = ?, spec = ?, etag = ?, version = ?, '
                     'changed_by = ?, changed_at = ? WHERE kind = ? AND key = ?',
                     row[2:] + (version or cur[0][0] + 1, actor, now(), doc['kind'], md['key']))
        else:
            self.run('INSERT INTO entity (kind, key, name, owner, lifecycle, metadata, spec, etag, version, changed_by, changed_at) '
                     'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', row + (version or 1, actor, now()))
        return tag

    def put(self, doc, if_match=None, create=False, actor='', relations=()):
        """write one entity; if_match: the etag it changes; create: it must not exist yet"""
        with self.transaction():
            return self._put(doc, if_match, create, actor, relations)

    def _put(self, doc, if_match, create, actor, relations):
        before = self.etag_of(doc['kind'], doc['metadata']['key'])
        if create and before:
            raise Conflict(before)
        if if_match and if_match != before:
            raise Conflict(before)
        tag = self._write(doc, actor)
        self.set_relations(doc['kind'], doc['metadata']['key'], relations)
        self.audit(actor, 'create' if before is None else 'update', doc['kind'], doc['metadata']['key'], before, tag)
        return tag

    def decide(self, row, doc=None, if_match=None, actor='', relations=()):
        """a record and, for a change kept as an entity, its new status: both or neither"""
        with self.transaction():
            seq = self._append(row, actor)
            if doc is not None:
                self._put(doc, if_match, False, actor, relations)
            return seq

    def delete(self, kind, key, if_match=None, actor=''):
        with self.transaction():
            before = self.etag_of(kind, key)
            if before is None:
                raise NotFound(f'{kind}/{key}')
            if if_match and if_match != before:
                raise Conflict(before)
            self.run('DELETE FROM entity WHERE kind = ? AND key = ?', (kind, key))
            self.run('DELETE FROM relation WHERE from_kind = ? AND from_key = ?', (kind, key))
            self.audit(actor, 'delete', kind, key, before, None)

    def set_relations(self, kind, key, relations):
        self.run('DELETE FROM relation WHERE from_kind = ? AND from_key = ?', (kind, key))
        for fld, to_kind, to_key in relations:
            self.run('INSERT INTO relation (from_kind, from_key, field, to_kind, to_key) VALUES (?, ?, ?, ?, ?)',
                     (kind, key, fld, to_kind, to_key))

    def audit(self, actor, action, kind, key, before, after, note=''):
        self.run('INSERT INTO audit (at, actor, action, kind, key, before, after, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                 (now(), actor, action, kind, key, before, after, note))

    def audit_log(self, limit=200):
        rows = self.query('SELECT at, actor, action, kind, key, before, after, note FROM audit ORDER BY id DESC LIMIT ?', (limit,))
        return [dict(zip(('at', 'actor', 'action', 'kind', 'key', 'before', 'after', 'note'), r)) for r in rows]

    def search(self, q, limit=50):
        like = '%' + q.lower().replace('%', '').replace('_', '') + '%'
        text = 'CAST(spec AS TEXT)' if self.dialect == 'postgres' else 'spec'
        mtext = 'CAST(metadata AS TEXT)' if self.dialect == 'postgres' else 'metadata'
        rows = self.query(f'SELECT kind, key, name FROM entity WHERE lower(name) LIKE ? OR lower(key) LIKE ? '
                          f'OR lower({mtext}) LIKE ? OR lower({text}) LIKE ? ORDER BY kind, key LIMIT ?',
                          (like, like, like, like, limit))
        return [{'kind': r[0], 'key': r[1], 'name': r[2]} for r in rows]

    def related(self, kind, key):
        out = self.query('SELECT field, to_kind, to_key FROM relation WHERE from_kind = ? AND from_key = ?', (kind, key))
        inn = self.query('SELECT field, from_kind, from_key FROM relation WHERE to_kind = ? AND to_key = ?', (kind, key))
        return out, inn

    # -- records
    def record_lines(self):
        return [r[0] for r in self.query('SELECT line FROM record ORDER BY seq')]

    def append_record(self, row, actor=''):
        with self.transaction():
            return self._append(row, actor)

    def _append(self, row, actor):
        last = self.query('SELECT seq, line FROM record ORDER BY seq DESC LIMIT 1')
        seq, prev = (last[0][0] + 1, recordlog.digest(last[0][1])) if last else (1, '')
        line = recordlog.line_of(row, seq, prev)
        self.run('INSERT INTO record (seq, line, actor) VALUES (?, ?, ?)', (seq, line, actor))
        self.audit(actor, 'record', 'Change', row.get('change'), None, None, f'{row.get("status")} by {row.get("by")}')
        return seq

    # -- the whole of it
    def replace_all(self, docs, lines, relations, actor='sync'):
        """make the database hold exactly these entities and record lines"""
        with self.transaction():
            self.run('DELETE FROM relation')
            self.run('DELETE FROM entity')
            self.run('DELETE FROM record')
            for doc in docs:
                self._write(doc, actor)
            for (fk, fkey), rels in relations.items():
                for fld, tk, tkey in rels:
                    self.run('INSERT INTO relation (from_kind, from_key, field, to_kind, to_key) VALUES (?, ?, ?, ?, ?)',
                             (fk, fkey, fld, tk, tkey))
            for i, line in enumerate(lines, 1):
                self.run('INSERT INTO record (seq, line, actor) VALUES (?, ?, ?)', (i, line, None))
            self.audit(actor, 'sync', None, None, None, None, f'{len(docs)} entities, {len(lines)} records')


# ------------------------------------------------------------------------- sync
def relations_of(m):
    out = {}
    for e, fld, to in m.relations():
        out.setdefault((e.kind, e.key), []).append((fld, to.kind, to.key))
    return out


def log_lines(p):
    """the records log's lines as written; a records.csv becomes a chained log on the way"""
    rel = p.records_file
    if not rel or not os.path.exists(p.path(rel)):
        return []
    if rel.endswith('.jsonl'):
        with open(p.path(rel), encoding='utf-8') as f:
            return [ln for ln in f.read().split('\n') if ln.strip()]
    lines, prev = [], ''
    for i, r in enumerate(p.records, 1):
        line = recordlog.line_of({k: v for k, v in r.items() if k != '_line'}, i, prev)
        lines.append(line)
        prev = recordlog.digest(line)
    return lines


def sync_to(p, db):
    """the files -> the database: it holds exactly what the files hold"""
    m = p.model
    docs = [canonical(e.doc, m.registry) for e in m.entities()]
    lines = log_lines(p)
    db.replace_all(docs, lines, relations_of(m))
    return len(docs), len(lines)


def sync_from(p, db):
    """the database -> the files: one file an entity, the records log as the database keeps it;
    entity files the database does not hold are removed"""
    from .core import Project
    files = FileStore(p)
    dbp = Project(p.root, store=db)
    m = dbp.model
    keep, written = set(), 0
    for e in m.entities():
        rel = files.write(e.doc, m.registry)
        keep.add(rel)
        written += 1
    removed = []
    for doc, rel, pos, source in files.load()[0]:
        if rel not in keep:
            os.remove(p.path(rel))
            removed.append(rel)
    rel = p.records_file or '.checkli/records.jsonl'
    if not rel.endswith('.jsonl'):
        rel = rel.rsplit('.', 1)[0] + '.jsonl'
    lines = db.record_lines()
    with open(p.path(rel), 'w', encoding='utf-8') as f:
        f.write(''.join(ln + '\n' for ln in lines))
    return written, removed, len(lines), dbp
