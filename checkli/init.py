"""checkli init: start Checkli in a project. Writes what is missing and never overwrites
a file: a configuration, a first chapter with one change, the records, the work
packages, a page with the register's numbers, the rules for builders in AGENTS.md, and
with --ci github a workflow. Then it writes the generated blocks, so the project passes
`checkli check` at once."""
import os

CONFIG = '''# Checkli: https://github.com/nalet/checkli  (the formats: docs/format.md there)

[project]
name = "{name}"
docs = ["*.md", "spec/**/*.md"]

[changes]
files = ["spec/*.md"]                  # the chapters that hold Changes tables
id = '\\d+\\.C\\d+'                       # a change's number: 1.C1, 12.C30
columns = ["No.", "Change", "Where", "Today", "Target", "Status"]
statuses = ["proposed", "approved", "built", "verified", "withdrawn"]
records = "spec/records.csv"           # who decided what, when
roles = ["owner", "reviewer"]          # who may decide: roles, never names
packages = "spec/packages.csv"         # the order of the work

[[block]]
file = "spec/README.md"
name = "status"

[[block]]
file = "spec/README.md"
name = "next"

[[block]]
file = "AGENTS.md"
name = "rules"
render = "agents"

[hygiene]                              # what a public repository must not hold
allow_mail = ['@users\\.noreply\\.github\\.com$', '@example\\.(?:com|org|net)$']
skip = []                              # globs of files the hygiene check leaves alone
'''

README = '''# The specification

Every difference between what {name} does and what it is meant to do is a
numbered change in a chapter's Changes table. Only an approved change is built,
one at a time, in the order of the [work packages](./packages.csv); who
approved what is in [records.csv](./records.csv).

| Chapter | What it specifies |
|---|---|
| [1 Start](./start.md) | the first change |

## Where it stands

<!-- generated: status -->
<!-- end: status -->

## What may be built now

<!-- generated: next -->
<!-- end: next -->
'''

CHAPTER = '''# 1 Start

What this chapter specifies, in a sentence or two. Each section says how
something is meant to work; the Changes table says what differs today.

## 1.1 Checks in CI

`checkli check` runs on every push and pull request, and a problem fails it.

## 1.2 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 1.C1 | Checkli in CI | CI | no check | section 1.1 | proposed |
'''

RECORDS = 'change,status,date,by,ref,target,code,until,note\n'

PACKAGES = 'key,package,needs,changes,note\nstart,Start,,1.*,The first changes\n'

AGENTS_SECTION = '''## Building from the specification

The rules a builder follows, a person or an agent. `checkli write` writes them
from checkli.toml, so they say what the checks hold.

<!-- generated: rules -->
<!-- end: rules -->
'''

WORKFLOW = '''name: checkli

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  checkli:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nalet/checkli@main
'''


def init(root, name=None, ci=None):
    """-> the files written, and the files left as they were"""
    from .core import Project, blocks
    root = os.path.abspath(root)
    name = name or os.path.basename(root)
    files = {
        'checkli.toml': CONFIG.format(name=name),
        'spec/README.md': README.format(name=name),
        'spec/start.md': CHAPTER,
        'spec/records.csv': RECORDS,
        'spec/packages.csv': PACKAGES,
    }
    if ci == 'github':
        files['.github/workflows/checkli.yml'] = WORKFLOW
    written, kept = [], []
    for rel, text in files.items():
        path = os.path.join(root, rel)
        if os.path.exists(path):
            kept.append(rel)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        written.append(rel)
    agents = os.path.join(root, 'AGENTS.md')
    if not os.path.exists(agents):
        with open(agents, 'w', encoding='utf-8') as f:
            f.write(f'# {name}\n\nFor whoever builds {name}, a person or an agent.\n\n' + AGENTS_SECTION)
        written.append('AGENTS.md')
    else:
        with open(agents, encoding='utf-8') as f:
            text = f.read()
        if '<!-- generated: rules -->' in text:
            kept.append('AGENTS.md')
        else:
            with open(agents, 'a', encoding='utf-8') as f:
                f.write(('\n' if text.endswith('\n') else '\n\n') + AGENTS_SECTION)
            written.append('AGENTS.md (a section added)')
    blocks(Project(root), write=True)
    return written, kept
