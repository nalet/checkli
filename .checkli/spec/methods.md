# 11 Methods: domain-driven design and TOGAF

Checkli speaks the methods architects and teams already use, without
becoming one of them: a method comes as a pack of kinds, rules, views and
templates, and a project names the packs it uses. The reasons and the mapping
are in [ADR-0002](../../docs/decisions/0002-domain-driven-design-and-togaf.md).

## 11.1 Packs

A pack brings kinds with their schemas, the fields it adds to the kinds of
other packs, rules for the checks, views on the site, the examples `init`
writes, and the method's words for the glossary. A project names its packs in
the configuration (`[model] packs = ["ddd", "togaf"]`) or with
`checkli init --pack`; a pack brings the packs it needs. Four come with
Checkli: `core`, always there and method-neutral, `enterprise`, `ddd` and
`togaf`, the last two needing `enterprise`.

## 11.2 Domain-driven design

Domains and subdomains say where the business's problems are: core,
supporting or generic, each with its complexity and how much it sets the
business apart, and the capabilities it groups. A bounded context serves one
subdomain, is owned by one team and implemented by components that team owns;
its ubiquitous language is a set of terms, each with its definition and the
words to avoid, and a word to avoid found in the code of its components is a
problem. The context map is made of the contracts between contexts, each
naming its patterns: a relation (customer–supplier, partnership, shared kernel
or separate ways), and on the provider's side, upstream, an open host service
or a published language, on the consumer's side, downstream, a conformist or an
anticorruption layer. Aggregates are a context's model of a business object; a
domain event has one publishing context. Context maps go out and in as the
Context Mapper language (CML).

## 11.3 TOGAF

Principles, the standards with their lifecycle, transition architectures over
the work packages, stakeholders with their concerns and the viewpoints that
answer them. Every entity has a lifecycle: baseline, transition, target or
retired, so the baseline and target landscapes and the gap between them are
views. The ADM comes as a template of processes, each phase saying which part
of Checkli serves it.

## 11.4 Where the two meet

A subdomain groups capabilities; a bounded context serves a subdomain and is
implemented by application components; each context models a business object
as its own aggregate; a contract is both TOGAF's agreement and DDD's
relationship on the context map; the team that owns a context owns its
components.

## 11.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 11.C1 | Packs | CLI | the kinds are fixed | section 11.1: a pack's kinds, the fields it adds to other kinds, rules, views, templates and words; `[model] packs`; a pack brings the packs it needs; `checkli init --pack`; core, enterprise, ddd and togaf ship with Checkli | approved |
| 11.C2 | Domains and subdomains | CLI, Pages | nothing | section 11.2: kinds `Domain` and `Subdomain` (core, supporting, generic; complexity and differentiation 1 to 5; the capabilities it groups); the core domain chart | approved |
| 11.C3 | Bounded contexts | CLI, Pages | components only | section 11.2: kind `BoundedContext`: its subdomain, its owner a team, the components that implement it | approved |
| 11.C4 | The ubiquitous language | CLI, Pages | nothing | section 11.2: kind `Term` per context, with its definition and the words to avoid; a glossary per context with the method's words; a word to avoid found in the code of the context's components is a problem with its line | approved |
| 11.C5 | The context map | CLI, Pages | contracts without a pattern | section 11.2: a contract names its patterns, the provider upstream; the context map drawn from the contracts between contexts | approved |
| 11.C6 | Aggregates and domain events | CLI | nothing | section 11.2: kind `Aggregate` (its context, the business object it models, invariants, commands, events) and `DomainEvent` (one publishing context, its schema, the contexts that react) | approved |
| 11.C7 | The rules of domain-driven design | CLI | nothing | section 11.2: a context owned by a team; a component in one context and owned by its team; a pattern on every contract between contexts, and patterns that fit together; a shared kernel with both teams as owner or responsible; a term defined once in its context; a core subdomain served only by bought or external components is a finding | approved |
| 11.C8 | Baseline, transition and target on every entity | CLI, Pages | Today and Target in a change's row | section 11.3: `lifecycle` on every entity; the baseline, target and gap landscapes as a view; a reference from a living entity to a retired one is a problem | approved |
| 11.C9 | Principles | CLI, Pages | nothing | section 11.3: kind `Principle`; an accepted decision names the principles it applies or departs from | approved |
| 11.C10 | Standards with a lifecycle | CLI, Pages | nothing | section 11.3: kind `Standard` (adopt, trial, assess, hold, retire); an active component using one on hold or retired is a problem unless a waiver holds it; the standards as a radar | approved |
| 11.C11 | Transition architectures | CLI, Pages | packages in an order | section 11.3: kind `Transition`, a plateau reached when its packages are built, with a date; the transitions follow the order of the work; one past its date and not reached is a problem; the roadmap as a view | approved |
| 11.C12 | Stakeholders and viewpoints | Pages | the same views for everyone | section 11.3: kinds `Stakeholder` (with concerns) and `Viewpoint` (concerns, kinds, views); every concern answered by a viewpoint; one page per viewpoint | approved |
| 11.C13 | The ADM as a process template | CLI | nothing | section 11.3: `checkli init --pack togaf` writes Preliminary, phases A to H and Requirements Management as processes, each saying which part of Checkli serves it; every target entity traces to a requirement, a principle or a goal | approved |
| 11.C14 | Context maps in and out | CLI | nothing | section 11.2: `checkli export --format cml` and `checkli import --format cml`, the Context Mapper language | approved |
