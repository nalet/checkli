# Checkli's specification

Checkli is specified with Checkli. Every capability below is an entity of
[the model](../model/capabilities/), one file each; every difference between what Checkli
does and its target is a numbered change in a chapter's Changes table; every
approval is a line of [the records](../records.jsonl), with a fingerprint of the
target it approved. The tables on this page are written by `checkli write`
from those files and checked by `checkli check` on every push. The reasons
behind all of it are in [the concept](../../docs/concept.md).

| Chapter | What it specifies |
|---|---|
| [1 The register](./register.md) | numbered changes in tables, their statuses, work packages, status moves |
| [2 Records](./records.md) | who decided what and when; what an approval covers; waivers |
| [3 Evidence](./evidence.md) | built proven by a test that carries the change's number |
| [4 The model](./model.md) | a project's own tables, their schema, and nothing left without an answer |
| [5 Pages](./pages.md) | links, anchors, generated blocks, a chapter's structure |
| [6 Outputs](./outputs.md) | status, the page, problems for CI, release notes |
| [7 For agents](./agents.md) | the brief, what comes next, the rules and a guard |
| [8 Hygiene, plugins and adapters](./plugins.md) | what a public repository must not hold; plugins; issues |
| [9 Adopting Checkli](./adoption.md) | the `.checkli` folder, `checkli init`, the GitHub Action, the pre-commit hook, the formats |
| [10 Entities, stores and the service](./platform.md) | entities in YAML, files, SQLite and Postgres, one read API, the service with enterprise access, a whole company (proposed) |
| [11 Methods: domain-driven design and TOGAF](./methods.md) | packs; subdomains, bounded contexts, the ubiquitous language, the context map; principles, standards, transitions, viewpoints, the ADM (proposed) |

## Where it stands

<!-- generated: status -->
| Status | Changes |
|---|---|
| proposed | 0 |
| approved | 45 |
| built | 45 |
| verified | 0 |
| withdrawn | 3 |
| all | 93 |
<!-- end: status -->

## What may be built now

<!-- generated: next -->
| No. | Change | Package |
|---|---|---|
| [4.C6](model.md#46-changes) | The inventory and its claims | core |
| [4.C7](model.md#46-changes) | Decision records | core |
| [5.C3](pages.md#54-changes) | The structure of a chapter | core |
| [6.C8](outputs.md#65-changes) | Releases | core |
| [7.C2](agents.md#75-changes) | The full brief | core |
| [10.C8](platform.md#106-changes) | The read API, static-compatible | api-ui |
| [10.C9](platform.md#106-changes) | One UI over the read API | api-ui |
| [10.C12](platform.md#106-changes) | Search | api-ui |
| [11.C1](methods.md#115-changes) | Packs | method-ddd |
| [11.C2](methods.md#115-changes) | Domains and subdomains | method-ddd |
| [11.C3](methods.md#115-changes) | Bounded contexts | method-ddd |
| [11.C4](methods.md#115-changes) | The ubiquitous language | method-ddd |
| [11.C5](methods.md#115-changes) | The context map | method-ddd |
| [11.C6](methods.md#115-changes) | Aggregates and domain events | method-ddd |
| [11.C7](methods.md#115-changes) | The rules of domain-driven design | method-ddd |
| [11.C14](methods.md#115-changes) | Context maps in and out | method-ddd |
<!-- end: next -->

## Work packages

<!-- generated: packages -->
| Package | Needs | Built | What it is for |
|---|---|---|---|
| The bootstrap: Checkli checks its own specification | — | 20 of 20 | Enough of Checkli to hold its own register, records and model, and to publish this page |
| v0.0.2: easy to adopt, easy for agents | bootstrap | 7 of 7 | One command to start, one line for CI, a commit hook or an agent; every problem explained |
| v0.0.3: the .checkli folder, the meta model, the website | adoption | 10 of 10 | Goals, processes, contracts and owners in one meta model, and the model as a website |
| v0.1: the core checks | model-site | 0 of 5 | A chapter's structure, the inventory, decision records, the full brief, releases |
| v0.2: evidence, moves, records from history, notes | core | 0 of 8 | Built proven by tests, status moves checked on a pull request, release notes |
| v0.3: controls, annotations, guard, issues | evidence | 0 of 6 | Checkli where the work happens: CI, the code repositories, the issue board |
| v0.4: plugins, depth, owed artefacts | outputs | 0 of 6 | Plugins for words and policies, and the model rules that make coverage honest |
| Entities in YAML, records as a log, CSV as interchange | model-site | 6 of 6 | Every item an entity with one envelope and a schema, one file each |
| Files, SQLite and Postgres, and sync | entities | 2 of 2 | The same entities in git or a database, and the source of truth per workspace |
| One read API and one UI, static or live | stores | 0 of 3 | The same pages on GitHub Pages and in the service |
| The service: writes, enterprise access, interchange | api-ui | 0 of 3 | A whole company modelled in the browser, with sign-in, rights and an audit |
| Packs, and domain-driven design | entities | 0 of 8 | Subdomains, bounded contexts, the ubiquitous language, the context map, aggregates and events |
| TOGAF | method-ddd | 0 of 6 | Baseline and target, principles, standards, transitions, viewpoints, the ADM |
<!-- end: packages -->

## Capabilities

<!-- generated: capabilities -->
### Methods: domain-driven design and TOGAF

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Run the ADM as a process, phase by phase | no | owner | [11.C13](methods.md#115-changes) |
| Hold aggregates and domain events, one publisher each | no | maintainer | [11.C6](methods.md#115-changes) |
| Show the baseline, the target and the gap between them | no | owner | [11.C8](methods.md#115-changes) |
| Hold bounded contexts, their teams and the components that implement them | no | maintainer | [11.C3](methods.md#115-changes) |
| Draw the context map from the contracts and their patterns | no | maintainer | [11.C5](methods.md#115-changes), [11.C14](methods.md#115-changes) |
| Check the rules of domain-driven design | no | maintainer | [11.C7](methods.md#115-changes) |
| Bring a method as a pack of kinds, rules, views and templates | no | maintainer | [11.C1](methods.md#115-changes) |
| Hold principles, and the decisions that apply or depart from them | no | owner | [11.C9](methods.md#115-changes) |
| Hold standards with a lifecycle, and find components that use retired ones | no | maintainer | [11.C10](methods.md#115-changes) |
| Say where the business's problems are: core, supporting, generic | no | owner | [11.C2](methods.md#115-changes) |
| Plan transition architectures over the work packages | no | owner | [11.C11](methods.md#115-changes) |
| Keep each context's language, and check code and screens against it | no | maintainer | [11.C4](methods.md#115-changes) |
| Give each stakeholder the view that answers their concerns | no | maintainer | [11.C12](methods.md#115-changes) |

### For agents

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Tell an agent how to connect and how to work | built | maintainer | [7.C8](agents.md#75-changes) |
| Write the rules a builder follows | built | maintainer | [7.C4](agents.md#75-changes) |
| Offer the commands as tools to an agent | built | maintainer | [7.C6](agents.md#75-changes) |
| Brief a builder on one change | partial | maintainer | [7.C1](agents.md#75-changes), [7.C2](agents.md#75-changes) |
| Explain each problem and how to fix it | built | maintainer | [7.C7](agents.md#75-changes) |
| Guard a code repository before a push | no | maintainer | [7.C5](agents.md#75-changes) |
| Say what may be built next | built | maintainer | [7.C3](agents.md#75-changes) |

### The model

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Leave no row without an answer | built | maintainer | [4.C2](model.md#46-changes) |
| Hold the contracts between the parts: provider, consumers, version, definition | built | maintainer | [4.C10](model.md#46-changes) |
| Check decision records and their successors | no | maintainer | [4.C7](model.md#46-changes) |
| Coverage that follows an area's declared depth | no | maintainer | [4.C4](model.md#46-changes) |
| Show which goal each capability serves, and which goal nothing serves | built | owner | [4.C12](model.md#46-changes) |
| Claim what the code offers through an inventory | no | maintainer | [4.C6](model.md#46-changes) |
| Hold goals, capabilities, processes, components, contracts and roles in one meta model | built | maintainer | [4.C8](model.md#46-changes) |
| Check model tables: keys, values, forms and references | built | maintainer | [4.C1](model.md#46-changes), [4.C3](model.md#46-changes) |
| List the artefacts a row owes | no | maintainer | [4.C5](model.md#46-changes) |
| Give every item one owner, and say who else is responsible, consulted or informed | built | owner | [4.C9](model.md#46-changes) |
| Hold processes in levels, each step with the capabilities it needs | built | maintainer | [4.C11](model.md#46-changes) |

### Entities, stores and the service

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Hold changes as entities | no | maintainer | [10.C4](platform.md#106-changes) |
| Import and export CSV, and migrate a project's tables | no | maintainer | [10.C5](platform.md#106-changes) |
| Sign in with the company's identity provider, with rights by role and an audit | no | owner | [10.C11](platform.md#106-changes) |
| Hold every item as an entity with one envelope and a schema per kind | no | maintainer | [10.C1](platform.md#106-changes), [10.C13](platform.md#106-changes) |
| Keep one YAML file per entity, read without dependencies | no | maintainer | [10.C2](platform.md#106-changes) |
| Exchange the model with architecture and process tools | no | maintainer | [10.C14](platform.md#106-changes) |
| Read the model over one API, static or live | no | maintainer | [10.C8](platform.md#106-changes), [10.C12](platform.md#106-changes) |
| Keep the decisions as an append-only log that shows tampering | no | owner | [10.C3](platform.md#106-changes) |
| Edit the model in the service | no | maintainer | [10.C10](platform.md#106-changes) |
| Run on files, SQLite or Postgres, with sync between them | no | maintainer | [10.C6](platform.md#106-changes), [10.C7](platform.md#106-changes) |
| One UI for the static site and the service | no | maintainer | [10.C9](platform.md#106-changes) |

### Pages

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Check a chapter's numbers, figures and legends | no | maintainer | [5.C3](pages.md#54-changes) |
| Check links and anchors | built | maintainer | [5.C1](pages.md#54-changes) |
| Write and check generated blocks | built | maintainer | [5.C2](pages.md#54-changes) |
| Write whole files from the model, never over a written one | no | maintainer | [5.C4](pages.md#54-changes) |

### The register

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Check a status move in a pull request | no | maintainer | [1.C5](register.md#14-changes) |
| Read the numbered changes from the chapters' tables | built | maintainer | [1.C1](register.md#14-changes), [1.C2](register.md#14-changes) |
| Resolve every reference to a change | built | maintainer | [1.C4](register.md#14-changes) |
| Order the work in packages | built | maintainer | [1.C3](register.md#14-changes) |

### Adopting Checkli

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Keep everything Checkli reads in one .checkli folder | built | maintainer | [9.C9](adoption.md#95-changes), [9.C10](adoption.md#95-changes) |
| Run in GitHub Actions with one line | built | maintainer | [9.C5](adoption.md#95-changes) |
| Document every format it reads | built | maintainer | [9.C7](adoption.md#95-changes) |
| Start Checkli in a project with one command | built | maintainer | [9.C4](adoption.md#95-changes) |
| Run before a commit | built | maintainer | [9.C6](adoption.md#95-changes) |
| Replace a project's own checks one at a time | no | maintainer | [9.C8](adoption.md#95-changes) |

### Outputs

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Rank every rule: enforced, recorded or described | no | maintainer | [6.C4](outputs.md#65-changes) |
| Show problems where CI shows them | partial | maintainer | [6.C5](outputs.md#65-changes), [6.C6](outputs.md#65-changes) |
| Publish the register as a page | partial | maintainer | [6.C2](outputs.md#65-changes), [6.C7](outputs.md#65-changes) |
| Release notes from the changes built between two tags | no | maintainer | [6.C3](outputs.md#65-changes) |
| Install with pipx or run as one file | no | maintainer | [6.C8](outputs.md#65-changes) |
| Show the website on this machine while the model is written | built | maintainer | [6.C10](outputs.md#65-changes) |
| Report the register in numbers, again at any time | built | maintainer | [6.C1](outputs.md#65-changes) |
| Publish the model as a website, built into dist | built | maintainer | [6.C9](outputs.md#65-changes), [6.C11](outputs.md#65-changes) |

### Hygiene, plugins and adapters

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Keep mail addresses, secrets and private names out of a public repository | built | maintainer | [8.C1](plugins.md#83-changes) |
| Keep each change and its story in step | no | maintainer | [8.C5](plugins.md#83-changes) |
| Check deploy configuration against policies | no | maintainer | [8.C4](plugins.md#83-changes) |
| Run plugins that print problems as JSON lines | no | maintainer | [8.C2](plugins.md#83-changes) |
| Check the words a screen shows against the chapter | no | maintainer | [8.C3](plugins.md#83-changes) |

### Evidence

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Count a test once its CI says it passed | no | maintainer | [3.C4](evidence.md#33-changes) |
| Hold built to a test in every repository the row names | no | maintainer | [3.C3](evidence.md#33-changes), [3.C5](evidence.md#33-changes) |
| Find the tests that carry a change's number | no | maintainer | [3.C1](evidence.md#33-changes), [3.C2](evidence.md#33-changes) |

### Process models

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Model processes in levels, with BPMN written from the tables | no | owner |  |

### Records

| Capability | Status | Owner | Changes |
|---|---|---|---|
| Record who decided what, when and where | built | owner | [2.C1](records.md#25-changes), [2.C3](records.md#25-changes) |
| Turn the decisions in git history into records | no | owner | [2.C5](records.md#25-changes) |
| Notice an approval given for an older text | built | owner | [2.C2](records.md#25-changes) |
| Accept a known problem until a date | built | owner | [2.C4](records.md#25-changes) |
<!-- end: capabilities -->

## Left for later

What is not built and no change builds, and why.

<!-- generated: scope -->
| Capability | Scope | Why |
|---|---|---|
| process-models | later | decided 2026-12-07: later, as a plugin, once a project with a process layer asks for it |
<!-- end: scope -->
