# 9 Adopting Checkli

Checkli is for any project that keeps a specification in git. Adopting it
takes one command, and wiring it into CI, a commit hook or an agent one line
each.

## 9.1 Starting

`checkli init` writes what a project needs to start: the configuration, a
first chapter with one change, the records, the work packages, a page with the
register's numbers, and the rules for builders in AGENTS.md, a section added
when the file exists. It never overwrites a file. With `--ci github` it also
writes a workflow. Then it writes the generated blocks, so the project passes
`checkli check` at once.

## 9.2 Where it runs

The repository is a GitHub Action (`uses: nalet/checkli@main`) that runs
`checkli check` and shows its problems on the pull request, and a pre-commit
hook (`id: checkli`). The formats Checkli reads are documented in one page.

## 9.3 A project with checks of its own

A project that has checks of its own keeps them until Checkli finds exactly
what they find: CI runs both and compares them, and each is replaced in a pull
request of its own. What is the project's alone stays the project's, as a
plugin.

## 9.4 The .checkli folder

Everything Checkli reads lives in one folder, `.checkli/`: `config.toml`,
`records.csv`, `packages.csv`, the meta model's tables in `model/` and the
specification's chapters in `spec/`. A `checkli.toml` at the root is still
read, for projects that started with one. `checkli init` writes the folder,
with one example row in each table of the meta model, and with `--pages` a
workflow that builds the website and publishes it on GitHub Pages.

## 9.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 9.C1 | Parity with the first user's scripts | — | — | withdrawn: Checkli is general, and no one project is its reference; section 9.3 says how any project switches | withdrawn |
| 9.C2 | The first user's plugin | — | — | withdrawn with 9.C1 | withdrawn |
| 9.C3 | The first user's switch, script by script | — | — | withdrawn with 9.C1 | withdrawn |
| 9.C4 | `checkli init` | CLI | a project copies the files from an example | section 9.1 | built |
| 9.C5 | A GitHub Action | CI | a project writes its own workflow step | section 9.2: `action.yml` at the repository's root, problems as annotations | built |
| 9.C6 | A pre-commit hook | CLI | nothing | section 9.2: `.pre-commit-hooks.yaml` with the hook `checkli` | built |
| 9.C7 | The formats, documented | docs | the formats are read from the code | section 9.2: docs/format.md: checkli.toml, Changes tables, records, packages, model tables, generated blocks, the private names list | built |
| 9.C8 | Switching from a project's own checks | CLI, docs | nothing | section 9.3: a way to run a project's checks beside Checkli in CI and compare their problems | approved |
| 9.C9 | The `.checkli` folder | CLI | checkli.toml at the root, the other files wherever it names them | section 9.4 | built |
| 9.C10 | `init` writes the meta model and a Pages workflow | CLI | init writes a chapter, the records and the packages | section 9.4: an example row in each table of the meta model; `--pages` writes the workflow | built |
