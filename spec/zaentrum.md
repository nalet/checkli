# 9 zaentrum, the first user

zaentrum's specification works as governance in code already: numbered
changes, rules for builders, scripts that hold the model together in CI.
Checkli takes what any project needs out of it; zaentrum keeps everything of
its own, and keeps its scripts until Checkli replaces them check for check.

## 9.1 Parity

Checkli's own tests run zaentrum's three scripts (`capabilities.py --check`,
`check-spec.py`, `check-docs.py`) and Checkli on a pinned zaentrum commit, and
on one planted fault of every kind the scripts report. Both find the same
problems.

## 9.2 zaentrum's own rules

What only zaentrum has, its faces, its apps and the wiring rules of its
architecture, stays in zaentrum's repository as a plugin.

## 9.3 The switch

Each script is replaced in a reviewed pull request of its own in zaentrum.
CI runs both and compares them before the script is deleted.

## 9.4 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 9.C1 | Parity with zaentrum's scripts | CLI, tests | nothing | section 9.1 | approved |
| 9.C2 | zaentrum's plugin | zaentrum | nothing | section 9.2 | approved |
| 9.C3 | The switch, script by script | zaentrum | zaentrum runs its own three scripts | section 9.3 | approved |
