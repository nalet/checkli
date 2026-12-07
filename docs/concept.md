# Checkli: the concept

Status: **approved** by the owner on 2026-12-07, with the recommended answer
to each of the eight open questions below. What it asks for is now numbered
changes in [the specification](../spec/README.md), each with its approval on
record.

## In one paragraph

Checkli keeps a project's specification and its code in step. Every difference
between what is built and the target is a numbered change with a status:
proposed, approved, built, verified or withdrawn. Checkli reads these changes
from the Markdown and CSV files in git, checks that each status is backed by
evidence: a record of who approved it, a test that carries its number, a
release it shipped in. It tells the people and AI agents who build what they
may build next and exactly what a change asks for. It runs the same checks on
a laptop and in CI, writes only the parts of the pages marked as generated,
and keeps no database and no server. The text in git is the truth.

The design system is generic and the products use it. Checkli works the same
way. It holds what any project needs. zaentrum's specification is its first
user and its reference, and zaentrum keeps everything of its own.

## The four questions it answers

| Question | How Checkli answers it |
|---|---|
| What may be built now? | `checkli next`: the approved changes, in the order of the work packages, whose earlier packages are built |
| Is what the specification says true? | `checkli check`: a change marked built has a test with its number in every repository its row names; a verified change has a record |
| Who decided, and when? | `records.csv`: one row a decision (approved, verified, withdrawn, reopened), with the date, who decided it, and the pull request, issue or decision record it came in |
| What changed in this release? | `checkli notes v1.2.0 v1.3.0`: the changes that became built between two tags, with their records and tests |

## The model

```mermaid
flowchart LR
  spec["chapters (Markdown)<br/>Changes tables"] -->|rows| change["change<br/>id, title, where,<br/>today, target, status"]
  change -->|"each status move"| record["record<br/>status, date, by, ref"]
  change -->|"built needs"| evidence["evidence<br/>test named with the id,<br/>in a repo the row names"]
  change -->|"in exactly one"| package["work package<br/>needs other packages"]
  change -->|"may cite"| adr["decision record (ADR)<br/>amends / supersedes / extends"]
  table["model tables (CSV)<br/>own schema per project"] -->|"refer to"| change
  table -->|"claim"| inventory["inventory<br/>what the code offers"]
  block["generated blocks<br/>&lt;!-- generated: name --&gt;"] -->|"written from"| table
```

**Change.** A row of a chapter's Changes table. The id follows a pattern the
project sets (zaentrum's is `11.C30`, `H.C8`). It has a title, where it applies,
today, target and status. Its home is the file and heading it stands under.
The columns are named in the configuration, and zaentrum's six columns
(`No. | Change | Where | Today | Target | Status`) are the default.

**Status and its moves.** The lifecycle is set in the configuration. The default:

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

A move into approved, verified or withdrawn, and a reopening, needs a record.
A move into built needs evidence. A pull request that changes a status cell
without one fails.

**Record.** One row in `records.csv`:
`change, status, date, by, ref, target, note`. `by` is a role the configuration
lists (`owner`, `reviewer`), never a private name. `ref` is the pull request,
issue or decision record the decision came in. This replaces sentences such as
"(approved by the owner 2026-12-05)" in a target's text.

A record approves the target as it read on that day. `target` holds a
fingerprint of the row's Target text, written by `checkli record`. If the target
is changed afterwards, the approval no longer covers it: `checkli check` reports
the change as approved for a different text until a new record is written. An
approval that survives an edit is worse than none, because it looks like a
statement about the row as it stands.

The status and the record answer two separate questions. The status says
where a change stands. The record says who decided that, and when. If they
were one field, every finished but unapproved change would have to be shown
either as approved or as unfinished.

A record can also accept a known problem until a date:
`status = waived, until = 2027-03-31`, with the problem's code. That problem
stops failing until the date passes. Without a dated record, "known and
accepted" and "not noticed yet" are the same state.

**Evidence.** Written by `checkli trace` and never by hand. It scans the
repositories a project names for test names that carry a change's id, and
writes `trace.csv` (`change, repo, file, line, test`) and `trace-sources.csv`
(`repo, commit`), the same way zaentrum's inventory is pinned. Most languages
can't put a dot in a name, so the id also counts without it: zaentrum's
R.C28 tests are named `TestRC28…` today, in zae and in zaentrum-portal.
`11.C30`, `11C30` and `11_C30` are the same change. Evidence has
two levels, and the project chooses which one built requires:

- `named`: a test with the id exists on the repository's main.
- `passed`: the repository's CI reports that test as passed, read from a JUnit
  XML report. JUnit XML is what Go, pytest, Jest, Gradle and Playwright all
  write.

The configuration maps a row's "where" words to repositories (`Web` →
`chino-web`), so Checkli knows where each change's tests have to be.

There is one path of evidence, from the change to its tests. Issues, pull
requests and commit messages that name a change are shown beside it, but they
never count towards built. Two paths can disagree, and once they can, neither
proves anything.

**Work packages** (optional). They set the order of the work. Each change that
is not withdrawn is in exactly one package, and no package waits for itself.
A package names its changes one by one, as a run (`3.C1-3.C13`) or as a whole
chapter (`11.*`).

**Decision records** (optional). Files with a status line. Where one amends,
supersedes or extends another, the other one has to say so. An accepted
record whose decision text changes later needs a successor: a decision that
changes quietly can't be audited. A record may say what has to be true for
the decision to count as carried out, and by when.

**Model tables** (optional). Any CSV a project declares, with its own schema:
its columns, its key, the values a column allows, and the references it makes
to another table's key, to a change, to a heading in the docs or to an
inventory row. A project can also require coverage, for example "every
inventory row of the kind `route` is claimed by exactly one capability". These
rules are the generic half of zaentrum's `capabilities.py`. Its other half,
the faces, the apps and the architecture's wiring rules, stays in zaentrum as
a plugin.

Three rules make the tables trustworthy:

- **A reference names the level it points at.** A column can require the
  pattern of the id it refers to, for example a level-3 capability and not
  the area above it. If two tables link to the same tree at different levels,
  every link resolves and their join is still empty. Nobody notices until the
  model is queried. Ids whose prefix carries the level make a wrong link
  visible in any list.
- **Depth is declared, not inferred.** An area of the model can be `deep`,
  `working` or `stub`, as zaentrum's areas already are, and coverage rules
  follow the depth. A row that is linked to nothing is a defect in a deep
  area, expected in a working one, and the definition of a stub. Without the
  declaration, "out of scope" and "overlooked" look the same.
- **Owed artefacts are listed, never hidden.** A table can expect artefacts
  for each row: a section in its chapter, a specification file, a diagram.
  Each one that is missing is listed with its path as owed.

**Generated blocks.** The text between `<!-- generated: name -->` and
`<!-- end: name -->` is written by Checkli from the model, never by hand.
`checkli check` fails when a block is not what the model says. A whole
generated file, such as a diagram, carries the same marker within its first
lines, and there is one definition of generated: the marker. Generated text is
always rewritten. A written file is never overwritten.

Every writer has a check mode. Without one, a generated file is just a one-off
export, and nobody can tell whether it still matches the model.

**Generated tables inside written prose, never generated prose.** Checkli
writes tables, lists and counts. Release notes are a list of changes under
the titles people wrote, not sentences put together from templates. A
generated table that is wrong looks wrong. A generated paragraph reads as
though somebody meant it, and so nobody notices when it is no longer true.
Numbers on a page come from a generated block. A number typed into prose is
true only on the day it was written.

## The checks

| Check | What fails | Comes from |
|---|---|---|
| `links` | a relative link to a file that doesn't exist, an anchor no heading makes, a heading with `{#id}` | zaentrum `check-docs.py` |
| `structure` | chapter and section numbers out of order, a figure without its caption, a figure never named in the text, a legend with a different number of items than the drawing has marks | zaentrum `check-spec.py`, made configurable |
| `register` | an id that is malformed or used twice, a status outside the lifecycle, a change in no package or in two, a reference to a change that doesn't exist or is withdrawn | zaentrum `capabilities.py` |
| `moves` | on a pull request: a status move the lifecycle forbids, or one without its record or evidence. At any time: an approval whose target has changed since it was given, or a waiver whose date has passed | new |
| `trace` | a built change without evidence in a repository its row names; a test naming a change that doesn't exist, is withdrawn or isn't approved yet | new |
| `model` | a value its column doesn't allow, a reference that leads nowhere or points at the wrong level, an inventory row nothing claims, an owed artefact, a row unlinked in a deep area, a generated block or file out of date | zaentrum `capabilities.py`, the generic half; the level, depth and owed-artefact rules are new |
| `decisions` | a decision record's relation that the other record doesn't return | zaentrum `capabilities.py` |
| `hygiene` | an e-mail address, a key or token, or a name from a private patterns file, in a public repository. It prints file, line and rule name, never the matched text. The patterns file stays outside the repository | zaentrum's neutrality check and the private names check |
| `words` (plugin) | a label in the code that differs from the chapter's Words section | new, with Vale |
| `policy` (plugin) | deploy configuration against the project's policies | new, with Conftest/OPA |

Each problem is one line, `file:line: code: what`, with a stable code such as
`CK-REG-003`. The exit status is 1 when there is a problem.
`--format github` writes annotations on the pull request, `--format gitlab`
writes a Code Quality report, and `--format json` writes data.

A plugin is any command that prints one JSON object per line
(`file, line, code, message, level`). Checkli runs it and merges what it
prints. The Vale and Conftest wrappers come with Checkli, and the tools
themselves are installed separately.

## The commands

| Command | What it does |
|---|---|
| `checkli check [--base main]` | every check. With `--base`, also the status moves since that commit |
| `checkli write` | writes the generated blocks |
| `checkli show 11.C30` | a change's brief: its row, the sections and figures its target names, the Words, the decision records it cites, its records and its evidence. It is the reading list zaentrum's AGENTS.md asks a builder to go through, gathered in one place |
| `checkli next` | what may be built now, in order |
| `checkli status [--csv]` | the dashboard as data: changes by status, package and repository; approved and not built; built and not verified; approvals that cover an older text; waivers and when they run out; with the time it ran |
| `checkli status --controls` | each rule of the project, ranked: **enforced** (a check fails in CI when it is broken), **recorded** (the model holds the answer, nothing checks it), **described** (written down, not built). A rule that only a person runs by hand is not counted as enforced |
| `checkli record 11.C30 approved --by owner --ref #654` | writes a record with the fingerprint of the target as it reads now |
| `checkli trace --src DIR [--fetch]` | scans the repositories again and writes `trace.csv` |
| `checkli notes FROM TO` | release notes from the changes that became built or verified between two tags |
| `checkli site OUT` | a static site: the dashboard, a matrix of changes by repository, a page per change, in the nalet design system's look. Every id in the prose links to its item and shows its status; an id that resolves to nothing stays in the text, marked. `--json` writes the resolved model for a site of the project's own |
| `checkli guard` | for code repositories, before a push and in CI: the branch names an approved change, nothing was written inside a generated block, and the change's tests carry its id |
| `checkli init` / `checkli agents` | starts a project. `agents` writes the rules block of AGENTS.md from the configuration, so the written rules and the checks always agree |

## Made for AI builders

This is what Checkli adds that other requirements tools don't: the rules an
agent follows are part of the product.

- **The rules are generated.** AGENTS.md carries a generated block: build only
  approved changes, one at a time, in package order; put the change's id in
  the test name; stop and ask when the target is unclear; never edit a
  generated block; never set verified yourself; never write an installation's
  names in public.
- **The brief is generated.** With `checkli show` and `checkli next`, nobody
  has to put the brief together by hand.
- **Rules are enforced where the agent works.** `checkli guard` runs in the
  code repository, before the push.
- **Everything can be read by a program.** Every command has `--json`, and
  every problem has a stable code.
- **Later:** `checkli mcp`, which offers show, next, check and status as tools
  to an agent.

## Configuration

One file at the root, `checkli.toml`:

```toml
[project]
spec = ["spec/**/*.md"]
docs = ["docs/**/*.md"]

[changes]
id = '(?:\d+|[A-Z])\.C\d+'
columns = ["No.", "Change", "Where", "Today", "Target", "Status"]
records = "spec/records.csv"
roles = ["owner", "reviewer"]
packages = "spec/capabilities/packages.csv"

[changes.where]            # where a change applies -> the repositories that hold its tests
Web = ["chino-web"]
Phone = ["chino-mobile"]
"Android TV" = ["chino-androidtv"]

[trace]
src = ".."                 # clones side by side
tests = ["**/*_test.go", "**/test_*.py", "**/*.test.ts", "**/*Test.kt"]
level = "named"            # named | passed

[[table]]
path = "spec/capabilities/capabilities.csv"
key = "key"
columns.who = { values = ["person", "admin", "operator", "addon", "system"] }
columns.changes = { refs = "change", many = ";" }
columns.spec = { refs = "heading" }

[plugins]
zaentrum = "python3 scripts/checkli_zaentrum.py"   # the project's own rules
words = "vale"
```

## Built with what

**Recommended: Python 3.11 or newer, standard library only** (`tomllib`,
`csv`, `re`, `json`, git through `subprocess`).

- The scripts it replaces are already Python with no dependencies, so
  extracting them is moving code, not rewriting it. The parity proof is then
  straightforward.
- `python3` is on every CI runner and every developer machine.
- With no dependencies, there is nothing to vet and nothing to update.
- It installs with `pipx install checkli` or `uvx checkli`, or as one file:
  every GitHub release carries `checkli.pyz`, which runs with
  `python3 checkli.pyz`. That is the design system's approach too: a release
  file, no registry needed.

The alternative is Go: one binary and a faster start, like the zae CLI. It
means rewriting rather than extracting, and the parity proof gets harder.

Licence: MIT, as the design system.

Checkli is specified with Checkli: its own repository has a Changes table,
`records.csv` and a generated AGENTS.md block from the first release.

## Taking it out of zaentrum, check for check

| Step | What | Done when |
|---|---|---|
| 0 | The owner decides this concept and the open questions. The repository is created with the hygiene check in its first commit | the repository exists |
| 1 (v0.1) | The core, on zaentrum's format: reading the register, `links`, `structure`, `register`, `model` (generic rules), `decisions`, generated blocks. Commands `check`, `write`, `show`, `next`, `status` | Checkli's own tests run zaentrum's three scripts and Checkli on a pinned zaentrum commit, and on one planted fault of every kind the scripts report: both find the same problems |
| 2 (v0.2) | What zaentrum lacks: `records.csv`, the `moves` check, `trace`, `notes` | zaentrum's records are back-filled from git history (the commit where each status cell changed, and the "(approved by the owner …)" notes), and the owner has reviewed that list once |
| 3 (v0.3) | `site`, CI annotations, `guard`, a GitHub issues adapter that keeps each change and its story in step. That adapter replaces the scripts that filed zaentrum's stories | zaentrum's board and register agree |
| 4 (v0.4) | Plugins `words` and `policy`, `hygiene`, inventory extractors as plugins | one other project has adopted Checkli |
| 5 (later) | Process models: a process table in levels, each level-3 process with its expected artefacts, and `checkli diagram`. That command writes BPMN or Mermaid from the tables, uses the ids as the elements' ids, and has a check mode. It draws nothing by hand | a project with a process layer asks for it |

**The switch in zaentrum.** Each script is replaced in its own reviewed pull
request. CI runs both the script and Checkli and compares their results, and
the script is deleted only after they have agreed. zaentrum keeps its
specification and its vocabulary (faces, apps, chapters). It also keeps its
own rules, as a plugin in its repository, and `release.py`: cutting a release
isn't governance, though its notes can come from `checkli notes`. Its site
reads `checkli site --json` where it reads `capabilities.py --json` today.

## What Checkli is not

- It is not an issue tracker. It links to the tracker and doesn't replace it.
- It is not a requirements database with an editor. The editor is the text
  editor, and the review is the pull request.
- It is not a server. Everything runs in the terminal and in CI.
- It doesn't run tests. It reads their names and their results.
- It is not a release tool.

## What the checks still leave open

- A test carrying a change's number shows that someone wrote a test, not that
  the test checks the target. Review does that, and the `passed` level closes
  part of the gap.
- Whether the text is true of the code is checked only through the inventory
  and the tests.
- Verified stays a person's judgement on a released build. Checkli asks for
  the record and can't replace the judgement.

## Open questions for the owner

| No. | Question | Recommended |
|---|---|---|
| 1 | Language | Python, standard library only |
| 2 | Licence | MIT |
| 3 | Where approvals are recorded | `records.csv` in the specification's repository. Other options: the pull request's approvals read through the GitHub API, or commit trailers |
| 4 | Evidence that built requires in zaentrum, at first | `named` on main. `passed` once the code repositories publish their test results |
| 5 | Repository | public from its first commit, under `nalet/checkli`, like the design system |
| 6 | Back-filling zaentrum's records from git history | yes, reviewed once by the owner |
| 7 | What v0.1 holds | step 1 only |
| 8 | Process models (step 5) | later, as a plugin. zaentrum has no process layer today: its hub is the capability |
