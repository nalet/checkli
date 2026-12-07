# The formats

Everything Checkli reads is a text file in the repository. This page is the
reference for each; `checkli init` writes a working example of all of them.

## checkli.toml

At the project's root. Checkli finds it from any folder below.

```toml
[project]
name = "shop"
docs = ["*.md", "docs/**/*.md", "spec/**/*.md"]   # the pages whose links are checked
repository = "https://github.com/you/shop"         # optional: links on the page

[changes]
files = ["spec/*.md"]                  # the files that hold Changes tables
id = '\d+\.C\d+'                       # the form of a change's number
columns = ["No.", "Change", "Where", "Today", "Target", "Status"]
statuses = ["proposed", "approved", "built", "verified", "withdrawn"]
records = "spec/records.csv"
roles = ["owner", "reviewer"]
packages = "spec/packages.csv"         # optional

[[table]]                              # a model table, as many as needed
name = "capabilities"
path = "spec/capabilities.csv"
key = "key"
answer = { status = "status", built = ["built"], changes = "changes", scope = "scope" }
[table.columns]
status = { values = ["built", "partial", "no"] }
changes = { refs = "change", many = ";", pattern = '\d+\.C\d+', what = "a change's number" }
spec = { refs = "heading", required = true }
area = { refs = "table:areas" }

[[block]]                              # a generated block, as many as needed
file = "spec/README.md"
name = "status"                        # status | next | packages | changes | agents | codes | table
# render = "table", table = "capabilities", columns = [...], titles = [...], group = "area"

[hygiene]
allow_mail = ['@users\.noreply\.github\.com$', '@example\.(?:com|org|net)$']
skip = []                              # globs of files the hygiene check leaves alone
```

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

One row a decision. Written by `checkli record`, by the role it names.

| Column | What it holds |
|---|---|
| `change` | the change's number; for a waiver, the item the problem is about, or `*` |
| `status` | `approved`, `reopened`, `verified`, `withdrawn` or `waived` |
| `date` | `YYYY-MM-DD` |
| `by` | one of the configured roles, never a person's name |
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

## Model tables

A CSV with a header and a key column. The schema in `[table.columns]` says per
column: `values` (the values allowed), `pattern` (a regular expression a value
has to match, with `what` saying in words what it should point at), `refs`
(`change`, `heading` for `file.md#anchor` from the root, or `table:NAME`), `many`
(the separator when a cell holds several), `required`. `answer` declares the
rule that leaves nothing without an answer: a row that is not built is named by
a live change or has a row in the scope table.

## Generated blocks

```markdown
<!-- generated: status -->
(written by checkli write; never edit by hand)
<!-- end: status -->
```

## The private names list

For names a public repository must not hold and a public file must not list:
a file outside the repository, named by the environment variable
`CHECKLI_NAMES_FILE`, one rule a line: its name, a tab, a regular expression.
A problem names the file, the line and the rule, never the text.
