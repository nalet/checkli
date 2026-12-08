"""The part of JSON Schema the kinds use, with typing: a value read as text becomes the
number, the boolean or the list its schema says, or a problem with the path to it.

`validate(value, schema)` -> (the typed value, the problems, the references). A problem
is (path, what, message): what is one of required, enum, pattern, type, unknown, range,
const or twice. A reference is (path, target, value) for every field with `x-ref`; the
caller resolves them, since only it knows the other entities."""
import datetime
import re

INT = re.compile(r'^[-+]?\d+$')
NUM = re.compile(r'^[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?$')


def label(path):
    out = ''
    for p in path:
        out += f'[{p}]' if isinstance(p, int) else (f'.{p}' if out else str(p))
    return out


def validate(value, schema, path=()):
    problems, references = [], []
    typed = _walk(value, schema, path, problems, references)
    return typed, problems, references


def _types(schema):
    t = schema.get('type')
    return [t] if isinstance(t, str) else (t or [])


def _walk(v, s, path, problems, references):
    if 'const' in s:
        if v != s['const']:
            problems.append((path, 'const', f'{label(path)} is "{v}", and must be "{s["const"]}"'))
        return v
    types = _types(s)
    if not types:
        return v
    t = types[0]
    if t == 'object':
        if not isinstance(v, dict):
            problems.append((path, 'type', f'{label(path) or "the file"} is no mapping of keys to values'))
            return v
        out = {}
        props = s.get('properties', {})
        extra = s.get('additionalProperties', True)
        for k, x in v.items():
            if x is None:
                continue
            if k in props:
                out[k] = _walk(x, props[k], path + (k,), problems, references)
            elif isinstance(extra, dict):
                out[k] = _walk(x, extra, path + (k,), problems, references)
            elif extra is False:
                problems.append((path + (k,), 'unknown', f'{label(path + (k,))}: no such field'
                                 + (f'; the fields are {", ".join(props)}' if props else '')))
                out[k] = x
            else:
                out[k] = x
        for k in s.get('required', []):
            if v.get(k) in (None, '', [], {}):
                problems.append((path + (k,), 'required', f'{label(path + (k,))} is empty'))
        return out
    if t == 'array':
        if not isinstance(v, list):
            problems.append((path, 'type', f'{label(path)} is a list: [{v}]'))
            return v
        out = []
        seen = set()
        for i, x in enumerate(v):
            if x is None:
                continue
            y = _walk(x, s.get('items', {}), path + (i,), problems, references)
            if isinstance(y, str) and 'x-ref' in s.get('items', {}):
                if y in seen:
                    problems.append((path + (i,), 'twice', f'{label(path)} names {y} twice'))
                seen.add(y)
            out.append(y)
        return out
    if isinstance(v, (dict, list)):
        problems.append((path, 'type', f'{label(path)} is a single value, not a {"mapping" if isinstance(v, dict) else "list"}'))
        return v
    if t == 'integer':
        if isinstance(v, bool) or not (isinstance(v, int) or (isinstance(v, str) and INT.match(v))):
            problems.append((path, 'type', f'{label(path)} is "{v}", not a whole number'))
            return v
        n = int(v)
        _range(n, s, path, problems)
        return n
    if t == 'number':
        if isinstance(v, bool) or not (isinstance(v, (int, float)) or (isinstance(v, str) and NUM.match(v))):
            problems.append((path, 'type', f'{label(path)} is "{v}", not a number'))
            return v
        n = float(v)
        n = int(n) if n.is_integer() and not (isinstance(v, str) and '.' in v) else n
        _range(n, s, path, problems)
        return n
    if t == 'boolean':
        if isinstance(v, bool):
            return v
        if v in ('true', 'false'):
            return v == 'true'
        problems.append((path, 'type', f'{label(path)} is "{v}", not true or false'))
        return v
    # string
    if isinstance(v, bool):
        v = 'true' if v else 'false'
    elif isinstance(v, (int, float)):
        v = str(v)
    if 'enum' in s and v not in s['enum']:
        problems.append((path, 'enum', f'{label(path)} "{v}" is none of {", ".join(s["enum"])}'))
    if 'pattern' in s and not re.search(_end(s['pattern']), v):
        problems.append((path, 'pattern', f'{label(path)} "{v}" does not have the form {s.get("x-what", s["pattern"])}'))
    if s.get('format') == 'date':
        try:
            datetime.date.fromisoformat(v)
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', v):
                raise ValueError
        except ValueError:
            problems.append((path, 'pattern', f'{label(path)} "{v}" is no date of the form YYYY-MM-DD'))
    if 'x-ref' in s and v != '':
        references.append((path, s['x-ref'], v))
    return v


def _end(pattern):
    """JSON Schema's $ is the end of the text; Python's $ also matches before a last newline"""
    return pattern[:-1] + r'\Z' if pattern.endswith('$') and not pattern.endswith(r'\$') else pattern


def _range(n, s, path, problems):
    if 'minimum' in s and n < s['minimum'] or 'maximum' in s and n > s['maximum']:
        problems.append((path, 'range', f'{label(path)} is {n}, outside {s.get("minimum", "…")} to {s.get("maximum", "…")}'))
