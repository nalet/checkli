# 5 Pages

The specification is pages of Markdown that people read. Checkli checks that
they hold together, and writes the parts of them that come from the model.

## 5.1 Links and anchors

Every relative link leads to a file, and every `#anchor` into a page to a
heading there, made the way GitHub makes it. A heading with `{#id}` is a
problem: nothing that shows these pages reads it.

## 5.2 Generated blocks

The text between `<!-- generated: name -->` and `<!-- end: name -->` is
written by `checkli write` from the model and never by hand. `checkli check`
fails when a block is not what the model says. A block holds tables, lists
and counts; every word in it is a word somebody wrote in a row or in the
configuration. Generated tables inside written prose, never generated prose.

## 5.3 Structure and generated files

A chapter's numbers run in order: its sections, its figures and their
captions, a legend with as many items as its drawing has marks. A whole
generated file, a diagram for one, carries a marker within its first lines;
it is always rewritten, and a written file is never overwritten.

## 5.4 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 5.C1 | Links and anchors | CLI | zaentrum's check-docs.py | section 5.1, for the pages the configuration names | built |
| 5.C2 | Generated blocks | CLI | zaentrum's capabilities.py writes zaentrum's blocks | section 5.2: `checkli write` writes, `checkli check` compares | built |
| 5.C3 | The structure of a chapter | CLI | zaentrum's check-spec.py, for chino's chapters | section 5.3's numbers, for the chapters and the forms the configuration names | approved |
| 5.C4 | Generated files | CLI | nothing | section 5.3's marker; a writer for whole files with a check mode | approved |
