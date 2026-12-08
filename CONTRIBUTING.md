# Contributing

Checkli is built the way it asks other projects to build.

- **A change starts in the specification.** Open an issue that describes the
  difference between what Checkli does and what it should do. If it is taken up,
  it becomes a numbered change in a chapter of [.checkli/spec/](./.checkli/spec/README.md), with
  the status `proposed`.
- **Only an approved change is built.** Its approval is a line of
  [.checkli/records.jsonl](./.checkli/records.jsonl), written by a maintainer with
  `checkli record`. `python3 -m checkli next` lists what may be built now.
- **A pull request builds one change** and is named by its number. Its tests
  carry the number in their names, the change's status becomes `built`, and
  `python3 -m checkli write` has been run.
- **The checks pass:** `python3 -m unittest discover -s tests` and
  `python3 -m checkli check`.
- **Nothing private:** no mail address, no key, no token, no name of a real
  installation or a private person. The hygiene check looks for them.
- **Standard library only.** Checkli has no dependencies, and keeps none.

[AGENTS.md](./AGENTS.md) holds the same rules for agents, written from the
configuration.
