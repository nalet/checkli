// Checkli's UI: the parts without a page. Escaping, routes, colours, and the diagrams
// written from the model: Mermaid text for flows and maps, SVG for charts. Every value
// that comes from the model goes through esc(), or through html`…`, which escapes
// what it is given unless it is raw() already.

export const esc = (v) => String(v ?? '').replace(/[&<>"']/g,
  (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

export class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
export const raw = (s) => new Raw(s);

function part(v) {
  if (v instanceof Raw) return v.s;
  if (Array.isArray(v)) return v.map(part).join('');
  if (v === null || v === undefined || v === false) return '';
  return esc(v);
}

export function html(strings, ...vals) {
  let out = strings[0];
  vals.forEach((v, i) => { out += part(v) + strings[i + 1]; });
  return raw(out);
}

export const COLOUR = {
  proposed: '#AEB8C2', approved: '#58A6FF', built: '#2EA043', verified: '#E6E6E6', withdrawn: '#F85149',
  partial: '#F2B233', no: '#7B8597', active: '#2EA043', deprecated: '#F2B233', retired: '#7B8597',
  planned: '#58A6FF', external: '#AEB8C2', baseline: '#AEB8C2', transition: '#F2B233', target: '#58A6FF',
  core: '#58A6FF', supporting: '#2EA043', generic: '#7B8597', adopt: '#2EA043', trial: '#58A6FF',
  assess: '#F2B233', hold: '#F85149', retire: '#7B8597', accepted: '#2EA043', superseded: '#7B8597',
  rejected: '#F85149', running: '#58A6FF', done: '#2EA043', stopped: '#F85149', reopened: '#F2B233', waived: '#F2B233',
};
export const colour = (s) => COLOUR[s] || '#AEB8C2';

// '#/k/capabilities/x' -> {name: 'k', parts: ['capabilities', 'x'], anchor: '', query: {}}
// '#/p/spec/register#11-x' -> {name: 'p', parts: ['spec/register'], anchor: '11-x'}
export function route(hash) {
  let h = (hash || '').replace(/^#\/?/, '');
  let anchor = '';
  const a = h.indexOf('#');
  if (a >= 0) { anchor = h.slice(a + 1); h = h.slice(0, a); }
  const q = h.indexOf('?');
  const query = {};
  if (q >= 0) {
    for (const kv of h.slice(q + 1).split('&')) {
      const [k, v = ''] = kv.split('=');
      if (k) query[decodeURIComponent(k)] = decodeURIComponent(v.replace(/\+/g, ' '));
    }
    h = h.slice(0, q);
  }
  const bits = h.split('/').filter(Boolean).map(decodeURIComponent);
  const name = bits.shift() || '';
  const parts = name === 'p' ? [bits.join('/')] : bits;
  return { name, parts, anchor, query };
}

// ------------------------------------------------------------------- Mermaid
export const mid = (prefix, key) => prefix + String(key || '').replace(/\W/g, '_');
export const label = (text) => '"' + String(text ?? '').replace(/"/g, '#quot;').replace(/[\n\r]+/g, ' ') + '"';

// a level-1 process: its steps in order, each step's own steps as a subgraph
export function processFlow(steps, kids) {
  const lines = ['flowchart LR'];
  for (const s of steps) {
    const sub = kids(s.metadata.key);
    if (sub.length) {
      lines.push(`  subgraph ${mid('s_', s.metadata.key)}[${label(s.metadata.name)}]`, '    direction LR');
      for (const x of sub) lines.push(`    ${mid('n_', x.metadata.key)}[${label(x.metadata.name)}]`);
      sub.slice(1).forEach((x, i) => lines.push(`    ${mid('n_', sub[i].metadata.key)} --> ${mid('n_', x.metadata.key)}`));
      lines.push('  end');
    } else {
      lines.push(`  ${mid('s_', s.metadata.key)}[${label(s.metadata.name)}]`);
    }
  }
  steps.slice(1).forEach((x, i) => lines.push(`  ${mid('s_', steps[i].metadata.key)} --> ${mid('s_', x.metadata.key)}`));
  return lines.join('\n');
}

// provider -> consumer, one edge a pair with the names of the contracts between them
export function contractMap(contracts, names) {
  const edges = new Map();
  const used = new Set();
  for (const c of contracts) {
    const s = c.spec || {};
    for (const to of s.consumers || []) {
      const k = `${s.provider}|${to}`;
      if (!edges.has(k)) edges.set(k, []);
      edges.get(k).push(c.metadata.name);
      used.add(s.provider); used.add(to);
    }
  }
  const lines = ['flowchart LR'];
  for (const k of [...used].filter(Boolean).sort()) lines.push(`  ${mid('c_', k)}[${label(names[k] || k)}]`);
  for (const [k, list] of edges) {
    const [a, b] = k.split('|');
    lines.push(`  ${mid('c_', a)} -->|${label(list.join(', '))}| ${mid('c_', b)}`);
  }
  return lines.join('\n');
}

const SHORT = {
  'open-host-service': 'OHS', 'published-language': 'PL', conformist: 'CF', 'anticorruption-layer': 'ACL',
  'customer-supplier': 'C/S', partnership: 'P', 'shared-kernel': 'SK', 'separate-ways': 'SW',
};
const UP = ['open-host-service', 'published-language'];
const DOWN = ['conformist', 'anticorruption-layer'];

// the context map: contexts as nodes, a contract between two contexts as an edge, upstream to downstream
export function contextMap(contexts, contracts, contextOf, subdomains) {
  const lines = ['flowchart LR'];
  for (const bc of contexts) {
    const sd = subdomains[bc.spec?.subdomain];
    const type = sd ? ` · ${sd.spec?.type}` : '';
    lines.push(`  ${mid('x_', bc.metadata.key)}[${label(bc.metadata.name + type)}]`);
  }
  const seen = new Set();
  for (const c of contracts) {
    const up = contextOf[c.spec?.provider];
    if (!up) continue;
    const pats = c.spec?.pattern || [];
    for (const consumer of c.spec?.consumers || []) {
      const down = contextOf[consumer];
      if (!down || down === up) continue;
      const k = `${up}|${down}|${c.metadata.key}`;
      if (seen.has(k)) continue;
      seen.add(k);
      const u = ['U', ...pats.filter((p) => UP.includes(p)).map((p) => SHORT[p])].join(',');
      const d = ['D', ...pats.filter((p) => DOWN.includes(p)).map((p) => SHORT[p])].join(',');
      const rel = pats.filter((p) => !UP.includes(p) && !DOWN.includes(p)).map((p) => SHORT[p]).join(' ');
      const symmetric = pats.some((p) => ['partnership', 'shared-kernel', 'separate-ways'].includes(p));
      const text = symmetric ? `${rel} · ${c.metadata.name}` : `[${u}] ${rel ? rel + ' ' : ''}[${d}] · ${c.metadata.name}`;
      lines.push(`  ${mid('x_', up)} ${symmetric ? '<-->' : '-->'}|${label(text)}| ${mid('x_', down)}`);
    }
  }
  return lines.join('\n');
}

// ------------------------------------------------------------------------ SVG
// the core domain chart: complexity across, differentiation up, one dot a subdomain
export function scatter(points, w = 560, hgt = 400) {
  const pad = 48;
  const x = (v) => pad + ((v - 0.5) / 5) * (w - pad * 1.5);
  const y = (v) => hgt - pad - ((v - 0.5) / 5) * (hgt - pad * 1.5);
  let s = `<svg viewBox="0 0 ${w} ${hgt}" role="img" aria-label="The core domain chart: each subdomain by complexity and differentiation" class="chart">`;
  s += `<line x1="${x(3)}" y1="${y(0.5)}" x2="${x(3)}" y2="${y(5.5)}" class="mid"/><line x1="${x(0.5)}" y1="${y(3)}" x2="${x(5.5)}" y2="${y(3)}" class="mid"/>`;
  for (let i = 1; i <= 5; i++) {
    s += `<text x="${x(i)}" y="${hgt - pad + 18}" class="tick">${i}</text><text x="${pad - 18}" y="${y(i) + 4}" class="tick">${i}</text>`;
  }
  s += `<text x="${w / 2}" y="${hgt - 8}" class="axis">model complexity →</text>`;
  s += `<text x="14" y="${hgt / 2}" class="axis" transform="rotate(-90 14 ${hgt / 2})">business differentiation →</text>`;
  s += `<text x="${x(5.4)}" y="${y(5.3)}" class="zone" text-anchor="end">core</text><text x="${x(0.6)}" y="${y(0.7)}" class="zone">generic</text>`;
  const seen = {};
  for (const p of points) {
    const k = `${p.x},${p.y}`;
    const n = (seen[k] = (seen[k] || 0) + 1) - 1;
    const cx = x(p.x) + n * 9, cy = y(p.y) - n * 9;
    s += `<a href="${esc(p.href)}"><circle cx="${cx}" cy="${cy}" r="7" fill="${colour(p.type)}"><title>${esc(p.name)}: ${esc(p.type)}, complexity ${p.x}, differentiation ${p.y}</title></circle>`;
    s += `<text x="${cx + 11}" y="${cy + 4}" class="dot">${esc(p.name)}</text></a>`;
  }
  return s + '</svg>';
}

export const RINGS = ['adopt', 'trial', 'assess', 'hold', 'retire'];

// the standards as a radar: rings from adopt (inside) to retire, a quarter a category
export function radar(items, size = 560) {
  const c = size / 2, outer = c - 70, step = outer / RINGS.length;
  const cats = [...new Set(items.map((i) => i.category || 'other'))].sort().slice(0, 8);
  let s = `<svg viewBox="0 0 ${size} ${size}" role="img" aria-label="The standards by ring, from adopt in the middle to retire at the edge" class="chart radar">`;
  RINGS.forEach((r, i) => {
    s += `<circle cx="${c}" cy="${c}" r="${step * (RINGS.length - i)}" class="ring r${RINGS.length - 1 - i}"/>`;
  });
  const start = -Math.PI / 2;
  cats.forEach((cat, i) => {
    const a = start + (i / cats.length) * 2 * Math.PI;
    if (cats.length > 1) s += `<line x1="${c}" y1="${c}" x2="${c + Math.cos(a) * outer}" y2="${c + Math.sin(a) * outer}" class="mid"/>`;
    const la = start + ((i + 0.5) / cats.length) * 2 * Math.PI;
    const x = c + Math.cos(la) * (outer + 14), y = c + Math.sin(la) * (outer + 14) + 4;
    const anchor = Math.cos(la) > 0.25 ? 'start' : Math.cos(la) < -0.25 ? 'end' : 'middle';
    s += `<text x="${x}" y="${y}" class="axis" text-anchor="${anchor}">${esc(cat)}</text>`;
  });
  const placed = {};
  for (const it of items) {
    const ring = Math.max(0, RINGS.indexOf(it.ring));
    const ci = Math.max(0, cats.indexOf(it.category || 'other'));
    const k = `${ring}.${ci}`;
    const n = placed[k] = (placed[k] || 0) + 1;
    const a = start + ((ci + 0.2 + ((n * 0.29) % 0.6)) / cats.length) * 2 * Math.PI;
    const rad = step * ring + step * (ring ? 0.3 + ((n * 0.37) % 0.45) : 0.5 + ((n * 0.23) % 0.35));
    const x = c + Math.cos(a) * rad, y = c + Math.sin(a) * rad;
    s += `<a href="${esc(it.href)}"><circle cx="${x}" cy="${y}" r="6" fill="${colour(it.ring)}"><title>${esc(it.name)}: ${esc(it.ring)}</title></circle>`;
    s += `<text x="${x + 9}" y="${y + 4}" class="dot">${esc(it.name)}</text></a>`;
  }
  return s + '</svg>';
}

// the risks as a 5 × 5 grid: likelihood up, impact across
export function heat(risks) {
  const cells = {};
  for (const r of risks) {
    const k = `${r.spec?.likelihood}.${r.spec?.impact}`;
    (cells[k] = cells[k] || []).push(r);
  }
  let out = '<table class="heat" aria-label="Risks by likelihood and impact"><thead><tr><th>likelihood \\ impact</th>';
  for (let i = 1; i <= 5; i++) out += `<th>${i}</th>`;
  out += '</tr></thead><tbody>';
  for (let l = 5; l >= 1; l--) {
    out += `<tr><th>${l}</th>`;
    for (let i = 1; i <= 5; i++) {
      const score = l * i;
      const cls = score >= 15 ? 'hi' : score >= 8 ? 'md' : 'lo';
      const here = cells[`${l}.${i}`] || [];
      out += `<td class="${cls}">${here.map((r) => `<a href="#/k/risks/${esc(r.metadata.key)}">${esc(r.metadata.name)}</a>`).join('<br>')}</td>`;
    }
    out += '</tr>';
  }
  return out + '</tbody></table>';
}
