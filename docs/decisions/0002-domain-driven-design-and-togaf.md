# ADR-0002: Domain-driven design and TOGAF as method packs

**Status:** accepted, 2026-12-08. Proposed 2026-12-07; the owner then handed the decision over: "build it as it should be, approve yourself". The five open questions were settled as recommended, and [what building it settled](#what-building-it-settled) is at the end.
**Extends:** [ADR-0001](./0001-entities-stores-and-the-service.md): its kinds for a whole company become the first of the packs below.

## Context

Architects work with TOGAF, and teams that build software work with domain-driven design (DDD). Checkli should speak both without becoming either.

**What Checkli already does, in TOGAF's terms.** Much of it, under other names:

| TOGAF | In Checkli today |
|---|---|
| Architecture Repository | the `.checkli` folder |
| Baseline and target architecture | a change's Today and Target; a capability that is built, partial or not |
| Gap analysis | the numbered changes: every gap between baseline and target is one |
| Work packages (phases E and F) | `packages.csv`, in the order of the work |
| Requirements Management | the register; requirements as a kind are planned |
| Architecture Board | the decision roles that approve, withdraw and verify |
| Governance Log | the records, each decision with who, when and where |
| Compliance review (phase G) | `checkli check` and the evidence for built |
| Dispensation | a waiver: a known problem accepted until a date |
| Architecture Contract (phase G) | a contract of the type `agreement` |
| Architecture Change Management (phase H) | the change lifecycle and its records |

**What is missing:**

- From TOGAF: principles, the Standards Information Base, transition architectures, stakeholders and their viewpoints, the ADM's phases, and baseline and target on every item.
- From DDD: all of strategic design. That means domains and subdomains (core, supporting, generic), bounded contexts, the ubiquitous language of each context, the context map with its integration patterns, and aggregates and domain events.

## Decision

1. **Packs.** A method comes as a pack, and Checkli's core stays method-neutral. A project names its packs (`packs = ["ddd", "togaf"]`, or `checkli init --pack ddd`). A pack contains:
   - kinds with their schemas
   - rules for the checks
   - views on the site, and their diagrams
   - templates `init` writes
   - words for the glossary

   Three packs come with Checkli:
   - `enterprise`: the ArchiMate layers of ADR-0001
   - `ddd`
   - `togaf`

2. **The DDD pack.**
   - **Kinds:**
     - `Domain`
     - `Subdomain`: core, supporting or generic, with its complexity and how much it sets the business apart (1–5 each)
     - `BoundedContext`: the subdomain it serves, the team that owns it, the components that implement it
     - `Term`: a word of a context's ubiquitous language, its definition, and the words to avoid
     - `Aggregate`: a context's model of a business object, and its invariants
     - `DomainEvent`: the one context that publishes it, and its schema
   - **The context map** is made of contracts. A contract between two contexts gains a `pattern`:
     - open host service
     - published language
     - customer–supplier
     - conformist
     - anticorruption layer
     - shared kernel
     - partnership
     - separate ways

     The provider is upstream and the consumers are downstream.
   - **Rules:**
     - every context serves one subdomain and has one owning team;
     - a contract between contexts names its pattern;
     - a shared kernel has both teams as owner or responsible;
     - a domain event has exactly one publisher;
     - a term is defined once in its context;
     - a word to avoid used in a context's code or screens is a problem, through the `words` plugin;
     - a core subdomain served only by a bought, generic component is a finding: build the core, buy the generic.
   - **Views:** the context map, the core domain chart (subdomains by complexity and differentiation) and the glossary of each context.

3. **The TOGAF pack.**
   - **Kinds:**
     - `Principle`: statement, rationale, implications
     - `Standard`: the Standards Information Base, each with a lifecycle (adopt, trial, assess, hold, retire)
     - `Transition`: a transition architecture, a plateau reached when its packages are built, with a date
     - `Stakeholder`: with their concerns
     - `Viewpoint`: which kinds and views answer which concerns
   - **On every entity:** `lifecycle` (`baseline`, `transition`, `target`, `retired`), so the baseline and target landscapes and the gap between them are queries.
   - **The ADM:** a process template for Preliminary, phases A to H and Requirements Management. Each phase is linked to the Checkli capabilities that serve it; Checkli's own change lifecycle is phases G and H.
   - **Rules:**
     - every target entity traces to a requirement, a principle or a goal;
     - a decision names the principles it applies or departs from;
     - a transition's packages are in the order of the work;
     - an active component that uses a standard on hold or retired is a problem, unless a dispensation (a waiver) holds it.
   - **Views:** the baseline, target and gap landscapes, the roadmap of transitions, the principles, the standards as a radar, and one page per viewpoint for its stakeholders.

4. **One model, two lenses.** TOGAF describes the enterprise; DDD describes how software models a part of it. They meet in four places:

   ```mermaid
   flowchart LR
     cap["capability<br/>(TOGAF, business)"] -->|grouped into| sub["subdomain<br/>(DDD, problem space)"]
     sub -->|served by| bc["bounded context<br/>(DDD, solution space)"]
     bc -->|implemented by| comp["application component<br/>(TOGAF)"]
     bo["business object<br/>(TOGAF data entity)"] -->|modelled per context as| agg["aggregate"]
     agg --> bc
     bc -->|context map| ct["contract with a pattern<br/>(both: TOGAF contract, DDD relationship)"]
     team["team / organisation unit"] -->|owns| bc
   ```

   - A **capability** says what the business does; a **subdomain** groups capabilities into a problem worth its own model.
   - A **business object** is one concept for the enterprise; each context that uses it has its own **aggregate** for it. The differences are on purpose and visible.
   - An **application component** implements a **bounded context**; the team that owns the context owns its components. Conway's law is written down.
   - A **contract** is both TOGAF's agreement between provider and consumer and DDD's relationship on the context map.

5. **Interchange.**
   - ArchiMate's exchange format, as in ADR-0001.
   - The Context Mapper language (CML), in and out, for context maps.
   - The results of an EventStorming, entered through CSV import as events, commands and aggregates.

## Consequences

- Checkli stays usable without any method; a team adopts DDD, TOGAF or both, one pack at a time.
- The checks can hold rules the methods only recommend: a context without an owner, a core domain bought off the shelf, a term used against its context's language, a target nothing asks for.
- Each pack is a set of schemas, rules and views to keep in step with its method's versions (TOGAF 10, the DDD patterns as the community uses them today).

## The questions, as settled

| No. | Question | Settled |
|---|---|---|
| 1 | Methods as packs, the core method-neutral | yes |
| 2 | Which pack first | `ddd`: it is smaller and closest to the people and agents who build; `togaf` after it |
| 3 | Who owns a bounded context | a team, a new kind `Team` (an organisation unit) in the `enterprise` pack; `owner` may name a role or a team |
| 4 | Baseline and target | a `lifecycle` field on every entity, rather than separate copies of the landscape |
| 5 | The core domain chart | complexity and differentiation, 1 to 5, on each subdomain |

## What building it settled

Decided while building, within the decision above:

- **`ddd` and `togaf` need `enterprise`.** An aggregate models a business object, and a stakeholder can stand for an organisation unit. Naming either pack brings `enterprise` with it.
- **`Team` is in the core**, not in `enterprise` ([ADR-0001](./0001-entities-stores-and-the-service.md#what-building-it-settled)).
- **A contract's `pattern` is a list.** A relation between two contexts often has a pattern on each side, such as `[customer-supplier, open-host-service, anticorruption-layer]`. The rules check that the patterns fit together.
- **A component says how it is sourced:** `build`, `buy`, `open-source` or `saas`. That is what "build the core, buy the generic" is checked against.
- **The words to avoid are checked in the code of a context's components.** Checking the screens stays with the `words` plugin (8.C3).
- **CML covers the strategic part:** domains, subdomains, bounded contexts and the context map. A relation becomes `[U,S,OHS]->[D,C,ACL]`, `[SK]<->[SK]` or `[P]<->[P]`. Separate ways has no CML relation and is written as a comment. Aggregates stay in Checkli.
- **A viewpoint has a page of its own.** It shows the views it names, one after another, for its stakeholders.
