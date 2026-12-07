# 4 The model

Beside the register, a project keeps tables of its own: capabilities, areas,
settings, components. Checkli checks them against the schema the
configuration declares for each, and against one another.

## 4.1 Tables and their schema

A table is a CSV file with a key column. For each column the configuration can
say which values it allows, what form a value has, whether it may be empty,
whether it holds several values and with which separator, and what it refers
to: a change, a heading of a page (`spec/x.md#anchor`), or a row of another
table. A key is unique and in kebab-case.

## 4.2 Nothing without an answer

A table can declare an answer rule. A row that is built has every change it
names built. A row that is not built is named by a live change, or has a row
in the scope table that says what becomes of it: later, a plugin's, or ruled
out. Nothing is left without an answer.

## 4.3 A reference names the level it points at

If two tables point into the same tree at different levels, every link
resolves and their join is still empty. A column can therefore require the
form of the id it refers to, for example a level-3 capability and not the area
above it. Ids whose prefix carries the level make a wrong link visible.

## 4.4 Depth, owed artefacts, the inventory and decisions

An area declares its depth: `deep`, `working` or `stub`. A row linked to
nothing is a defect in a deep area, expected in a working one, and the
definition of a stub. A table can expect artefacts for each row, a section or a
file, and each missing one is listed as owed. An inventory lists what the code
offers, and a table can be required to claim each row of it. Decision records
that amend, supersede or extend one another say so on both sides, and an
accepted decision whose text changes needs a successor.

## 4.5 The meta model

Every project can use the same meta model, one CSV file a part in the model
folder (`.checkli/model/`); a part whose file is not there is a part the project
does not use.

- **Goals**: why the project exists. A goal can refine a parent goal.
- **Areas and capabilities**: what the project can do, built or not, each
  serving a goal and named by the changes that build it.
- **Processes**: how the work is done, in up to four levels. A process is one
  level below its parent; a step that nothing refines requires at least one
  capability.
- **Components and contracts**: the parts that do the work and what one
  promises another: an interface, a format, an event, a service level. A
  contract names its provider, its consumers, its version and the file that
  defines it; one without a consumer is a promise to nobody.
- **Roles and responsibilities**: every goal, area, capability, process,
  component and contract has one owner, a role of `roles.csv`, accountable for
  it. `responsibilities.csv` names who else is responsible (R), consulted (C)
  or informed (I). A role is never a person's name.

Every capability serves a goal, and a goal that no capability serves and no
goal refines is a problem: nothing in the model works towards it.

## 4.6 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 4.C1 | Tables with a schema | CLI | nothing: each project checks its tables with scripts of its own | section 4.1, for every table the configuration declares | built |
| 4.C2 | The answer rule | CLI | nothing | section 4.2 | built |
| 4.C3 | The form of a reference | CLI | nothing | section 4.3: a column's `pattern`, with the words that say what it should point at | built |
| 4.C4 | Coverage that follows the depth | CLI | nothing | an area's depth decides whether a row linked to nothing is a problem | approved |
| 4.C5 | Owed artefacts | CLI | nothing | each artefact a row should have and lacks is listed as owed, with its path | approved |
| 4.C6 | The inventory and its claims | CLI | nothing | an inventory table of what the code offers; a table can be required to claim every row of given kinds | approved |
| 4.C7 | Decision records | CLI | nothing | relations stated on both sides; an accepted decision whose text changed needs a successor; an optional "done when" with a date | approved |
| 4.C8 | The meta model, built in | CLI | each project declares its tables | section 4.5: the schemas of goals, areas, capabilities, processes, components, contracts, roles, responsibilities and scope, for the files in the model folder | built |
| 4.C9 | Owners and responsibilities | CLI | an owner is a word in a column | section 4.5: every item has one owner from roles.csv; responsibilities.csv names who else is responsible, consulted or informed, and never the owner again | built |
| 4.C10 | Contracts | CLI | nothing | section 4.5: a contract names its provider and consumers among the components, its version, the file that defines it and its owner; one without a consumer is a problem | built |
| 4.C11 | Processes in levels | CLI | nothing | section 4.5: a process is one level below its parent, no process is its own ancestor, a step that nothing refines requires a capability | built |
| 4.C12 | Goals served | CLI | nothing | section 4.5: every capability serves a goal; a goal that nothing serves and nothing refines is a problem | built |
