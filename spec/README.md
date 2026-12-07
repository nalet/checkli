# Checkli's specification

Checkli is specified with Checkli. Every capability below is a row of
[capabilities.csv](./capabilities.csv); every difference between what Checkli
does and its target is a numbered change in a chapter's Changes table; every
approval is a row of [records.csv](./records.csv), with a fingerprint of the
target it approved. The tables on this page are written by `checkli write`
from those files and checked by `checkli check` on every push. The reasons
behind all of it are in [the concept](../docs/concept.md).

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
| [9 Adopting Checkli](./adoption.md) | `checkli init`, the GitHub Action, the pre-commit hook, the formats |

## Where it stands

<!-- generated: status -->
| Status | Changes |
|---|---|
| proposed | 0 |
| approved | 25 |
| built | 27 |
| verified | 0 |
| withdrawn | 3 |
| all | 55 |
<!-- end: status -->

## What may be built now

<!-- generated: next -->
| No. | Change | Package |
|---|---|---|
| [4.C6](model.md#45-changes) | The inventory and its claims | core |
| [4.C7](model.md#45-changes) | Decision records | core |
| [5.C3](pages.md#54-changes) | The structure of a chapter | core |
| [6.C8](outputs.md#64-changes) | Releases | core |
| [7.C2](agents.md#75-changes) | The full brief | core |
<!-- end: next -->

## Work packages

<!-- generated: packages -->
| Package | Needs | Built | What it is for |
|---|---|---|---|
| The bootstrap: Checkli checks its own specification | — | 20 of 20 | Enough of Checkli to hold its own register, records and model, and to publish this page |
| v0.0.2: easy to adopt, easy for agents | bootstrap | 7 of 7 | One command to start, one line for CI, a commit hook or an agent; every problem explained |
| v0.1: the core checks | adoption | 0 of 5 | A chapter's structure, the inventory, decision records, the full brief, releases |
| v0.2: evidence, moves, records from history, notes | core | 0 of 8 | Built proven by tests, status moves checked on a pull request, release notes |
| v0.3: controls, annotations, guard, issues | evidence | 0 of 6 | Checkli where the work happens: CI, the code repositories, the issue board |
| v0.4: plugins, depth, owed artefacts | outputs | 0 of 6 | Plugins for words and policies, and the model rules that make coverage honest |
<!-- end: packages -->

## Capabilities

<!-- generated: capabilities -->
### The register

| Capability | Status | Changes |
|---|---|---|
| Read the numbered changes from the chapters' tables | built | [1.C1](register.md#14-changes), [1.C2](register.md#14-changes) |
| Resolve every reference to a change | built | [1.C4](register.md#14-changes) |
| Order the work in packages | built | [1.C3](register.md#14-changes) |
| Check a status move in a pull request | no | [1.C5](register.md#14-changes) |

### Records

| Capability | Status | Changes |
|---|---|---|
| Record who decided what, when and where | built | [2.C1](records.md#25-changes), [2.C3](records.md#25-changes) |
| Notice an approval given for an older text | built | [2.C2](records.md#25-changes) |
| Accept a known problem until a date | built | [2.C4](records.md#25-changes) |
| Turn the decisions in git history into records | no | [2.C5](records.md#25-changes) |

### Evidence

| Capability | Status | Changes |
|---|---|---|
| Find the tests that carry a change's number | no | [3.C1](evidence.md#33-changes), [3.C2](evidence.md#33-changes) |
| Hold built to a test in every repository the row names | no | [3.C3](evidence.md#33-changes), [3.C5](evidence.md#33-changes) |
| Count a test once its CI says it passed | no | [3.C4](evidence.md#33-changes) |

### The model

| Capability | Status | Changes |
|---|---|---|
| Check model tables: keys, values, forms and references | built | [4.C1](model.md#45-changes), [4.C3](model.md#45-changes) |
| Leave no row without an answer | built | [4.C2](model.md#45-changes) |
| Coverage that follows an area's declared depth | no | [4.C4](model.md#45-changes) |
| List the artefacts a row owes | no | [4.C5](model.md#45-changes) |
| Claim what the code offers through an inventory | no | [4.C6](model.md#45-changes) |
| Check decision records and their successors | no | [4.C7](model.md#45-changes) |

### Pages

| Capability | Status | Changes |
|---|---|---|
| Check links and anchors | built | [5.C1](pages.md#54-changes) |
| Write and check generated blocks | built | [5.C2](pages.md#54-changes) |
| Check a chapter's numbers, figures and legends | no | [5.C3](pages.md#54-changes) |
| Write whole files from the model, never over a written one | no | [5.C4](pages.md#54-changes) |

### Outputs

| Capability | Status | Changes |
|---|---|---|
| Report the register in numbers, again at any time | built | [6.C1](outputs.md#64-changes) |
| Publish the register as a page | partial | [6.C2](outputs.md#64-changes), [6.C7](outputs.md#64-changes) |
| Show problems where CI shows them | partial | [6.C5](outputs.md#64-changes), [6.C6](outputs.md#64-changes) |
| Release notes from the changes built between two tags | no | [6.C3](outputs.md#64-changes) |
| Rank every rule: enforced, recorded or described | no | [6.C4](outputs.md#64-changes) |
| Install with pipx or run as one file | no | [6.C8](outputs.md#64-changes) |

### For agents

| Capability | Status | Changes |
|---|---|---|
| Brief a builder on one change | partial | [7.C1](agents.md#75-changes), [7.C2](agents.md#75-changes) |
| Say what may be built next | built | [7.C3](agents.md#75-changes) |
| Write the rules a builder follows | built | [7.C4](agents.md#75-changes) |
| Guard a code repository before a push | no | [7.C5](agents.md#75-changes) |
| Offer the commands as tools to an agent | built | [7.C6](agents.md#75-changes) |
| Explain each problem and how to fix it | built | [7.C7](agents.md#75-changes) |
| Tell an agent how to connect and how to work | built | [7.C8](agents.md#75-changes) |

### Hygiene, plugins and adapters

| Capability | Status | Changes |
|---|---|---|
| Keep mail addresses, secrets and private names out of a public repository | built | [8.C1](plugins.md#83-changes) |
| Run plugins that print problems as JSON lines | no | [8.C2](plugins.md#83-changes) |
| Check the words a screen shows against the chapter | no | [8.C3](plugins.md#83-changes) |
| Check deploy configuration against policies | no | [8.C4](plugins.md#83-changes) |
| Keep each change and its story in step | no | [8.C5](plugins.md#83-changes) |

### Adopting Checkli

| Capability | Status | Changes |
|---|---|---|
| Start Checkli in a project with one command | built | [9.C4](adoption.md#94-changes) |
| Run in GitHub Actions with one line | built | [9.C5](adoption.md#94-changes) |
| Run before a commit | built | [9.C6](adoption.md#94-changes) |
| Document every format it reads | built | [9.C7](adoption.md#94-changes) |
| Replace a project's own checks one at a time | no | [9.C8](adoption.md#94-changes) |

### Process models

| Capability | Status | Changes |
|---|---|---|
| Model processes in levels, with BPMN written from the tables | no |  |
<!-- end: capabilities -->

## Left for later

What is not built and no change builds, and why.

<!-- generated: scope -->
| Capability | Scope | Why |
|---|---|---|
| process-models | later | decided 2026-12-07: later, as a plugin, once a project with a process layer asks for it |
<!-- end: scope -->
