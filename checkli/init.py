"""checkli init: start Checkli in a project. Writes the .checkli folder and what is
missing in it, and never overwrites a file: the configuration, a first chapter with one
change, the records log, the work packages, an example model (one YAML file an entity,
with the examples of each pack named with --pack), and the rules for builders in
AGENTS.md (a section added when the file exists). With --ci github a workflow that
checks every push; with --pages one that publishes the website. Then it writes the
generated blocks, so the project passes `checkli check`."""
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
records = ".checkli/records.jsonl"     # who decided what, when: one decision a line, chained
roles = ["owner", "reviewer"]          # who may decide: roles, never names (and every key of model/roles.csv)
packages = ".checkli/packages.csv"     # the order of the work

[model]
dir = ".checkli/model"                 # one folder a kind, one YAML file an entity: checkli kinds lists them
packs = {packs}                        # beyond the core: enterprise, ddd, togaf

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
approved what is in [the records](../records.jsonl). The goals, capabilities,
processes, components, contracts and owners are in [the model](../model/), one
file an entity. `checkli serve` shows all of it as a website.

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


def init(root, name=None, ci=None, pages=False, packs=()):
    """-> the files written, and the files left as they were"""
    import json
    from .core import Project, blocks
    from .interchange import dump_doc, template_docs
    from .kinds import Registry
    from .packs import load_packs
    root = os.path.abspath(root)
    name = name or os.path.basename(root)
    names, modules, problems = load_packs(list(packs))
    if problems:
        raise SystemExit('checkli: ' + '; '.join(problems))
    files = {'.checkli/config.toml': CONFIG.format(name=name, packs=json.dumps([n for n in names if n != 'core'])),
             '.checkli/spec/README.md': README.format(name=name),
             '.checkli/spec/start.md': CHAPTER, '.checkli/records.jsonl': '', '.checkli/packages.csv': PACKAGES}
    registry = Registry(modules)
    for doc in template_docs(modules):
        kind = registry.get(doc['kind'])
        files[f'.checkli/model/{kind.folder}/{doc["metadata"]["key"]}.yaml'] = dump_doc(doc, registry)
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
