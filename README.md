# checkli

**Keep a project's specification and its code in step — for people and for AI agents.**

Every difference between what a project does and what it is meant to do is a
numbered change in a Markdown table, with a status: proposed, approved, built,
verified or withdrawn. Checkli reads those tables and checks that each status
rests on something: an approval on record, for the text as it reads now; a
test that carries the change's number; a release it shipped in. It tells
whoever builds, a person or an agent, what may be built next and what a change
asks for, and it runs the same checks on a laptop, in a pre-commit hook and in
CI. Plain Markdown and YAML in git, no dependencies; when a whole company is to
be modelled in the browser, the same model runs on SQLite or Postgres, with the
company's sign-in.

```markdown
| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 3.C1 | Search as you type | Web, Server | a search button | results after each letter, at most 300 ms late | approved |
```

```text
$ checkli check
.checkli/spec/search.md:24: CK-REC-002: 3.C1 was approved on 2026-12-01 for a different target: it changed since; a new record approves the text as it reads now
1 problem; 14 changes, 14 live; 9 records; 41 entities of 7 kinds
```

## Start

```sh
pipx install git+https://github.com/nalet/checkli    # or run it from a clone: python3 -m checkli
cd your-project
checkli init --ci github --pages   # writes .checkli/ and AGENTS.md, and two workflows; overwrites nothing
                                   # --pack enterprise, --pack ddd, --pack togaf for the methods
checkli check
checkli serve                      # the model as a website on http://127.0.0.1:8000/
```

## The .checkli folder

```text
.checkli/
  config.toml        what Checkli reads, and how
  spec/              the chapters: how things are meant to work, and their Changes tables
  model/             the model, one YAML file an entity, a folder a kind:
    goals/             why: each goal and its owner
    capabilities/      what can be done, in levels, built or not, the goals it serves, its changes
    processes/         how the work is done, in levels, each step with the capabilities it needs
    components/        the parts that do the work
    contracts/         what one part promises another: provider, consumers, version, definition
    roles/, teams/     who owns things; a role, never a person's name
    …                  the kinds of the packs: value streams, risks, bounded contexts, principles …
  records.jsonl      who decided what, when, for which text: one line each, chained
  packages.csv       the order of the work
```

```yaml
apiVersion: checkli/v1
kind: Capability
metadata:
  key: type-ahead
  name: Results while typing
  owner: search-team          # the one accountable; responsible, consulted, informed beside it
spec:
  parent: search
  level: 2
  goals: [fast-search]
  status: no
  changes: [3.C1]
```

Every entity has the same envelope and a JSON Schema for its kind
(`checkli schema Capability`). The core kinds are there in every project;
**packs** bring the rest of a company by the layers of ArchiMate (`enterprise`),
**domain-driven design** (`ddd`: subdomains, bounded contexts, the ubiquitous
language, the context map) and **TOGAF** (`togaf`: principles, standards,
baseline and target, transitions, viewpoints, the ADM), each with its rules and
its views.

## Commands

| Command | What it does |
|---|---|
| `checkli check [--format text\|github\|json]` | every check; exit 1 on a problem |
| `checkli next` | the approved changes that may be built now, in order |
| `checkli show 3.C1` | one change: its row, its home, its package, its records |
| `checkli record 3.C1 approved --by owner --ref #42` | write a decision, with the fingerprint of the approved text |
| `checkli write` | write the generated blocks of the pages |
| `checkli status [--csv\|--json]` | the register in numbers |
| `checkli build [--out dist]` | the model as a static website for GitHub Pages: the UI and the read API as files |
| `checkli serve [--writes] [--access proxy\|oidc]` | the same website with the API live; with writes, the service: edits by owners, decisions by the decision roles, sign-in |
| `checkli kinds`, `checkli schema KIND` | the kinds of the project's packs; a kind's JSON Schema |
| `checkli sync --to sqlite:… \| --from postgresql://…` | the model between the files and a database |
| `checkli import KIND FILE`, `checkli export KIND` | a kind's entities from and to CSV |
| `checkli migrate` | move a project from the CSV tables to entity files and the records log |
| `checkli explain CK-REC-002` | what a problem means and how to fix it |
| `checkli mcp` | the commands as tools for an agent (Model Context Protocol) |
| `checkli init` | start Checkli in a project: `.checkli/`, AGENTS.md, workflows |

## In CI, before a commit, in an agent

**GitHub Actions**

```yaml
- uses: actions/checkout@v7
- uses: nalet/checkli@main
```

**GitHub Pages:** `checkli init --pages` writes the workflow; the step that builds is

```yaml
- uses: nalet/checkli@main
  with:
    command: build
    args: --out dist
```

**pre-commit**

```yaml
- repo: https://github.com/nalet/checkli
  rev: main
  hooks:
    - id: checkli
```

**Agents:** AGENTS.md gets the rules, written from the configuration; `checkli
mcp` serves next, show, check, status, explain, kinds, model, entity, search and write as MCP tools. How to
connect Claude Code, Codex, Cursor and VS Code: [docs/agents.md](./docs/agents.md).

## Documentation

- [The concept](./docs/concept.md): why Checkli works the way it does
- [The formats](./docs/format.md): the .checkli folder, config.toml, entities and kinds, Changes tables, records, packages, the read API
- [Decisions](./docs/decisions/): why entities in YAML, three stores and one API ([ADR-0001](./docs/decisions/0001-entities-stores-and-the-service.md)); domain-driven design and TOGAF as packs ([ADR-0002](./docs/decisions/0002-domain-driven-design-and-togaf.md))
- [Agents](./docs/agents.md): the loop, the rules, MCP
- [Problems](./docs/problems.md): every problem code, what it means, how to fix it

## Checkli, specified with Checkli

Checkli's own [.checkli folder](./.checkli/spec/README.md) holds its goals, capabilities,
processes, components, contracts, owners and every change, and, with the `ddd`
pack, its own subdomains, bounded contexts, context map and language. Its
website is built by `checkli build` on every push: https://nalet.github.io/checkli/

<!-- generated: status -->
| Status | Changes |
|---|---|
| proposed | 0 |
| approved | 25 |
| built | 65 |
| verified | 0 |
| withdrawn | 3 |
| all | 93 |
<!-- end: status -->

## Contributing and licence

[CONTRIBUTING.md](./CONTRIBUTING.md) · MIT
