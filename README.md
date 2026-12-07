# checkli

Checkli keeps a project's specification and its code in step.

Every difference between what a project does and its target is a numbered
change with a status: proposed, approved, built, verified or withdrawn.
Checkli reads these changes from the Markdown and CSV files in git and checks
that each status rests on something: an approval on record, with the text it
approved; a test that carries the change's number; a release it shipped in.
It tells the people and the AI agents who build what may be built next and
what a change asks for, writes the parts of the pages that come from the
model, and runs the same checks on a laptop and in CI. No database, no
server: the text in git is the truth.

- **The register, as a page:** https://nalet.github.io/checkli/
- **The specification:** [spec/](./spec/README.md), Checkli specified with Checkli
- **The concept:** [docs/concept.md](./docs/concept.md), approved on 2026-12-07
- **For whoever builds it:** [AGENTS.md](./AGENTS.md)

## Where it stands

<!-- generated: status -->
| Status | Changes |
|---|---|
| proposed | 0 |
| approved | 27 |
| built | 20 |
| verified | 0 |
| withdrawn | 0 |
| all | 47 |
<!-- end: status -->

This is the bootstrap: enough of Checkli to hold its own register, records and
model and to publish its page. What comes next is in
[the specification](./spec/README.md#what-may-be-built-now).

## Run it

Python 3.11 or newer, nothing else.

```sh
python3 -m checkli check            # every check; exit 1 on a problem
python3 -m checkli write            # the generated blocks
python3 -m checkli status           # the register in numbers
python3 -m checkli show 2.C2        # one change, its home, its records
python3 -m checkli next             # what may be built now
python3 -m checkli site _site       # the register as a page
python3 -m unittest discover -s tests
```

## Licence

MIT
