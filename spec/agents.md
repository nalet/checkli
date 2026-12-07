# 7 For agents

People and AI agents build the changes. The rules they follow are part of
Checkli, not an afterthought: written from the same configuration the checks
read, so the written rules and the checks cannot drift apart.

## 7.1 The brief

`checkli show NUMBER` prints what a builder reads first: the change's row, its
home, its package, the rows that name it and its records. The full brief adds
the sections and figures its target names, the chapter's words, and the
decision records it cites.

## 7.2 What comes next

`checkli next` lists the approved changes that may be built now: those of the
first packages, in their order, whose earlier packages are built.

## 7.3 The rules, and a guard

`AGENTS.md` carries a generated block with the rules: only approved changes,
one at a time, in package order; the change's number in the test's name; stop
when a target is unclear; never edit a generated block; never write a record
on one's own or set verified; never write a mail address, a secret or a private name.
`checkli guard` holds them in a code repository, before a push and in CI.

## 7.4 Tools for agents

`checkli mcp` serves the commands over the Model Context Protocol on stdio:
next, show, check, status, explain and write, each reading the project anew on
every call. No tool writes a record. Every problem has a stable code;
`checkli explain CODE` says what it means and how to fix it, and
`docs/problems.md` lists every code, written from the same source. A guide
says how to connect the common agents.

## 7.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 7.C1 | `checkli show` | CLI | a person puts the brief together | section 7.1's first part, with `--json` | built |
| 7.C2 | The full brief | CLI | nothing | section 7.1's second part: the sections and figures the target names, the words and the decision records | approved |
| 7.C3 | `checkli next` | CLI | nothing | section 7.2, with `--json` | built |
| 7.C4 | The rules block | CLI | the rules are written by hand in each project | section 7.3's rules, written into AGENTS.md from the configuration | built |
| 7.C5 | `checkli guard` | CLI, CI | nothing | the branch names an approved change, nothing was written inside a generated block, the change's tests carry its number | approved |
| 7.C6 | `checkli mcp` | CLI, agents | an agent runs the commands in a shell and reads their text | section 7.4: an MCP server on stdio with the tools next, show, check, status, explain and write; none writes a record | built |
| 7.C7 | Problem codes explained | CLI, docs | a code says nothing about the fix | section 7.4: `checkli explain CODE`, a fix with each problem in `--format json` and in MCP, and docs/problems.md written from the same table | built |
| 7.C8 | A guide for agents | docs | nothing | docs/agents.md: the loop, the rules, and how to connect Claude Code, Codex, Cursor and VS Code | built |
