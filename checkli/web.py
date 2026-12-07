"""checkli build and checkli serve: the project's model as a website.

`checkli build` writes a static site into dist/ (for GitHub Pages or any web server):
an overview, the goals, the capabilities, the processes, the components and their
contracts, the owners and who is responsible for what, the changes, the records, the
problems, and the specification's pages. `checkli serve` shows the same site on this
machine and builds it again when a file it is made from changes. Every value on a page
is read from the repository and escaped; the diagrams are written from the model."""
import datetime
import glob
import html
import http.server
import json
import os
import re
import shutil
import tempfile
import threading

from . import __version__, markdown, meta
from .core import next_changes, run_checks, split
from .render import counts

COLOUR = {'proposed': '#AEB8C2', 'approved': '#58A6FF', 'built': '#2EA043', 'verified': '#E6E6E6',
          'withdrawn': '#F85149', 'partial': '#F2B233', 'no': '#7B8597', 'active': '#2EA043',
          'deprecated': '#F2B233', 'retired': '#7B8597', 'planned': '#58A6FF', 'external': '#AEB8C2'}
MERMAID = ('<script type="module">import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
           'mermaid.initialize({startOnLoad:true,theme:"dark",securityLevel:"strict"});</script>')
VIEWS = [('index.html', 'Overview'), ('goals.html', 'Goals'), ('capabilities.html', 'Capabilities'),
         ('processes.html', 'Processes'), ('contracts.html', 'Contracts'), ('components.html', 'Components'),
         ('owners.html', 'Owners'), ('changes.html', 'Changes'), ('records.html', 'Records'),
         ('problems.html', 'Problems'), ('pages.html', 'Pages')]

CSS = """:root{color-scheme:dark;--bg:#0B0F19;--bg2:#0D1117;--sf:#11161F;--bd:#1F2633;--bd2:#2A3142;--ink:#E6E6E6;--ink2:#C9D1D9;--mut:#AEB8C2;--dim:#7B8597;--blue:#58A6FF;--green:#2EA043;--amber:#F2B233;--red:#F85149;--mono:'JetBrains Mono',ui-monospace,monospace;--ui:Inter,system-ui,sans-serif}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--ui);overflow-x:clip}
header.top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px;padding:12px max(4vw,16px);border-bottom:1px solid var(--bd);background:var(--bg2)}
.brand{font:800 18px var(--mono);color:var(--ink);text-decoration:none}.brand b{color:var(--blue)}
nav{display:flex;flex-wrap:wrap;gap:4px}
nav a{font:500 13px var(--mono);color:var(--mut);text-decoration:none;padding:6px 9px;border:1px solid transparent}
nav a:hover,nav a:focus-visible{color:var(--ink);border-color:var(--bd2);outline:none}
nav a[aria-current]{color:var(--ink);border-color:var(--blue)}
main{max-width:1180px;margin:0 auto;padding:clamp(20px,4vw,44px) max(4vw,16px)}
h1,h2,h3,h4{font-family:var(--mono);text-wrap:balance;margin:1.4em 0 .5em}
h1{font-size:clamp(28px,4.5vw,42px);line-height:1.08;letter-spacing:-.02em;font-weight:800;margin-top:0}
h2{font-size:21px;font-weight:600}h3{font-size:16px;font-weight:600;color:var(--ink2)}
p,li{max-width:74ch;color:var(--ink2)}
a{color:var(--blue)}
code{font-family:var(--mono);font-size:.86em;overflow-wrap:anywhere;color:var(--ink)}
pre{background:#06090F;border:1px solid var(--bd2);padding:12px 14px;overflow-x:auto;font:500 13px/1.6 var(--mono)}
pre.mermaid{background:var(--bg2);text-align:center}
blockquote{margin:0;border-left:3px solid var(--blue);padding:2px 16px;background:var(--bg2)}
.meta{font-size:13px;color:var(--dim)}
.lede{font-size:18px;color:var(--ink);max-width:70ch}
.bar{display:flex;height:14px;border:1px solid var(--bd2);margin:18px 0 8px;background:var(--bg2)}
.bar span{display:block;height:100%}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font:500 13px var(--mono);color:var(--mut)}
.legend i{display:inline-block;width:10px;height:10px;margin-right:6px;vertical-align:-1px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(9.5em,1fr));gap:1px;background:var(--bd);border:1px solid var(--bd);margin:18px 0}
.fg{background:var(--bg2);padding:12px 14px;text-decoration:none;color:inherit;display:block}
a.fg:hover{background:var(--sf)}
.fg b{display:block;font:700 clamp(24px,3vw,30px)/1.1 var(--mono);white-space:nowrap;color:var(--ink)}
.fg span{font-size:13px;color:var(--mut)}
.scroll{overflow-x:auto;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th{font:600 12px var(--mono);color:var(--mut);text-align:left;padding:8px 10px;border-bottom:1px solid var(--bd2);vertical-align:bottom}
td{padding:8px 10px;border-bottom:1px solid var(--bd);vertical-align:top;color:var(--ink2)}
td.id,.id{font-family:var(--mono);white-space:nowrap;color:var(--ink)}
.st{font:600 12px var(--mono);white-space:nowrap}
.tag{display:inline-block;font:500 12px var(--mono);color:var(--mut);border:1px solid var(--bd2);padding:1px 6px;margin:1px 2px 1px 0;white-space:nowrap}
.raci td.c{text-align:center;font:700 13px var(--mono)}
.raci .A{color:var(--blue)}.raci .R{color:var(--green)}.raci .C{color:var(--amber)}.raci .I{color:var(--mut)}
.tree{list-style:none;padding-left:0}.tree .tree{padding-left:22px;border-left:1px solid var(--bd2);margin-left:6px}
.tree li{margin:8px 0;max-width:none}
.card{background:var(--sf);border:1px solid var(--bd);padding:12px 14px}
.ok{color:var(--green)}.bad{color:var(--red)}
.cols{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:32px}
.toc{position:sticky;top:16px;align-self:start;font-size:13px}.toc a{display:block;color:var(--mut);text-decoration:none;padding:3px 0}
.toc a:hover{color:var(--ink)}.toc .l3{padding-left:12px}
@media(max-width:860px){.cols{grid-template-columns:minmax(0,1fr)}.toc{display:none}}
@media(max-width:600px){table{font-size:13px}td,th{padding:6px 5px}}
footer{border-top:1px solid var(--bd);color:var(--dim);font-size:13px;padding:18px max(4vw,16px)}
"""


def e(v):
    return html.escape(str(v if v is not None else ''), quote=True)


def chip(status):
    return f'<span class="st" style="color:{COLOUR.get(status, "#AEB8C2")}">{e(status)}</span>' if status else ''


def mid(prefix, key):
    return prefix + re.sub(r'\W', '_', key or '')


def label(text):
    return '"' + str(text).replace('"', '#quot;').replace('\n', ' ') + '"'


class Site:
    def __init__(self, p):
        self.p = p
        self.problems, self.held = run_checks(p)
        self.ran = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        self.name = p.config.get('project', {}).get('name', 'checkli')
        self.repo = p.config.get('project', {}).get('repository', '')
        self.pages = self.find_pages()

    # -- the specification's pages
    def find_pages(self):
        site = self.p.config.get('site', {})
        pats = site.get('pages') or self.p.config.get('changes', {}).get('files', [])
        files = self.p.files(pats)
        return {self.p.rel(f): self.out_path(self.p.rel(f)) for f in files if f.endswith('.md')}

    @staticmethod
    def out_path(rel):
        rel = re.sub(r'^\.checkli/', '', rel)
        return re.sub(r'\.md$', '.html', rel).replace('/README.html', '/index.html') if rel != 'README.md' else 'readme.html'

    def href(self, rel_from, target):
        """a link written in a page, as a link of the site"""
        if re.match(r'^[a-z][a-z0-9+.-]*:', target) or target.startswith('#'):
            return target
        file, _, anchor = target.partition('#')
        src = os.path.normpath(os.path.join(os.path.dirname(rel_from), file)).replace(os.sep, '/')
        out_from = self.pages.get(rel_from, 'index.html')
        if src in self.pages:
            to = os.path.relpath(self.pages[src], os.path.dirname(out_from) or '.').replace(os.sep, '/')
            return to + ('#' + anchor if anchor else '')
        if self.repo:
            return f'{self.repo}/blob/main/{src}' + ('#' + anchor if anchor else '')
        return target

    def change_href(self, cid, depth=0):
        c = self.p.changes.get(cid)
        if not c or c.file not in self.pages:
            return ''
        return '../' * depth + self.pages[c.file] + (f'#{c.anchor}' if c.anchor else '')

    def change_tags(self, ids, depth=0):
        out = []
        for cid in split(ids):
            c = self.p.changes.get(cid)
            colour = COLOUR.get(c.status, '#AEB8C2') if c else '#F85149'
            h = self.change_href(cid, depth)
            text = f'<span class="st" style="color:{colour}">{e(cid)}</span>'
            out.append(f'<a href="{e(h)}" title="{e(c.title if c else "no such change")}">{text}</a>' if h else text)
        return ' '.join(out)

    # -- the frame
    def frame(self, path, title, body, mermaid=False):
        depth = path.count('/')
        up = '../' * depth
        nav = ''.join(f'<a href="{up}{href}"{" aria-current=page" if href == path else ""}>{e(name)}</a>' for href, name in VIEWS)
        return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
                f'<title>{e(title)} · {e(self.name)}</title>'
                '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
                '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&amp;family=JetBrains+Mono:wght@500;600;700;800&amp;display=swap" rel="stylesheet">'
                f'<link rel="stylesheet" href="{up}style.css"></head><body>'
                f'<header class="top"><a class="brand" href="{up}index.html"><b>&gt;</b> {e(self.name)}</a><nav aria-label="views">{nav}</nav></header>'
                f'<main>{body}</main>'
                f'<footer>Written by <code>checkli build</code> {e(__version__)} on {e(self.ran)} from the repository'
                + (f' · <a href="{e(self.repo)}">source</a>' if self.repo else '') + '</footer>'
                + (MERMAID if mermaid else '') + '</body></html>\n')

    def table(self, head, rows, cls=''):
        return (f'<div class="scroll"><table class="{cls}"><thead><tr>' + ''.join(f'<th>{e(h)}</th>' for h in head)
                + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
                + '</tbody></table></div>')

    def role(self, key):
        r = meta.by_key(self.p, 'roles').get(key)
        return f'<a class="tag" href="owners.html#role-{e(key)}" title="{e(r.get("role") if r else "")}">{e(key)}</a>' if key else ''

    # -- the views
    def overview(self):
        p, n = self.p, counts(self.p)
        total = sum(n.values()) or 1
        live = [c for c in p.changes.values() if c.status != 'withdrawn']
        built = [c for c in live if c.status in ('built', 'verified')]
        figs = [('goals.html', len(meta.rows(p, 'goals')), 'goals'),
                ('capabilities.html', len(meta.rows(p, 'capabilities')), 'capabilities'),
                ('processes.html', len(meta.rows(p, 'processes')), 'processes'),
                ('contracts.html', len(meta.rows(p, 'contracts')), 'contracts'),
                ('owners.html', len(meta.rows(p, 'roles')), 'roles'),
                ('changes.html', f'{len(built)} of {len(live)}', 'changes built'),
                ('problems.html', len(self.problems), 'problems')]
        nx = next_changes(p)
        body = (f'<h1>{e(self.name)}</h1><p class="lede">{e(p.config.get("project", {}).get("about", ""))}</p>'
                '<div class="figs">' + ''.join(f'<a class="fg" href="{h}"><b class="{"bad" if lbl == "problems" and v else ""}">{e(v)}</b><span>{e(lbl)}</span></a>'
                                               for h, v, lbl in figs) + '</div>'
                '<h2>Changes by status</h2>'
                f'<div class="bar" role="img" aria-label="changes by status">'
                + ''.join(f'<span style="width:{100 * n.get(s, 0) / total:.2f}%;background:{COLOUR.get(s)}"></span>' for s in p.statuses if n.get(s))
                + '</div><div class="legend">' + ''.join(f'<span><i style="background:{COLOUR.get(s)}"></i>{e(s)} {n.get(s, 0)}</span>' for s in p.statuses) + '</div>'
                '<h2>What may be built now</h2>'
                + (self.table(['No.', 'Change', 'Package'], [[self.change_tags(c.id), e(c.title), e(k)] for k, c in nx]) if nx else '<p class="meta">Nothing: every approved change waits for a package before it.</p>')
                + '<h2>The goals</h2>' + self.goal_tree(compact=True))
        return self.frame('index.html', 'Overview', body)

    def goal_tree(self, compact=False):
        goals = meta.rows(self.p, 'goals')
        if not goals:
            return '<p class="meta">The model has no goals (.checkli/model/goals.csv).</p>'
        caps = meta.rows(self.p, 'capabilities')

        def node(g):
            kids = [x for x in goals if x.get('parent') == g.get('key')]
            mine = [c for c in caps if c.get('goal') == g.get('key')]
            done = sum(1 for c in mine if c.get('status') == 'built')
            inner = (f'<li id="goal-{e(g.get("key"))}"><div class="card"><strong>{e(g.get("goal"))}</strong> {self.role(g.get("owner"))}'
                     f' <span class="meta">· {done} of {len(mine)} capabilities built</span>')
            if not compact:
                inner += f'<p>{e(g.get("why", ""))}</p>' if g.get('why') else ''
                if mine:
                    inner += '<p>' + ' '.join(f'<a class="tag" href="capabilities.html#capability-{e(c.get("key"))}">{e(c.get("capability"))} · <span style="color:{COLOUR.get(c.get("status"))}">{e(c.get("status"))}</span></a>' for c in mine) + '</p>'
            inner += '</div>'
            if kids:
                inner += '<ul class="tree">' + ''.join(node(k) for k in kids) + '</ul>'
            return inner + '</li>'
        roots = [g for g in goals if not g.get('parent')]
        return '<ul class="tree">' + ''.join(node(g) for g in roots) + '</ul>'

    def goals(self):
        return self.frame('goals.html', 'Goals', '<h1>Goals</h1><p class="lede">Why the project exists: each goal, its owner, '
                          'and the capabilities that serve it.</p>' + self.goal_tree())

    def capabilities(self):
        p = self.p
        areas = meta.by_key(p, 'areas')
        goals = meta.by_key(p, 'goals')
        scope = meta.by_key(p, 'scope')
        caps = meta.rows(p, 'capabilities')
        order = list(dict.fromkeys(c.get('area') for c in caps))
        body = '<h1>Capabilities</h1><p class="lede">What the project can do, by area: built, partly built or not, the goal each serves, its owner, and the changes that build it.</p>'
        for a in order:
            ar = areas.get(a, {})
            body += f'<h2 id="area-{e(a)}">{e(ar.get("name") or a or "Without an area")}</h2>'
            body += f'<p class="meta">depth {e(ar.get("depth", "—"))} · owner {self.role(ar.get("owner"))}</p>' if ar else ''
            rows = []
            for c in caps:
                if c.get('area') != a:
                    continue
                sc = scope.get(c.get('key'))
                why = f' <span class="meta">{e(sc.get("scope"))}: {e(sc.get("why"))}</span>' if sc else ''
                g = goals.get(c.get('goal'), {})
                rows.append([f'<span id="capability-{e(c.get("key"))}">{e(c.get("capability"))}</span>', chip(c.get('status')),
                             f'<a href="goals.html#goal-{e(c.get("goal"))}">{e(g.get("goal", c.get("goal", "")))}</a>' if c.get('goal') else '',
                             self.role(c.get('owner')), self.change_tags(c.get('changes')) + why])
            body += self.table(['Capability', 'Status', 'Goal', 'Owner', 'Changes'], rows)
        return self.frame('capabilities.html', 'Capabilities', body)

    def processes(self):
        p = self.p
        procs = meta.rows(p, 'processes')
        caps = meta.by_key(p, 'capabilities')
        if not procs:
            return self.frame('processes.html', 'Processes', '<h1>Processes</h1><p class="meta">The model has no processes (.checkli/model/processes.csv).</p>')

        def kids(k):
            return sorted([x for x in procs if x.get('parent') == k], key=lambda x: int(x.get('order') or 0))
        body = ('<h1>Processes</h1><p class="lede">How the work is done, level by level: each process, who owns it, '
                'and the capabilities each step needs. The diagrams are written from the model.</p>')
        for top in kids(''):
            lines = ['flowchart LR']
            steps = kids(top.get('key'))
            for s in steps:
                sub = kids(s.get('key'))
                if sub:
                    lines.append(f'  subgraph {mid("s_", s["key"])}[{label(s.get("process"))}]')
                    lines.append('    direction LR')
                    lines += [f'    {mid("n_", x["key"])}[{label(x.get("process"))}]' for x in sub]
                    lines += [f'    {mid("n_", a["key"])} --> {mid("n_", b["key"])}' for a, b in zip(sub, sub[1:])]
                    lines.append('  end')
                else:
                    lines.append(f'  {mid("s_", s["key"])}[{label(s.get("process"))}]')
            lines += [f'  {mid("s_", a["key"])} --> {mid("s_", b["key"])}' for a, b in zip(steps, steps[1:])]
            body += f'<h2 id="process-{e(top.get("key"))}">{e(top.get("process"))}</h2><p class="meta">level 1 · owner {self.role(top.get("owner"))}</p>'
            if steps:
                body += f'<pre class="mermaid">{e(chr(10).join(lines))}</pre>'
            rows = []

            def walk(r, depth):
                need = ' '.join(f'<a class="tag" href="capabilities.html#capability-{e(c)}">{e(caps.get(c, {}).get("capability", c))} · '
                                f'<span style="color:{COLOUR.get(caps.get(c, {}).get("status"), "#F85149")}">{e(caps.get(c, {}).get("status", "?"))}</span></a>'
                                for c in split(r.get('capabilities')))
                rows.append([f'<span id="process-{e(r.get("key"))}" style="padding-left:{depth * 18}px">{e(r.get("process"))}</span>',
                             f'<span class="id">L{e(r.get("level"))}</span>', self.role(r.get('owner')), need])
                for k in kids(r.get('key')):
                    walk(k, depth + 1)
            for s in steps:
                walk(s, 0)
            if rows:
                body += self.table(['Process', 'Level', 'Owner', 'Capabilities it needs'], rows)
        return self.frame('processes.html', 'Processes', body, mermaid=True)

    def contracts(self):
        p = self.p
        comps = meta.by_key(p, 'components')
        cons = meta.rows(p, 'contracts')
        if not cons:
            return self.frame('contracts.html', 'Contracts', '<h1>Contracts</h1><p class="meta">The model has no contracts (.checkli/model/contracts.csv).</p>')
        lines = ['flowchart LR']
        used, edges = set(), {}
        for c in cons:
            for to in split(c.get('consumers')):
                edges.setdefault((c.get('provider'), to), []).append(c.get('contract'))
                used |= {c.get('provider'), to}
        lines += [f'  {mid("c_", a)} -->|{label(", ".join(names))}| {mid("c_", b)}' for (a, b), names in edges.items()]
        lines[1:1] = [f'  {mid("c_", k)}[{label(comps.get(k, {}).get("component", k))}]' for k in sorted(k for k in used if k)]
        rows = [[f'<span id="contract-{e(c.get("key"))}">{e(c.get("contract"))}</span>', f'<span class="tag">{e(c.get("kind"))}</span>',
                 f'<a href="components.html#component-{e(c.get("provider"))}">{e(comps.get(c.get("provider"), {}).get("component", c.get("provider")))}</a>',
                 ', '.join(f'<a href="components.html#component-{e(x)}">{e(comps.get(x, {}).get("component", x))}</a>' for x in split(c.get('consumers'))),
                 e(c.get('version')), chip(c.get('status')), self.role(c.get('owner')),
                 ((f'<a href="{e(self.repo)}/blob/main/{e(c["definition"])}">{e(c["definition"])}</a>' if self.repo else f'<code>{e(c["definition"])}</code>') if c.get('definition') else ''),
                 self.change_tags(c.get('changes'))] for c in cons]
        body = ('<h1>Contracts</h1><p class="lede">What one part promises another: an interface, a format, an event, a service level. '
                'Each has a provider, its consumers, a version, the file that defines it and an owner.</p>'
                f'<pre class="mermaid">{e(chr(10).join(lines))}</pre>'
                + self.table(['Contract', 'Kind', 'Provider', 'Consumers', 'Version', 'Status', 'Owner', 'Defined in', 'Changes'], rows))
        return self.frame('contracts.html', 'Contracts', body, mermaid=True)

    def components(self):
        p = self.p
        cons = meta.rows(p, 'contracts')
        rows = []
        for c in meta.rows(p, 'components'):
            k = c.get('key')
            gives = [x for x in cons if x.get('provider') == k]
            takes = [x for x in cons if k in split(x.get('consumers'))]
            code = c.get('code')
            rows.append([f'<span id="component-{e(k)}">{e(c.get("component"))}</span>', f'<span class="tag">{e(c.get("kind"))}</span>', chip(c.get('status')),
                         self.role(c.get('owner')),
                         (f'<a href="{e(self.repo + "/tree/main/" + code if self.repo else code)}">{e(code)}</a>' if code else ''),
                         ' '.join(f'<a class="tag" href="contracts.html#contract-{e(x.get("key"))}">{e(x.get("contract"))}</a>' for x in gives),
                         ' '.join(f'<a class="tag" href="contracts.html#contract-{e(x.get("key"))}">{e(x.get("contract"))}</a>' for x in takes)])
        body = ('<h1>Components</h1><p class="lede">The parts that do the work, inside the project and outside it, '
                'and the contracts each provides and consumes.</p>'
                + (self.table(['Component', 'Kind', 'Status', 'Owner', 'Code', 'Provides', 'Consumes'], rows) if rows else '<p class="meta">The model has no components.</p>'))
        return self.frame('components.html', 'Components', body)

    def owners(self):
        p = self.p
        roles = meta.rows(p, 'roles')
        matrix = meta.raci(p)
        keys = [r.get('key') for r in roles]
        owned = {k: sum(1 for _, _, _, cells in matrix if cells.get(k) == 'A') for k in keys}
        page = {'goal': 'goals', 'area': 'capabilities', 'capability': 'capabilities', 'process': 'processes',
                'component': 'components', 'contract': 'contracts'}
        rrows = [[f'<span id="role-{e(r.get("key"))}" class="id">{e(r.get("key"))}</span>', e(r.get('role')), e(r.get('description', '')),
                  f'{owned.get(r.get("key"), 0)}'] for r in roles]
        mrows = []
        for kind, key, name, cells in matrix:
            if not cells:
                continue
            mrows.append('<tr><td>' + f'<span class="tag">{e(kind)}</span> <a href="{page[kind]}.html#{kind}-{e(key)}">{e(name or key)}</a></td>'
                         + ''.join(f'<td class="c {e(cells.get(k, ""))}">{e(cells.get(k, ""))}</td>' for k in keys) + '</tr>')
        body = ('<h1>Owners and responsibilities</h1><p class="lede">Every item has one owner, the role accountable for it (A). '
                'Others are responsible for doing the work (R), consulted (C) or informed (I).</p><h2>Roles</h2>'
                + (self.table(['Role', 'Name', 'What it does', 'Owns'], rrows) if rrows else '<p class="meta">The model has no roles.</p>')
                + '<h2>Who does what</h2>'
                + ('<div class="scroll"><table class="raci"><thead><tr><th>Item</th>' + ''.join(f'<th>{e(k)}</th>' for k in keys)
                   + '</tr></thead><tbody>' + ''.join(mrows) + '</tbody></table></div>' if mrows else ''))
        return self.frame('owners.html', 'Owners', body)

    def changes(self):
        p = self.p
        of = p.package_of()
        last = {}
        for r in p.records:
            if r.get('status') in ('approved', 'reopened'):
                last[r.get('change')] = r
        rows = []
        for c in sorted(p.changes.values(), key=lambda c: p.number_key(c.id)):
            r = last.get(c.id)
            ap = (f'{e(r.get("date"))} · {e(r.get("by"))}' + ('' if r.get('target') == c.fingerprint else ' · <span class="bad">for an older text</span>')) if r else ''
            rows.append([self.change_tags(c.id), e(c.title), e(c.where), chip(c.status), e(of.get(c.id, '')), f'<span class="meta">{ap}</span>'])
        pk = []
        for k in p.packages or []:
            mine = [c for c, x in of.items() if x == k['key'] and c in p.changes and p.changes[c].status != 'withdrawn']
            b = sum(1 for c in mine if p.changes[c].status in ('built', 'verified'))
            pk.append([e(k.get('package')), e(', '.join(split(k.get('needs'))) or '—'), f'<span class="st">{b} of {len(mine)}</span>', e(k.get('note'))])
        body = ('<h1>Changes</h1><p class="lede">Every difference between what is built and the target, with its status and its approval. '
                'A number leads to its row in the specification.</p><h2>Work packages</h2>'
                + self.table(['Package', 'Needs', 'Built', 'What it is for'], pk) + '<h2>Every change</h2>'
                + self.table(['No.', 'Change', 'Where', 'Status', 'Package', 'Approved'], rows))
        return self.frame('changes.html', 'Changes', body)

    def records(self):
        rows = [[self.change_tags(r.get('change')) if r.get('change') in self.p.changes else e(r.get('change')), chip(r.get('status')),
                 f'<span class="meta">{e(r.get("date"))}</span>', self.role(r.get('by')), e(r.get('ref')),
                 f'<span class="id meta">{e(r.get("target"))}</span>', e(r.get('note'))] for r in self.p.records]
        body = ('<h1>Records</h1><p class="lede">Who decided what, when and where: one row a decision. '
                'An approval keeps a fingerprint of the target it approved.</p>'
                + self.table(['Change', 'Status', 'Date', 'By', 'Where', 'Target', 'Note'], rows))
        return self.frame('records.html', 'Records', body)

    def problems_page(self):
        if self.problems:
            rows = [[f'<span class="id">{e(x.code)}</span>', e(f'{x.file}:{x.line}' if x.line else x.file), e(x.message)] for x in self.problems]
            body = self.table(['Code', 'Where', 'What'], rows)
        else:
            body = '<p class="ok">None: <code>checkli check</code> passes.</p>'
        held = f'<p class="meta">{len(self.held)} more held by a waiver.</p>' if self.held else ''
        return self.frame('problems.html', 'Problems', '<h1>Problems</h1><p class="lede">What <code>checkli check</code> finds, '
                          f'read on {e(self.ran)}. <code>checkli explain CODE</code> says how to fix each.</p>' + body + held)

    def pages_index(self):
        rows = [[f'<a href="{e(out)}">{e(src)}</a>'] for src, out in sorted(self.pages.items())]
        return self.frame('pages.html', 'Pages', '<h1>Pages</h1><p class="lede">The specification\'s pages, as written.</p>' + self.table(['Page'], rows))

    def page(self, src, out):
        with open(self.p.path(src), encoding='utf-8') as f:
            text = f.read()
        body, mermaid, toc = markdown.render(text, lambda h: self.href(src, h))
        side = ''.join(f'<a class="l{lvl}" href="#{e(a)}">{e(t)}</a>' for lvl, t, a in toc if lvl in (2, 3))
        title = next((t for lvl, t, a in toc if lvl == 1), src)
        edit = f'<p class="meta"><a href="{e(self.repo)}/blob/main/{e(src)}">{e(src)}</a></p>' if self.repo else f'<p class="meta">{e(src)}</p>'
        return self.frame(out, title, f'<div class="cols"><article>{edit}{body}</article><aside class="toc">{side}</aside></div>', mermaid)

    def build(self, out):
        os.makedirs(out, exist_ok=True)
        files = {'index.html': self.overview(), 'goals.html': self.goals(), 'capabilities.html': self.capabilities(),
                 'processes.html': self.processes(), 'contracts.html': self.contracts(), 'components.html': self.components(),
                 'owners.html': self.owners(), 'changes.html': self.changes(), 'records.html': self.records(),
                 'problems.html': self.problems_page(), 'pages.html': self.pages_index(), 'style.css': CSS}
        for src, dst in self.pages.items():
            files[dst] = self.page(src, dst)
        data = {'ran': self.ran, 'version': __version__, 'changes': [c.as_dict() for c in self.p.changes.values()],
                'records': [{k: v for k, v in r.items() if k != '_line'} for r in self.p.records],
                'model': {n: [{k: v for k, v in r.items() if k != '_line'} for r in rows] for n, rows in self.p.tables.items()},
                'problems': [x.as_dict() for x in self.problems]}
        files['checkli.json'] = json.dumps(data, indent=1, ensure_ascii=False)
        files['.nojekyll'] = ''
        for rel, text in files.items():
            path = os.path.join(out, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
        return sorted(files)


def build(p, out):
    return Site(p).build(out)


def sources(p):
    pats = [p.config_file, '.checkli/**/*', p.config.get('changes', {}).get('records', '')]
    pats += p.config.get('changes', {}).get('files', []) + p.config.get('site', {}).get('pages', [])
    pats += [t['path'] for t in p.config.get('table', [])]
    latest = 0.0
    for pat in pats:
        for f in glob.glob(os.path.join(p.root, pat), recursive=True) if pat else []:
            if os.path.isfile(f):
                latest = max(latest, os.path.getmtime(f))
    return latest


def server(root, host='127.0.0.1', port=8000):
    """-> (an HTTP server showing the site, the folder it builds into); the caller serves and closes it"""
    from .core import Project
    out = tempfile.mkdtemp(prefix='checkli-site-')
    state = {'built': -1.0}
    lock = threading.Lock()

    def fresh():
        with lock:
            p = Project(root)
            latest = sources(p)
            if latest > state['built']:
                for name in os.listdir(out):
                    path = os.path.join(out, name)
                    shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
                build(p, out)
                state['built'] = latest

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=out, **k)

        def do_GET(self):
            if self.path.split('?')[0].endswith(('/', '.html')):
                fresh()
            super().do_GET()

        def log_message(self, *a):
            pass
    fresh()
    return http.server.ThreadingHTTPServer((host, port), Handler), out


def serve(root, host='127.0.0.1', port=8000):
    httpd, out = server(root, host, port)
    print(f'checkli serve: http://{host}:{httpd.server_address[1]}/  (built again when a file changes; Ctrl-C stops it)', flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        shutil.rmtree(out, ignore_errors=True)
