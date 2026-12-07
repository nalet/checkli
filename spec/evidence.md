# 3 Evidence

A change is built when there is evidence, not when somebody sets the status:
a test that carries the change's number, in every repository the change's row
names. There is one path of evidence, from the change to its tests. Issues,
pull requests and commit messages that name a change are shown beside it and
never count; two paths can disagree, and once they can, neither proves
anything.

## 3.1 Tests that carry a number

`checkli trace` reads the repositories the configuration names, at their main
branch, and lists every test whose name carries a change's number:
`trace.csv` (`change, repo, file, line, test`) and `trace-sources.csv`
(`repo, commit`). Most languages cannot put a dot in a name, so the number
also counts without it: `11.C30`, `11C30` and `11_C30` are the same change.

## 3.2 Built needs evidence

The configuration maps the words of a row's Where to repositories. A built
change has a test in each of them. A test that names a change that does not
exist, is withdrawn or is not approved yet is a problem too.

Evidence has two levels: `named`, a test exists on main; `passed`, the
repository's CI reports it passed, read from a JUnit XML report.

## 3.3 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 3.C1 | `checkli trace` | CLI | nothing | section 3.1: trace.csv and trace-sources.csv, written from the repositories at their main | approved |
| 3.C2 | The number without its dot | CLI | nothing | a test named `TestSearch3C1…` or `test_1C1_…` counts for `3.C1` and `1.C1` | approved |
| 3.C3 | Built needs a test in every repository its row names | CLI | the status is set by hand | section 3.2, at the level `named` | approved |
| 3.C4 | The level `passed` | CLI, CI | nothing | a test counts once a JUnit XML report of its repository says it passed | approved |
| 3.C5 | A test for an unknown change | CLI | nothing | a test that names a change that does not exist, is withdrawn or is not approved yet is a problem | approved |
