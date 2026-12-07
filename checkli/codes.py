"""Every problem Checkli reports, by its code: what it means and how to fix it. The codes
are stable; a tool or an agent can rely on them. `checkli explain CODE` prints one, and
docs/problems.md holds them all, written from this table."""

CODES = {
    # the register
    'CK-REG-001': ('A row of a Changes table has a number that does not have the configured form.',
                   'Give the row a number of the form `[changes] id` sets in checkli.toml, or move the row out of the table.'),
    'CK-REG-002': ('Two rows carry the same change number.',
                   'Give one of them a new number. A number is never reused, even for a withdrawn change.'),
    'CK-REG-003': ('A change\'s status is none of the configured statuses.',
                   'Use one of `[changes] statuses`, by default proposed, approved, built, verified, withdrawn.'),
    'CK-REG-004': ('A row has fewer cells than the table\'s header.',
                   'Fill the missing cells; an empty cell is two pipes with a space between them.'),
    # work packages
    'CK-PKG-001': ('A work package\'s key is not kebab-case.', 'Rename it: lowercase words joined by hyphens.'),
    'CK-PKG-002': ('Two work packages have the same key.', 'Rename one.'),
    'CK-PKG-003': ('Two packages take the same whole chapter (`3.*`).', 'Leave the chapter to one package; name single changes in the other.'),
    'CK-PKG-004': ('A package names a change, or a chapter, that is not in the register.', 'Correct the number or add the change.'),
    'CK-PKG-005': ('A package names a withdrawn change.', 'Take the withdrawn change out of the package.'),
    'CK-PKG-006': ('A change is in two packages.', 'Keep it in one.'),
    'CK-PKG-007': ('A package needs a package that does not exist.', 'Correct the key in its `needs` column.'),
    'CK-PKG-008': ('A package waits for itself, by way of the packages it needs.', 'Break the cycle in the `needs` columns.'),
    'CK-PKG-009': ('A live change is in no work package.', 'Add it to the package it is built with.'),
    # records
    'CK-REC-001': ('A change is approved, built or verified, and no record says who approved it.',
                   'The role that approved it writes the record: `checkli record NUMBER approved --by ROLE --ref WHERE`. An agent does not write it on its own.'),
    'CK-REC-002': ('The change\'s target changed after it was approved: the approval covers an older text.',
                   'Have the change approved again as it reads now (`checkli record NUMBER approved …`), or put the earlier target back.'),
    'CK-REC-003': ('A change is verified, and no record says who saw it working.', 'The role that verified it writes a `verified` record.'),
    'CK-REC-004': ('A change is withdrawn, and no record says who withdrew it.', 'The role that withdrew it writes a `withdrawn` record.'),
    'CK-REC-005': ('A record names a change that is not in the register.', 'Correct the number in records.csv.'),
    'CK-REC-006': ('A record\'s `by` is none of the configured roles.', 'Use a role of `[changes] roles`; never a person\'s name.'),
    'CK-REC-007': ('A record\'s date is not YYYY-MM-DD.', 'Write the date as YYYY-MM-DD.'),
    'CK-REC-008': ('A record\'s status is none of approved, reopened, verified, withdrawn, waived.', 'Use one of them.'),
    'CK-REC-009': ('An approval holds no fingerprint of the target it approved.',
                   'Write approvals with `checkli record`, which adds the fingerprint.'),
    'CK-REC-010': ('A waiver does not name the problem\'s code or the date it holds until.', 'Give it `code` and `until` (YYYY-MM-DD).'),
    'CK-REC-011': ('A waiver ran out.', 'Fix the problem it held, or have a new waiver written with a later date.'),
    # the model
    'CK-MOD-000': ('A file the configuration names does not exist.', 'Create it, or correct the path in checkli.toml.'),
    'CK-MOD-001': ('A table lacks a column its schema declares.', 'Add the column to the CSV, or take it out of the schema.'),
    'CK-MOD-002': ('Two rows of a table have the same key.', 'Give one a new key.'),
    'CK-MOD-003': ('A key is not kebab-case.', 'Rename it: lowercase words joined by hyphens.'),
    'CK-MOD-004': ('A value is none of the values its column allows.', 'Use one of the column\'s `values`.'),
    'CK-MOD-005': ('A value does not have the form its column requires: it points at the wrong kind or level of thing.',
                   'Point it at what the column\'s `pattern` asks for, for example a level-3 capability rather than the area above it.'),
    'CK-MOD-006': ('A column names a change that is not in the register.', 'Correct the number.'),
    'CK-MOD-007': ('A column names a withdrawn change.', 'Take it out, or name the change that replaced it.'),
    'CK-MOD-008': ('A reference to a page leads to no file, or to no heading there.', 'Correct the path or the anchor (`file.md#heading-anchor`).'),
    'CK-MOD-009': ('A reference to another table\'s row finds no such row.', 'Correct the key, or add the row.'),
    'CK-MOD-010': ('A row is built, and a change it names is not.', 'Build the change, or correct the row\'s status.'),
    'CK-MOD-011': ('A row is not built, no live change names it and the scope table has no row for it: nothing says what becomes of it.',
                   'Name the change that builds it, or add a scope row that says why it is left (later, a plugin\'s, out).'),
    'CK-MOD-012': ('A built row still has a scope row.', 'Delete the scope row.'),
    'CK-MOD-013': ('A required value is empty.', 'Fill it.'),
    'CK-MOD-014': ('A reference to a file leads to no file.', 'Correct the path; it is read from the repository\'s root.'),
    # the meta model
    'CK-META-001': ('A process is not one level below its parent (a process without a parent is at level 1).',
                    'Correct its level or its parent.'),
    'CK-META-002': ('A goal or a process is its own ancestor, by way of its parents.', 'Break the cycle in the `parent` column.'),
    'CK-META-003': ('A responsibility names an item that does not exist, or is not KIND:KEY.',
                    'Write the item as goal:KEY, area:KEY, capability:KEY, process:KEY, component:KEY or contract:KEY.'),
    'CK-META-004': ('A responsibility lists an item\'s owner again.', 'The owner is the one accountable role; list only who else is R, C or I.'),
    'CK-META-005': ('A contract has no consumer.', 'Name the components it is promised to, in `consumers`.'),
    'CK-META-007': ('A process step that nothing refines requires no capability.', 'Name the capabilities the step needs, in `capabilities`.'),
    'CK-META-008': ('A capability serves no goal.', 'Name the goal it serves, in `goal`.'),
    'CK-META-009': ('A goal that no capability serves and no other goal refines.', 'Name it as the goal of the capabilities that serve it, or refine it into goals.'),
    # pages
    'CK-LNK-001': ('A relative link leads to no file.', 'Correct the link.'),
    'CK-LNK-002': ('A link\'s anchor names no heading in that page.', 'Use the anchor GitHub makes from the heading\'s words.'),
    'CK-LNK-003': ('A heading carries `{#id}`, which nothing reads.', 'Take it out; link to the anchor made from the heading\'s words.'),
    'CK-BLK-001': ('A generated block, or its file, is missing.', 'Add `<!-- generated: NAME -->` and `<!-- end: NAME -->` where the block goes.'),
    'CK-BLK-002': ('A generated block is not what the model says.', 'Run `checkli write`. Never edit a block by hand.'),
    # hygiene
    'CK-HYG-001': ('A mail address in the repository.', 'Take it out, or allow its domain in `[hygiene] allow_mail` if it is meant to be public.'),
    'CK-HYG-002': ('Something that looks like a key or a token.', 'Take it out and revoke it: it is in the history now.'),
    'CK-HYG-003': ('A name from the private list (CHECKLI_NAMES_FILE).', 'Take it out; the rule\'s name says what kind of name it is.'),
}


def explain(code):
    what, fix = CODES.get(code.upper(), (None, None))
    if not what:
        return None
    return {'code': code.upper(), 'what': what, 'fix': fix}
