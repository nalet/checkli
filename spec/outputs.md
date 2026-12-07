# 6 Outputs

What Checkli writes for people to read and for programs to use. Every output
is the output of a program that can be run again, with the time it ran; no
number in it is typed.

## 6.1 Status and the page

`checkli status` gives the register in numbers: changes by status, what is
approved and not built, what is built and not verified, approvals given for an
older text, waivers and when they run out. `--csv` and `--json` give the same
as data. `checkli site OUT` writes the register as one static page in the
nalet design system's look: the capabilities by area, what may be built now,
the packages, every change with its approval, the records and the problems.

## 6.2 Problems for CI

`checkli check` prints one line a problem, `file:line: code: what`, with a
stable code, and exits 1 when there is one. `--format github` writes them as
annotations on a pull request, `--format json` as data.

## 6.3 Notes, controls and releases

`checkli notes FROM TO` lists the changes that became built or verified between
two tags, under the titles people wrote. `checkli status --controls` ranks
each rule of the project: enforced (a check fails in CI), recorded (the model
holds the answer, nothing checks it) or described. A release ships as one file
that runs with `python3`, and installs with `pipx`.

## 6.4 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 6.C1 | `checkli status` | CLI | nothing | section 6.1's numbers, with `--csv` and `--json` and the time it ran | built |
| 6.C2 | `checkli site` | CLI, Pages | nothing | section 6.1's page, every value escaped, and `--json` for a site of one's own | built |
| 6.C3 | `checkli notes` | CLI | zaentrum's release notes are commit subjects | section 6.3: the changes built or verified between two tags, with their records and tests | approved |
| 6.C4 | `checkli status --controls` | CLI | nothing | section 6.3's ranking of every rule | approved |
| 6.C5 | Problems for CI | CLI, CI | nothing | section 6.2: text, GitHub annotations and JSON | built |
| 6.C6 | GitLab Code Quality | CLI, CI | nothing | `--format gitlab` writes a Code Quality report | approved |
| 6.C7 | Ids in prose resolved on the page | Pages | nothing | a change's number in a page's prose links to the change and shows its status; an id that leads nowhere stays, marked | approved |
| 6.C8 | Releases | CI | nothing | each release carries `checkli.pyz`; `pipx install` works from the repository | approved |
