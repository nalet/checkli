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

## 4.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 4.C1 | Tables with a schema | CLI | zaentrum's capabilities.py checks zaentrum's tables alone | section 4.1, for every table the configuration declares | built |
| 4.C2 | The answer rule | CLI | nothing | section 4.2 | built |
| 4.C3 | The form of a reference | CLI | nothing | section 4.3: a column's `pattern`, with the words that say what it should point at | built |
| 4.C4 | Coverage that follows the depth | CLI | nothing | an area's depth decides whether a row linked to nothing is a problem | approved |
| 4.C5 | Owed artefacts | CLI | nothing | each artefact a row should have and lacks is listed as owed, with its path | approved |
| 4.C6 | The inventory and its claims | CLI | zaentrum's inventory.py and capabilities.py, for zaentrum | an inventory table of what the code offers; a table can be required to claim every row of given kinds | approved |
| 4.C7 | Decision records | CLI | zaentrum's capabilities.py checks the relations | relations stated on both sides; an accepted decision whose text changed needs a successor; an optional "done when" with a date | approved |
