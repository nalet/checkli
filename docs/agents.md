# Checkli for agents

Checkli is made to be used by AI coding agents as much as by people. An agent
gets three things from it: the rules, written into AGENTS.md; the work, in
order, with a brief for each change; and a check that says, with a stable code
and a fix, what is not in step yet.

## The loop

1. `checkli next` — the approved changes that may be built now. Take the first.
2. `checkli show NUMBER` — read its row, its home, its records. Read the section
   its target names.
3. Build it. Name each test with the change's number (`test_3C1_…`,
   `TestSearch3C1…`).
4. Set its status to `built`, run `checkli write`, then `checkli check` until
   it reports no problems; `checkli explain CODE` for any code you do not know.
5. Open a pull request named by the number.

An agent never writes a record on its own, never sets `verified`, never edits a
generated block, and stops and asks when a target is unclear: the
specification changes first, then the code.

## The rules in AGENTS.md

`checkli init` adds a section to AGENTS.md (or writes the file) with a generated
block of these rules, and `checkli write` keeps it in step with .checkli/config.toml.
Every agent that reads AGENTS.md reads them.

## MCP

`checkli mcp` serves Checkli over the Model Context Protocol on stdio. The tools:

| Tool | What it does |
|---|---|
| `checkli_next` | the approved changes that may be built now |
| `checkli_show` | one change, by `number` |
| `checkli_check` | every check; each problem with file, line, code and a fix |
| `checkli_status` | the register in numbers |
| `checkli_explain` | what a problem `code` means and how to fix it |
| `checkli_model` | the rows of one part of the meta model, by `kind`: goals, capabilities, processes, contracts, roles … |
| `checkli_write` | rewrite the generated blocks |

No tool writes a record. Each tool takes an optional `root`, the project folder;
by default the folder the server started in.

Install Checkli once:

```sh
pipx install git+https://github.com/nalet/checkli
```

Then connect it:

**Claude Code**

```sh
claude mcp add checkli -- checkli mcp
```

**A project's `.mcp.json`** (Claude Code, and other clients that read it), and
**Cursor** (`.cursor/mcp.json`):

```json
{"mcpServers": {"checkli": {"command": "checkli", "args": ["mcp"]}}}
```

**Codex** (`~/.codex/config.toml`):

```toml
[mcp_servers.checkli]
command = "checkli"
args = ["mcp"]
```

**VS Code** (`.vscode/mcp.json`):

```json
{"servers": {"checkli": {"type": "stdio", "command": "checkli", "args": ["mcp"]}}}
```

Without installing, from a clone: `python3 -m checkli mcp` with the clone on
`PYTHONPATH`.

## For the people who review

`checkli serve` shows the model as a website while an agent works: goals,
capabilities, processes, contracts, owners, changes and problems, built again
whenever a file changes. `checkli build` writes the same site into `dist/`.

## For programs

- Every command that reports has `--json`; `checkli build` also writes the whole model as `dist/checkli.json`.
- `checkli check --format json` gives each problem with `file`, `line`, `code`,
  `message`, `subject` and `fix`.
- The exit status is 0 when nothing is wrong, 1 when there are problems, 2 when a
  command cannot run.
- The problem codes are stable; [Problems](./problems.md) lists them all.
