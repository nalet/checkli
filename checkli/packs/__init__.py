"""Packs: a method's kinds, rules, views, templates and words, named in the
configuration (`[model] packs = ["ddd", "togaf"]`). The core pack is always there and is
method-neutral: roles and teams, goals, capabilities, processes, components, contracts
and changes. A pack may need another; naming it brings that one too.

A pack is a module with NAME, ABOUT, NEEDS, KINDS, EXTEND (fields it adds to kinds of
other packs), VIEWS, WORDS, TEMPLATE (the entities `checkli init --pack` writes) and
rules(model, project)."""
from . import core, ddd, enterprise, togaf

PACKS = {'core': core, 'enterprise': enterprise, 'ddd': ddd, 'togaf': togaf}


def load_packs(names):
    """-> (the names, the modules in order, problems)"""
    problems, out = [], ['core']

    def add(n):
        if n in out:
            return
        if n not in PACKS:
            problems.append(f'[model] packs names "{n}", which is no pack; the packs are {", ".join(PACKS)}')
            return
        for need in PACKS[n].NEEDS:
            add(need)
        out.append(n)
    for n in names or []:
        add(n)
    return out, [PACKS[n] for n in out], problems
