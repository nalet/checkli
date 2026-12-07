# checkli

**Keep a project's specification and its code in step — for people and for AI agents.**

Every difference between what a project does and what it is meant to do is a
numbered change in a Markdown table, with a status: proposed, approved, built,
verified or withdrawn. Checkli reads those tables and checks that each status
rests on something: an approval on record, for the text as it reads now; a
test that carries the change's number; a release it shipped in. It tells
whoever builds, a person or an agent, what may be built next and what a change
asks for, and it runs the same checks on a laptop, in a pre-commit hook and in
CI. Plain Markdown and CSV in git, no database, no server, no dependencies.

```markdown
| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 3.C1 | Search as you type | Web, Server | a search button | results after each letter, at most 300 ms late | approved |
```

```text
$ checkli check
.checkli/spec/search.md:24: CK-REC-002: 3.C1 was approved on 2026-12-01 for a different target: it changed since; a new record approves the text as it reads now
1 problem; 14 changes, 14 live; 9 records; 41 rows in 9 tables
```

## Start

```sh
pipx install git+https://github.com/nalet/checkli    # or run it from a clone: python3 -m checkli
cd your-project
checkli init --ci github --pages   # writes .checkli/ and AGENTS.md, and two workflows; overwrites nothing
checkli check
checkli serve                      # the model as a website on http://127.0.0.1:8000/
```

## The .checkli folder

```text
.checkli/
  config.toml        what Checkli reads, and how
  spec/              the chapters: how things are meant to work, and their Changes tables
  model/             the meta model, one CSV a part:
    goals.csv          why: each goal and its owner
    areas.csv          the areas of capabilities, with a declared depth
    capabilities.csv   what the project can do, built or not, the goal it serves, its changes
    processes.csv      how the work is done, in levels, each step with the capabilities it needs
    components.csv     the parts that do the work
    contracts.csv      what one part promises another: provider, consumers, version, definition
    roles.csv          the roles that own things; never a person's name
    responsibilities.csv  who else is responsible, consulted or informed
    scope.csv          what is left for later, to a plugin, or out, and why
  records.csv        who decided what, when, for which text
  packages.csv       the order of the work
```

Every item of the model has one owner, a role, accountable for it. A part whose
file is not there is a part the project does not use.

## Commands

| Command | What it does |
|---|---|
| `checkli check [--format text\|github\|json]` | every check; exit 1 on a problem |
| `checkli next` | the approved changes that may be built now, in order |
| `checkli show 3.C1` | one change: its row, its home, its package, its records |
| `checkli record 3.C1 approved --by owner --ref #42` | write a decision, with the fingerprint of the approved text |
| `checkli write` | write the generated blocks of the pages |
| `checkli status [--csv\|--json]` | the register in numbers |
| `checkli build [--out dist]` | the model as a website: goals, capabilities, processes, contracts, owners, changes, records, problems, the chapters |
| `checkli serve` | the same website on this machine, built again when a file changes |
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
mcp` serves next, show, check, status, explain, model and write as MCP tools. How to
connect Claude Code, Codex, Cursor and VS Code: [docs/agents.md](./docs/agents.md).

## Documentation

- [The concept](./docs/concept.md): why Checkli works the way it does
- [The formats](./docs/format.md): the .checkli folder, config.toml, Changes tables, records, packages, the meta model
- [Agents](./docs/agents.md): the loop, the rules, MCP
- [Problems](./docs/problems.md): every problem code, what it means, how to fix it

## Checkli, specified with Checkli

Checkli's own [.checkli folder](./.checkli/spec/README.md) holds its goals, capabilities,
processes, components, contracts, owners and every change, and its website is
built by `checkli build` on every push: https://nalet.github.io/checkli/

<!-- generated: status -->
| Status | Changes |
|---|---|
| proposed | 14 |
| approved | 25 |
| built | 37 |
| verified | 0 |
| withdrawn | 3 |
| all | 79 |
<!-- end: status -->

## Contributing and licence

[CONTRIBUTING.md](./CONTRIBUTING.md) · MIT
