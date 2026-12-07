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
spec/search.md:24: CK-REC-002: 3.C1 was approved on 2026-12-01 for a different target: it changed since; a new record approves the text as it reads now
1 problem; 14 changes, 14 live; 9 records; 0 rows in 0 tables
```

## Start

```sh
pipx install git+https://github.com/nalet/checkli    # or run it from a clone: python3 -m checkli
cd your-project
checkli init --ci github    # writes the configuration, a first chapter, the records, AGENTS.md; overwrites nothing
checkli check
```

## Commands

| Command | What it does |
|---|---|
| `checkli check [--format text\|github\|json]` | every check; exit 1 on a problem |
| `checkli next` | the approved changes that may be built now, in order |
| `checkli show 3.C1` | one change: its row, its home, its package, its records |
| `checkli record 3.C1 approved --by owner --ref #42` | write a decision, with the fingerprint of the approved text |
| `checkli write` | write the generated blocks of the pages |
| `checkli status [--csv\|--json]` | the register in numbers |
| `checkli site OUT` | the register as one static page |
| `checkli explain CK-REC-002` | what a problem means and how to fix it |
| `checkli mcp` | the commands as tools for an agent (Model Context Protocol) |
| `checkli init` | start Checkli in a project |

## In CI, before a commit, in an agent

**GitHub Actions**

```yaml
- uses: actions/checkout@v7
- uses: nalet/checkli@main
```

**pre-commit**

```yaml
- repo: https://github.com/nalet/checkli
  rev: main
  hooks:
    - id: checkli
```

**Agents:** AGENTS.md gets the rules, written from the configuration; `checkli
mcp` serves next, show, check, status, explain and write as MCP tools. How to
connect Claude Code, Codex, Cursor and VS Code: [docs/agents.md](./docs/agents.md).

## Documentation

- [The concept](./docs/concept.md): why Checkli works the way it does
- [The formats](./docs/format.md): checkli.toml, Changes tables, records, packages, model tables
- [Agents](./docs/agents.md): the loop, the rules, MCP
- [Problems](./docs/problems.md): every problem code, what it means, how to fix it

## Checkli, specified with Checkli

Checkli's own [specification](./spec/README.md) is a Checkli register, and its
page is written by `checkli site` on every push: https://nalet.github.io/checkli/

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

## Contributing and licence

[CONTRIBUTING.md](./CONTRIBUTING.md) · MIT
