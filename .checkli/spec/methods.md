# 11 Methods: domain-driven design and TOGAF

Checkli speaks the methods architects and teams already use, without
becoming one of them: a method comes as a pack of kinds, rules, views and
templates, and a project names the packs it uses. The reasons and the mapping
are in [ADR-0002](../../docs/decisions/0002-domain-driven-design-and-togaf.md).

## 11.1 Packs

A pack brings kinds with their schemas, rules for the checks, views and their
diagrams on the site, templates for `init`, and words for the glossary. A
project names its packs in the configuration (`packs = ["ddd", "togaf"]`) or
with `checkli init --pack`. Three come with Checkli: `enterprise`, `ddd` and
`togaf`.

## 11.2 Domain-driven design

Domains and subdomains say where the business's problems are: core,
supporting or generic, each with its complexity and how much it sets the
business apart. A bounded context serves one subdomain, is owned by one team
and implemented by components; its ubiquitous language is a set of terms, each
with its definition and the words to avoid. The context map is made of
contracts with a pattern: open host service, published language,
customer–supplier, conformist, anticorruption layer, shared kernel,
partnership or separate ways, the provider upstream. Aggregates are a
context's model of a business object; a domain event has one publishing
context.

## 11.3 TOGAF

Principles, the standards with their lifecycle, transition architectures over
the work packages, stakeholders with their concerns and the viewpoints that
answer them. Every entity has a lifecycle: baseline, transition, target or
retired, so the baseline and target landscapes and the gap between them are
queries. The ADM comes as a process template whose phases are linked to the
capabilities of Checkli that serve them.

## 11.4 Where the two meet

A subdomain groups capabilities; a bounded context serves a subdomain and is
implemented by application components; each context models a business object
as its own aggregate; a contract is both TOGAF's agreement and DDD's
relationship on the context map; the team that owns a context owns its
components.

## 11.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 11.C1 | Packs | CLI | the kinds are fixed | section 11.1: kinds, rules, views, templates and words per pack; `packs` in the configuration; `checkli init --pack` | proposed |
| 11.C2 | Domains and subdomains | CLI, Pages | nothing | section 11.2: kinds `Domain` and `Subdomain` (core, supporting, generic; complexity and differentiation 1 to 5); the core domain chart | proposed |
| 11.C3 | Bounded contexts | CLI, Pages | components only | section 11.2: kind `BoundedContext`: its subdomain, its owning team, the components that implement it | proposed |
| 11.C4 | The ubiquitous language | CLI, Pages | nothing | section 11.2: kind `Term` per context, with its definition and the words to avoid; a glossary per context; the `words` plugin checks code and screens against it | proposed |
| 11.C5 | The context map | CLI, Pages | contracts without a pattern | section 11.2: a contract between contexts names its pattern, the provider upstream; the context map as a diagram | proposed |
| 11.C6 | Aggregates and domain events | CLI | nothing | section 11.2: kind `Aggregate` (its context, the business object it models, its invariants) and `DomainEvent` (one publishing context, its schema) | proposed |
| 11.C7 | The rules of domain-driven design | CLI | nothing | section 11.2: one subdomain and one team per context; a pattern per contract between contexts; a shared kernel with both teams; one publisher per event; a core subdomain served only by a bought, generic component is a finding | proposed |
| 11.C8 | Baseline, transition and target on every entity | CLI, Pages | Today and Target in a change's row | section 11.3: `lifecycle` on every entity; the baseline, target and gap landscapes as views | proposed |
| 11.C9 | Principles | CLI, Pages | nothing | section 11.3: kind `Principle`; a decision names the principles it applies or departs from | proposed |
| 11.C10 | Standards with a lifecycle | CLI, Pages | nothing | section 11.3: kind `Standard` (adopt, trial, assess, hold, retire); an active component using one on hold or retired is a problem unless a waiver holds it; the standards as a radar | proposed |
| 11.C11 | Transition architectures | CLI, Pages | packages in an order | section 11.3: kind `Transition`, a plateau reached when its packages are built, with a date; the roadmap as a view | proposed |
| 11.C12 | Stakeholders and viewpoints | Pages | the same views for everyone | section 11.3: kinds `Stakeholder` (with concerns) and `Viewpoint`; one page per viewpoint | proposed |
| 11.C13 | The ADM as a process template | CLI | nothing | section 11.3: Preliminary, phases A to H and Requirements Management as processes, each linked to the capabilities of Checkli that serve it; every target entity traces to a requirement, a principle or a goal | proposed |
| 11.C14 | Context maps in and out | CLI | nothing | section 11.2: import and export of the Context Mapper language (CML) | proposed |
