# Checkli: the concept

Status: **approved** on 2026-12-07, with the decisions at the end of this page.
What it asks for is numbered changes in [the specification](../.checkli/spec/README.md),
each with its approval on record.

## In one paragraph

Checkli keeps a project's specification and its code in step. Every
difference between what is built and the target is a numbered change with a
status: proposed, approved, built, verified or withdrawn. Checkli reads these
changes from the Markdown and YAML files in git and checks that each status
rests on evidence: a record of who approved it and for which text, a test that
carries its number, a release it shipped in. It tells the people and the AI
agents who build what they may build next and exactly what a change asks for.
It runs the same checks on a laptop and in CI, writes only the parts of the
pages marked as generated, and keeps no database and no server. The text in
git is the truth.

## The four questions it answers

| Question | How Checkli answers it |
|---|---|
| What may be built now? | `checkli next`: the approved changes, in the order of the work packages, whose earlier packages are built |
| Is what the specification says true? | `checkli check`: a change marked built has a test with its number in every repository its row names; an approval covers the text as it reads now |
| Who decided, and when? | the records: one line a decision, with the date, the role that decided and where it was decided, each chained to the one before |
| What changed in this release? | `checkli notes v1.2.0 v1.3.0`: the changes that became built between two tags |

## The model

```mermaid
flowchart LR
  spec["chapters (Markdown)<br/>Changes tables"] -->|rows| change["change<br/>number, title, where,<br/>today, target, status"]
  change -->|"each decision"| record["record<br/>status, date, by, ref,<br/>target fingerprint"]
  change -->|"built needs"| evidence["evidence<br/>a test named with the number,<br/>in a repository the row names"]
  change -->|"in exactly one"| package["work package<br/>needs other packages"]
  change -->|"may cite"| adr["decision record<br/>amends / supersedes / extends"]
  table["the model (entities, YAML)<br/>a schema per kind"] -->|"refer to"| change
  block["generated blocks<br/>&lt;!-- generated: name --&gt;"] -->|"written from"| table
```

**Change.** A row of a chapter's Changes table: a number of the form the
project sets (`3.C12`, `A.C4`), a title, where it applies, today, target and
status. Its home is the file and the heading it stands under.

**Status and its moves.** The default lifecycle:

```mermaid
stateDiagram-v2
  [*] --> proposed
  proposed --> approved: record
  approved --> built: evidence
  built --> verified: record
  proposed --> withdrawn: record
  approved --> withdrawn: record
  built --> approved: record (reopened)
```

A move into approved, verified or withdrawn, and a reopening, needs a record. A
move into built needs evidence.

**Record.** One line of the records log, `records.jsonl`: `change, status,
date, by, ref, target, code, until, note`, with its number and the hash of the
line before. `by` is a role the project lists (`owner`, `reviewer`),
never a person's name. `ref` is where the decision was taken: a pull request,
an issue, a decision record.

A record approves the target as it read on the day: `target` holds a
fingerprint of the row's Target text, written by `checkli record`. If the
target changes afterwards, the approval no longer covers it, and the check
says so until a new record approves the text as it reads now. An approval that
survives an edit is worse than none, because it looks like a statement about
the row as it stands.

The status and the record answer different questions: the status says where a
change stands, the record says who decided that, and when. A record can also
accept a known problem until a date (`waived`, with the problem's code and
`until`); without a dated record, "known and accepted" and "not noticed yet"
look the same.

**Evidence.** `checkli trace` reads the repositories a project names and lists
the tests whose names carry a change's number. Most languages cannot put a dot
in a name, so `3.C12`, `3C12` and `3_C12` are the same change. Evidence has two
levels: `named` (a test exists on main) and `passed` (CI reports it passed, from
a JUnit XML report, which most test runners write). The configuration maps a
row's Where words to repositories (`Web` → `web`, `Server` → `api`).

There is one path of evidence, from the change to its tests. Issues, pull
requests and commits that name a change are shown beside it and never count:
two paths can disagree, and once they can, neither proves anything.

**Work packages.** The order of the work. Each live change is in exactly one
package, and no package waits for itself.

**Decision records.** Where one amends, supersedes or extends another, the
other says so. An accepted decision whose text changes needs a successor.

**Model tables.** Any CSV a project declares, with a schema: its key, the
values a column allows, the form a value has, and what it refers to (a change,
a heading of a page, a row of another table). Three rules make such tables
trustworthy:

- **A reference names the level it points at.** If two tables point into the
  same tree at different levels, every link resolves and their join is empty.
  A column can require the form of the id it refers to.
- **Depth is declared, not inferred.** An area is `deep`, `working` or `stub`;
  a row linked to nothing is a defect in a deep area, expected in a working one,
  the definition of a stub.
- **Nothing is left without an answer.** A row that is not built is named by a
  live change, or the scope says what becomes of it: later, a plugin's, out.

**The meta model.** Every project can use the same kinds, one YAML file an
entity in `.checkli/model/`: goals (why), capabilities in levels (what),
processes in levels (how), components and the contracts between them (with
what), and roles and teams (who). Every item has one owner, a role or a team
accountable for it; others are responsible, consulted or informed. A contract
names its provider, its consumers, its version and the file that defines it.
Packs add the rest of a company and the methods: `enterprise`, `ddd` and
`togaf` ([ADR-0001](./decisions/0001-entities-stores-and-the-service.md),
[ADR-0002](./decisions/0002-domain-driven-design-and-togaf.md)).

**Where it lives.** Everything Checkli reads is in one folder, `.checkli/`:
the configuration, the chapters, the model, the records and the packages.
`checkli build` turns it into a website in `dist/`, for GitHub Pages or any web
server, and `checkli serve` shows the same site live; with writes and the
company's sign-in it is the service, on SQLite or Postgres.

**Generated blocks.** The text between `<!-- generated: name -->` and
`<!-- end: name -->` is written by `checkli write`, never by hand, and checked by
`checkli check`. Checkli writes tables, lists and counts; every word in them is
a word somebody wrote in a row or in the configuration. **Generated tables
inside written prose, never generated prose:** a generated table that is wrong
looks wrong, a generated paragraph reads as though somebody meant it.

## Made for AI builders

The rules an agent follows are part of the product:

- **The rules are generated.** AGENTS.md carries a block written from the
  configuration: build only approved changes, one at a time, in package order;
  name each test with the change's number; stop when a target is unclear; never
  edit a generated block; never write a record on one's own.
- **The brief is generated.** `checkli next` says what comes next, `checkli
  show` what it asks for.
- **Everything can be read by a program.** Every command has `--json`, every
  problem a stable code, and `checkli explain` says what a code means and how to
  fix it.
- **It speaks MCP.** `checkli mcp` offers check, next, show, status, explain and
  write as tools to any agent that speaks the Model Context Protocol.
- **The rules hold where the agent works**: in CI with the GitHub Action, before
  a commit with the pre-commit hook, and later with `checkli guard` in each code
  repository.

[Agents](./agents.md) says how to connect each kind of agent.

## Adopting Checkli in a project

1. `checkli init` writes the `.checkli/` folder: the configuration, a first
   chapter, the records, the work packages, the meta model with an example row
   in each table, and the rules for builders; it overwrites nothing.
2. A project that keeps its changes in another table layout names its columns
   in the configuration.
3. Decisions taken before are turned into records once, from the git history
   and from sentences such as "approved by …" in the targets, and reviewed once.
4. A project that has checks of its own keeps them until Checkli finds exactly
   what they find: CI runs both and compares, and each script is replaced in a
   pull request of its own. What is the project's alone stays the project's, as
   a plugin.

## Built with what

Python 3.11 or newer, standard library only. There is nothing to vet and
nothing to update, `python3` is on every CI runner and developer machine, and
a release also ships as one file that runs with `python3`. Licence: MIT.

Checkli is specified with Checkli: its own repository has its Changes tables,
its records and its generated AGENTS.md block.

## What Checkli is not

- An issue tracker: it links to one.
- A requirements database with an editor: the editor is the text editor, the
  review is the pull request.
- A server: everything runs in the terminal and in CI.
- A test runner: it reads the names and the results of tests.
- A release tool.

## What the checks still leave open

- A test that carries a change's number shows that someone wrote a test, not
  that the test checks the target. Review does that; the level `passed` closes
  part of the gap.
- Whether the prose is true of the code is checked only through the tests and
  the model tables.
- Verified stays a person's judgement on a released build. Checkli asks for the
  record and cannot replace the judgement.

## The decisions taken

| No. | Question | Decided |
|---|---|---|
| 1 | Language | Python, standard library only; Postgres and nothing else as an optional extra ([ADR-0001](./decisions/0001-entities-stores-and-the-service.md)) |
| 2 | Licence | MIT |
| 3 | Where approvals are recorded | beside the specification, written by `checkli record`; since ADR-0001 a chained log, `records.jsonl` |
| 4 | The evidence built requires at first | `named`; `passed` once a project's repositories publish their test results |
| 5 | Repository | public from its first commit |
| 6 | Decisions taken before a project adopts Checkli | turned into records from the git history, reviewed once |
| 7 | What the first release holds | the core checks; evidence, moves and notes after it |
| 8 | Process models (levels, diagrams written from tables) | later, as a plugin; built into the meta model since 4.C11, BPMN out and in since 10.C14 |
