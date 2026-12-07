"""checkli init: start Checkli in a project. Writes the .checkli folder and what is
missing in it, and never overwrites a file: the configuration, a first chapter with one
change, the records, the work packages, the meta model with one example row in each
table, and the rules for builders in AGENTS.md (a section added when the file exists).
With --ci github a workflow that checks every push; with --pages one that publishes the
website. Then it writes the generated blocks, so the project passes `checkli check`."""
import os

CONFIG = '''# Checkli: https://github.com/nalet/checkli  (the formats: docs/format.md there)

[project]
name = "{name}"
docs = ["*.md", "docs/**/*.md", ".checkli/spec/*.md"]   # the pages whose links are checked

[changes]
files = [".checkli/spec/*.md"]         # the chapters that hold Changes tables
id = '\\d+\\.C\\d+'                       # a change's number: 1.C1, 12.C30
columns = ["No.", "Change", "Where", "Today", "Target", "Status"]
statuses = ["proposed", "approved", "built", "verified", "withdrawn"]
records = ".checkli/records.csv"       # who decided what, when
roles = ["owner", "reviewer"]          # who may decide: roles, never names (and every key of model/roles.csv)
packages = ".checkli/packages.csv"     # the order of the work

[model]
dir = ".checkli/model"                 # goals, areas, capabilities, processes, components, contracts, roles, responsibilities, scope

[site]
pages = [".checkli/spec/*.md", "README.md"]   # the pages checkli build and checkli serve show

[[block]]
file = ".checkli/spec/README.md"
name = "status"

[[block]]
file = ".checkli/spec/README.md"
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
one at a time, in the order of the [work packages](../packages.csv); who
approved what is in [records.csv](../records.csv). The goals, capabilities,
processes, components, contracts and owners are in [the model](../model/).
`checkli serve` shows all of it as a website.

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

SPEC = '.checkli/spec/start.md#11-checks-in-ci'
MODEL = {
    'roles.csv': 'key,role,description\n'
                 'owner,Owner,"decides: approves, withdraws and verifies changes"\n'
                 'reviewer,Reviewer,reviews a pull request against the change it builds\n'
                 'builder,Builder,builds an approved change: a person or an agent\n',
    'goals.csv': 'key,goal,parent,owner,why\n'
                 'in-step,The specification and the code in step,,owner,what the project says it does is what it does\n',
    'areas.csv': f'key,name,depth,owner,spec\ndelivery,Delivery,working,owner,{SPEC}\n',
    'capabilities.csv': 'key,area,capability,goal,owner,status,changes,spec\n'
                        f'checks-in-ci,delivery,Check the specification on every push,in-step,owner,no,1.C1,{SPEC}\n',
    'processes.csv': 'key,process,parent,level,order,owner,capabilities,spec\n'
                     f'deliver,Deliver a change,,1,1,owner,,{SPEC}\n'
                     f'build-change,Build an approved change,deliver,2,1,builder,checks-in-ci,{SPEC}\n',
    'components.csv': 'key,component,kind,owner,status,code\n'
                      'repository,The repository,data,owner,active,\n'
                      'ci,CI,ci,owner,active,\n',
    'contracts.csv': 'key,contract,kind,provider,consumers,version,definition,owner,status,changes,spec\n'
                     f'spec-format,The specification\'s format,file,repository,ci,1,.checkli/config.toml,owner,active,1.C1,{SPEC}\n',
    'responsibilities.csv': 'item,role,raci\nprocess:build-change,reviewer,C\n',
    'scope.csv': 'key,scope,why\n',
}

RECORDS = 'change,status,date,by,ref,target,code,until,note\n'
PACKAGES = 'key,package,needs,changes,note\nstart,Start,,1.*,The first changes\n'

AGENTS_SECTION = '''## Building from the specification

The rules a builder follows, a person or an agent. `checkli write` writes them
from .checkli/config.toml, so they say what the checks hold.

<!-- generated: rules -->
<!-- end: rules -->
'''

CHECK_WORKFLOW = '''name: checkli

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

PAGES_WORKFLOW = '''# The model as a website, built by checkli into dist/ and published on GitHub Pages.
# In the repository's settings: Pages, source "GitHub Actions".
name: checkli-pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: nalet/checkli@main
        with:
          command: build
          args: --out dist
      - uses: actions/upload-pages-artifact@v5
        with:
          path: dist

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - id: deployment
        uses: actions/deploy-pages@v5
'''


def init(root, name=None, ci=None, pages=False):
    """-> the files written, and the files left as they were"""
    from .core import Project, blocks
    root = os.path.abspath(root)
    name = name or os.path.basename(root)
    files = {'.checkli/config.toml': CONFIG.format(name=name), '.checkli/spec/README.md': README.format(name=name),
             '.checkli/spec/start.md': CHAPTER, '.checkli/records.csv': RECORDS, '.checkli/packages.csv': PACKAGES}
    files.update({f'.checkli/model/{k}': v for k, v in MODEL.items()})
    if ci == 'github':
        files['.github/workflows/checkli.yml'] = CHECK_WORKFLOW
    if pages:
        files['.github/workflows/checkli-pages.yml'] = PAGES_WORKFLOW
    if os.path.exists(os.path.join(root, 'checkli.toml')):
        files.pop('.checkli/config.toml')       # a project that started with checkli.toml keeps it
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
