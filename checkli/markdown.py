"""A small Markdown renderer for the site: headings with GitHub's anchors, paragraphs,
lists, tables, fenced code (```mermaid becomes a diagram), quotes, rules, and inline
code, emphasis and links. HTML in the source is shown as text, never run; comments
(the generated blocks' markers) are dropped."""
import html
import re

from .core import slug, strip_inline


def inline(text, link):
    """one line of inline Markdown -> HTML; link(href) rewrites a relative link"""
    out, pos = [], 0
    for m in re.finditer(r'`([^`]+)`', text):
        out.append(_span(text[pos:m.start()], link))
        out.append(f'<code>{html.escape(m.group(1))}</code>')
        pos = m.end()
    out.append(_span(text[pos:], link))
    return ''.join(out)


def _span(text, link):
    text = html.escape(text, quote=False)
    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)',
                  lambda m: f'<a href="{html.escape(link(html.unescape(m.group(2))), quote=True)}">{m.group(1)}</a>', text)
    text = re.sub(r'(?<![\w">])(https?://[^\s<)]+)', r'<a href="\1">\1</a>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![\w*])\*([^*\s][^*]*)\*(?!\w)', r'<em>\1</em>', text)
    return text


def cells(line):
    parts = re.split(r'(?<!\\)\|', line.strip())
    return [c.strip().replace('\\|', '|') for c in parts[1:-1]]


def render(text, link=lambda h: h):
    """-> (html, has_mermaid, [(level, text, anchor)])"""
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    lines = text.split('\n')
    out, toc, seen, i, mermaid = [], [], {}, 0, False
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        fence = re.match(r'^\s*(```|~~~)\s*([\w-]*)', line)
        if fence:
            lang, body = fence.group(2), []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence.group(1)):
                body.append(lines[i])
                i += 1
            i += 1
            code = html.escape('\n'.join(body))
            if lang == 'mermaid':
                mermaid = True
                out.append(f'<pre class="mermaid">{code}</pre>')
            else:
                out.append(f'<pre><code>{code}</code></pre>')
            continue
        h = re.match(r'^(#{1,6})\s+(.*?)\s*#*\s*$', line)
        if h:
            level, words = len(h.group(1)), h.group(2)
            base = slug(strip_inline(words))
            n = seen.get(base, 0)
            seen[base] = n + 1
            anchor = base if n == 0 else f'{base}-{n}'
            toc.append((level, strip_inline(words), anchor))
            out.append(f'<h{level} id="{html.escape(anchor)}">{inline(words, link)}</h{level}>')
            i += 1
            continue
        if re.match(r'^\s*(-{3,}|\*{3,})\s*$', line):
            out.append('<hr>')
            i += 1
            continue
        if line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:|-]+\|?\s*$', lines[i + 1]):
            head = cells(line)
            i += 2
            body = []
            while i < len(lines) and lines[i].startswith('|'):
                body.append(cells(lines[i]))
                i += 1
            out.append('<div class="scroll"><table><thead><tr>' + ''.join(f'<th>{inline(c, link)}</th>' for c in head)
                       + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c, link)}</td>' for c in r) + '</tr>'
                                                          for r in body) + '</tbody></table></div>')
            continue
        if line.startswith('>'):
            quote = []
            while i < len(lines) and lines[i].startswith('>'):
                quote.append(lines[i][1:].strip())
                i += 1
            out.append(f'<blockquote><p>{inline(" ".join(quote), link)}</p></blockquote>')
            continue
        item = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', line)
        if item:
            tag = 'ol' if item.group(2)[0].isdigit() else 'ul'
            items = []
            while i < len(lines):
                m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', lines[i])
                if m:
                    items.append(m.group(3))
                elif lines[i].startswith(('  ', '\t')) and lines[i].strip() and items:
                    items[-1] += ' ' + lines[i].strip()
                else:
                    break
                i += 1
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(t, link)}</li>' for t in items) + f'</{tag}>')
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,6}\s|\||>|\s*```|\s*~~~|\s*([-*]|\d+\.)\s)', lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f'<p>{inline(" ".join(para), link)}</p>')
    return '\n'.join(out), mermaid, toc
