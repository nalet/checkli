// Checkli's UI: one page that reads the read API (api/v1/*.json), the same from a
// static build on GitHub Pages and from the service. In the service it also shows the
// forms a signed-in user may use: edit what they own, decide when their role decides.
import {
  esc, html, raw, colour, route, processFlow, contractMap, contextMap, scatter, radar, heat, RINGS,
} from './lib.js';

const API = 'api/v1/';
const $main = document.getElementById('main');
const $nav = document.getElementById('views');
const cache = new Map();
let INDEX = null;
let ME = null;
const KIND = {};
const FOLDER = {};

// ------------------------------------------------------------------ fetching
async function get(path, fresh = false) {
  if (fresh) cache.delete(path);
  if (!cache.has(path)) {
    cache.set(path, fetch(API + path, { credentials: 'same-origin' }).then(async (r) => {
      if (!r.ok) throw new Error(r.status === 404 ? `nothing at ${path}` : `${r.status} for ${path}`);
      return r.json();
    }));
  }
  try { return await cache.get(path); } catch (e) { cache.delete(path); throw e; }
}

async function send(method, path, body, headers = {}) {
  const r = await fetch(API + path, {
    method, credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let data = null;
  try { data = await r.json(); } catch { data = null; }
  return { status: r.status, data };
}

async function all(kind) {
  const k = KIND[kind];
  if (!k || !k.count) return [];
  let page = await get(`${k.folder}.json`);
  const items = [...page.items];
  while (page.next) { page = await get(page.next); items.push(...page.items); }
  return items;
}

let REFNAME = {};
const byKey = (items) => Object.fromEntries(items.map((e) => [e.metadata.key, e]));

// ------------------------------------------------------------------ pieces
const chip = (s) => (s ? html`<span class="st" style="color:${colour(s)}">${s}</span>` : '');
const tag = (t) => html`<span class="tag">${t}</span>`;
const meta = (t) => html`<span class="meta">${t}</span>`;

function eref(kind, key, name) {
  const k = KIND[kind];
  if (!k || !key) return esc(key || '');
  return html`<a href="#/k/${k.folder}/${key}">${name || key}</a>`;
}

function owner(key) {
  if (!key) return '';
  const kind = KIND.Team && OWNERS.teams.has(key) ? 'Team' : 'Role';
  const k = KIND[kind];
  return html`<a class="tag" href="#/k/${k ? k.folder : 'roles'}/${key}">${key}</a>`;
}
const OWNERS = { teams: new Set() };

function table(head, rows, cls = '') {
  if (!rows.length) return html`<p class="meta">None.</p>`;
  return html`<div class="scroll"><table class="${cls}"><thead><tr>${head.map((h) => html`<th>${h}</th>`)}</tr></thead>
<tbody>${rows.map((r) => html`<tr>${r.map((c) => html`<td>${c}</td>`)}</tr>`)}</tbody></table></div>`;
}

let CHANGES = null;
async function changes() {
  if (!CHANGES) CHANGES = byKey((await get('changes.json')).changes.map((c) => ({ ...c, metadata: { key: c.id } })));
  return CHANGES;
}
function changeTags(ids) {
  return (ids || []).map((id) => {
    const c = CHANGES && CHANGES[id];
    return html`<a href="#/c/${id}" title="${c ? c.title : 'no such change'}"><span class="st" style="color:${c ? colour(c.status) : '#F85149'}">${id}</span></a> `;
  });
}

let PAGES = null;
async function pageOf(ref) {
  if (!PAGES) PAGES = (await get('pages.json')).pages;
  const [file, anchor] = String(ref).split('#');
  const pg = PAGES.find((x) => x.source === file);
  if (pg) return `#/p/${pg.id}${anchor ? '#' + anchor : ''}`;
  return INDEX.repository ? `${INDEX.repository}/blob/main/${file}${anchor ? '#' + anchor : ''}` : '';
}

function fileLink(path) {
  if (!path) return '';
  return INDEX.repository ? html`<a href="${INDEX.repository}/blob/main/${path}">${path}</a>` : html`<code>${path}</code>`;
}

// a field's value, by its schema: references become links
async function value(v, s) {
  if (v === undefined || v === null || v === '') return '';
  const target = s?.['x-ref'] || s?.items?.['x-ref'];
  if (Array.isArray(v)) {
    if (s?.items?.type === 'object') return html`<pre class="small">${JSON.stringify(v, null, 1)}</pre>`;
    return raw((await Promise.all(v.map((x) => value(x, s.items || {})))).map(String).join(' '));
  }
  if (typeof v === 'object') {
    const rows = await Promise.all(Object.entries(v).map(async ([k, x]) => html`<span class="meta">${k}</span> ${await value(x, s?.properties?.[k])}`));
    return raw(rows.map(String).join('<br>'));
  }
  if (target === 'change') return changeTags([v]);
  if (target === 'heading') { const h = await pageOf(v); return h ? html`<a href="${h}">${v}</a>` : esc(v); }
  if (target === 'file') return fileLink(v);
  if (target === 'package') return html`<a class="tag" href="#/v/changes#package-${v}">${v}</a>`;
  if (target === '*') { const [k, key] = String(v).split('/'); return html`${tag(k)} ${eref(k, key, REFNAME[`${k}/${key}`])}`; }
  if (target) {
    const kinds = Array.isArray(target) ? target : [target];
    if (kinds.includes('Role') || kinds.includes('Team')) return owner(v);
    const kind = kinds.find((k) => REFNAME[`${k}/${v}`]) || kinds[0];
    return html`<span class="tag">${eref(kind, v, REFNAME[`${kind}/${v}`])}</span>`;
  }
  if (s?.enum) return chip(v);
  return esc(v);
}

// ------------------------------------------------------------------ views
const VIEWS = {};

VIEWS.overview = async () => {
  await changes();
  const n = INDEX.counts;
  const live = Object.entries(n.changes).filter(([s]) => s !== 'withdrawn').reduce((a, [, v]) => a + v, 0);
  const built = (n.changes.built || 0) + (n.changes.verified || 0);
  const total = Object.values(n.changes).reduce((a, b) => a + b, 0) || 1;
  const count = (k) => KIND[k]?.count || 0;
  const figs = [['#/v/goals', count('Goal'), 'goals'], ['#/v/capabilities', count('Capability'), 'capabilities'],
    ['#/v/processes', count('Process'), 'processes'], ['#/v/contracts', count('Contract'), 'contracts'],
    ['#/kinds', n.entities, 'entities'], ['#/v/changes', `${built} of ${live}`, 'changes built'],
    ['#/v/problems', n.problems, 'problems']];
  const goals = await all('Goal');
  const caps = await all('Capability');
  return html`<h1>${INDEX.name}</h1><p class="lede">${INDEX.about}</p>
<div class="figs">${figs.map(([h, v, l]) => html`<a class="fg" href="${h}"><b class="${l === 'problems' && v ? 'bad' : ''}">${v}</b><span>${l}</span></a>`)}</div>
<h2>Changes by status</h2>
<div class="bar" role="img" aria-label="changes by status">${INDEX.statuses.filter((s) => n.changes[s]).map((s) => html`<span style="width:${(100 * n.changes[s] / total).toFixed(2)}%;background:${colour(s)}"></span>`)}</div>
<div class="legend">${INDEX.statuses.map((s) => html`<span><i style="background:${colour(s)}"></i>${s} ${n.changes[s] || 0}</span>`)}</div>
<h2>What may be built now</h2>
${INDEX.next.length ? table(['No.', 'Change', 'Package'], INDEX.next.map((c) => [changeTags([c.id]), c.title, c.package])) : html`<p class="meta">Nothing: every approved change waits for a package before it.</p>`}
<h2>The goals</h2>${goalTree(goals, caps, true)}
<h2>Packs</h2><p>${INDEX.packs.map((p) => html`<span class="tag" title="${p.about}">${p.pack}</span> `)}</p>
<p class="meta">${INDEX.mode === 'live' ? `Live from the ${INDEX.store}` : 'Written by checkli build'} · ${INDEX.ran} · Checkli ${INDEX.version}</p>`;
};

function goalTree(goals, caps, compact = false) {
  if (!goals.length) return html`<p class="meta">The model has no goals.</p>`;
  const node = (g) => {
    const kids = goals.filter((x) => x.spec?.parent === g.metadata.key);
    const mine = caps.filter((c) => (c.spec?.goals || []).includes(g.metadata.key));
    const done = mine.filter((c) => c.spec?.status === 'built').length;
    return html`<li><div class="card"><strong>${eref('Goal', g.metadata.key, g.metadata.name)}</strong> ${owner(g.metadata.owner)}
<span class="meta">· ${done} of ${mine.length} capabilities built</span>
${!compact && g.spec?.why ? html`<p>${g.spec.why}</p>` : ''}
${!compact && mine.length ? html`<p>${mine.map((c) => html`<a class="tag" href="#/k/capabilities/${c.metadata.key}">${c.metadata.name} · <span style="color:${colour(c.spec?.status)}">${c.spec?.status || '—'}</span></a>`)}</p>` : ''}
</div>${kids.length ? html`<ul class="tree">${kids.map(node)}</ul>` : ''}</li>`;
  };
  return html`<ul class="tree">${goals.filter((g) => !g.spec?.parent).map(node)}</ul>`;
}

VIEWS.goals = async () => html`<h1>Goals</h1><p class="lede">Why the project exists: each goal, its owner, and the capabilities that serve it.</p>${goalTree(await all('Goal'), await all('Capability'))}`;

VIEWS.capabilities = async () => {
  await changes();
  const caps = await all('Capability');
  const goals = byKey(await all('Goal'));
  const kids = (k) => caps.filter((c) => (c.spec?.parent || '') === k);
  const roots = kids('');
  const map = html`<div class="capmap">${roots.map((r) => html`<section class="cap"><h3><a href="#/k/capabilities/${r.metadata.key}">${r.metadata.name}</a></h3>
<div>${kids(r.metadata.key).map((c) => html`<a class="cell" href="#/k/capabilities/${c.metadata.key}" style="border-color:${colour(c.spec?.status)}" title="${c.spec?.status || ''}">${c.metadata.name}</a>`)}</div></section>`)}</div>`;
  const rows = [];
  const walk = (c, depth) => {
    const scope = c.spec?.scope ? html` <span class="meta">${c.spec.scope.answer}: ${c.spec.scope.why}</span>` : '';
    rows.push([html`<span style="padding-left:${depth * 16}px"><a href="#/k/capabilities/${c.metadata.key}">${c.metadata.name}</a></span>`,
      chip(c.spec?.status), (c.spec?.goals || []).map((g) => html`<a class="tag" href="#/k/goals/${g}">${goals[g]?.metadata.name || g}</a>`),
      owner(c.metadata.owner), html`${changeTags(c.spec?.changes)}${scope}`]);
    kids(c.metadata.key).forEach((x) => walk(x, depth + 1));
  };
  roots.forEach((r) => walk(r, 0));
  return html`<h1>Capabilities</h1><p class="lede">What can be done, in levels: built, partly built or not, the goals each serves, its owner, and the changes that build it.</p>
${map}<div class="legend">${['built', 'partial', 'no'].map((s) => html`<span><i style="background:${colour(s)}"></i>${s}</span>`)}</div>
<h2>Every capability</h2>${table(['Capability', 'Status', 'Goals', 'Owner', 'Changes'], rows)}`;
};

VIEWS.processes = async () => {
  const procs = await all('Process');
  const caps = byKey(await all('Capability'));
  if (!procs.length) return html`<h1>Processes</h1><p class="meta">The model has no processes.</p>`;
  const kids = (k) => procs.filter((x) => (x.spec?.parent || '') === k).sort((a, b) => (a.spec?.order || 0) - (b.spec?.order || 0));
  let out = html`<h1>Processes</h1><p class="lede">How the work is done, level by level: each process, who owns it, and the capabilities each step needs. The diagrams are written from the model.</p>`;
  for (const top of kids('')) {
    const steps = kids(top.metadata.key);
    const rows = [];
    const walk = (r, depth) => {
      rows.push([html`<span style="padding-left:${depth * 18}px"><a href="#/k/processes/${r.metadata.key}">${r.metadata.name}</a></span>`,
        html`<span class="id">L${r.spec?.level}</span>`, owner(r.metadata.owner),
        (r.spec?.capabilities || []).map((c) => html`<a class="tag" href="#/k/capabilities/${c}">${caps[c]?.metadata.name || c} · <span style="color:${colour(caps[c]?.spec?.status || 'withdrawn')}">${caps[c]?.spec?.status || '?'}</span></a>`)]);
      kids(r.metadata.key).forEach((k) => walk(k, depth + 1));
    };
    steps.forEach((s) => walk(s, 0));
    out = html`${out}<h2 id="process-${top.metadata.key}"><a href="#/k/processes/${top.metadata.key}">${top.metadata.name}</a></h2>
<p class="meta">level 1 · owner ${owner(top.metadata.owner)}${top.metadata.description ? ' · ' + top.metadata.description : ''}</p>
${steps.length ? html`<pre class="mermaid">${processFlow(steps, kids)}</pre>` : ''}${rows.length ? table(['Process', 'Level', 'Owner', 'Capabilities it needs'], rows) : ''}`;
  }
  return out;
};

VIEWS.contracts = async () => {
  await changes();
  const cons = await all('Contract');
  const comps = byKey(await all('Component'));
  if (!cons.length) return html`<h1>Contracts</h1><p class="meta">The model has no contracts.</p>`;
  const names = Object.fromEntries(Object.values(comps).map((c) => [c.metadata.key, c.metadata.name]));
  const rows = cons.map((c) => [eref('Contract', c.metadata.key, c.metadata.name), tag(c.spec?.type || ''),
    eref('Component', c.spec?.provider, names[c.spec?.provider]),
    (c.spec?.consumers || []).map((x) => html`${eref('Component', x, names[x])} `), c.spec?.version || '', chip(c.spec?.status),
    owner(c.metadata.owner), fileLink(c.spec?.definition), changeTags(c.spec?.changes)]);
  return html`<h1>Contracts</h1><p class="lede">What one part promises another: an interface, a format, an event, a service level. Each has a provider, its consumers, a version, the file that defines it and an owner.</p>
<pre class="mermaid">${contractMap(cons, names)}</pre>${table(['Contract', 'Type', 'Provider', 'Consumers', 'Version', 'Status', 'Owner', 'Defined in', 'Changes'], rows)}`;
};

VIEWS.components = async () => {
  const comps = await all('Component');
  const cons = await all('Contract');
  const rows = comps.map((c) => {
    const k = c.metadata.key;
    return [eref('Component', k, c.metadata.name), tag(c.spec?.type || ''), chip(c.spec?.status), c.spec?.sourcing || '',
      owner(c.metadata.owner), fileLink(c.spec?.code),
      cons.filter((x) => x.spec?.provider === k).map((x) => html`<a class="tag" href="#/k/contracts/${x.metadata.key}">${x.metadata.name}</a>`),
      cons.filter((x) => (x.spec?.consumers || []).includes(k)).map((x) => html`<a class="tag" href="#/k/contracts/${x.metadata.key}">${x.metadata.name}</a>`)];
  });
  return html`<h1>Components</h1><p class="lede">The parts that do the work, inside the project and outside it, and the contracts each provides and consumes.</p>
${table(['Component', 'Type', 'Status', 'Sourcing', 'Owner', 'Code', 'Provides', 'Consumes'], rows)}`;
};

VIEWS.owners = async (r) => {
  const roles = await all('Role');
  const teams = await all('Team');
  const who = [...roles.map((x) => ['Role', x]), ...teams.map((x) => ['Team', x])];
  const keys = who.map(([, x]) => x.metadata.key);
  const skip = new Set(['Role', 'Team', 'Change', 'Term']);
  const kinds = INDEX.kinds.filter((k) => k.count && !skip.has(k.kind));
  const only = r.query.kind || '';
  const items = [];
  for (const k of kinds) {
    if (only && k.kind !== only) continue;
    for (const e of await all(k.kind)) {
      const m = e.metadata;
      const cells = {};
      if (m.owner) cells[m.owner] = 'A';
      for (const [f, l] of [['responsible', 'R'], ['consulted', 'C'], ['informed', 'I']]) for (const x of m[f] || []) cells[x] = cells[x] || l;
      if (Object.keys(cells).length) items.push([k, e, cells]);
    }
  }
  const owned = Object.fromEntries(keys.map((k) => [k, items.filter(([, , c]) => c[k] === 'A').length]));
  const wrows = who.map(([kind, x]) => [html`<span class="id">${eref(kind, x.metadata.key)}</span>`, tag(kind), x.metadata.name,
    x.metadata.description || x.spec?.group || '', String(owned[x.metadata.key] || 0)]);
  return html`<h1>Owners and responsibilities</h1><p class="lede">Every item has one owner, the role or team accountable for it (A). Others are responsible for doing the work (R), consulted (C) or informed (I).</p>
<h2>Roles and teams</h2>${table(['Key', 'Kind', 'Name', 'What it does', 'Owns'], wrows)}
<h2>Who does what</h2><p><label class="meta">Kind <select data-go="#/v/owners?kind="><option value="">all</option>${kinds.map((k) => html`<option ${k.kind === only ? 'selected' : ''}>${k.kind}</option>`)}</select></label></p>
<div class="scroll"><table class="raci"><thead><tr><th>Item</th>${keys.map((k) => html`<th>${k}</th>`)}</tr></thead><tbody>
${items.map(([k, e, cells]) => html`<tr><td>${tag(k.kind)} <a href="#/k/${k.folder}/${e.metadata.key}">${e.metadata.name}</a></td>${keys.map((x) => html`<td class="c ${cells[x] || ''}">${cells[x] || ''}</td>`)}</tr>`)}
</tbody></table></div>`;
};

VIEWS.changes = async () => {
  const all_ = (await get('changes.json')).changes;
  await changes();
  const pks = (await get('packages.json')).packages;
  const rows = all_.map((c) => [changeTags([c.id]), c.title, c.where, chip(c.status), c.package,
    c.approval ? html`<span class="meta">${c.approval.date} · ${c.approval.by}${c.approval.current ? '' : raw(' · <span class="bad">for an older text</span>')}</span>` : '']);
  return html`<h1>Changes</h1><p class="lede">Every difference between what is built and the target, with its status and its approval.</p>
<h2>Work packages</h2>${table(['Package', 'Needs', 'Built', 'What it is for'], pks.map((p) => [html`<span id="package-${p.key}">${p.name}</span>`, p.needs.join(', ') || '—', html`<span class="st">${p.built} of ${p.total}</span>`, p.note]))}
<h2>Every change</h2>${table(['No.', 'Change', 'Where', 'Status', 'Package', 'Approved'], rows)}`;
};

VIEWS.records = async () => {
  const d = await get('records.json');
  await changes();
  const rows = d.records.map((r) => [CHANGES[r.change] ? changeTags([r.change]) : esc(r.change), chip(r.status), meta(r.date), owner(r.by), r.ref,
    html`<span class="id meta">${r.target}${r.code ? ` ${r.code} until ${r.until}` : ''}</span>`, r.note]);
  return html`<h1>Records</h1><p class="lede">Who decided what, when and where: one line a decision, each chained to the one before. An approval keeps a fingerprint of the target it approved.</p>
${d.head ? html`<p class="meta">The log's head: <code>${d.head}</code></p>` : ''}${table(['Change', 'Status', 'Date', 'By', 'Where', 'Target', 'Note'], rows)}`;
};

VIEWS.problems = async () => {
  const d = await get('problems.json');
  const body = d.problems.length
    ? table(['Code', 'Where', 'What', 'How to fix it'], d.problems.map((x) => [html`<span class="id">${x.code}</span>`, x.line ? `${x.file}:${x.line}` : x.file, x.message, meta(x.fix)]))
    : html`<p class="ok">None: <code>checkli check</code> passes.</p>`;
  return html`<h1>Problems</h1><p class="lede">What <code>checkli check</code> finds, read on ${d.ran}.</p>${body}${d.held.length ? html`<p class="meta">${d.held.length} more held by a waiver.</p>` : ''}`;
};

VIEWS.pages = async () => {
  const d = await get('pages.json');
  return html`<h1>Pages</h1><p class="lede">The specification's pages, as written.</p>${table(['Page', 'File'], d.pages.map((p) => [html`<a href="#/p/${p.id}">${p.title}</a>`, meta(p.source)]))}`;
};

VIEWS.kinds = async () => {
  const layers = ['strategy', 'business', 'application', 'technology', 'governance'];
  return html`<h1>Kinds</h1><p class="lede">Everything the model can hold, by layer, from the packs ${INDEX.packs.map((p) => p.pack).join(', ')}.</p>
${layers.map((l) => html`<h2>${l}</h2>${table(['Kind', 'Count', 'Pack', 'What it is'], INDEX.kinds.filter((k) => k.layer === l).map((k) => [html`<a href="#/k/${k.folder}">${k.title}</a>`, String(k.count), tag(k.pack), k.about]))}`)}`;
};

VIEWS.layers = async () => {
  const layers = ['strategy', 'business', 'application', 'technology', 'governance'];
  const cols = [];
  for (const l of layers) {
    const ks = INDEX.kinds.filter((k) => k.layer === l && k.count && k.kind !== 'Change');
    const parts = [];
    for (const k of ks) {
      const items = (await all(k.kind)).slice(0, 12);
      parts.push(html`<h3><a href="#/k/${k.folder}">${k.title}</a> <span class="meta">${k.count}</span></h3>
<p>${items.map((e) => html`<a class="tag" href="#/k/${k.folder}/${e.metadata.key}" style="border-color:${colour(e.metadata.lifecycle || 'baseline')}">${e.metadata.name}</a>`)}${k.count > 12 ? html`<a class="meta" href="#/k/${k.folder}"> … all</a>` : ''}</p>`);
    }
    cols.push(html`<section class="layer"><h2>${l}</h2>${parts.length ? parts : html`<p class="meta">nothing yet</p>`}</section>`);
  }
  return html`<h1>Layers</h1><p class="lede">The whole model by the layers of ArchiMate: strategy, business, application, technology and governance.</p><div class="layers">${cols}</div>`;
};

VIEWS['value-streams'] = async () => {
  const vs = await all('ValueStream');
  const caps = byKey(await all('Capability'));
  return html`<h1>Value streams</h1><p class="lede">How value reaches a customer, stage by stage, and the capabilities each stage needs.</p>
${vs.length ? vs.map((v) => html`<h2><a href="#/k/value-streams/${v.metadata.key}">${v.metadata.name}</a></h2><p class="meta">for ${v.spec?.customer || '—'} · owner ${owner(v.metadata.owner)}</p>
<ol class="stream">${(v.spec?.stages || []).map((s) => html`<li><strong>${s.name}</strong><p>${(s.capabilities || []).map((c) => html`<a class="tag" href="#/k/capabilities/${c}" style="border-color:${colour(caps[c]?.spec?.status)}">${caps[c]?.metadata.name || c}</a>`)}</p></li>`)}</ol>`) : html`<p class="meta">The model has no value streams.</p>`}`;
};

VIEWS.organisation = async () => {
  const units = await all('OrganisationUnit');
  const teams = await all('Team');
  const node = (u) => {
    const kids = units.filter((x) => x.spec?.parent === u.metadata.key);
    const mine = teams.filter((t) => t.spec?.unit === u.metadata.key);
    return html`<li><div class="card"><strong>${eref('OrganisationUnit', u.metadata.key, u.metadata.name)}</strong> ${tag(u.spec?.type || 'unit')}
${mine.length ? html`<p>${mine.map((t) => html`<a class="tag" href="#/k/teams/${t.metadata.key}">${t.metadata.name}</a>`)}</p>` : ''}</div>
${kids.length ? html`<ul class="tree">${kids.map(node)}</ul>` : ''}</li>`;
  };
  const loose = teams.filter((t) => !t.spec?.unit);
  return html`<h1>Organisation</h1><p class="lede">The organisation units and the teams in each.</p>
<ul class="tree">${units.filter((u) => !u.spec?.parent).map(node)}</ul>
${loose.length ? html`<h2>Teams without a unit</h2><p>${loose.map((t) => html`<a class="tag" href="#/k/teams/${t.metadata.key}">${t.metadata.name}</a>`)}</p>` : ''}`;
};

VIEWS.risks = async () => {
  const risks = await all('Risk');
  const rows = risks.map((r) => [eref('Risk', r.metadata.key, r.metadata.name), String((r.spec?.likelihood || 0) * (r.spec?.impact || 0)),
    `${r.spec?.likelihood} × ${r.spec?.impact}`, (r.spec?.controls || []).map((c) => html`<a class="tag" href="#/k/controls/${c}">${c}</a>`), owner(r.metadata.owner)]);
  return html`<h1>Risks</h1><p class="lede">What could go wrong, how likely and how bad, and what keeps it in check.</p>${raw(heat(risks))}
${table(['Risk', 'Score', 'Likelihood × impact', 'Controls', 'Owner'], rows)}`;
};

async function contexts() {
  const ctx = await all('BoundedContext');
  const contextOf = {};
  for (const bc of ctx) for (const c of bc.spec?.components || []) contextOf[c] = contextOf[c] || bc.metadata.key;
  return { ctx, contextOf };
}

VIEWS['context-map'] = async () => {
  const { ctx, contextOf } = await contexts();
  const cons = await all('Contract');
  const subs = byKey(await all('Subdomain'));
  const between = cons.filter((c) => contextOf[c.spec?.provider] && (c.spec?.consumers || []).some((x) => contextOf[x] && contextOf[x] !== contextOf[c.spec?.provider]));
  return html`<h1>Context map</h1><p class="lede">The bounded contexts and how they relate: an arrow from upstream to downstream, with the patterns each relation follows. The map is drawn from the contracts between the contexts' components.</p>
${ctx.length ? html`<pre class="mermaid">${contextMap(ctx, cons, contextOf, subs)}</pre>` : html`<p class="meta">The model has no bounded contexts.</p>`}
<h2>The relations</h2>${table(['Contract', 'Upstream', 'Downstream', 'Patterns'], between.map((c) => [eref('Contract', c.metadata.key, c.metadata.name),
    eref('BoundedContext', contextOf[c.spec.provider]),
    [...new Set((c.spec.consumers || []).map((x) => contextOf[x]).filter((x) => x && x !== contextOf[c.spec.provider]))].map((x) => html`${eref('BoundedContext', x)} `),
    (c.spec.pattern || []).map((p) => html`${tag(p)} `)]))}
<h2>The contexts</h2>${table(['Context', 'Subdomain', 'Team', 'Components'], ctx.map((bc) => [eref('BoundedContext', bc.metadata.key, bc.metadata.name),
    bc.spec?.subdomain ? html`${eref('Subdomain', bc.spec.subdomain, subs[bc.spec.subdomain]?.metadata.name)} ${chip(subs[bc.spec.subdomain]?.spec?.type)}` : '',
    owner(bc.metadata.owner), (bc.spec?.components || []).map((c) => html`<a class="tag" href="#/k/components/${c}">${c}</a>`)]))}`;
};

VIEWS['core-domain-chart'] = async () => {
  const subs = await all('Subdomain');
  const pts = subs.filter((s) => s.spec?.complexity && s.spec?.differentiation).map((s) => ({
    x: s.spec.complexity, y: s.spec.differentiation, type: s.spec.type, name: s.metadata.name, href: `#/k/subdomains/${s.metadata.key}`,
  }));
  return html`<h1>Core domain chart</h1><p class="lede">Each subdomain by how complex its model is and how much it sets the business apart. Top right is the core: build it. Bottom left is generic: buy it.</p>
${pts.length ? raw(scatter(pts)) : html`<p class="meta">No subdomain has a complexity and a differentiation yet.</p>`}
<div class="legend">${['core', 'supporting', 'generic'].map((s) => html`<span><i style="background:${colour(s)}"></i>${s}</span>`)}</div>
${table(['Subdomain', 'Type', 'Complexity', 'Differentiation', 'Domain'], subs.map((s) => [eref('Subdomain', s.metadata.key, s.metadata.name), chip(s.spec?.type), String(s.spec?.complexity ?? '—'), String(s.spec?.differentiation ?? '—'), eref('Domain', s.spec?.domain)]))}`;
};

VIEWS.glossary = async () => {
  const terms = await all('Term');
  const ctx = byKey(await all('BoundedContext'));
  const groups = {};
  for (const t of terms) (groups[t.spec?.context] = groups[t.spec?.context] || []).push(t);
  const words = Object.entries(INDEX.words).sort(([a], [b]) => a.localeCompare(b));
  return html`<h1>Glossary</h1><p class="lede">The ubiquitous language of each bounded context: what a word means there, and the words not to use for it. Then the words of the methods.</p>
${Object.keys(groups).sort().map((k) => html`<h2>${ctx[k] ? eref('BoundedContext', k, ctx[k].metadata.name) : k}</h2>
<dl class="gloss">${groups[k].sort((a, b) => a.metadata.name.localeCompare(b.metadata.name)).map((t) => html`<dt><a href="#/k/terms/${t.metadata.key}">${t.metadata.name}</a></dt><dd>${t.spec?.definition}${(t.spec?.avoid || []).length ? html` <span class="meta">· not: ${t.spec.avoid.join(', ')}</span>` : ''}</dd>`)}</dl>`)}
<h2>The methods' words</h2><dl class="gloss">${words.map(([w, d]) => html`<dt>${w} ${tag(d.pack)}</dt><dd>${d.definition}</dd>`)}</dl>`;
};

VIEWS.landscape = async () => {
  const states = ['baseline', 'transition', 'target', 'retired'];
  const layers = ['strategy', 'business', 'application', 'technology', 'governance'];
  const grid = {};
  for (const k of INDEX.kinds.filter((k) => k.count && k.kind !== 'Change')) {
    for (const e of await all(k.kind)) {
      const key = `${k.layer}.${e.metadata.lifecycle || 'baseline'}`;
      (grid[key] = grid[key] || []).push([k, e]);
    }
  }
  const cell = (l, s) => (grid[`${l}.${s}`] || []).slice(0, 40).map(([k, e]) => html`<a class="tag" href="#/k/${k.folder}/${e.metadata.key}" title="${k.kind}">${e.metadata.name}</a>`);
  const gap = [...(grid['strategy.target'] || []), ...layers.flatMap((l) => [...(grid[`${l}.target`] || []), ...(grid[`${l}.transition`] || [])])];
  const gone = layers.flatMap((l) => grid[`${l}.retired`] || []);
  return html`<h1>Landscape</h1><p class="lede">The baseline (what is there today), the transitions, the target and what is retired, layer by layer. Each entity's lifecycle puts it in its column.</p>
<div class="scroll"><table class="land"><thead><tr><th></th>${states.map((s) => html`<th style="color:${colour(s)}">${s}</th>`)}</tr></thead>
<tbody>${layers.map((l) => html`<tr><th>${l}</th>${states.map((s) => html`<td>${cell(l, s)}</td>`)}</tr>`)}</tbody></table></div>
<h2>The gap</h2><p class="meta">What the target adds (${new Set(gap).size}) and what it retires (${gone.length}); every change is a gap of its own.</p>
<p>${[...new Set(gap)].map(([k, e]) => html`<a class="tag" href="#/k/${k.folder}/${e.metadata.key}">+ ${e.metadata.name}</a>`)}${gone.map(([k, e]) => html`<a class="tag" href="#/k/${k.folder}/${e.metadata.key}">− ${e.metadata.name}</a>`)}</p>`;
};

VIEWS.roadmap = async () => {
  const ts = (await all('Transition')).sort((a, b) => String(a.spec?.date || '9999').localeCompare(String(b.spec?.date || '9999')));
  const pks = byKey((await get('packages.json')).packages.map((p) => ({ ...p, metadata: { key: p.key } })));
  const today = new Date().toISOString().slice(0, 10);
  return html`<h1>Roadmap</h1><p class="lede">The transition architectures, in order: each a plateau reached when its work packages are built.</p>
<ol class="roadmap">${ts.map((t) => {
    const ps = (t.spec?.packages || []).map((k) => pks[k]).filter(Boolean);
    const b = ps.reduce((a, p) => a + p.built, 0), n = ps.reduce((a, p) => a + p.total, 0);
    const reached = n > 0 && b === n;
    const late = !reached && t.spec?.date && t.spec.date < today;
    return html`<li class="${reached ? 'ok' : late ? 'bad' : ''}"><span class="id">${t.spec?.date || 'no date'}</span> <strong>${eref('Transition', t.metadata.key, t.metadata.name)}</strong>
<span class="meta">${reached ? 'reached' : `${b} of ${n} changes built`}${late ? ' · late' : ''}</span>
<p>${ps.map((p) => html`<a class="tag" href="#/v/changes#package-${p.key}">${p.name} · ${p.built}/${p.total}</a>`)}</p></li>`;
  })}</ol>${ts.length ? '' : html`<p class="meta">The model has no transitions.</p>`}`;
};

VIEWS.principles = async () => {
  const ps = await all('Principle');
  const ds = await all('Decision');
  return html`<h1>Principles</h1><p class="lede">The rules the architecture follows, why, and what they imply; and the decisions that apply them or depart from them.</p>
${ps.map((p) => {
    const ap = ds.filter((d) => (d.spec?.applies || []).includes(p.metadata.key));
    const dp = ds.filter((d) => (d.spec?.departs || []).includes(p.metadata.key));
    return html`<section class="card principle"><h2>${eref('Principle', p.metadata.key, p.metadata.name)}</h2><p class="lede">${p.spec?.statement}</p>
${p.spec?.rationale ? html`<p><span class="meta">why</span> ${p.spec.rationale}</p>` : ''}
${(p.spec?.implications || []).length ? html`<ul>${p.spec.implications.map((i) => html`<li>${i}</li>`)}</ul>` : ''}
${ap.length ? html`<p><span class="meta">applied by</span> ${ap.map((d) => html`<a class="tag" href="#/k/decisions/${d.metadata.key}">${d.metadata.name}</a>`)}</p>` : ''}
${dp.length ? html`<p><span class="meta">departed from by</span> ${dp.map((d) => html`<a class="tag" href="#/k/decisions/${d.metadata.key}">${d.metadata.name}</a>`)}</p>` : ''}</section>`;
  })}${ps.length ? '' : html`<p class="meta">The model has no principles.</p>`}`;
};

VIEWS.standards = async () => {
  const ss = await all('Standard');
  const comps = await all('Component');
  const items = ss.map((s) => ({ name: s.metadata.name, ring: s.spec?.ring, category: s.spec?.category, href: `#/k/standards/${s.metadata.key}` }));
  return html`<h1>Standards</h1><p class="lede">The Standards Information Base: each standard and where it stands, from adopt in the middle to retire at the edge.</p>
${ss.length ? raw(radar(items)) : html`<p class="meta">The model has no standards.</p>`}
<div class="legend">${RINGS.map((r) => html`<span><i style="background:${colour(r)}"></i>${r}</span>`)}</div>
${RINGS.map((r) => {
    const here = ss.filter((s) => s.spec?.ring === r);
    return here.length ? html`<h2 style="color:${colour(r)}">${r}</h2>${table(['Standard', 'Category', 'Used by'], here.map((s) => [eref('Standard', s.metadata.key, s.metadata.name), s.spec?.category || '',
      comps.filter((c) => (c.spec?.standards || []).includes(s.metadata.key)).map((c) => html`<a class="tag" href="#/k/components/${c.metadata.key}">${c.metadata.name}</a>`)]))}` : '';
  })}`;
};

VIEWS.viewpoints = async (r) => {
  const vps = await all('Viewpoint');
  const sh = byKey(await all('Stakeholder'));
  const viewName = Object.fromEntries(INDEX.views.map((v) => [v.view, v.title]));
  const one = r?.query?.vp && vps.find((v) => v.metadata.key === r.query.vp);
  if (one) {
    // a viewpoint's own page: the views it names, one after another, for its stakeholders
    const parts = [];
    for (const v of one.spec?.views || []) {
      if (!VIEWS[v] || v === 'viewpoints') continue;
      const body = String(await VIEWS[v]({ name: 'v', parts: [v], anchor: '', query: {} }));
      parts.push(raw(`<section class="vp">${body.replace(/<h1>/g, '<h2>').replace(/<\/h1>/g, '</h2>')}</section>`));
    }
    for (const k of one.spec?.kinds || []) {
      if (KIND[k] && KIND[k].count) parts.push(raw(String(await kindList(KIND[k].folder, { query: {} })).replace(/<h1>/g, '<h2>').replace(/<\/h1>/g, '</h2>')));
    }
    return html`<p class="meta"><a href="#/v/viewpoints">Viewpoints</a></p><h1>${one.metadata.name}</h1>
<p class="lede">For ${(one.spec?.stakeholders || []).map((s) => sh[s]?.metadata.name || s).join(', ') || 'everyone'}: ${(one.spec?.concerns || []).join('; ')}</p>${parts}`;
  }
  return html`<h1>Viewpoints</h1><p class="lede">For each stakeholder the views that answer their concerns.</p>
${vps.map((v) => html`<section class="card"><h2>${eref('Viewpoint', v.metadata.key, v.metadata.name)}</h2>
<p><span class="meta">for</span> ${(v.spec?.stakeholders || []).map((s) => html`<a class="tag" href="#/k/stakeholders/${s}">${sh[s]?.metadata.name || s}</a>`)}</p>
<p><span class="meta">answers</span> ${(v.spec?.concerns || []).join('; ')}</p>
<p><a class="button" href="#/v/viewpoints?vp=${v.metadata.key}">Its page</a> ${(v.spec?.views || []).map((x) => html`<a class="tag" href="#/v/${x}">${viewName[x] || x}</a>`)}${(v.spec?.kinds || []).map((k) => KIND[k] ? html`<a class="tag" href="#/k/${KIND[k].folder}">${KIND[k].title}</a>` : '')}</p></section>`)}
${vps.length ? '' : html`<p class="meta">The model has no viewpoints.</p>`}`;
};

// ------------------------------------------------------------------ one kind, one entity
const SHOWN = ['status', 'type', 'ring', 'level', 'lifecycle'];

async function kindList(folder, r) {
  const k = FOLDER[folder];
  if (!k) throw new Error(`no kind keeps its entities in ${folder}`);
  if (k.kind === 'Change') return VIEWS.changes(r);
  const items = await all(k.kind);
  const s = await get(`schemas/${k.kind}.json`);
  const props = s.properties.spec?.properties || {};
  const cols = Object.keys(props).filter((f) => SHOWN.includes(f) || props[f].enum).slice(0, 3);
  const rows = items.map((e) => [html`<a href="#/k/${folder}/${e.metadata.key}">${e.metadata.name}</a>`, html`<span class="id meta">${e.metadata.key}</span>`,
    owner(e.metadata.owner), ...cols.map((c) => (props[c].enum ? chip(e.spec?.[c]) : esc(e.spec?.[c] ?? ''))), chip(e.metadata.lifecycle)]);
  return html`<h1>${k.title}</h1><p class="lede">${k.about}</p>
<p class="meta">${k.count} · ${k.layer} · from the pack ${k.pack}${k.archimate ? ` · ArchiMate ${k.archimate}` : ''} · <a href="${API}schemas/${k.kind}.json">schema</a>
${canWrite() ? html` · <a class="button" href="#/new/${folder}">New</a>` : ''}</p>
<p><input class="filter" type="search" placeholder="Filter" aria-label="Filter the list"></p>
${table(['Name', 'Key', 'Owner', ...cols, 'Lifecycle'], rows)}`;
}

async function entityPage(folder, key) {
  const k = FOLDER[folder];
  if (!k) throw new Error(`no kind keeps its entities in ${folder}`);
  if (k.kind === 'Change') return changePage(key);
  await changes();
  const e = await get(`${folder}/${key}.json`);
  const s = await get(`schemas/${k.kind}.json`);
  const mprops = s.properties.metadata.properties;
  const sprops = s.properties.spec?.properties || {};
  REFNAME = Object.fromEntries(e.relations.out.map((x) => [`${x.kind}/${x.key}`, x.name]));
  const rows = [];
  for (const f of ['responsible', 'consulted', 'informed', 'traces', 'labels']) {
    if (e.metadata[f] !== undefined) rows.push([meta(f), await value(e.metadata[f], mprops[f])]);
  }
  for (const [f, sch] of Object.entries(sprops)) {
    if (e.spec?.[f] !== undefined) rows.push([html`<span class="meta" title="${sch.description || ''}">${f}</span>`, await value(e.spec[f], sch)]);
  }
  for (const [f, v] of Object.entries(e.spec || {})) if (!sprops[f]) rows.push([meta(f), esc(JSON.stringify(v))]);
  const group = (list) => {
    const g = {};
    for (const x of list) (g[x.field] = g[x.field] || []).push(x);
    return Object.entries(g).map(([f, xs]) => [meta(f), xs.map((x) => html`${tag(x.kind)} <a href="#/k/${x.folder}/${x.key}">${x.name}</a> `)]);
  };
  const may = canEdit(e);
  return html`<p class="meta"><a href="#/k/${folder}">${k.title}</a> · ${k.layer}</p>
<h1>${e.metadata.name}</h1>
<p class="meta"><span class="id">${k.kind}/${e.metadata.key}</span> · owner ${owner(e.metadata.owner) || '—'} · ${chip(e.metadata.lifecycle || 'baseline')}
 · <a href="${INDEX.repository && !String(e.file).startsWith('db:') ? `${INDEX.repository}/blob/main/${e.file}` : `${API}${folder}/${key}.json`}">${String(e.file).startsWith('db:') ? 'JSON' : e.file}</a>
${may ? html` · <a class="button" href="#/edit/${folder}/${key}">Edit</a>` : ''}</p>
${e.metadata.description ? html`<p class="lede">${e.metadata.description}</p>` : ''}
${rows.length ? html`<div class="scroll"><table class="fields"><tbody>${rows.map(([a, b]) => html`<tr><th>${a}</th><td>${b}</td></tr>`)}</tbody></table></div>` : ''}
${e.children?.length ? html`<h2>Below it</h2><p>${e.children.map((c) => html`<a class="tag" href="#/k/${c.folder}/${c.key}">${c.name}</a>`)}</p>` : ''}
${e.relations.in.length ? html`<h2>Named by</h2>${table(['Field', 'Who'], group(e.relations.in))}` : ''}
${e.problems.length ? html`<h2 class="bad">Problems</h2>${table(['Code', 'Line', 'What'], e.problems.map((x) => [html`<span class="id">${x.code}</span>`, String(x.line || ''), x.message]))}` : ''}`;
}

async function changePage(id) {
  const c = await get(`changes/${id}.json`);
  await changes();
  const home = c.home ? await pageOf(c.home) : '';
  const decide = ME && ME.writes && ME.decides && ME.decides.length;
  return html`<p class="meta"><a href="#/v/changes">Changes</a>${c.package ? html` · package ${c.package}` : ''}</p>
<h1><span class="id">${c.id}</span> ${c.title}</h1>
<p class="meta">${chip(c.status)} · ${c.where}${home ? html` · <a href="${home}">${c.heading || c.home}</a>` : ''}${c.approval ? html` · approved ${c.approval.date} by ${c.approval.by}${c.approval.current ? '' : raw(' · <span class="bad">for an older text</span>')}` : ''}</p>
<div class="scroll"><table class="fields"><tbody>
<tr><th>${meta('today')}</th><td>${c.today}</td></tr><tr><th>${meta('target')}</th><td>${c.target}</td></tr>
<tr><th>${meta('fingerprint')}</th><td><code>${c.fingerprint}</code></td></tr></tbody></table></div>
${c.named_by.length ? html`<h2>Named by</h2><p>${c.named_by.map((x) => html`${tag(x.kind)} <a href="#/k/${x.folder}/${x.key}">${x.name}</a> `)}</p>` : ''}
<h2>Records</h2>${table(['Date', 'Status', 'By', 'Where', 'Note'], c.records.map((r) => [meta(r.date), chip(r.status), owner(r.by), r.ref, r.note]))}
${decide ? html`<h2>Decide</h2><form class="decide" data-change="${c.id}">
<label>Status <select name="status">${['approved', 'reopened', 'verified', 'withdrawn'].map((s) => html`<option>${s}</option>`)}</select></label>
<label>As <select name="by">${ME.decides.map((r) => html`<option>${r}</option>`)}</select></label>
<label>Where it was decided <input name="ref" required placeholder="a pull request, an issue, a meeting"></label>
<label>Note <input name="note"></label><button>Record it</button><output></output></form>` : ''}`;
}

async function pageView(id, anchor) {
  const pg = await get(`pages/${id}.json`);
  const side = pg.toc.filter((t) => t.level === 2 || t.level === 3).map((t) => html`<a class="l${t.level}" href="#/p/${id}#${t.anchor}">${t.text}</a>`);
  return html`<div class="cols"><article><p class="meta">${INDEX.repository ? html`<a href="${INDEX.repository}/blob/main/${pg.source}">${pg.source}</a>` : pg.source}</p>${raw(pg.html)}</article><aside class="toc">${side}</aside></div>`;
}

async function searchView(q) {
  let results = [];
  if (q) {
    if (INDEX.mode === 'live') {
      results = (await get(`search.json?q=${encodeURIComponent(q)}`, true)).results;
    } else {
      const ix = (await get('search-index.json')).entries;
      const words = q.toLowerCase().split(/\s+/).filter(Boolean);
      results = ix.filter((x) => words.every((w) => x.text.includes(w) || x.key.toLowerCase().includes(w))).slice(0, 100);
    }
  }
  return html`<h1>Search</h1><form class="search">
<input name="q" type="search" value="${q}" aria-label="Search the model" autofocus><button>Search</button></form>
${q ? table(['Kind', 'Name', 'Key'], results.map((x) => [tag(x.kind), x.kind === 'Change' ? html`<a href="#/c/${x.key}">${x.name}</a>` : html`<a href="#/k/${x.folder}/${x.key}">${x.name}</a>`, html`<span class="id meta">${x.key}</span>`])) : ''}`;
}

// ------------------------------------------------------------------ writing (the service)
function canWrite() { return !!(ME && ME.writes); }
function canEdit(e) {
  if (!canWrite()) return false;
  if (ME.admin) return true;
  const mine = new Set(ME.roles || []);
  const m = e.metadata;
  return mine.has(m.owner) || (m.responsible || []).some((x) => mine.has(x));
}

async function editForm(folder, key) {
  const k = FOLDER[folder];
  if (!k || !canWrite()) throw new Error('editing needs the service, signed in');
  const s = await get(`schemas/${k.kind}.json`);
  const e = key ? await get(`${folder}/${key}.json`, true) : { metadata: { key: '', name: '' }, spec: {} };
  const field = (path, name, sch, v, required) => {
    const id = `f-${path.join('-')}`;
    const lab = html`<label for="${id}">${name}${required ? ' *' : ''} <span class="meta">${sch.description || ''}</span></label>`;
    const val = v === undefined || v === null ? '' : v;
    if (sch.enum) return html`${lab}<select id="${id}" data-path="${path.join('.')}" data-type="text"><option value=""></option>${sch.enum.map((x) => html`<option ${x === val ? 'selected' : ''}>${x}</option>`)}</select>`;
    if (sch.type === 'integer' || sch.type === 'number') return html`${lab}<input id="${id}" type="number" data-path="${path.join('.')}" data-type="${sch.type}" value="${val}"${sch.minimum !== undefined ? html` min="${sch.minimum}"` : ''}${sch.maximum !== undefined ? html` max="${sch.maximum}"` : ''}>`;
    if (sch.type === 'boolean') return html`${lab}<input id="${id}" type="checkbox" data-path="${path.join('.')}" data-type="boolean" ${val === true ? 'checked' : ''}>`;
    if (sch.type === 'array' && sch.items?.type !== 'object') return html`${lab}<input id="${id}" data-path="${path.join('.')}" data-type="list" value="${(val || []).join(', ')}" placeholder="a, b, c">`;
    if (sch.type === 'object' || sch.type === 'array') return html`${lab}<textarea id="${id}" rows="4" data-path="${path.join('.')}" data-type="json">${val === '' ? '' : JSON.stringify(val, null, 1)}</textarea>`;
    const long = ['description', 'why', 'definition', 'statement', 'rationale', 'target', 'today'].includes(name);
    return long ? html`${lab}<textarea id="${id}" rows="3" data-path="${path.join('.')}" data-type="text">${val}</textarea>`
      : html`${lab}<input id="${id}" data-path="${path.join('.')}" data-type="text" value="${val}"${name === 'key' && key ? ' readonly' : ''}>`;
  };
  const mprops = s.properties.metadata.properties;
  const mreq = s.properties.metadata.required || [];
  const sprops = s.properties.spec?.properties || {};
  const sreq = s.properties.spec?.required || [];
  return html`<p class="meta"><a href="#/k/${folder}">${k.title}</a></p><h1>${key ? `Edit ${e.metadata.name}` : `New ${k.kind}`}</h1>
<form class="edit" data-folder="${folder}" data-key="${key || ''}" data-etag="${e.etag || ''}" data-kind="${k.kind}">
<fieldset><legend>metadata</legend>${Object.entries(mprops).filter(([f]) => f !== 'labels').map(([f, sch]) => field(['metadata', f], f, sch, e.metadata[f], mreq.includes(f)))}</fieldset>
${Object.keys(sprops).length ? html`<fieldset><legend>spec</legend>${Object.entries(sprops).map(([f, sch]) => field(['spec', f], f, sch, e.spec?.[f], sreq.includes(f)))}</fieldset>` : ''}
<p><button>${key ? 'Save' : 'Create'}</button>${key ? html` <button type="button" class="danger" data-delete>Delete</button>` : ''} <output></output></p></form>`;
}

function readForm(form) {
  const doc = { apiVersion: 'checkli/v1', kind: form.dataset.kind, metadata: {}, spec: {} };
  for (const el of form.querySelectorAll('[data-path]')) {
    const [part, f] = el.dataset.path.split('.');
    let v;
    const t = el.dataset.type;
    if (t === 'boolean') v = el.checked;
    else if (t === 'list') v = el.value.split(',').map((x) => x.trim()).filter(Boolean);
    else if (t === 'json') v = el.value.trim() ? JSON.parse(el.value) : undefined;
    else if (t === 'integer' || t === 'number') v = el.value === '' ? undefined : Number(el.value);
    else v = el.value.trim();
    if (v === undefined || v === '' || (Array.isArray(v) && !v.length)) continue;
    doc[part][f] = v;
  }
  if (!Object.keys(doc.spec).length) delete doc.spec;
  return doc;
}

function said(out, res) {
  const d = res.data || {};
  if (res.status === 202 && d.proposal) {
    out.innerHTML = String(html`Proposed on the branch <code>${d.proposal.branch}</code>${d.proposal.open ? html`: <a href="${d.proposal.open}">open the pull request</a>` : ''}.`);
    return true;
  }
  if (res.status < 300) { out.textContent = 'Saved.'; return true; }
  const probs = (d.problems || []).map((p) => `${p.code}: ${p.message}`).join('; ');
  out.innerHTML = String(html`<span class="bad">${d.error || res.status}${probs ? ': ' + probs : ''}</span>`);
  return false;
}

function bind() {
  for (const el of $main.querySelectorAll('input.filter')) {
    el.addEventListener('input', () => {
      const q = el.value.toLowerCase();
      for (const tr of $main.querySelectorAll('tbody tr')) tr.hidden = !tr.textContent.toLowerCase().includes(q);
    });
  }
  for (const el of $main.querySelectorAll('select[data-go]')) {
    el.addEventListener('change', () => { location.hash = el.value ? el.dataset.go + encodeURIComponent(el.value) : el.dataset.go.split('?')[0]; });
  }
  for (const form of $main.querySelectorAll('form.search')) {
    form.addEventListener('submit', (ev) => { ev.preventDefault(); location.hash = `#/search?q=${encodeURIComponent(form.q.value)}`; });
  }
  for (const form of $main.querySelectorAll('form.edit')) {
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const out = form.querySelector('output');
      let doc;
      try { doc = readForm(form); } catch (err) { out.textContent = `JSON: ${err.message}`; return; }
      const key = form.dataset.key || doc.metadata.key;
      const headers = form.dataset.key ? { 'If-Match': form.dataset.etag } : { 'If-None-Match': '*' };
      const res = await send('PUT', `${form.dataset.folder}/${key}.json`, doc, headers);
      if (said(out, res) && res.status < 300) { cache.clear(); CHANGES = null; location.hash = `#/k/${form.dataset.folder}/${key}`; }
    });
    const del = form.querySelector('[data-delete]');
    if (del) {
      del.addEventListener('click', async () => {
        if (!confirm(`Delete ${form.dataset.key}?`)) return;
        const res = await send('DELETE', `${form.dataset.folder}/${form.dataset.key}.json`, undefined, { 'If-Match': form.dataset.etag });
        if (said(form.querySelector('output'), res) && res.status < 300) { cache.clear(); location.hash = `#/k/${form.dataset.folder}`; }
      });
    }
  }
  for (const form of $main.querySelectorAll('form.decide')) {
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const body = { change: form.dataset.change, status: form.status.value, by: form.by.value, ref: form.ref.value, note: form.note.value };
      const res = await send('POST', 'records.json', body);
      if (said(form.querySelector('output'), res) && res.status < 300) { cache.clear(); CHANGES = null; show(); }
    });
  }
}

// ------------------------------------------------------------------ the frame
let mermaidP = null;
function mermaid() {
  if (!mermaidP) {
    mermaidP = import('https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs').then((m) => {
      m.default.initialize({ startOnLoad: false, theme: 'dark', securityLevel: 'strict' });
      return m.default;
    });
  }
  return mermaidP;
}

function navigation() {
  const core = INDEX.views.filter((v) => v.pack === 'core');
  const more = INDEX.views.filter((v) => v.pack !== 'core');
  const link = (href, text) => html`<a href="${href}">${text}</a>`;
  $nav.innerHTML = String(html`${core.map((v) => link(v.view === 'overview' ? '#/' : `#/v/${v.view}`, v.title))}${link('#/kinds', 'Kinds')}${link('#/search', 'Search')}`);
  const $packs = document.getElementById('packs');
  if (more.length) {
    $packs.innerHTML = String(html`${INDEX.packs.filter((p) => p.pack !== 'core').map((p) => {
      const mine = more.filter((v) => v.pack === p.pack);
      return mine.length ? html`<span class="pk">${p.pack}</span>${mine.map((v) => link(`#/v/${v.view}`, v.title))}` : '';
    })}`);
    $packs.hidden = false;
  }
  const who = document.getElementById('who');
  if (who && ME) who.innerHTML = String(html`<span class="meta">${ME.user || 'not signed in'}${ME.writes ? ' · can edit' : ''}</span>${ME.login && !ME.user ? html` <a href="${ME.login}">Sign in</a>` : ''}${ME.logout && ME.user ? html` <a href="${ME.logout}">Sign out</a>` : ''}`);
}

async function show() {
  const r = route(location.hash);
  let body;
  try {
    if (!r.name) body = await VIEWS.overview(r);
    else if (r.name === 'v' && VIEWS[r.parts[0]]) body = await VIEWS[r.parts[0]](r);
    else if (r.name === 'kinds') body = await VIEWS.kinds(r);
    else if (r.name === 'k' && r.parts.length === 1) body = await kindList(r.parts[0], r);
    else if (r.name === 'k') body = await entityPage(r.parts[0], r.parts.slice(1).join('/'));
    else if (r.name === 'c') body = await changePage(r.parts.join('/'));
    else if (r.name === 'p') body = await pageView(r.parts[0], r.anchor);
    else if (r.name === 'search') body = await searchView(r.query.q || '');
    else if (r.name === 'edit') body = await editForm(r.parts[0], r.parts[1]);
    else if (r.name === 'new') body = await editForm(r.parts[0], '');
    else throw new Error(`nothing at ${location.hash}`);
  } catch (err) {
    body = html`<h1>Not here</h1><p class="meta">${err.message}</p><p><a href="#/">Back to the overview</a></p>`;
  }
  $main.innerHTML = String(body);
  const here = location.hash || '#/';
  for (const a of document.querySelectorAll('header nav a')) {
    const h = a.getAttribute('href');
    if (h === here.split('?')[0] || (h !== '#/' && here.startsWith(h + '/'))) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  }
  const h1 = $main.querySelector('h1');
  document.title = `${h1 ? h1.textContent : 'Checkli'} · ${INDEX.name}`;
  bind();
  const nodes = $main.querySelectorAll('pre.mermaid');
  if (nodes.length) {
    try { await (await mermaid()).run({ nodes }); } catch (err) { console.warn('mermaid', err); }
  }
  if (r.anchor) document.getElementById(r.anchor)?.scrollIntoView();
  else window.scrollTo(0, 0);
}

async function boot() {
  try {
    INDEX = await get('index.json');
  } catch (err) {
    let me = null;
    try { me = await get('me.json'); } catch { me = null; }
    $main.innerHTML = String(me && !me.user && err.message.startsWith('401')
      ? html`<h1>Sign in</h1><p class="lede">This model is for those who sign in.</p>${me.login ? html`<p><a class="button" href="${me.login}?next=${encodeURIComponent('/' + location.hash)}">Sign in</a></p>` : html`<p class="meta">Sign in through the company's sign-in page.</p>`}`
      : html`<h1>No model here</h1><p class="meta">${err.message}</p>`);
    return;
  }
  for (const k of INDEX.kinds) { KIND[k.kind] = k; FOLDER[k.folder] = k; }
  if (INDEX.mode === 'live') { try { ME = await get('me.json'); } catch { ME = null; } }
  if (KIND.Team?.count) for (const t of await all('Team')) OWNERS.teams.add(t.metadata.key);
  document.getElementById('brand').lastChild.textContent = ` ${INDEX.name}`;
  document.getElementById('foot').textContent = `${INDEX.mode === 'live' ? `Live from the ${INDEX.store}` : 'Written by checkli build'} ${INDEX.version} · ${INDEX.ran}`;
  navigation();
  window.addEventListener('hashchange', show);
  show();
}

boot();
