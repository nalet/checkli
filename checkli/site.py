"""checkli site OUT: the register as one static page, in the nalet design system's look.
Every value on it is read from the repository and escaped; nothing on it is typed."""
import datetime
import html
import json
import os

from .core import next_changes, run_checks, split
from .render import counts

COLOUR = {'proposed': '#AEB8C2', 'approved': '#58A6FF', 'built': '#2EA043', 'verified': '#E6E6E6',
          'withdrawn': '#F85149', 'partial': '#F2B233', 'no': '#7B8597'}

CSS = """
:root{color-scheme:dark;--bg:#0B0F19;--bg2:#0D1117;--sf:#11161F;--bd:#1F2633;--bd2:#2A3142;--ink:#E6E6E6;--ink2:#C9D1D9;--mut:#AEB8C2;--dim:#7B8597;--blue:#58A6FF;--green:#2EA043;--amber:#F2B233;--red:#F85149;--mono:'JetBrains Mono',ui-monospace,monospace;--ui:Inter,system-ui,sans-serif}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--ui);overflow-x:clip}
.band{padding:clamp(24px,4vw,48px) max(5vw,16px)}
.wrap{max-width:1180px;margin:0 auto}
h1,h2,h3{font-family:var(--mono);margin:0 0 12px;text-wrap:balance}
h1{font-size:clamp(30px,5vw,46px);line-height:1.05;letter-spacing:-.02em;font-weight:800}
h1 b{color:var(--blue)}
h2{font-size:21px;font-weight:600;margin-top:8px}
h3{font-size:15px;font-weight:600;margin:20px 0 8px;color:var(--ink2)}
p{max-width:72ch;color:var(--ink2);margin:0 0 12px}
a{color:var(--blue)}
code{font-family:var(--mono);font-size:.86em;overflow-wrap:anywhere}
.top{border-bottom:1px solid var(--bd)}
.meta{font-size:13px;color:var(--dim)}
.bar{display:flex;height:14px;border:1px solid var(--bd2);margin:18px 0 8px;background:var(--bg2)}
.bar span{display:block;height:100%}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font:500 13px var(--mono);color:var(--mut)}
.legend i{display:inline-block;width:10px;height:10px;margin-right:6px;vertical-align:-1px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(9.5em,1fr));gap:1px;background:var(--bd);border:1px solid var(--bd);margin-top:18px}
.fg{background:var(--bg2);padding:12px 14px}
.fg b{display:block;font:700 clamp(24px,3vw,30px)/1.1 var(--mono);white-space:nowrap}
.fg span{font-size:13px;color:var(--mut)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th{font:600 12px var(--mono);color:var(--mut);text-align:left;padding:8px 10px;border-bottom:1px solid var(--bd2)}
td{padding:8px 10px;border-bottom:1px solid var(--bd);vertical-align:top;color:var(--ink2)}
td.id{font-family:var(--mono);white-space:nowrap;color:var(--ink)}
.st{font:600 12px var(--mono);white-space:nowrap}
.alt{background:var(--bg2);border-block:1px solid var(--bd)}
.ok{color:var(--green)}.bad{color:var(--red)}
.caps{table-layout:fixed}.caps th:nth-child(2),.caps td:nth-child(2){width:6.5em}.caps th:nth-child(3),.caps td:nth-child(3){width:34%}
.probs{font:500 13px/1.6 var(--mono);background:#06090F;border:1px solid var(--bd2);padding:12px 14px;overflow-x:auto;white-space:pre}
nav{display:flex;gap:6px;overflow-x:auto;padding:10px max(5vw,16px);border-bottom:1px solid var(--bd);background:var(--bg2)}
nav a{flex:none;font:500 13px var(--mono);color:var(--mut);text-decoration:none;padding:7px 10px;border:1px solid var(--bd2)}
nav a:hover,nav a:focus-visible{color:var(--ink);border-color:var(--blue);outline:none}
@media(max-width:600px){table{font-size:13px}td,th{padding:6px 5px}}
"""


def e(v):
    return html.escape(str(v if v is not None else ''), quote=True)


def chip(status):
    return f'<span class="st" style="color:{COLOUR.get(status, "#AEB8C2")}">{e(status)}</span>'


def github_url(p):
    return p.config.get('project', {}).get('repository', '')


def file_link(p, file, line=0):
    base = github_url(p)
    if not base:
        return e(file)
    return f'<a href="{e(base)}/blob/main/{e(file)}{"#L" + str(line) if line else ""}">{e(file)}</a>'


def build(p, out, as_json=False):
    problems, held = run_checks(p)
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    os.makedirs(out, exist_ok=True)
    if as_json:
        data = {'ran': now, 'changes': [c.as_dict() for c in p.changes.values()],
                'records': [{k: v for k, v in r.items() if k != '_line'} for r in p.records],
                'tables': {n: [{k: v for k, v in r.items() if k != '_line'} for r in rows] for n, rows in p.tables.items()},
                'problems': [x.as_dict() for x in problems], 'waived': [x.as_dict() for x in held]}
        with open(os.path.join(out, 'checkli.json'), 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
    name = p.config.get('project', {}).get('name', 'checkli')
    n = counts(p)
    total = sum(n.values()) or 1
    live = [c for c in p.changes.values() if c.status != 'withdrawn']
    built = [c for c in live if c.status in ('built', 'verified')]
    of = p.package_of()
    approved_on = {}
    for r in p.records:
        if r.get('status') in ('approved', 'reopened'):
            approved_on[r.get('change')] = r
    parts = []
    parts.append(f"""<header class="band top"><div class="wrap">
<h1><b>&gt;</b> {e(name)}</h1>
<p>{e(p.config.get('project', {}).get('about', ''))}</p>
<p class="meta">The register as the repository holds it, read by <code>checkli site</code> on {e(now)}. Source: {file_link(p, 'checkli.toml')}.</p>
<div class="bar" role="img" aria-label="changes by status">{''.join(f'<span style="width:{100 * n.get(s, 0) / total:.2f}%;background:{COLOUR.get(s)}"></span>' for s in p.statuses if n.get(s))}</div>
<div class="legend">{''.join(f'<span><i style="background:{COLOUR.get(s)}"></i>{e(s)} {n.get(s, 0)}</span>' for s in p.statuses)}</div>
<div class="figs">
<div class="fg"><b>{len(built)} of {len(live)}</b><span>changes built or verified</span></div>
<div class="fg"><b>{len(next_changes(p))}</b><span>approved changes that may be built now</span></div>
<div class="fg"><b>{sum(1 for r in p.records if r.get('status') in ('approved', 'reopened'))}</b><span>approvals on record, each with the target it approved</span></div>
<div class="fg"><b class="{'ok' if not problems else 'bad'}">{len(problems)}</b><span>problems <code>checkli check</code> finds{f', {len(held)} held by a waiver' if held else ''}</span></div>
</div></div></header>
<nav aria-label="sections"><a href="#capabilities">capabilities</a><a href="#next">next</a><a href="#packages">packages</a><a href="#changes">changes</a><a href="#records">records</a><a href="#problems">problems</a></nav>""")
    caps = p.tables.get('capabilities')
    if caps is not None:
        areas = {r.get('key'): r for r in p.tables.get('areas', [])}
        parts.append('<section class="band" id="capabilities"><div class="wrap"><h2>What it can do, by area</h2>')
        order = []
        for r in caps:
            if r.get('area') not in order:
                order.append(r.get('area'))
        for a in order:
            ar = areas.get(a, {})
            parts.append(f'<h3>{e(ar.get("name") or a)} <span class="meta">· {e(ar.get("depth", ""))}</span></h3>')
            parts.append('<div class="scroll"><table class="caps"><thead><tr><th>Capability</th><th>Status</th><th>Changes</th></tr></thead><tbody>')
            for r in caps:
                if r.get('area') != a:
                    continue
                chs = ' '.join(f'<span class="st" style="color:{COLOUR.get(p.changes[c].status, "#AEB8C2")}">{e(c)}</span>'
                               if c in p.changes else f'<span class="st bad">{e(c)}</span>' for c in split(r.get('changes')))
                scope = next((s for s in p.tables.get('scope', []) if s.get('key') == r.get('key')), None)
                if scope:
                    chs += f' <span class="meta">{e(scope.get("scope"))}: {e(scope.get("why"))}</span>'
                parts.append(f'<tr><td>{e(r.get("capability"))}</td><td>{chip(r.get("status"))}</td><td>{chs}</td></tr>')
            parts.append('</tbody></table></div>')
        parts.append('</div></section>')
    nx = next_changes(p)
    parts.append('<section class="band alt" id="next"><div class="wrap"><h2>What may be built now</h2>'
                 '<p>The approved changes of the first work packages whose earlier packages are built, in order: <code>checkli next</code>.</p>')
    if nx:
        parts.append('<div class="scroll"><table><thead><tr><th>No.</th><th>Change</th><th>Package</th></tr></thead><tbody>')
        parts += [f'<tr><td class="id">{e(c.id)}</td><td>{e(c.title)}</td><td>{e(k)}</td></tr>' for k, c in nx]
        parts.append('</tbody></table></div>')
    else:
        parts.append('<p class="meta">None.</p>')
    parts.append('</div></section>')
    parts.append('<section class="band" id="packages"><div class="wrap"><h2>Work packages</h2>'
                 '<div class="scroll"><table><thead><tr><th>Package</th><th>Needs</th><th>Built</th><th>What it is for</th></tr></thead><tbody>')
    for pk in p.packages or []:
        mine = [c for c, k in of.items() if k == pk['key'] and c in p.changes and p.changes[c].status != 'withdrawn']
        b = sum(1 for c in mine if p.changes[c].status in ('built', 'verified'))
        parts.append(f'<tr><td>{e(pk.get("package"))}</td><td>{e(", ".join(split(pk.get("needs"))) or "—")}</td>'
                     f'<td class="st">{b} of {len(mine)}</td><td>{e(pk.get("note"))}</td></tr>')
    parts.append('</tbody></table></div></div></section>')
    parts.append('<section class="band alt" id="changes"><div class="wrap"><h2>Every change</h2>'
                 '<div class="scroll"><table><thead><tr><th>No.</th><th>Change</th><th>Status</th><th>Approved</th><th>Where it stands</th></tr></thead><tbody>')
    for c in sorted(p.changes.values(), key=lambda c: p.number_key(c.id)):
        r = approved_on.get(c.id)
        ok = r and r.get('target') == c.fingerprint
        ap = f'{e(r.get("date"))} · {e(r.get("by"))}{"" if ok else " · <span class=bad>for an older text</span>"}' if r else '—'
        parts.append(f'<tr><td class="id">{e(c.id)}</td><td>{e(c.title)}</td><td>{chip(c.status)}</td><td class="meta">{ap}</td>'
                     f'<td class="meta">{file_link(p, c.file, c.line)}</td></tr>')
    parts.append('</tbody></table></div></div></section>')
    parts.append('<section class="band" id="records"><div class="wrap"><h2>Records</h2>'
                 '<p>Who decided, when and where: one row a decision. An approval keeps a fingerprint of the target it approved.</p>'
                 '<div class="scroll"><table><thead><tr><th>Change</th><th>Status</th><th>Date</th><th>By</th><th>Ref</th><th>Target</th></tr></thead><tbody>')
    for r in p.records:
        parts.append(f'<tr><td class="id">{e(r.get("change"))}</td><td>{chip(r.get("status"))}</td><td class="meta">{e(r.get("date"))}</td>'
                     f'<td>{e(r.get("by"))}</td><td class="meta">{e(r.get("ref"))}</td><td class="id meta">{e(r.get("target"))}</td></tr>')
    parts.append('</tbody></table></div></div></section>')
    parts.append('<section class="band alt" id="problems"><div class="wrap"><h2>Problems</h2>')
    if problems:
        parts.append('<div class="probs">' + e('\n'.join(x.text() for x in problems)) + '</div>')
    else:
        parts.append('<p class="ok">None: <code>checkli check</code> passes.</p>')
    parts.append('</div></section>')
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;family=JetBrains+Mono:wght@500;600;700;800&amp;display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
{''.join(parts)}
<footer class="band meta" style="border-top:1px solid var(--bd)"><div class="wrap">Written by <code>checkli site</code>. {f'<a href="{e(github_url(p))}">Source</a>.' if github_url(p) else ''}</div></footer>
</body></html>
"""
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    return problems
