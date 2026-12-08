# Building Checkli

For whoever builds a change of Checkli, a person or an agent. Checkli is
specified with Checkli: the changes are in the chapters of [.checkli/spec/](./.checkli/spec/README.md),
the approvals in [.checkli/records.jsonl](./.checkli/records.jsonl).

## The rules

Written by `checkli write` from [.checkli/config.toml](./.checkli/config.toml), so they say what
the checks hold.

<!-- generated: rules -->
1. Build only a change whose status is `approved`. Every difference between what is built and the target is a numbered change (`1.C1`, `1.C2`) in a Changes table; its status is one of `proposed`, `approved`, `built`, `verified`, `withdrawn`.
2. One change at a time, in the order of the work packages (`checkli next`). Anything no change names stays as it is.
3. Read the change first: `checkli show <number>`.
4. If the target is unclear, contradicts another change or cannot be built as written, stop and say so. The specification changes first, then the code.
5. Give each test a name that carries the change's number; a name that cannot hold a dot drops it (`1C1`).
6. Never edit the text between `<!-- generated: … -->` and `<!-- end: … -->`: `checkli write` writes it.
7. A record says who decided, by role (`owner`, `reviewer`), in `.checkli/records.jsonl`: write one (`checkli record`) only on the word of the role it names, and never set `verified` yourself.
8. Never write a mail address, a key, a token, or a name of a real installation or a private person into the repository.
9. When the change is built: its status `built`, its tests pass, and `checkli check` passes.
<!-- end: rules -->

## Build and test

Nothing is compiled. The code is the package `checkli/`, standard library
only; the tests are in `tests/`, each named with the change it proves.

```sh
python3 -m unittest discover -s tests   # the tests
python3 -m checkli check                # Checkli on its own specification
python3 -m checkli write                # after a change to the model or the register
python3 -m checkli serve                # the model as a website on http://127.0.0.1:8000/
```

Everything Checkli reads about itself is in [.checkli/](./.checkli/config.toml):
the configuration, the records, the work packages, the meta model in
`model/` and the chapters in `spec/`.

CI runs the tests and the check on every push and pull request
(`.github/workflows/ci.yml`), and builds the website into `dist/` and
publishes it from main (`.github/workflows/pages.yml`).
