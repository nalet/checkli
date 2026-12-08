"""The domain-driven design pack: the problem space in domains and subdomains (core,
supporting, generic), the solution space in bounded contexts owned by teams, the
ubiquitous language of each context, the context map made of contracts with their
patterns, and aggregates and domain events."""
import os
import re

from ..kinds import Kind, choice, ref, refs, text, texts, whole

NAME = 'ddd'
ABOUT = 'domains and subdomains, bounded contexts, the ubiquitous language, the context map, aggregates and domain events'
NEEDS = ['enterprise']

UPSTREAM = ['open-host-service', 'published-language']
DOWNSTREAM = ['conformist', 'anticorruption-layer']
RELATIONSHIP = ['customer-supplier', 'partnership', 'shared-kernel', 'separate-ways']
SYMMETRIC = ['partnership', 'shared-kernel', 'separate-ways']
PATTERNS = RELATIONSHIP + UPSTREAM + DOWNSTREAM

KINDS = [
    Kind('Domain', 'domains', NAME, 'strategy', 'A sphere of knowledge and activity the business works in.',
         {}, archimate='Grouping', title='Domains'),
    Kind('Subdomain', 'subdomains', NAME, 'strategy',
         'A part of a domain with problems of its own: core (it sets the business apart), supporting or generic.',
         {'domain': ref('Domain', 'the domain it is part of'),
          'type': choice(['core', 'supporting', 'generic'], 'core sets the business apart; generic is the same everywhere'),
          'complexity': whole('how hard its model is, 1 to 5', 1, 5),
          'differentiation': whole('how much it sets the business apart, 1 to 5', 1, 5),
          'capabilities': refs('Capability', 'the capabilities it groups')},
         required=('domain', 'type'), archimate='Grouping', title='Subdomains'),
    Kind('BoundedContext', 'bounded-contexts', NAME, 'application',
         'Where one model and its language hold: it serves a subdomain, a team owns it, components implement it.',
         {'subdomain': ref('Subdomain', 'the subdomain it serves'),
          'components': refs('Component', 'the components that implement it')},
         required=('subdomain',), archimate='ApplicationCollaboration', title='Bounded contexts'),
    Kind('Term', 'terms', NAME, 'business', "A word of a context's ubiquitous language: what it means there, and the words to avoid.",
         {'context': ref('BoundedContext', 'the context whose language it is'),
          'definition': text('what it means in this context'),
          'avoid': texts('words not to use for it, in the code or on the screens')},
         required=('context', 'definition'), owner='optional', archimate='Meaning', title='Terms'),
    Kind('Aggregate', 'aggregates', NAME, 'application', "A context's model of a business object, kept consistent as one.",
         {'context': ref('BoundedContext', 'the context it belongs to'),
          'models': ref('BusinessObject', 'the business object it models'),
          'invariants': texts('what always holds inside it'),
          'commands': texts('what it is asked to do'),
          'events': refs('DomainEvent', 'what it publishes')},
         required=('context',), owner='optional', archimate='DataObject', title='Aggregates'),
    Kind('DomainEvent', 'domain-events', NAME, 'application', 'Something that happened in a context, which others may react to.',
         {'publisher': ref('BoundedContext', 'the one context that publishes it'),
          'schema': ref('file', 'the file that defines its payload'),
          'consumers': refs('BoundedContext', 'the contexts that react to it')},
         required=('publisher',), owner='optional', archimate='BusinessEvent', title='Domain events'),
]

EXTEND = {
    'Contract': {'pattern': {'type': 'array', 'items': {'type': 'string', 'enum': PATTERNS},
                             'description': 'its patterns on the context map; the provider is upstream'}},
}

VIEWS = [('context-map', 'Context map'), ('core-domain-chart', 'Core domain chart'), ('glossary', 'Glossary')]

WORDS = {
    'bounded context': 'Where one model and its language hold. Outside it, the same word may mean something else.',
    'subdomain': 'A part of the business with problems of its own: core, supporting or generic.',
    'core subdomain': 'What sets the business apart. Build it; buy the generic.',
    'ubiquitous language': "The words a context's people and code share, each with one meaning there.",
    'context map': 'The contexts and how they relate: who is upstream, and the pattern each relation follows.',
    'aggregate': 'A cluster of objects kept consistent as one, the model of a business object in one context.',
    'domain event': 'Something that happened, published by one context.',
    'open host service': 'The upstream offers one protocol to all its consumers.',
    'published language': 'A documented language the contexts exchange, such as a schema.',
    'customer–supplier': 'The downstream is a customer: the upstream plans for its needs.',
    'conformist': 'The downstream takes the upstream model as it is.',
    'anticorruption layer': 'The downstream translates the upstream model into its own.',
    'shared kernel': 'Two contexts share part of a model, and both teams own it.',
    'partnership': 'Two contexts succeed or fail together and plan together.',
    'separate ways': 'No integration: each context does it on its own.',
}

TEMPLATE = [
    ('Team', 'core-team', 'The core team', None, {'roles': ['builder']}, {}),
    ('Domain', 'delivery-domain', 'Delivery', 'owner', {}, {}),
    ('Subdomain', 'change-control', 'Change control', 'owner',
     {'domain': 'delivery-domain', 'type': 'core', 'complexity': 4, 'differentiation': 4, 'capabilities': ['checks-in-ci']}, {}),
    ('BoundedContext', 'register', 'The register', 'core-team', {'subdomain': 'change-control'}, {}),
    ('Term', 'change', 'Change', None, {'context': 'register', 'definition': 'a numbered difference between what is built and the target',
                                         'avoid': ['ticket']}, {}),
]


def context_of(m):
    """{component key: context}"""
    out = {}
    for bc in m.all('BoundedContext'):
        for c in bc.list('components'):
            out.setdefault(c, bc)
    return out


def contract_contexts(m, c, of=None):
    """-> (the provider's context, [the consumers' contexts]) for a contract"""
    of = of if of is not None else context_of(m)
    up = of.get(c.get('provider'))
    down = [of[x] for x in c.list('consumers') if x in of]
    return up, down


def rules(m, p):
    of = context_of(m)
    seen_in = {}
    for bc in m.all('BoundedContext'):
        if bc.owner and not m.get('Team', bc.owner):
            m.problem(bc, 'owner', 'CK-DDD-001', f'{bc.owner} is no team: a bounded context is owned by a team')
        for c in bc.list('components'):
            if c in seen_in and seen_in[c] is not bc:
                m.problem(bc, 'components', 'CK-DDD-009', f'{c} implements {seen_in[c].key} too: a component is in one context')
            seen_in.setdefault(c, bc)
            comp = m.get('Component', c)
            if comp and bc.owner and comp.owner and comp.owner != bc.owner:
                m.problem(comp, 'owner', 'CK-DDD-008', f'it implements {bc.key}, which {bc.owner} owns, and {comp.owner} owns it: '
                                                       'the team that owns a context owns its components')
    for c in m.all('Contract'):
        up, downs = contract_contexts(m, c, of)
        between = up is not None and any(d is not up for d in downs)
        pats = c.list('pattern')
        if between and not pats and c.lifecycle != 'retired':
            m.problem(c, 'pattern', 'CK-DDD-002', f'it is between the contexts {up.key} and '
                                                  f'{", ".join(d.key for d in downs if d is not up)}, and names no pattern')
        rel = [x for x in pats if x in RELATIONSHIP]
        if len(rel) > 1:
            m.problem(c, 'pattern', 'CK-DDD-004', f'{" and ".join(rel)}: a relation is one of {", ".join(RELATIONSHIP)}')
        if any(x in SYMMETRIC for x in rel) and any(x in UPSTREAM + DOWNSTREAM for x in pats):
            m.problem(c, 'pattern', 'CK-DDD-004', f'{rel[0]} is symmetric: it has no upstream or downstream patterns')
        if 'conformist' in pats and 'anticorruption-layer' in pats:
            m.problem(c, 'pattern', 'CK-DDD-004', 'conformist and anticorruption layer: the downstream either takes the model or translates it')
        if 'shared-kernel' in pats and between:
            teams = {up.owner} | {d.owner for d in downs}
            named = {c.owner} | set(c.meta.get('responsible', []))
            missing = sorted(t for t in teams if t and t not in named)
            if missing:
                m.problem(c, 'owner', 'CK-DDD-003', f'a shared kernel, and {", ".join(missing)} is neither its owner nor responsible: '
                                                    'both teams own a shared kernel')
    terms = {}
    for t in m.all('Term'):
        k = (t.get('context'), t.name.strip().lower())
        if k in terms:
            m.problem(t, 'name', 'CK-DDD-005', f'"{t.name}" is defined twice in {t.get("context")}: also {terms[k].key}')
        terms.setdefault(k, t)
    for sd in m.all('Subdomain'):
        if sd.get('type') != 'core':
            continue
        comps = [m.get('Component', c) for bc in m.all('BoundedContext') if bc.get('subdomain') == sd.key for c in bc.list('components')]
        comps = [c for c in comps if c]
        if comps and all(c.get('sourcing') in ('buy', 'saas') or c.get('status') == 'external' for c in comps):
            m.problem(sd, 'type', 'CK-DDD-007', 'a core subdomain served only by bought or external components: '
                                                'build the core, buy the generic')
    words(m, p)


def words(m, p):
    """a word to avoid, found in the code of the context's components"""
    by_context = {}
    for t in m.all('Term'):
        for w in t.list('avoid'):
            by_context.setdefault(t.get('context'), []).append((w, t))
    for ctx, pairs in by_context.items():
        bc = m.get('BoundedContext', ctx)
        if not bc:
            continue
        rx = [(re.compile(r'(?<![A-Za-z0-9_])' + re.escape(w) + r'(?![A-Za-z0-9_])', re.I), w, t) for w, t in pairs]
        for c in bc.list('components'):
            comp = m.get('Component', c)
            code = comp.get('code') if comp else None
            if not code:
                continue
            for path in _files(p.path(code)):
                rel = p.rel(path)
                try:
                    with open(path, encoding='utf-8') as f:
                        lines = f.read().split('\n')
                except (UnicodeDecodeError, OSError):
                    continue
                for no, line in enumerate(lines, 1):
                    for r, w, t in rx:
                        if r.search(line):
                            p.problem(rel, no, 'CK-DDD-006', f'"{w}", a word {ctx} avoids: its language says "{t.name}"', t.key)


def _files(path, limit=2000):
    if os.path.isfile(path):
        return [path]
    out = []
    for d, dirs, files in os.walk(path):
        dirs[:] = [x for x in dirs if not x.startswith('.') and x not in ('node_modules', '__pycache__', 'dist', 'build')]
        for f in sorted(files):
            if os.path.getsize(os.path.join(d, f)) < 1_000_000:
                out.append(os.path.join(d, f))
            if len(out) >= limit:
                return out
    return out
