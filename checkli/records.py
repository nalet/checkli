"""The records: who decided what, when, where and for which text, one decision a line.

`.checkli/records.jsonl` is an append-only log: one JSON object a line, with its number
(`seq`) and `prev`, the SHA-256 of the line before it, so a line that was changed or
taken out shows at the line after it. `records.csv`, the earlier form, is still read.
A record's `by` is a role, never a person."""
import csv
import hashlib
import io
import json
import os

FIELDS = ['change', 'status', 'date', 'by', 'ref', 'target', 'code', 'until', 'note']


def digest(line):
    return hashlib.sha256(line.encode('utf-8')).hexdigest()


def is_log(rel):
    return rel.endswith('.jsonl')


def read(p, rel):
    """-> [record dict with _line]; problems for the form and the chain"""
    path = p.path(rel)
    if not os.path.exists(path):
        p.problem(rel, 0, 'CK-MOD-000', 'the records file does not exist')
        return []
    if not is_log(rel):
        return p.read_csv(rel, 'records', FIELDS)
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return parse(p, rel, lines)


def parse(p, rel, lines):
    """the lines of a log -> [record dict with _line]; a problem where the chain breaks"""
    out, prev = [], ''
    for no, line in enumerate(lines, 1):
        if not line.strip():
            p.problem(rel, no, 'CK-REC-012', 'an empty line: the log holds one record a line')
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            p.problem(rel, no, 'CK-REC-012', f'not JSON: {e.msg}')
            prev = digest(line)
            continue
        if not isinstance(r, dict):
            p.problem(rel, no, 'CK-REC-012', 'not a JSON object')
            prev = digest(line)
            continue
        if r.get('prev', '') != prev:
            p.problem(rel, no, 'CK-REC-012', 'the chain breaks here: the line before was changed or taken out '
                                             '(prev is not the SHA-256 of the line before)', r.get('change', ''))
        if r.get('seq') != len(out) + 1:
            p.problem(rel, no, 'CK-REC-012', f'seq is {r.get("seq")}, and this is record {len(out) + 1}', r.get('change', ''))
        row = {k: str(r.get(k, '') or '') for k in FIELDS}
        row['_line'] = no
        out.append(row)
        prev = digest(line)
    return out


def line_of(row, seq, prev):
    obj = {'seq': seq}
    obj.update({k: row.get(k, '') for k in FIELDS if row.get(k, '')})
    obj['prev'] = prev
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def append(path, row):
    """append one record to the log at path (or a CSV records file), chained to the last line"""
    if not path.endswith('.jsonl'):
        new = not os.path.exists(path) or os.path.getsize(path) == 0
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, '') for k in FIELDS})
        with open(path, 'a', encoding='utf-8', newline='') as f:
            f.write(buf.getvalue())
        return
    seq, prev = 1, ''
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            lines = [ln for ln in f.read().split('\n') if ln.strip()]
        if lines:
            prev = digest(lines[-1])
            try:
                seq = int(json.loads(lines[-1]).get('seq', len(lines))) + 1
            except (json.JSONDecodeError, ValueError, AttributeError):
                seq = len(lines) + 1
    with open(path, 'a', encoding='utf-8') as f:
        f.write(line_of(row, seq, prev) + '\n')


def write_log(path, rows):
    """a whole log from rows, chained from the first"""
    prev, lines = '', []
    for i, r in enumerate(rows, 1):
        line = line_of(r, i, prev)
        lines.append(line)
        prev = digest(line)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(''.join(ln + '\n' for ln in lines))
    return prev


def head(p, rel):
    """the SHA-256 of the last line: keep it to see that no line was taken off the end"""
    path = p.path(rel)
    if not is_log(rel) or not os.path.exists(path):
        return ''
    with open(path, encoding='utf-8') as f:
        lines = [ln for ln in f.read().split('\n') if ln.strip()]
    return digest(lines[-1]) if lines else ''
