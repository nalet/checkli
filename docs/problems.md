# Problems

Every problem Checkli reports has a stable code. `checkli explain CODE` prints
one; this table is written from the same source by `checkli write`.

<!-- generated: codes -->
| Code | What it means | How to fix it |
|---|---|---|
| `CK-REG-001` | A row of a Changes table has a number that does not have the configured form. | Give the row a number of the form `[changes] id` sets in checkli.toml, or move the row out of the table. |
| `CK-REG-002` | Two rows carry the same change number. | Give one of them a new number. A number is never reused, even for a withdrawn change. |
| `CK-REG-003` | A change's status is none of the configured statuses. | Use one of `[changes] statuses`, by default proposed, approved, built, verified, withdrawn. |
| `CK-REG-004` | A row has fewer cells than the table's header. | Fill the missing cells; an empty cell is two pipes with a space between them. |
| `CK-PKG-001` | A work package's key is not kebab-case. | Rename it: lowercase words joined by hyphens. |
| `CK-PKG-002` | Two work packages have the same key. | Rename one. |
| `CK-PKG-003` | Two packages take the same whole chapter (`3.*`). | Leave the chapter to one package; name single changes in the other. |
| `CK-PKG-004` | A package names a change, or a chapter, that is not in the register. | Correct the number or add the change. |
| `CK-PKG-005` | A package names a withdrawn change. | Take the withdrawn change out of the package. |
| `CK-PKG-006` | A change is in two packages. | Keep it in one. |
| `CK-PKG-007` | A package needs a package that does not exist. | Correct the key in its `needs` column. |
| `CK-PKG-008` | A package waits for itself, by way of the packages it needs. | Break the cycle in the `needs` columns. |
| `CK-PKG-009` | A live change is in no work package. | Add it to the package it is built with. |
| `CK-REC-001` | A change is approved, built or verified, and no record says who approved it. | The role that approved it writes the record: `checkli record NUMBER approved --by ROLE --ref WHERE`. An agent does not write it on its own. |
| `CK-REC-002` | The change's target changed after it was approved: the approval covers an older text. | Have the change approved again as it reads now (`checkli record NUMBER approved …`), or put the earlier target back. |
| `CK-REC-003` | A change is verified, and no record says who saw it working. | The role that verified it writes a `verified` record. |
| `CK-REC-004` | A change is withdrawn, and no record says who withdrew it. | The role that withdrew it writes a `withdrawn` record. |
| `CK-REC-005` | A record names a change that is not in the register. | The number was mistyped: a record is not changed; have a new one written for the right number. |
| `CK-REC-006` | A record's `by` is none of the configured roles. | Use a role of `[changes] roles`; never a person's name. |
| `CK-REC-007` | A record's date is not YYYY-MM-DD. | Write the date as YYYY-MM-DD. |
| `CK-REC-008` | A record's status is none of approved, reopened, verified, withdrawn, waived. | Use one of them. |
| `CK-REC-009` | An approval holds no fingerprint of the target it approved. | Write approvals with `checkli record`, which adds the fingerprint. |
| `CK-REC-010` | A waiver does not name the problem's code or the date it holds until. | Give it `code` and `until` (YYYY-MM-DD). |
| `CK-REC-011` | A waiver ran out. | Fix the problem it held, or have a new waiver written with a later date. |
| `CK-REC-012` | The records log is broken at this line: a line before it was changed or taken out, a line is not JSON, or its number is not the next. | Put the log back as it was (git has it). Records are only ever appended, with `checkli record`. |
| `CK-MOD-000` | A file the configuration names does not exist. | Create it, or correct the path in checkli.toml. |
| `CK-MOD-001` | A table lacks a column its schema declares. | Add the column to the CSV, or take it out of the schema. |
| `CK-MOD-002` | Two rows of a table, or two entities of a kind, have the same key; or a list names the same thing twice. | Give one a new key, or name it once. |
| `CK-MOD-003` | A key is not kebab-case. | Rename it: lowercase words joined by hyphens. |
| `CK-MOD-004` | A value is none of the values its column or field allows. | Use one of the values the message lists (`checkli schema KIND` shows them). |
| `CK-MOD-005` | A value does not have the form its column or field requires: it points at the wrong kind or level of thing, or is no date. | Point it at what the `pattern` asks for, for example a level-3 capability rather than the one above it; write a date as YYYY-MM-DD. |
| `CK-MOD-006` | A column or a field names a change that is not in the register. | Correct the number. |
| `CK-MOD-007` | A column or a field names a withdrawn change. | Take it out, or name the change that replaced it. |
| `CK-MOD-008` | A reference to a page leads to no file, or to no heading there. | Correct the path or the anchor (`file.md#heading-anchor`). |
| `CK-MOD-009` | A reference finds nothing: no row of that table, no entity of that kind and key, no work package, or a kind no pack of the project has. | Correct the key, add what it names, or add the pack that has the kind (`[model] packs`). |
| `CK-MOD-010` | A row or a capability is built, and a change it names is not. | Build the change, or correct the status. |
| `CK-MOD-011` | A row or a capability is not built, no live change names it and it has no scope: nothing says what becomes of it. | Name the change that builds it, or give it a `scope` that says why it is left (later, a plugin's, out). |
| `CK-MOD-012` | A built row or capability still has a scope. | Delete the scope. |
| `CK-MOD-013` | A required value is empty. | Fill it. |
| `CK-MOD-014` | A reference to a file leads to no file. | Correct the path; it is read from the repository's root. |
| `CK-ENT-001` | An entity file is not in the YAML subset Checkli reads, or not JSON: an anchor, an alias, a tag, a second document, a key twice, a plain value over two lines, a tab in the indent. | Write it plainly, as the message says at the line; quote a value with ": " or " #" in it, and use \| or > for text over several lines. |
| `CK-ENT-002` | An entity file lacks its envelope: apiVersion checkli/v1, kind, metadata with a key. | Start the file with `apiVersion: checkli/v1`, `kind:` and `metadata:` with `key:` and `name:`. |
| `CK-ENT-003` | An entity names a kind that no pack of the project has. | Correct the kind (`checkli kinds` lists them), or add its pack in `[model] packs`. |
| `CK-ENT-004` | An entity file is in the wrong folder, or is named other than its key. | Keep it as `.checkli/model/<folder>/<key>.yaml`, the folder the kind's (`checkli kinds`). |
| `CK-ENT-005` | A value is not of its type: no whole number, number, true or false, list or mapping where the schema asks for one, or outside its range. | Write the value the schema asks for (`checkli schema KIND`). |
| `CK-ENT-006` | A field that the kind does not have: a typo, or a field of a pack the project does not use. | Correct the name (`checkli schema KIND` lists the fields), or add the pack. |
| `CK-ENT-007` | A kind of the project's own (.checkli/kinds/) cannot be read. | Make it a JSON Schema named `<Kind>.schema.json`, the kind's name in UpperCamelCase. |
| `CK-ENT-008` | The configuration names a pack that does not exist. | Use enterprise, ddd or togaf in `[model] packs`. |
| `CK-META-001` | A process or a capability is not one level below its parent (one without a parent is at level 1). | Correct its level or its parent. |
| `CK-META-002` | An entity is its own ancestor, by way of its parents. | Break the cycle in the `parent` field. |
| `CK-META-003` | A responsibility (responsibilities.csv) names an item that does not exist, or is not KIND:KEY. | Write the item as goal:KEY, area:KEY, capability:KEY, process:KEY, component:KEY or contract:KEY; after `checkli migrate`, R, C and I are in the item's metadata. |
| `CK-META-004` | An item's owner is listed again as responsible, consulted or informed. | The owner is the one accountable; list only who else is R, C or I. |
| `CK-META-005` | A contract has no consumer. | Name the components it is promised to, in `consumers`. |
| `CK-META-007` | A process step that nothing refines requires no capability. | Name the capabilities the step needs, in `capabilities`. |
| `CK-META-008` | A capability serves no goal, and no capability above it does. | Name the goals it serves, in `goals`, or on the capability above it. |
| `CK-META-010` | A contract's version is not the version its OpenAPI or AsyncAPI definition gives. | Bring the two in step: the definition is the contract. |
| `CK-META-009` | A goal that no capability serves and no other goal refines. | Name it in the `goals` of the capabilities that serve it, or refine it into goals. |
| `CK-EA-001` | A high risk (likelihood times impact 15 or more) has no control. | Name the controls that keep it in check, in `controls`, or lower the risk. |
| `CK-EA-002` | A requirement nothing answers: no change, no control, and nothing traces to it. | Name the changes that meet it, a control that holds it, or trace an entity to it. |
| `CK-EA-003` | A stage of a value stream needs no capability. | Name the capabilities the stage needs. |
| `CK-DDD-001` | A bounded context is owned by a role, not a team. | Make a team its owner: a context is owned by the team that builds it. |
| `CK-DDD-002` | A contract between two bounded contexts names no pattern. | Name its patterns: the relation, and the upstream and downstream patterns. |
| `CK-DDD-003` | A shared kernel, and one of the two teams is neither its owner nor responsible. | Make one team the owner and the other responsible. |
| `CK-DDD-004` | A contract's patterns do not fit together: two relations, a symmetric relation with an upstream or downstream pattern, or conformist and anticorruption layer at once. | Keep one relation, and on each side the patterns that side follows. |
| `CK-DDD-005` | A term is defined twice in one context. | Keep one definition; two meanings of one word belong in two contexts. |
| `CK-DDD-006` | A word the context avoids is used in the code of its components. | Use the word of the context's language, as the message says. |
| `CK-DDD-007` | A core subdomain is served only by bought or external components. | Build the core; buy the generic. Or the subdomain is not core. |
| `CK-DDD-008` | A component of a bounded context is owned by another team than the context. | The team that owns the context owns its components; or the component belongs to another context. |
| `CK-DDD-009` | A component implements two bounded contexts. | Keep it in one context, or split it. |
| `CK-TOGAF-001` | An entity in the target or a transition traces to no goal, requirement or principle. | Name what it answers, in `metadata.traces`. |
| `CK-TOGAF-002` | An accepted decision names no principle it applies or departs from. | Name the principles, in `applies` or `departs`. |
| `CK-TOGAF-003` | A transition's packages come before those of a transition reached earlier. | Order the transitions by the order of the work, or the packages. |
| `CK-TOGAF-004` | An active component uses a standard on hold or retired. | Move it off the standard, or have a waiver written: a dispensation with a date. |
| `CK-TOGAF-005` | A stakeholder's concern that no viewpoint answers. | Add a viewpoint for it, or name the concern in one. |
| `CK-TOGAF-006` | A transition's date has passed, and its packages are not built. | Build them, or give the transition a new date. |
| `CK-TOGAF-007` | An entity that is not retired names one that is. | Move it to what replaced the retired one, or retire it too. |
| `CK-TOGAF-008` | A viewpoint names a kind or a view that does not exist. | Use a kind of the project (`checkli kinds`) or a view of its packs. |
| `CK-LNK-001` | A relative link leads to no file. | Correct the link. |
| `CK-LNK-002` | A link's anchor names no heading in that page. | Use the anchor GitHub makes from the heading's words. |
| `CK-LNK-003` | A heading carries `{#id}`, which nothing reads. | Take it out; link to the anchor made from the heading's words. |
| `CK-BLK-001` | A generated block, or its file, is missing. | Add `<!-- generated: NAME -->` and `<!-- end: NAME -->` where the block goes. |
| `CK-BLK-002` | A generated block is not what the model says. | Run `checkli write`. Never edit a block by hand. |
| `CK-BLK-003` | A generated block shows a table or a kind that is not there. | Correct `table` or `kind` in the block's configuration. |
| `CK-HYG-001` | A mail address in the repository. | Take it out, or allow its domain in `[hygiene] allow_mail` if it is meant to be public. |
| `CK-HYG-002` | Something that looks like a key or a token. | Take it out and revoke it: it is in the history now. |
| `CK-HYG-003` | A name from the private list (CHECKLI_NAMES_FILE). | Take it out; the rule's name says what kind of name it is. |
<!-- end: codes -->
