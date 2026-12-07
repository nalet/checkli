# 2 Records

A record says who decided what, when, and where the decision was taken. The
status of a change says where it stands; the record says who moved it there.
They are two fields on purpose: a finished change can still be unapproved.

## 2.1 A record

One row of `records.csv`: `change, status, date, by, ref, target, code, until,
note`. The status is `approved`, `reopened`, `verified`, `withdrawn` or
`waived`. `by` is a role the configuration lists, never a person's name. `ref`
is where the decision was taken: a pull request, an issue, a decision record
or a document.

A change that is approved, built or verified has an approval on record; a
verified change also a record of who saw it working; a withdrawn change a
record of who withdrew it. `checkli record` writes a record; nothing else
does.

## 2.2 What an approval covers

An approval covers the target as it read on the day. The record keeps a
fingerprint of the target's text, the first twelve characters of its SHA-256
with whitespace evened out. If the target changes afterwards, the change is
reported as approved for an older text until a new record approves it as it
reads now. An approval that survives an edit is worse than none: it looks like
a statement about the row as it stands.

## 2.3 Waivers

A waiver accepts a known problem until a date: status `waived`, the problem's
code, the item it concerns (or `*`) and the date in `until`. Until that date
the problem does not fail the check; it is counted as held. After it, the
waiver is a problem of its own. Without a dated record, a problem that is
known and accepted looks the same as one nobody has noticed.

## 2.4 Records from history

A project that adopts Checkli has decisions on record already, in its git
history and in sentences such as "approved by the owner" in a target's text.
They can be turned into records once, and reviewed once.

## 2.5 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 2.C1 | Records, checked | CLI | approvals are sentences in a target's text | section 2.1: an approved, built or verified change without an approval on record, a verified one without a verified record, a withdrawn one without a withdrawn record, and a record by a role the configuration does not list are problems | built |
| 2.C2 | An approval covers its target's text | CLI | nothing | section 2.2: the record keeps the target's fingerprint; a change whose target changed since its last approval is a problem until a new record | built |
| 2.C3 | `checkli record` | CLI | records are typed by hand | `checkli record NUMBER STATUS --by ROLE --ref REF` appends a row, with the fingerprint for an approval and today's date unless one is given | built |
| 2.C4 | Waivers with a date | CLI | nothing | section 2.3: a waiver holds a problem of its code until its date; a waiver that ran out is a problem | built |
| 2.C5 | Records from git history | CLI | nothing | section 2.4: `checkli backfill` proposes a record for each change from the commit that set its status and from approval sentences in its text, for one review | approved |
