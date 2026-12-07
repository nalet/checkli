# 1 The register

Every difference between what Checkli does and what it is meant to do is a
numbered change in a chapter's Changes table, with a status. The register is
all of these tables together. Checkli reads it from the Markdown, so the table
a person reviews in a pull request is the register itself.

## 1.1 Changes in tables

A Changes table has the columns the configuration names; the default is
`No. | Change | Where | Today | Target | Status`. A row's number has the form
the configuration sets (here `1.C1`); it is unique across the register. Its
status is one of `proposed`, `approved`, `built`, `verified` and `withdrawn`.
A row's home is the file and the heading it stands under.

Anything else in the model that names a change, a capability's `changes`
column for one, has to name a change that exists and is not withdrawn.

## 1.2 Work packages

Work packages give the order of the work. A package names its changes one by
one, as a run (`1.C1-1.C4`) or as a whole chapter (`3.*`), and the packages it
waits for. Every change that is not withdrawn is in exactly one package, and
no package waits for itself.

## 1.3 Moves

A pull request that changes a status cell moves a change. The lifecycle says
which moves are allowed: proposed to approved, approved to built, built to
verified, proposed or approved to withdrawn, built back to approved.

## 1.4 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 1.C1 | Read the changes from the chapters' tables | CLI | nothing: zaentrum's capabilities.py reads zaentrum's tables alone | section 1.1: the tables the configuration names, in the files it names, each row a change with its home | built |
| 1.C2 | Numbers and statuses checked | CLI | nothing | a row whose number has another form, a number used twice, a status outside the lifecycle and a row with too few cells are problems | built |
| 1.C3 | Work packages checked | CLI | nothing | section 1.2: every live change in exactly one package, packages that exist, no package that waits for itself | built |
| 1.C4 | References to changes resolve | CLI | nothing | a model column that refers to changes names only changes that exist and are not withdrawn | built |
| 1.C5 | Status moves checked on a pull request | CLI, CI | nothing | section 1.3: `checkli check --base main` compares the register with the base; a move the lifecycle forbids, or one without its record or evidence, is a problem | approved |
