# The formats

Everything Checkli reads is a text file in the repository, in one folder,
`.checkli/`. This page is the reference for each file; `checkli init` writes a
working example of all of them.

```text
.checkli/
  config.toml        the configuration
  spec/*.md          the chapters, with their Changes tables
  model/<folder>/    the entities: one YAML file each, a folder a kind
  kinds/             the project's own kinds (optional)
  records.jsonl      the decisions, one a line, chained
  packages.csv       the work packages, in the order of the work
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
records = ".checkli/records.jsonl"     # records.csv is still read
roles = ["owner", "reviewer"]          # the roles that may decide: a record's `by`
packages = ".checkli/packages.csv"     # optional

[model]
dir = ".checkli/model"                 # the entities, a folder a kind
packs = ["enterprise", "ddd", "togaf"] # beyond the core; ddd and togaf bring enterprise
kinds = ".checkli/kinds"               # the project's own kinds

[workspace]
truth = "git"                          # or "database": then every command reads the store
store = "sqlite:.checkli/checkli.db"   # or postgresql://…; CHECKLI_STORE overrides it

[service]                              # checkli serve
writes = false                         # true: PUT, PATCH, DELETE and POST records
push = false                           # in git: push the branch of a proposal
remote = "origin"
base = "main"                          # the branch a proposal starts from; by default the checked-out one
author_email = "{user}@users.checkli.invalid"
refresh = 2                            # in database: seconds before the model is read again

[access]
mode = "proxy"                         # none (this machine only: localhost, 127.0.0.1), proxy or oidc
trusted_proxies = ["127.0.0.1/32", "::1/128"]   # who may say who the user is
user_header = "X-Forwarded-User"
groups_header = "X-Forwarded-Groups"
groups_separator = ","
admins = ["owner"]                     # roles that edit everything, and the only ones who write teams
public_read = false                    # true: reading needs no sign-in; writing always does
local_roles = []                       # in none: the roles of the local user; all when empty
[access.groups]                        # a group of the identity provider -> roles and teams
"architecture-board" = ["owner"]
"team-search" = ["search-team"]
[access.oidc]                          # mode = "oidc"; see below
issuer = "https://id.example.com/realms/company"
client_id = "checkli"
client_secret_env = "CHECKLI_OIDC_SECRET"
redirect_uri = "https://checkli.example.com/auth/callback"
groups_claim = "groups"
user_claim = "preferred_username"

[site]
pages = [".checkli/spec/*.md", "README.md"]   # the pages the website shows

[[table]]                              # a CSV table of the project's own, as many as needed
name = "settings"
path = ".checkli/settings.csv"
key = "key"
[table.columns]
capability = { refs = "table:capabilities", required = true }
default = { required = true }
where = { values = ["config", "env", "code"] }

[[block]]                              # a generated block, as many as needed
file = ".checkli/spec/README.md"
name = "status"                        # status | next | packages | changes | changes-table | entities | agents | codes | table
# render = "entities", kind = "Capability", columns = [...], titles = [...], group = "parent", leaves = true, has = "scope"
# render = "changes-table", chapter = "3"
# render = "table", table = "settings", columns = [...], titles = [...], group = "...", group_table = "..."

[hygiene]
allow_mail = ['@users\.noreply\.github\.com$', '@example\.(?:com|org|net)$']
skip = []                              # globs of files the hygiene check leaves alone
```

## An entity

One file an entity: `.checkli/model/<folder>/<key>.yaml`, the folder the
kind's (`checkli kinds` lists them). Every kind has the same envelope;
`checkli schema KIND` prints a kind's JSON Schema, and `checkli schema --out DIR`
writes them all, for an editor that checks YAML against a schema.

```yaml
apiVersion: checkli/v1
kind: Contract
metadata:
  key: search-api               # kebab-case, the file's name
  name: The search API
  owner: platform-team          # a role or a team: the one accountable (A)
  lifecycle: baseline           # baseline, transition, target or retired; baseline when not given
  description: |
    What it is, in a few sentences.
  labels: {domain: retail}
  responsible: [search-team]    # R
  consulted: [security]         # C
  informed: [support]           # I
  traces: [fast-search]         # the goals, requirements or principles it answers
spec:
  type: api
  provider: search-service
  consumers: [web, phone]
  version: "2.3"
  definition: apis/search/openapi.yaml
  status: active
  changes: [3.C1]
```

**The YAML Checkli reads** is a strict subset: mappings, lists, `[a, b]` and
`{a: b}` on one line, plain, `'single'` and `"double"` quoted text, `|` and `>`
blocks with `-` or `+`, comments, and one `---` at the start. It refuses
anchors, aliases, tags, a second document, a key twice, a plain value that runs
on to the next line, and tabs in an indent, each with its line. Every value is
text until the kind's schema types it: `NO` stays `NO`, and `2.10` stays
`2.10` in a text field. `.json` files are read as well.

**References** name another entity by its key: `provider: search-service` is a
Component. A field that may point at several kinds tries them in order; a field
for any kind takes `KIND/KEY` (`affects: [Component/search-service]`). `change`
fields take change numbers, `heading` fields a page and its heading from the
root (`.checkli/spec/start.md#11-checks-in-ci`), `file` fields a path from the
root, and `package` fields the key of a work package.

### The kinds

The core pack is always there; the others are named in `[model] packs`.

| Pack | Layer | Kinds |
|---|---|---|
| core | strategy | `Goal` (parent, why), `Capability` (parent, level, depth, goals, status, changes, spec, scope) |
| core | business | `Role`, `Team` (group, roles), `Process` (parent, level 1 to 4, order, capabilities, spec) |
| core | application | `Component` (type, status, sourcing, code), `Contract` (type, provider, consumers, version, definition, status, changes, spec) |
| core | governance | `Change` (where, today, target, status, home) |
| enterprise | strategy | `ValueStream` (customer, goal, stages), `KPI` (measures, unit, target, current, source) |
| enterprise | business | `OrganisationUnit` (parent, type), `BusinessObject` (parent) |
| enterprise | technology | `Technology` (type, version, vendor), `Location` (parent, type) |
| enterprise | governance | `Requirement` (type, source, changes), `Risk` (likelihood, impact, affects, controls), `Control` (requirement, how, evidence), `Decision` (status, date, record, supersedes, affects), `Initiative` (packages, changes, start, end, status) |
| ddd | strategy | `Domain`, `Subdomain` (domain, type, complexity, differentiation, capabilities) |
| ddd | business | `Term` (context, definition, avoid) |
| ddd | application | `BoundedContext` (subdomain, components), `Aggregate` (context, models, invariants, commands, events), `DomainEvent` (publisher, schema, consumers) |
| togaf | technology | `Standard` (ring, category, technology) |
| togaf | governance | `Principle` (statement, rationale, implications), `Transition` (date, packages, after), `Stakeholder` (represents, concerns), `Viewpoint` (stakeholders, concerns, kinds, views) |

A pack also adds fields to the kinds of others: `enterprise` gives a team its
`unit`, a goal its `kpis`, a process its `inputs`, `outputs` and `locations`,
and a component its `technologies`, `locations` and `objects`; `ddd` gives a
contract its `pattern`; `togaf` gives a component and a technology their
`standards`, and a decision what it `applies` and `departs` from.

**The checks over the model:** every value of its type and one of its
values; every reference finds what it names; a process or a capability one
level below its parent, and nothing its own ancestor; the owner not listed
again as R, C or I; a contract with a consumer; a step that nothing refines
needs a capability; every capability serves a goal, itself or through the one
above it, and every goal is served or refined; a capability that is built has
its changes built, and one that is not is named by a live change or has a
`scope` (`answer`: later, plugin or out, and `why`). Each pack adds its own
rules; [Problems](./problems.md) lists every code.

### A kind of the project's own

`.checkli/kinds/<Kind>.schema.json`, the kind's name in UpperCamelCase: a JSON
Schema of its spec, with `x-checkli` for where it belongs.

```json
{"description": "a service we run",
 "x-checkli": {"layer": "application", "owner": "required", "folder": "services"},
 "properties": {"tier": {"type": "integer", "minimum": 1, "maximum": 3},
                "runs": {"type": "string", "x-ref": "Component"}},
 "required": ["tier"]}
```

### CSV in and out, and the earlier tables

`checkli export KIND` writes a kind's entities as CSV and `checkli import KIND
FILE` reads them back: the columns are `key`, `name`, `owner`, `lifecycle`,
`description`, the kind's fields, `responsible`, `consulted`, `informed` and
`traces`; several values in a cell are separated by `;`, and a field that holds
a mapping or a list of mappings is JSON.

A project that kept its model as CSV tables in the model folder (`roles.csv`,
`goals.csv`, `areas.csv`, `capabilities.csv`, `processes.csv`,
`components.csv`, `contracts.csv`, `responsibilities.csv`, `scope.csv`) has
them read as entities until `checkli migrate` moves them: areas become
capabilities of level 1, `scope.csv` becomes each capability's `scope`, and
`responsibilities.csv` the items' R, C and I.

### Exchange with other tools

| Command | What it writes or reads |
|---|---|
| `checkli export --format archimate` | the Open Group's ArchiMate exchange format (3.1): every entity an element of its kind's type, every reference a relationship, the plain fields as properties, the changes as gaps and the work packages as work packages |
| `checkli import FILE --format archimate` | the elements whose kind the project has, by the kind and key they carry or by their type |
| `checkli export --format bpmn` | BPMN 2.0: each process of level 1 with its steps as tasks in order, a lane for each owner, and a diagram a modeller opens |
| `checkli import FILE --format bpmn [--owner R]` | each process as a process of level 1, its tasks and subprocesses as steps of level 2, in the order of the flow; a lane named like a role or team becomes the owner |
| `checkli export --format cml` | the Context Mapper language: domains, subdomains, bounded contexts and the context map |
| `checkli import FILE --format cml --owner TEAM` | the same back: each context with a component of its own, a contract for each relation, with its patterns |
| `checkli import FILE --format openapi` or `asyncapi`, with `--owner`, `--provider`, `--consumers` | a contract from its definition: its name and version from `info`, the file as its `definition` |

An import writes entity files and changes only the fields the file gives; the
check then says what they still need. A contract whose `definition` is an
OpenAPI or AsyncAPI file keeps the same version as the file.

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
unique across the register and never reused. A change can be an entity
instead (`kind: Change`, `.checkli/model/changes/3.C1.yaml` with `where`,
`today`, `target`, `status` and `home`), and its chapter shows it in a
generated block with `render = "changes-table"`. No change is read from inside
a generated block.

## records.jsonl

One decision a line, written by `checkli record` on the word of the role it
names, and never changed afterwards. Each line is a JSON object:

| Field | What it holds |
|---|---|
| `seq` | its number: 1 for the first line, one more on each |
| `change` | the change's number; for a waiver, the item the problem is about, or `*` |
| `status` | `approved`, `reopened`, `verified`, `withdrawn` or `waived` |
| `date` | `YYYY-MM-DD` |
| `by` | one of the roles in `[changes] roles`, never a person's name |
| `ref` | where the decision was taken: a pull request, an issue, a decision record |
| `target` | for an approval: the fingerprint of the target it approved (SHA-256 of the text with whitespace evened out, first 12 characters) |
| `code`, `until` | for a waiver: the problem's code and the last day it holds |
| `note` | anything else, in a few words |
| `prev` | the SHA-256 of the line before, as written; empty on the first |

A line that was changed or taken out breaks the chain at the line after it.
`records.csv`, the earlier form, has the same columns but `seq` and `prev`;
`checkli migrate` turns it into the log.

## packages.csv

| Column | What it holds |
|---|---|
| `key` | kebab-case |
| `package` | its name |
| `needs` | the packages built before it, `;` between them |
| `changes` | its changes: one by one (`3.C1`), as a run (`3.C1-3.C4`) or as a chapter (`3.*`), `;` between them |
| `note` | what it is for |

## A project's own tables

`[[table]]` declares a CSV of the project's own. Per column in
`[table.columns]`: `values` (the values allowed), `pattern` (a regular
expression a value has to match, with `what` saying in words what it should
point at), `refs` (`change`, `heading` for `file.md#anchor` from the root,
`file` for a path from the root, or `table:NAME`), `many` (the separator when a
cell holds several), `required`. `answer` declares the rule that leaves nothing
without an answer: a row that is not built is named by a live change or has a
row in the scope table.

## Generated blocks

```markdown
<!-- generated: status -->
(written by checkli write; never edit by hand)
<!-- end: status -->
```

## The website and the read API

`checkli build --out dist` writes the site: `index.html`, `app.js`, `lib.js`
and `style.css`, the read API as files under `api/v1/`, and `checkli.json`
with the whole model as data. `checkli serve` answers the same paths live.

| Path under `/api/v1/` | What it holds |
|---|---|
| `index.json` | the project, its packs, kinds, views, words and counts |
| `kinds.json`, `schemas/<Kind>.json` | every kind; a kind's JSON Schema |
| `<folder>.json` | a kind's entities, the first 1000; then `<folder>-page-2.json` … |
| `<folder>/<key>.json` | one entity, its `etag`, its relations both ways, its problems |
| `changes.json`, `changes/<number>.json` | the register; one change with its records and what names it |
| `records.json`, `packages.json`, `problems.json` | the decisions and the log's head; the work packages; the problems |
| `pages.json`, `pages/<id>.json` | the specification's pages, rendered |
| `search-index.json` | every entity and change, for search in the browser |
| `search.json?q=`, `me.json`, `audit.json` | live only: search, who is signed in, the audit (admins, in a database) |

## The private names list

For names a public repository must not hold and a public file must not list:
a file outside the repository, named by the environment variable
`CHECKLI_NAMES_FILE`, one rule a line: its name, a tab, a regular expression.
A problem names the file, the line and the rule, never the text.
