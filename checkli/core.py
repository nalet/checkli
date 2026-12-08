"""Checkli's core: the project and its configuration, the register of changes, the
records, the model tables, the pages and every check over them.

Everything is read from text files in the repository; nothing is kept anywhere else.
A check returns problems; it never changes a file. Only `write` and `record` write,
and they write only what is theirs: the generated blocks and a row of records.csv."""
import csv
import datetime
import fnmatch
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import tomllib
import unicodedata
from dataclasses import dataclass, field

CONFIG = 'checkli.toml'
HOME = '.checkli'            # the project's Checkli folder: .checkli/config.toml
KEBAB = re.compile(r'^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$')
RECORD_COLS = ['change', 'status', 'date', 'by', 'ref', 'target', 'code', 'until', 'note']
RECORD_STATUSES = ['approved', 'reopened', 'verified', 'withdrawn', 'waived']
DEFAULT_STATUSES = ['proposed', 'approved', 'built', 'verified', 'withdrawn']
DEFAULT_COLUMNS = ['No.', 'Change', 'Where', 'Today', 'Target', 'Status']


@dataclass
class Problem:
    file: str
    line: int
    code: str
    message: str
    subject: str = ''

    def text(self):
        where = f'{self.file}:{self.line}' if self.line else self.file
        return f'{where}: {self.code}: {self.message}'

    def as_dict(self):
        return {'file': self.file, 'line': self.line, 'code': self.code, 'message': self.message,
                'subject': self.subject}


@dataclass
class Change:
    id: str
    title: str
    where: str
    today: str
    target: str
    status: str
    file: str
    line: int
    heading: str = ''
    anchor: str = ''
    home: str = ''            # the page and heading it belongs to: spec/x.md#anchor
    entity: bool = False      # kept as an entity file, not as a row of a table

    @property
    def fingerprint(self):
        return fingerprint(self.target)

    def as_dict(self):
        return {'id': self.id, 'title': self.title, 'where': self.where, 'today': self.today,
                'target': self.target, 'status': self.status, 'file': self.file, 'line': self.line,
                'heading': self.heading, 'anchor': self.anchor, 'home': self.home or self.file + (f'#{self.anchor}' if self.anchor else ''),
                'fingerprint': self.fingerprint}


def fingerprint(text):
    """the target as approved: whitespace does not count, every other character does"""
    return hashlib.sha256(' '.join(text.split()).encode('utf-8')).hexdigest()[:12]


def today():
    return datetime.date.today().isoformat()


def find_root(start=None):
    d = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.exists(os.path.join(d, HOME, 'config.toml')) or os.path.exists(os.path.join(d, CONFIG)):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            raise SystemExit(f'checkli: no {HOME}/config.toml (or {CONFIG}) here or in a folder above: '
                             'checkli init starts one')
        d = parent


def split(value, sep=';'):
    return [v.strip() for v in (value or '').split(sep) if v.strip()]


def cells(line):
    """a Markdown table row's cells; a \\| inside a cell is the cell's own"""
    parts = re.split(r'(?<!\\)\|', line.strip())
    return [p.strip().replace('\\|', '|') for p in parts[1:-1]]


# ------------------------------------------------------------------- headings
def slug(text):
    """a heading's anchor as GitHub makes it: lowercase, keep letters, numbers, marks,
    "_", "-" and spaces, then each space becomes "-"; nothing is trimmed"""
    kept = ''.join(ch for ch in text.lower()
                   if ch in ' -' or unicodedata.category(ch)[0] in 'LMN' or unicodedata.category(ch) == 'Pc')
    return kept.replace(' ', '-')


def strip_inline(text):
    """a heading's words as GitHub reads them for its anchor: code ticks, emphasis and
    link targets do not count"""
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    return text.replace('`', '').replace('**', '').replace('*', '')


def headings(path):
    """[(line, level, text, anchor)] of a Markdown file; a repeated anchor gets -1, -2 …"""
    out, seen, fence = [], {}, False
    with open(path, encoding='utf-8') as f:
        for no, line in enumerate(f, 1):
            if line.lstrip().startswith(('```', '~~~')):
                fence = not fence
                continue
            if fence:
                continue
            m = re.match(r'^(#{1,6})\s+(.*?)\s*#*\s*$', line)
            if not m:
                continue
            base = slug(strip_inline(m.group(2)))
            n = seen.get(base, 0)
            seen[base] = n + 1
            out.append((no, len(m.group(1)), m.group(2), base if n == 0 else f'{base}-{n}'))
    return out


# -------------------------------------------------------------------- project
class Project:
    def __init__(self, root=None, store=None):
        self.root = find_root(root)
        home = os.path.join(self.root, HOME, 'config.toml')
        self.config_file = f'{HOME}/config.toml' if os.path.exists(home) else CONFIG
        with open(os.path.join(self.root, self.config_file), 'rb') as f:
            self.config = tomllib.load(f)
        ch = self.config.get('changes', {})
        self.id_pattern = re.compile(ch.get('id', r'(?:\d+|[A-Z])\.C\d+'))
        self.columns = ch.get('columns', DEFAULT_COLUMNS)
        self.statuses = ch.get('statuses', DEFAULT_STATUSES)
        self.roles = ch.get('roles', ['owner'])
        self.problems = []
        self._anchors = {}
        self.packages = self.read_csv(ch['packages'], 'packages') if ch.get('packages') else None
        self.store = store or self.open_store()
        from .entities import Model
        self.model = Model(self, self.store.load())
        self.changes = self.read_changes()
        self.records = self.read_records()
        self.tables = {t['name']: self.read_table(t) for t in self.config.get('table', [])}

    def workspace(self):
        """the source of truth: git (the files) or database, and the database's address"""
        w = self.config.get('workspace', {})
        url = os.environ.get('CHECKLI_STORE') or w.get('store', '')
        return w.get('truth', 'git'), url

    def open_store(self):
        from .store import FileStore, open_store
        truth, url = self.workspace()
        if truth == 'database':
            if not url:
                raise SystemExit('checkli: [workspace] truth is database, and no store is named: '
                                 '[workspace] store = "sqlite:PATH" or "postgresql://…", or CHECKLI_STORE')
            return open_store(url, self.root)
        return FileStore(self)

    @property
    def records_file(self):
        return self.config.get('changes', {}).get('records')

    # -- files
    def rel(self, path):
        return os.path.relpath(path, self.root).replace(os.sep, '/')

    def path(self, rel):
        return os.path.join(self.root, rel)

    def files(self, patterns):
        out = []
        for p in patterns:
            for f in sorted(glob.glob(os.path.join(self.root, p), recursive=True)):
                if os.path.isfile(f) and f not in out:
                    out.append(f)
        return out

    def problem(self, file, line, code, message, subject=''):
        self.problems.append(Problem(file, line, code, message, subject))

    def anchors(self, path):
        if path not in self._anchors:
            self._anchors[path] = {h[3] for h in headings(path)}
        return self._anchors[path]

    # -- the register
    def read_changes(self):
        out = {}
        files = self.files(self.config.get('changes', {}).get('files', ['spec/**/*.md']))
        for path in files:
            rel = self.rel(path)
            heading, anchor, fence, in_table, generated = '', '', False, False, False
            with open(path, encoding='utf-8') as f:
                lines = f.read().split('\n')
            for no, line in enumerate(lines, 1):
                if line.lstrip().startswith(('```', '~~~')):
                    fence = not fence
                    continue
                if fence:
                    continue
                if line.startswith('<!-- generated: '):
                    generated = True
                    continue
                if line.startswith('<!-- end: '):
                    generated = False
                    continue
                if generated:         # a generated block shows the model; it is not where a change lives
                    continue
                m = re.match(r'^(#{1,6})\s+(.*?)\s*$', line)
                if m:
                    heading, anchor, in_table = m.group(2), slug(strip_inline(m.group(2))), False
                    continue
                if not line.startswith('|'):
                    in_table = False
                    continue
                row = cells(line)
                if row == self.columns:
                    in_table = True
                    continue
                if not in_table or all(re.fullmatch(r':?-+:?', c) for c in row):
                    continue
                cid = row[0] if row else ''
                if not self.id_pattern.fullmatch(cid):
                    self.problem(rel, no, 'CK-REG-001', f'"{cid}" is not a change number of the form {self.id_pattern.pattern}')
                    continue
                if len(row) < len(self.columns):
                    self.problem(rel, no, 'CK-REG-004', f'{cid} has {len(row)} cells, the table {len(self.columns)}', cid)
                    row += [''] * (len(self.columns) - len(row))
                status = row[-1]
                extra = len(row) - len(self.columns)
                target = ' | '.join(row[4:5 + extra]) if len(self.columns) >= 6 else ''
                c = Change(cid, row[1], row[2] if len(row) > 2 else '', row[3] if len(row) > 3 else '', target,
                           status, rel, no, heading, anchor)
                if cid in out:
                    self.problem(rel, no, 'CK-REG-002', f'{cid} is numbered twice: also {out[cid].file}:{out[cid].line}', cid)
                    continue
                if status not in self.statuses:
                    self.problem(rel, no, 'CK-REG-003', f'{cid}: status "{status}" is none of {", ".join(self.statuses)}', cid)
                out[cid] = c
        for e in self.model.all('Change'):
            if not self.id_pattern.fullmatch(e.key):
                continue          # the schema's pattern reports it
            home = e.get('home', '')
            file_, _, anchor = home.partition('#')
            heading = ''
            if file_.endswith('.md') and os.path.isfile(self.path(file_)):
                heading = next((h[2] for h in headings(self.path(file_)) if h[3] == anchor), '')
            c = Change(e.key, e.name, e.get('where', ''), e.get('today', ''), e.get('target', ''), e.get('status', ''),
                       e.file, e.line('target'), heading, anchor, home, True)
            if e.key in out:
                self.problem(e.file, e.line(), 'CK-REG-002', f'{e.key} is numbered twice: also {out[e.key].file}:{out[e.key].line}', e.key)
                continue
            if c.status not in self.statuses:
                self.problem(e.file, e.line('status'), 'CK-REG-003', f'{e.key}: status "{c.status}" is none of {", ".join(self.statuses)}', e.key)
            out[e.key] = c
        return out

    def live(self):
        return {k: c for k, c in self.changes.items() if c.status != 'withdrawn'}

    def number_key(self, cid):
        return [int(p) if p.isdigit() else p for p in re.split(r'(\d+)', cid)]

    def expand(self, item):
        """a package's item: one change, a run (1.C1-1.C4 or 1.C1-4) or a chapter (1.*)"""
        if item.endswith('.*'):
            chapter = item[:-2]
            return [k for k in self.changes if k.startswith(chapter + '.C')], True
        run = re.match(r'^(.+\.C)(\d+)-(?:\1)?(\d+)$', item)
        if run:
            return [f'{run.group(1)}{i}' for i in range(int(run.group(2)), int(run.group(3)) + 1)], False
        return [item], False

    # -- records
    def read_records(self):
        from . import records
        rel = self.records_file
        if hasattr(self.store, 'record_lines'):
            rows = []
            for no, line in enumerate(self.store.record_lines(), 1):
                r = json.loads(line)
                row = {k: str(r.get(k, '') or '') for k in RECORD_COLS}
                row['_line'] = no
                rows.append(row)
            return rows
        if not rel:
            return []
        return records.read(self, rel) or []

    def read_csv(self, rel, what, cols=None):
        path = self.path(rel)
        if not os.path.exists(path):
            self.problem(rel, 0, 'CK-MOD-000', f'the {what} file does not exist')
            return []
        with open(path, encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            rows = []
            for i, r in enumerate(reader, 2):
                r = {k: (v or '').strip() for k, v in r.items() if k is not None}
                r['_line'] = i
                rows.append(r)
        for c in cols or []:
            if c not in header:
                self.problem(rel, 1, 'CK-MOD-001', f'has no column "{c}"')
        return rows

    def read_table(self, t):
        key = [t.get('key', 'key')] if t.get('key', 'key') else []
        return self.read_csv(t['path'], f'table {t["name"]}', key + list(t.get('columns', {})))

    def approvals(self, cid):
        return [r for r in self.records if r.get('change') == cid and r.get('status') in ('approved', 'reopened')]

    def package_of(self):
        out = {}
        for p in self.packages or []:
            for item in split(p.get('changes')):
                ids, _ = self.expand(item)
                for i in ids:
                    out.setdefault(i, p['key'])
        return out


# ---------------------------------------------------------------------- checks
def check_register(p):
    """every live change in exactly one work package; packages exist and wait for no cycle"""
    if p.packages is None:
        return
    rel = p.config['changes']['packages']
    keys, named, chapters = {}, {}, {}
    for r in p.packages:
        w = r['_line']
        if not KEBAB.match(r.get('key', '')):
            p.problem(rel, w, 'CK-PKG-001', f'key "{r.get("key")}" is not kebab-case')
        if r.get('key') in keys:
            p.problem(rel, w, 'CK-PKG-002', f'key {r["key"]} twice')
        keys[r.get('key')] = r
        for item in split(r.get('changes')):
            ids, is_chapter = p.expand(item)
            if is_chapter:
                chapter = item[:-2]
                if chapter in chapters:
                    p.problem(rel, w, 'CK-PKG-003', f'{item}: {chapters[chapter]} takes that chapter too')
                if not ids:
                    p.problem(rel, w, 'CK-PKG-004', f'{item}: no change of that chapter')
                chapters[chapter] = r['key']
                continue
            for i in ids:
                if i not in p.changes:
                    p.problem(rel, w, 'CK-PKG-004', f'{i} is no change of the register', i)
                elif p.changes[i].status == 'withdrawn':
                    p.problem(rel, w, 'CK-PKG-005', f'{i} is withdrawn', i)
                elif i in named:
                    p.problem(rel, w, 'CK-PKG-006', f'{i} is in {named[i]} too', i)
                named[i] = r['key']
    for r in p.packages:
        for n in split(r.get('needs')):
            if n not in keys:
                p.problem(rel, r['_line'], 'CK-PKG-007', f'needs {n}, which is no package')

    def reaches(k, seen):
        for n in split(keys[k].get('needs')):
            if n in keys and (n in seen or reaches(n, seen | {n})):
                return True
        return False
    for k in keys:
        if reaches(k, {k}):
            p.problem(rel, keys[k]['_line'], 'CK-PKG-008', f'{k} waits for itself, by way of the packages it needs')
    for cid, c in sorted(p.live().items(), key=lambda kv: p.number_key(kv[0])):
        if cid not in named and cid.partition('.C')[0] not in chapters:
            p.problem(c.file, c.line, 'CK-PKG-009', f'{cid} is in no work package', cid)


def check_records(p):
    rel = p.records_file
    if not rel and not hasattr(p.store, 'record_lines'):
        return
    rel = rel or 'db:records'
    roles = set(p.roles)
    for r in p.records:
        w, cid, st = r['_line'], r.get('change', ''), r.get('status', '')
        if st not in RECORD_STATUSES:
            p.problem(rel, w, 'CK-REC-008', f'status "{st}" is none of {", ".join(RECORD_STATUSES)}', cid)
            continue
        if r.get('by') not in roles:
            p.problem(rel, w, 'CK-REC-006', f'by "{r.get("by")}" is none of the roles {", ".join(p.roles)}', cid)
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', r.get('date', '')):
            p.problem(rel, w, 'CK-REC-007', f'date "{r.get("date")}" is not YYYY-MM-DD', cid)
        if st == 'waived':
            if not r.get('code') or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', r.get('until', '')):
                p.problem(rel, w, 'CK-REC-010', 'a waiver names the problem\'s code and the date it holds until', cid)
            elif r['until'] < today():
                p.problem(rel, w, 'CK-REC-011', f'the waiver of {r["code"]} ran out on {r["until"]}', cid)
            continue
        if cid not in p.changes:
            p.problem(rel, w, 'CK-REC-005', f'{cid} is no change of the register', cid)
        elif st in ('approved', 'reopened') and not r.get('target'):
            p.problem(rel, w, 'CK-REC-009', f'{cid}: the record holds no fingerprint of the target', cid)
    for cid, c in p.changes.items():
        if c.status in ('approved', 'built', 'verified'):
            ap = p.approvals(cid)
            if not ap:
                p.problem(c.file, c.line, 'CK-REC-001', f'{cid} is {c.status}, and no record says who approved it', cid)
            elif ap[-1].get('target') and ap[-1]['target'] != c.fingerprint:
                p.problem(c.file, c.line, 'CK-REC-002',
                          f'{cid} was approved on {ap[-1].get("date")} for a different target: it changed since; '
                          f'a new record approves the text as it reads now', cid)
        rec = [r['status'] for r in p.records if r.get('change') == cid]
        if c.status == 'verified' and 'verified' not in rec:
            p.problem(c.file, c.line, 'CK-REC-003', f'{cid} is verified, and no record says who saw it working', cid)
        if c.status == 'withdrawn' and 'withdrawn' not in rec:
            p.problem(c.file, c.line, 'CK-REC-004', f'{cid} is withdrawn, and no record says who withdrew it', cid)


def heading_ref(p, ref):
    """'spec/x.md#anchor' (from the root) -> None when it leads somewhere, else why not"""
    file, _, anchor = ref.partition('#')
    path = p.path(file)
    if not os.path.isfile(path):
        return f'{file} does not exist'
    if anchor and file.endswith('.md') and anchor not in p.anchors(path):
        return f'{file} has no heading #{anchor}'
    return None


def check_model(p):
    tables = {t['name']: t for t in p.config.get('table', [])}
    keys = {n: {r.get(t.get('key', 'key')) for r in p.tables[n]} for n, t in tables.items() if t.get('key', 'key')}
    for name, t in tables.items():
        rel, key = t['path'], t.get('key', 'key')
        seen = set()
        for r in p.tables[name]:
            w = r['_line']
            k = r.get(key, '') if key else f'row {w}'
            if key and k in seen:
                p.problem(rel, w, 'CK-MOD-002', f'key {k} twice', k)
            seen.add(k)
            if key and t.get('key_pattern', 'kebab') == 'kebab' and not KEBAB.match(k):
                p.problem(rel, w, 'CK-MOD-003', f'key "{k}" is not kebab-case', k)
            for col, spec in t.get('columns', {}).items():
                v = r.get(col, '')
                parts = split(v, spec['many']) if spec.get('many') else ([v] if v else [])
                if spec.get('required') and not parts:
                    p.problem(rel, w, 'CK-MOD-013', f'{k}: {col} is empty', k)
                for part in parts:
                    if 'values' in spec and part not in spec['values']:
                        p.problem(rel, w, 'CK-MOD-004', f'{k}: {col} "{part}" is none of {", ".join(spec["values"])}', k)
                    if 'pattern' in spec and not re.fullmatch(spec['pattern'], part):
                        what = spec.get('what', f'the form {spec["pattern"]}')
                        p.problem(rel, w, 'CK-MOD-005', f'{k}: {col} "{part}" does not point at {what}', k)
                    refs = spec.get('refs')
                    if refs == 'change':
                        if part not in p.changes:
                            p.problem(rel, w, 'CK-MOD-006', f'{k}: {col} names {part}, which is no change', k)
                        elif p.changes[part].status == 'withdrawn':
                            p.problem(rel, w, 'CK-MOD-007', f'{k}: {col} names {part}, which is withdrawn', k)
                    elif refs == 'heading':
                        why = heading_ref(p, part)
                        if why:
                            p.problem(rel, w, 'CK-MOD-008', f'{k}: {col}: {why}', k)
                    elif refs == 'file':
                        if not os.path.exists(p.path(part.partition('#')[0])):
                            p.problem(rel, w, 'CK-MOD-014', f'{k}: {col}: {part} does not exist', k)
                    elif refs and refs.startswith('table:'):
                        other = refs[6:]
                        if other not in keys:
                            p.problem(rel, w, 'CK-MOD-009', f'{col} refers to a table "{other}" the configuration lacks')
                        elif part not in keys[other]:
                            p.problem(rel, w, 'CK-MOD-009', f'{k}: {col} "{part}" is no row of {other}', k)
        answer = t.get('answer')
        if answer:
            check_answer(p, name, t, answer, keys)


def check_answer(p, name, t, a, keys):
    """a row that is built has every change it names built; a row that is not built is
    named by a live change or has a row in the scope table: nothing is left without an answer"""
    rel, key = t['path'], t.get('key', 'key')
    built, scope = set(a.get('built', ['built'])), keys.get(a.get('scope', ''), set())
    for r in p.tables[name]:
        k, w = r.get(key, ''), r['_line']
        named = [c for c in split(r.get(a.get('changes', 'changes'), '')) if c in p.changes]
        live = [c for c in named if p.changes[c].status != 'withdrawn']
        if r.get(a.get('status', 'status')) in built:
            open_ = [c for c in live if p.changes[c].status not in ('built', 'verified')]
            if open_:
                p.problem(rel, w, 'CK-MOD-010', f'{k} is built, and {", ".join(open_)} is not', k)
            if k in scope:
                p.problem(rel, w, 'CK-MOD-012', f'{k} is built: its scope row can go', k)
        elif not live and k not in scope:
            p.problem(rel, w, 'CK-MOD-011', f'{k} is not built, no change names it and the scope has no row for it: '
                                            'nothing says what becomes of it', k)


LINK = re.compile(r'\]\(([^)\s]+)\)')
EXPLICIT = re.compile(r'\{#[^}]+\}\s*$')


def check_links(p):
    for path in p.files(p.config.get('project', {}).get('docs', ['**/*.md'])):
        rel, here, fence = p.rel(path), os.path.dirname(path), False
        with open(path, encoding='utf-8') as f:
            for no, line in enumerate(f, 1):
                if line.lstrip().startswith(('```', '~~~')):
                    fence = not fence
                    continue
                if fence:
                    continue
                if re.match(r'^#{1,6}\s', line) and EXPLICIT.search(line):
                    p.problem(rel, no, 'CK-LNK-003', 'a heading with {#id}: it prints as text, the anchor comes from the words')
                for target in LINK.findall(line):
                    if re.match(r'^[a-z][a-z0-9+.-]*:', target):
                        continue
                    file, _, anchor = target.partition('#')
                    resolved = os.path.normpath(os.path.join(here, file)) if file else path
                    if not os.path.exists(resolved):
                        p.problem(rel, no, 'CK-LNK-001', f'the link {target} leads to no file')
                    elif anchor and resolved.endswith('.md') and anchor not in p.anchors(resolved):
                        p.problem(rel, no, 'CK-LNK-002', f'the link {target} names no heading there')


def block_pattern(name):
    return re.compile(rf'(<!-- generated: {re.escape(name)} -->\n).*?(<!-- end: {re.escape(name)} -->)', re.S)


def blocks(p, write=False):
    """the generated blocks: written with write=True, else a problem for each that is not
    what the model says. -> the files written"""
    from . import render
    by_file, written = {}, []
    for b in p.config.get('block', []):
        by_file.setdefault(b['file'], []).append(b)
    for rel, bs in by_file.items():
        path = p.path(rel)
        if not os.path.exists(path):
            p.problem(rel, 0, 'CK-BLK-001', 'the file of a generated block does not exist')
            continue
        with open(path, encoding='utf-8') as f:
            text = f.read()
        new = text
        for b in bs:
            pat = block_pattern(b['name'])
            if not pat.search(new):
                p.problem(rel, 0, 'CK-BLK-001', f'has no block "{b["name"]}" (<!-- generated: {b["name"]} --> … <!-- end: {b["name"]} -->)')
                continue
            try:
                body = render.block(p, b, os.path.dirname(rel))
            except (LookupError, StopIteration):
                p.problem(rel, 0, 'CK-BLK-003', f'the block "{b["name"]}" shows {b.get("table") or b.get("kind") or b.get("render")}, '
                                                'which the configuration and the model do not have')
                continue
            new = pat.sub(lambda m: m.group(1) + body + m.group(2), new)
        if new != text:
            if write:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(new)
                written.append(rel)
            else:
                p.problem(rel, 0, 'CK-BLK-002', 'its generated blocks are not what the model says: run checkli write')
    return written


# --------------------------------------------------------------------- hygiene
MAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
SECRETS = [
    ('private-key', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('github-token', re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})')),
    ('gitlab-token', re.compile(r'\bglpat-[A-Za-z0-9_-]{20,}')),
    ('aws-key', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('slack-token', re.compile(r'\bxox[abprs]-[A-Za-z0-9-]{10,}')),
]


def tracked(p):
    try:
        out = subprocess.run(['git', '-C', p.root, 'ls-files', '-z'], capture_output=True, check=True).stdout
        names = [n for n in out.decode('utf-8').split('\0') if n]
    except (OSError, subprocess.CalledProcessError):
        names = [p.rel(f) for f in glob.glob(os.path.join(p.root, '**', '*'), recursive=True) if os.path.isfile(f)]
    return [n for n in names if os.path.isfile(p.path(n))]


def check_hygiene(p):
    """what a public repository must not hold: mail addresses, keys and tokens, and the
    names in a private patterns file outside it (CHECKLI_NAMES_FILE: rule TAB regex per
    line). A problem says file, line and rule, never the text it found."""
    h = p.config.get('hygiene', {})
    if not h.get('on', True):
        return
    allow = [re.compile(a) for a in h.get('allow_mail', [r'@users\.noreply\.github\.com$', r'@example\.(?:com|org|net)$'])]
    skip = h.get('skip', [])
    private = []
    names = os.environ.get('CHECKLI_NAMES_FILE')
    if names:
        with open(names, encoding='utf-8') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '\t' in line:
                    rule, rx = line.rstrip('\n').split('\t', 1)
                    private.append((rule, re.compile(rx, re.I)))
    for rel in tracked(p):
        if any(fnmatch.fnmatch(rel, s) for s in skip):
            continue
        try:
            with open(p.path(rel), encoding='utf-8') as f:
                lines = f.read().split('\n')
        except (UnicodeDecodeError, OSError):
            continue
        for no, line in enumerate(lines, 1):
            for m in MAIL.finditer(line):
                if not any(a.search(m.group(0)) for a in allow):
                    p.problem(rel, no, 'CK-HYG-001', 'a mail address')
            for rule, rx in SECRETS:
                if rx.search(line):
                    p.problem(rel, no, 'CK-HYG-002', f'a secret ({rule})')
            for rule, rx in private:
                if rx.search(line):
                    p.problem(rel, no, 'CK-HYG-003', f'a name of the private list ({rule})')


# ---------------------------------------------------------------------- all
def run_checks(p):
    from . import entities
    check_register(p)
    check_records(p)
    check_model(p)
    entities.check(p)
    check_links(p)
    blocks(p, write=False)
    check_hygiene(p)
    return apply_waivers(p)


def apply_waivers(p):
    """-> (problems that stand, problems a waiver holds)"""
    now = today()
    waivers = [r for r in p.records if r.get('status') == 'waived' and r.get('until', '') >= now and r.get('code')]
    stand, held = [], []
    for pr in p.problems:
        if any(w['code'] == pr.code and w.get('change') in ('*', pr.subject) for w in waivers):
            held.append(pr)
        else:
            stand.append(pr)
    return stand, held


def record_row(p, cid, status, by, ref, note='', date=None, code='', until='', actor=''):
    """append one record; for an approval, with the fingerprint of the target as it reads now"""
    from . import records
    if status not in RECORD_STATUSES:
        raise SystemExit(f'checkli: status {status} is none of {", ".join(RECORD_STATUSES)}')
    if by not in p.roles:
        raise SystemExit(f'checkli: by {by} is none of the roles {", ".join(p.roles)}')
    if status != 'waived' and cid not in p.changes:
        raise SystemExit(f'checkli: {cid} is no change of the register')
    row = {'change': cid, 'status': status, 'date': date or today(), 'by': by, 'ref': ref,
           'target': p.changes[cid].fingerprint if status in ('approved', 'reopened') else '',
           'code': code, 'until': until, 'note': note}
    if hasattr(p.store, 'append_record'):
        p.store.append_record(row, actor)
        return row
    rel = p.records_file
    if not rel:
        raise SystemExit('checkli: the configuration names no records file ([changes] records)')
    records.append(p.path(rel), row)
    return row


def next_changes(p):
    """the approved changes that may be built now: those of the first packages, in their
    order, whose needed packages are all built"""
    if not p.packages:
        return []
    of = p.package_of()
    members = {}
    for cid, k in of.items():
        if cid in p.changes:
            members.setdefault(k, []).append(cid)
    for cid in p.live():
        chapter = cid.partition('.C')[0]
        for pk in p.packages:
            if cid not in of and f'{chapter}.*' in split(pk.get('changes')):
                members.setdefault(pk['key'], []).append(cid)

    def done(k):
        return all(p.changes[c].status in ('built', 'verified') for c in members.get(k, []) if p.changes[c].status != 'withdrawn')
    out = []
    for pk in p.packages:
        if all(done(n) for n in split(pk.get('needs'))):
            for cid in sorted(members.get(pk['key'], []), key=p.number_key):
                if p.changes[cid].status == 'approved':
                    out.append((pk['key'], p.changes[cid]))
    return out
