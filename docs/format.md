# The formats

Everything Checkli reads is a text file in the repository, in one folder,
`.checkli/`. This page is the reference for each file; `checkli init` writes a
working example of all of them.

```text
.checkli/
  config.toml      spec/*.md      model/*.csv      records.csv      packages.csv
```

Checkli finds `.checkli/config.toml` from any folder of the repository. A
`checkli.toml` at the root is read as well, for projects that started with one.
Every path in the configuration is written from the repository's root.

## config.toml

```toml
[project]
name = "shop"
about = "One sentence the website shows on its first page."
repository = "https://github.com/you/shop"          # optional: links to the files on the website
docs = ["*.md", "docs/**/*.md", ".checkli/spec/*.md"]   # the pages whose links are checked

[changes]
files = [".checkli/spec/*.md"]         # the files that hold Changes tables
id = '\d+\.C\d+'                       # the form of a change's number
columns = ["No.", "Change", "Where", "Today", "Target", "Status"]
statuses = ["proposed", "approved", "built", "verified", "withdrawn"]
records = ".checkli/records.csv"
roles = ["owner", "reviewer"]          # the roles that may decide: a record's `by`
packages = ".checkli/packages.csv"     # optional

[model]
dir = ".checkli/model"                 # the meta model; see below

[site]
pages = [".checkli/spec/*.md", "README.md"]   # the pages the website shows

[[table]]                              # a table of the project's own, as many as needed
name = "settings"
path = ".checkli/model/settings.csv"
key = "key"
[table.columns]
capability = { refs = "table:capabilities", required = true }
default = { required = true }
where = { values = ["config", "env", "code"] }

[[block]]                              # a generated block, as many as needed
file = ".checkli/spec/README.md"
name = "status"                        # status | next | packages | changes | agents | codes | table
# render = "table", table = "capabilities", columns = [...], titles = [...], group = "area", group_table = "areas"

[hygiene]
allow_mail = ['@users\.noreply\.github\.com$', '@example\.(?:com|org|net)$']
skip = []                              # globs of files the hygiene check leaves alone
```

## The meta model

One CSV file a part in the model folder, each with a header and, but for the
responsibilities, a `key` column in kebab-case. A part whose file is not there
is a part the project does not use. `owner` is always a key of `roles.csv`: the
one role accountable for the item.

| File | Columns | What the checks hold |
|---|---|---|
| `roles.csv` | `key`, `role`, `description` | a role is a role, never a person's name |
| `goals.csv` | `key`, `goal`, `parent`, `owner`, `why` | no goal is its own ancestor; a goal that no capability serves and no goal refines is a problem |
| `areas.csv` | `key`, `name`, `depth` (`deep`, `working`, `stub`), `owner`, `spec` | `spec` leads to a heading |
| `capabilities.csv` | `key`, `area`, `capability`, `goal`, `owner`, `status` (`built`, `partial`, `no`), `changes`, `spec` | every capability serves a goal; one that is built has its changes built; one that is not is named by a live change or has a scope row |
| `processes.csv` | `key`, `process`, `parent`, `level` (1 to 4), `order`, `owner`, `capabilities`, `spec` | a process is one level below its parent; a step that nothing refines requires at least one capability |
| `components.csv` | `key`, `component`, `kind`, `owner`, `status` (`planned`, `active`, `retired`, `external`), `code` | `code` is a file or folder that exists |
| `contracts.csv` | `key`, `contract`, `kind` (`api`, `event`, `schema`, `file`, `cli`, `service-level`, `agreement`), `provider`, `consumers`, `version`, `definition`, `owner`, `status` (`proposed`, `active`, `deprecated`, `retired`), `changes`, `spec` | provider and consumers are components; a contract has at least one consumer; `definition` is a file that exists |
| `responsibilities.csv` | `item` (`goal:KEY`, `area:KEY`, `capability:KEY`, `process:KEY`, `component:KEY`, `contract:KEY`), `role`, `raci` (`R`, `C`, `I`) | the item exists; the owner is not listed again |
| `scope.csv` | `key`, `scope` (`later`, `plugin`, `out`), `why` | a capability that is built needs no row |

Several values in one cell are separated by `;`. `spec` is a page and its
heading from the root (`.checkli/spec/start.md#11-checks-in-ci`).

## A Changes table

Any table in the change files whose header is exactly the configured columns.
The first column is the number, the second the title, the third where the
change applies, the fourth what is there today, the last the status; the
target is the column between today and the status. A `|` inside a cell is
written `\|`.

```markdown
## 3.4 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 3.C1 | Search as you type | Web, Server | a search button | results after each letter, at most 300 ms late | approved |
| 3.C2 | Search in the app | Phone | no search | the same search as the web | proposed |
```

A change's home is the file and the heading above its table; its number is
unique across the register and never reused.

## records.csv

One row a decision. Written by `checkli record`, on the word of the role it names.

| Column | What it holds |
|---|---|
| `change` | the change's number; for a waiver, the item the problem is about, or `*` |
| `status` | `approved`, `reopened`, `verified`, `withdrawn` or `waived` |
| `date` | `YYYY-MM-DD` |
| `by` | one of the roles in `[changes] roles`, never a person's name |
| `ref` | where the decision was taken: a pull request, an issue, a decision record |
| `target` | for an approval: the fingerprint of the target it approved (SHA-256 of the text with whitespace evened out, first 12 characters) |
| `code`, `until` | for a waiver: the problem's code and the last day it holds |
| `note` | anything else, in a few words |

## packages.csv

| Column | What it holds |
|---|---|
| `key` | kebab-case |
| `package` | its name |
| `needs` | the packages built before it, `;` between them |
| `changes` | its changes: one by one (`3.C1`), as a run (`3.C1-3.C4`) or as a chapter (`3.*`), `;` between them |
| `note` | what it is for |

## A project's own tables

`[[table]]` declares a CSV of the project's own, or replaces a part of the meta
model with the same name. Per column in `[table.columns]`: `values` (the
values allowed), `pattern` (a regular expression a value has to match, with
`what` saying in words what it should point at), `refs` (`change`, `heading`
for `file.md#anchor` from the root, `file` for a path from the root, or
`table:NAME`), `many` (the separator when a cell holds several), `required`.
`answer` declares the rule that leaves nothing without an answer: a row that is
not built is named by a live change or has a row in the scope table.

## Generated blocks

```markdown
<!-- generated: status -->
(written by checkli write; never edit by hand)
<!-- end: status -->
```

## The website

`checkli build --out dist` writes the site: `index.html` and one page a view
(goals, capabilities, processes, contracts, components, owners, changes,
records, problems, pages), each page of `[site] pages` as HTML, one
`style.css`, and `checkli.json` with the whole model as data.

## The private names list

For names a public repository must not hold and a public file must not list:
a file outside the repository, named by the environment variable
`CHECKLI_NAMES_FILE`, one rule a line: its name, a tab, a regular expression.
A problem names the file, the line and the rule, never the text.
