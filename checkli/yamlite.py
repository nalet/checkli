"""A strict subset of YAML, read and written without dependencies.

What it reads: block mappings and block sequences (a sequence may sit at its key's
indent), flow lists `[a, b]` and flow mappings `{a: b}` on one line, plain, 'single' and
"double" quoted text, `|` and `>` blocks with `-` or `+`, comments, and one `---` at the
start. What it refuses, each with its line: anchors, aliases and tags, several documents,
complex keys, a plain value that runs on to the next line, a key twice, and tabs in an
indent.

Every value is text: `NO` stays "NO" and `2.10` stays "2.10"; the kind's schema types
it later. A key with nothing after it and nothing below it is None. `dump` writes what
`load` reads, and quotes a text that another YAML reader would take for a number, a date,
a boolean or a null, so the files read the same everywhere."""
import json
import re

__all__ = ['YamlError', 'load', 'dump']


class YamlError(ValueError):
    def __init__(self, line, message):
        super().__init__(f'line {line}: {message}')
        self.line = line
        self.message = message


KEY = re.compile(r'''^(?P<key>"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^ \t"'\[\]{}#&*!|>%@`,?:-][^#]*?|-[^ \t#][^#]*?)[ \t]*:(?:[ \t]+|$)(?P<rest>.*)$''')
SPECIAL = re.compile(r'''^(?:~|null|Null|NULL|true|True|TRUE|false|False|FALSE|yes|Yes|YES|no|No|NO|on|On|ON|off|Off|OFF|y|Y|n|N|<<|=
                     |[-+]?(?:\d[\d_]*)?\.?\d[\d_]*(?:[eE][-+]?\d+)?|[-+]?\d[\d_]*\.[\d_]*(?:[eE][-+]?\d+)?
                     |[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)
                     |[-+]?0x[0-9a-fA-F_]+|[-+]?0o?[0-7_]+|[-+]?0b[01_]+|[-+]?\d[\d_]*(?::[0-5]?\d)+(?:\.\d*)?
                     |\d{4}-\d\d?-\d\d?(?:(?:[Tt]|[ \t]+)\d\d?:\d\d:\d\d(?:\.\d*)?(?:[ \t]*(?:Z|[-+]\d\d?(?::\d\d)?))?)?)$''', re.X)
ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', '"': '"', '\\': '\\', '/': '/', ' ': ' ', 'e': '\x1b',
           'a': '\a', 'b': '\b', 'f': '\f', 'v': '\v', 'N': '\x85', '_': '\xa0'}


# ------------------------------------------------------------------------ load
def load(text, positions=False):
    """text -> the value (a dict, a list, a str or None); with positions=True also
    {path tuple: line} for every key and item. Raises YamlError with the line."""
    r = _Reader(text)
    value = r.document()
    return (value, r.pos) if positions else value


class _Reader:
    def __init__(self, text):
        if text.startswith('\ufeff'):
            text = text[1:]
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        self.lines = text[:-1].split('\n') if text.endswith('\n') else text.split('\n')
        self.pos = {}

    # -- lines
    def significant(self, i):
        """the index of the first line from i that holds something, or len(lines)"""
        while i < len(self.lines):
            s = self.lines[i].strip()
            if s and not s.startswith('#'):
                return i
            i += 1
        return i

    def indent(self, i):
        line = self.lines[i]
        n = len(line) - len(line.lstrip(' '))
        if line[n:n + 1] == '\t':
            raise YamlError(i + 1, 'a tab in the indent: indent with spaces')
        return n

    def document(self):
        i = self.significant(0)
        if i < len(self.lines) and self.lines[i].rstrip() == '---':
            i = self.significant(i + 1)
        for j in range(i, len(self.lines)):
            s = self.lines[j].rstrip()
            if s in ('---', '...') or s.startswith('--- ') or s.startswith('%'):
                raise YamlError(j + 1, 'more than one document, or a directive: one entity a file')
        if i >= len(self.lines):
            return None
        value, i = self.block(i, self.indent(i), ())
        i = self.significant(i)
        if i < len(self.lines):
            raise YamlError(i + 1, 'this line is indented less than the start of the document, or follows a value that ended')
        return value

    def block(self, i, indent, path):
        line = self.lines[i][indent:]
        if line == '-' or line.startswith('- '):
            return self.sequence(i, indent, path)
        if KEY.match(_strip_comment(line)):
            return self.mapping(i, indent, path)
        value = self.inline(line, i + 1)
        nxt = self.significant(i + 1)
        if nxt < len(self.lines) and self.indent(nxt) >= indent and not isinstance(value, (dict, list)):
            raise YamlError(nxt + 1, 'a plain value runs on to the next line: quote it, or use | or >')
        return value, i + 1

    def mapping(self, i, indent, path):
        out = {}
        while i < len(self.lines):
            i = self.significant(i)
            if i >= len(self.lines):
                break
            ind = self.indent(i)
            if ind < indent:
                break
            if ind > indent:
                raise YamlError(i + 1, 'indented more than the keys above it')
            line = self.lines[i][indent:]
            if line == '-' or line.startswith('- '):
                break
            if line.startswith('? '):
                raise YamlError(i + 1, 'a complex key (?): keys are plain or quoted text')
            m = KEY.match(line)
            if not m:
                raise YamlError(i + 1, 'expected "key: value"')
            key = _key(m.group('key'), i + 1)
            if key in out:
                raise YamlError(i + 1, f'the key "{key}" twice')
            here = path + (key,)
            self.pos[here] = i + 1
            rest = m.group('rest')
            bare = _strip_comment(rest).strip()
            if bare[:1] in ('|', '>'):
                out[key], i = self.scalar_block(i, indent, bare)
            elif bare == '':
                nxt = self.significant(i + 1)
                if nxt < len(self.lines) and self.indent(nxt) > indent:
                    out[key], i = self.block(nxt, self.indent(nxt), here)
                elif nxt < len(self.lines) and self.indent(nxt) == indent and (
                        self.lines[nxt][indent:] == '-' or self.lines[nxt][indent:].startswith('- ')):
                    out[key], i = self.sequence(nxt, indent, here)
                else:
                    out[key], i = None, i + 1
            else:
                out[key] = self.inline(rest, i + 1)
                nxt = self.significant(i + 1)
                if nxt < len(self.lines) and self.indent(nxt) > indent:
                    raise YamlError(nxt + 1, f'"{key}" has a value on its line and more below it: a plain value '
                                             'runs on to the next line, quote it or use | or >')
                i += 1
        return out, i

    def sequence(self, i, indent, path):
        out = []
        while i < len(self.lines):
            i = self.significant(i)
            if i >= len(self.lines):
                break
            ind = self.indent(i)
            if ind < indent:
                break
            if ind > indent:
                raise YamlError(i + 1, 'indented more than the items above it')
            line = self.lines[i][indent:]
            if not (line == '-' or line.startswith('- ')):
                break
            here = path + (len(out),)
            self.pos[here] = i + 1
            content = line[1:]
            gap = len(content) - len(content.lstrip(' '))
            content = content.lstrip(' ')
            bare = _strip_comment(content).strip()
            if bare == '':
                nxt = self.significant(i + 1)
                if nxt < len(self.lines) and self.indent(nxt) > indent:
                    value, i = self.block(nxt, self.indent(nxt), here)
                else:
                    value, i = None, i + 1
            elif bare[:1] in ('|', '>'):
                value, i = self.scalar_block(i, indent, bare)
            elif content == '-' or content.startswith('- ') or (KEY.match(bare) and not bare[:1] in ('[', '{', '"', "'")):
                col = indent + 1 + gap
                self.lines[i] = ' ' * col + content          # the item's content as a line of its own
                value, i = self.block(i, col, here)
            elif bare[:1] in ('"', "'") and KEY.match(bare):
                col = indent + 1 + gap
                self.lines[i] = ' ' * col + content
                value, i = self.block(i, col, here)
            else:
                value = self.inline(content, i + 1)
                nxt = self.significant(i + 1)
                if nxt < len(self.lines) and self.indent(nxt) > indent:
                    raise YamlError(nxt + 1, 'a plain value runs on to the next line: quote it, or use | or >')
                i += 1
            out.append(value)
        return out, i

    def scalar_block(self, i, parent, header):
        m = re.fullmatch(r'([|>])([-+]?)([1-9]?)([-+]?)', header)
        if not m or (m.group(2) and m.group(4)):
            raise YamlError(i + 1, f'"{header}" is no block header: use |, |-, |+, > , >- or >+')
        style, chomp, width = m.group(1), m.group(2) or m.group(4), m.group(3)
        body, j = [], i + 1
        while j < len(self.lines):
            line = self.lines[j]
            if line.strip(' ') == '':          # only spaces: a non-breaking space is text
                body.append(line)
                j += 1
                continue
            if self.indent(j) <= parent:
                break
            body.append(line)
            j += 1
        content = [b for b in body if b.strip(' ')]
        if width:
            ci = parent + int(width)
        else:
            ci = min((len(b) - len(b.lstrip(' ')) for b in content), default=parent + 2)
        lines = []
        for b in body:
            if b.strip(' ') and len(b) - len(b.lstrip(' ')) < ci:
                raise YamlError(i + 1 + len(lines) + 1, 'a line of the block is indented less than its first line')
            lines.append(b[ci:] if b.strip(' ') or len(b) > ci else '')     # spaces beyond the indent are text
        trailing = 0
        while lines and lines[-1] == '':
            lines.pop()
            trailing += 1
        if style == '|':
            text = '\n'.join(lines)
        else:
            text, prev_more = '', False
            for k, ln in enumerate(lines):
                more = ln.startswith((' ', '\t'))
                if k == 0:
                    text = ln
                elif ln == '':
                    text += '\n'
                elif lines[k - 1] == '' or more or prev_more:
                    text += ('' if lines[k - 1] == '' else '\n') + ln
                else:
                    text += ' ' + ln
                prev_more = more
        if not lines:
            text = ''
        if chomp == '-':
            pass
        elif chomp == '+':
            text += '\n' * (trailing + (1 if lines else 0))
        elif lines:
            text += '\n'
        # the lines this block took, without the blank lines that follow it
        end = j
        while end > i + 1 and self.lines[end - 1].strip(' ') == '':
            end -= 1
        return text, end

    # -- values on one line
    def inline(self, text, line):
        s = text.strip()
        if s[:1] in ('[', '{'):
            value, rest = _Flow(s, line).value()
            rest = rest.strip()
            if rest and not rest.startswith('#'):
                raise YamlError(line, f'"{rest}" after the closing bracket')
            return value
        if s[:1] in ('"', "'"):
            value, end = _quoted(s, line)
            rest = s[end:].strip()
            if rest and not rest.startswith('#'):
                raise YamlError(line, f'"{rest}" after the closing quote')
            return value
        s = _strip_comment(s).strip()
        _plain_ok(s, line)
        return s


def _strip_comment(text):
    """the text before a comment; a # starts one at the start or after a space, outside quotes"""
    q, skip = None, False
    for k, ch in enumerate(text):
        if skip:
            skip = False
            continue
        if q:
            if q == '"' and ch == '\\':
                skip = True
            elif ch == q:
                q = None
            continue
        if ch in ('"', "'") and (k == 0 or text[k - 1] in ' [{,:'):
            q = ch
        elif ch == '#' and (k == 0 or text[k - 1] in ' \t'):
            return text[:k].rstrip()
    return text


def _plain_ok(s, line, flow=False):
    if not s:
        return
    first = s[0]
    if first == '&':
        raise YamlError(line, 'an anchor (&): write the value out')
    if first == '*':
        raise YamlError(line, 'an alias (*): write the value out')
    if first == '!':
        raise YamlError(line, 'a tag (!): every value is text, the schema types it')
    if first in '@`%':
        raise YamlError(line, f'a value that starts with {first}: quote it')
    if first in '|>' and flow:
        raise YamlError(line, f'a value that starts with {first}: quote it')
    if s == '-' or s.startswith('- '):
        raise YamlError(line, 'a list item where a value belongs: put it on its own line, or quote it')
    if s.startswith('? '):
        raise YamlError(line, 'a complex key (?): keys are plain or quoted text')
    if ': ' in s or s.endswith(':'):
        raise YamlError(line, 'a value with ": " in it, or ending in ":": quote it')
    if flow and any(c in s for c in ',[]{}'):
        raise YamlError(line, 'a value inside [ ] or { } with , [ ] { } in it: quote it')


def _key(raw, line):
    raw = raw.strip()
    if raw[:1] in ('"', "'"):
        value, end = _quoted(raw, line)
        if raw[end:].strip():
            raise YamlError(line, 'text after a quoted key')
        return value
    if raw[:1] in '&*!':
        raise YamlError(line, 'an anchor, alias or tag on a key')
    return raw


def _quoted(s, line):
    """'…' or "…" at the start of s -> (the text, the index after the closing quote)"""
    q = s[0]
    out, k = [], 1
    while k < len(s):
        ch = s[k]
        if q == "'":
            if ch == "'":
                if s[k + 1:k + 2] == "'":
                    out.append("'")
                    k += 2
                    continue
                return ''.join(out), k + 1
            out.append(ch)
            k += 1
            continue
        if ch == '"':
            return ''.join(out), k + 1
        if ch == '\\':
            nxt = s[k + 1:k + 2]
            if nxt in ESCAPES:
                out.append(ESCAPES[nxt])
                k += 2
                continue
            width = {'x': 2, 'u': 4, 'U': 8}.get(nxt)
            if width and re.fullmatch(r'[0-9a-fA-F]{%d}' % width, s[k + 2:k + 2 + width]):
                out.append(chr(int(s[k + 2:k + 2 + width], 16)))
                k += 2 + width
                continue
            raise YamlError(line, f'"\\{nxt}" is no escape')
        out.append(ch)
        k += 1
    raise YamlError(line, 'a quote that is not closed on its line')


class _Flow:
    """[a, b] and {a: b}, nested, on one line"""

    def __init__(self, s, line):
        self.s, self.k, self.line = s, 0, line

    def ws(self):
        while self.k < len(self.s) and self.s[self.k] in ' \t':
            self.k += 1

    def value(self):
        v = self.item()
        return v, self.s[self.k:]

    def item(self):
        self.ws()
        ch = self.s[self.k:self.k + 1]
        if ch == '[':
            return self.seq()
        if ch == '{':
            return self.map()
        if ch in ('"', "'"):
            v, n = _quoted(self.s[self.k:], self.line)
            self.k += n
            return v
        start = self.k
        while self.k < len(self.s) and self.s[self.k] not in ',]}':
            if self.s[self.k] == ':' and self.s[self.k + 1:self.k + 2] in (' ', ',', ']', '}', ''):
                break
            if self.s[self.k] == '#' and self.s[self.k - 1:self.k] in (' ', '\t'):
                raise YamlError(self.line, 'a comment inside [ ] or { }: close the brackets first')
            self.k += 1
        text = self.s[start:self.k].strip()
        _plain_ok(text, self.line, flow=True)
        return text

    def seq(self):
        self.k += 1
        out = []
        while True:
            self.ws()
            if self.s[self.k:self.k + 1] == ']':
                self.k += 1
                return out
            if self.k >= len(self.s):
                raise YamlError(self.line, 'a [ not closed on its line')
            item = self.item()
            self.ws()
            if self.s[self.k:self.k + 1] == ':':
                raise YamlError(self.line, 'a key: value inside [ ]: use { } for a mapping')
            out.append(item)
            self.ws()
            ch = self.s[self.k:self.k + 1]
            if ch == ',':
                self.k += 1
            elif ch != ']':
                raise YamlError(self.line, 'expected , or ] in a list')

    def map(self):
        self.k += 1
        out = {}
        while True:
            self.ws()
            if self.s[self.k:self.k + 1] == '}':
                self.k += 1
                return out
            if self.k >= len(self.s):
                raise YamlError(self.line, 'a { not closed on its line')
            key = self.item()
            if not isinstance(key, str) or key == '':
                raise YamlError(self.line, 'a key inside { } is text')
            self.ws()
            if self.s[self.k:self.k + 1] != ':':
                raise YamlError(self.line, f'"{key}" inside {{ }} has no ": value"')
            self.k += 1
            self.ws()
            value = None if self.s[self.k:self.k + 1] in (',', '}') else self.item()
            if key in out:
                raise YamlError(self.line, f'the key "{key}" twice')
            out[key] = value
            self.ws()
            ch = self.s[self.k:self.k + 1]
            if ch == ',':
                self.k += 1
            elif ch != '}':
                raise YamlError(self.line, 'expected , or } in a mapping')


# ------------------------------------------------------------------------ dump
def dump(value, width=100):
    """a dict (or any value) -> YAML text that load reads back as the same value, typed
    values (numbers, booleans) as their text"""
    if isinstance(value, dict):
        lines = _map_lines(value, 0, width)
    elif isinstance(value, list):
        lines = _seq_lines(value, 0, width)
    else:
        lines = [_scalar(value)]
    return '\n'.join(lines) + '\n'


def _text(v):
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if isinstance(v, float) and v.is_integer():
        return str(int(v)) if abs(v) < 1e15 else repr(v)
    return str(v)


def _safe(s, flow=False):
    if s == '' or s != s.strip() or SPECIAL.match(s):
        return False
    if s[0] in '-?:,[]{}#&*!|>\'"%@`':
        return False
    if ': ' in s or ' #' in s or s.endswith(':') or '\t' in s:
        return False
    if any(_odd(c) for c in s):
        return False
    if flow and any(c in s for c in ',[]{}?:#'):
        return False
    return True


def _odd(c):
    return ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in '\u2028\u2029\ufeff'


def _quote(s):
    """in double quotes: every character a YAML reader takes as it is, the rest escaped"""
    q = json.dumps(s, ensure_ascii=False)
    return re.sub('[\x7f-\x9f\u2028\u2029\ufeff]', lambda m: '\\u%04x' % ord(m.group()), q)


def _scalar(v, flow=False):
    if v is None:
        return ''
    if isinstance(v, (bool, int, float)):
        return _text(v)
    s = str(v)
    if _safe(s, flow):
        return s
    return _quote(s)


def _key_text(k):
    k = str(k)
    return k if _safe(k) and '#' not in k else _quote(k)


def _blockable(s):
    """text a | block gives back as it is: a first line with something on it, no odd characters"""
    body = s.rstrip('\n')
    return bool(body) and not body.startswith('\n') and not any(_odd(c) and c != '\n' for c in s)


def _short(items, width):
    if not all(v is None or isinstance(v, (str, int, float, bool)) for v in items):
        return None
    if any(isinstance(v, str) and '\n' in v for v in items):
        return None
    text = '[' + ', '.join(_scalar(v, flow=True) if v is not None else '""' for v in items) + ']'
    return text if len(text) <= width else None


def _block_text(s, indent):
    pad = ' ' * indent
    body = s.rstrip('\n')
    trailing = len(s) - len(body)
    head = '|' + ('-' if trailing == 0 else '' if trailing == 1 else '+')
    if body[:1] == ' ':
        head = head[0] + '2' + head[1:]
    lines = [head] + [(pad + ln if ln else '') for ln in body.split('\n')]
    if trailing > 1:
        lines += [''] * (trailing - 1)
    return lines


def _value_lines(key_text, v, indent, width):
    """the lines of `key_text v` at indent; key_text ends with ':' or is '-'"""
    pad = ' ' * indent
    if isinstance(v, dict):
        if not v:
            return [f'{pad}{key_text} {{}}']
        return [f'{pad}{key_text}'] + _map_lines(v, indent + 2, width)
    if isinstance(v, list):
        if not v:
            return [f'{pad}{key_text} []']
        short = _short(v, width - indent - len(key_text) - 1)
        if short:
            return [f'{pad}{key_text} {short}']
        return [f'{pad}{key_text}'] + _seq_lines(v, indent + 2, width)
    if isinstance(v, str) and '\n' in v and _blockable(v):
        lines = _block_text(v, indent + 2)
        return [f'{pad}{key_text} {lines[0]}'] + lines[1:]
    s = _scalar(v)
    return [f'{pad}{key_text}' + (f' {s}' if s else '')]


def _map_lines(d, indent, width):
    out = []
    for k, v in d.items():
        out += _value_lines(_key_text(k) + ':', v, indent, width)
    return out


def _seq_lines(items, indent, width):
    out = []
    pad = ' ' * indent
    for v in items:
        if isinstance(v, dict) and v:
            inner = _map_lines(v, indent + 2, width)
            out.append(pad + '- ' + inner[0][indent + 2:])
            out += inner[1:]
        elif isinstance(v, list) and v and not _short(v, width - indent - 2):
            inner = _seq_lines(v, indent + 2, width)
            out.append(pad + '- ' + inner[0][indent + 2:])
            out += inner[1:]
        else:
            out += _value_lines('-', v, indent, width)
    return out
