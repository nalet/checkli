# 10 Entities, stores and the service

Checkli runs in three ways with one interface: as files in git published as a
static site, on SQLite for one machine or a team, and as a service on Postgres
with the company's sign-in. Every item of the model is an entity with one
envelope, kept as one YAML file in git or one row in a database. The reasons,
the options weighed and what stays are in
[ADR-0001](../../docs/decisions/0001-entities-stores-and-the-service.md).

## 10.1 Entities

An entity has `apiVersion`, `kind`, `metadata` and `spec`. The metadata is the
same for every kind: its `key`, its `name`, its `owner` (a role or a team), its
`lifecycle`, `labels`, a `description`, who is `responsible`, `consulted` and
`informed`, and what it `traces` to. The spec is the kind's own, described by a
JSON Schema that ships with Checkli (`checkli schema`); a project adds kinds of
its own as `.checkli/kinds/<Kind>.schema.json`.

In git an entity is one file, `.checkli/model/<folder>/<key>.yaml`, the folder
being the kind's plural (`capabilities`, `bounded-contexts`). It is written in
a strict subset of YAML that Checkli reads without dependencies: mappings,
lists, `[a, b]` and `{a: b}` on one line, quoted text, `|` and `>` blocks and
comments; no anchors, aliases, tags or second documents. Every value is text
until the schema types it, so `NO` stays `NO`. `.json` files are read as well.
A file outside the subset, in the wrong folder or named other than its key is
a problem with its line.

Changes can be entities too (`kind: Change`), and a chapter's Changes table is
then a generated block written from them. The records are an append-only log,
`.checkli/records.jsonl`: one decision a line, each with its number and the
SHA-256 of the line before, so a changed or removed line shows. CSV is for
import and export, and `checkli migrate` moves a project from the CSV tables.

## 10.2 Stores and the source of truth

The same entities are kept in files, in SQLite or in Postgres, behind one
interface. Both databases have one schema: `entity` (with metadata and spec as
JSON, an etag, a version, who changed it and when), `relation` (every
reference, for graph queries), `record` (the lines of the log, so the chain
still holds) and `audit`. An entity's etag is the SHA-256 of its canonical
JSON, the same in every store.

A workspace says which is its truth:

```toml
[workspace]
truth = "git"                         # or "database"
store = "sqlite:.checkli/checkli.db"  # or postgresql://…; CHECKLI_STORE overrides it
```

In `git` the files are the truth and `checkli sync --to STORE` fills a
database from them. In `database` every command reads the database, and
`checkli sync --from STORE` writes the files from it, as an export.

## 10.3 The read API and the UI

Every read is a GET of a path ending in `.json` under `/api/v1/`, so a static
build writes it as a file and the service answers it live: the index, the
kinds and their schemas, every kind and every entity with its relations both
ways, the changes, records, packages, problems, the specification's pages and
an index for search. One UI reads it: plain JavaScript modules in the package,
without a build step, the same on GitHub Pages and in the service.

## 10.4 The service and access

`checkli serve` answers the read API live from the workspace's truth. With
`[service] writes = true` it also takes writes: `PUT`, `PATCH` and `DELETE` of
an entity's path, each naming the etag it changes in `If-Match`, and decisions
as `POST /api/v1/records`. In `database` the write is kept and audited. In
`git` it becomes a branch with one commit, pushed when configured, and a link
to open the pull request: approval stays in the review.

Sign-in is the company's: behind an authenticating proxy that passes the user
and their groups in headers, trusted only from the proxy's addresses, or with
OIDC built in (the code flow with PKCE, tokens signed with RS256 and checked
against the provider's keys). The identity provider's groups map to roles and
teams. The members of an entity's owner and of those responsible for it edit
it; only the decision roles decide; every write is audited.

## 10.5 A whole company

The core kinds are those every project has: roles and teams, goals,
capabilities in levels, processes in up to four, components, contracts and
changes. The `enterprise` pack adds the rest of a company, by the layers of
ArchiMate:

- **Strategy:** value streams and KPIs.
- **Business:** organisation units and business objects.
- **Technology:** technologies and locations.
- **Governance:** requirements, risks, controls, decisions and initiatives.

A model goes out and in as the ArchiMate exchange format, processes as BPMN
2.0, and contracts come in from their OpenAPI or AsyncAPI definitions.

## 10.6 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 10.C1 | Entities with one envelope | CLI | items are rows of CSV tables, each kind with columns of its own | section 10.1: apiVersion, kind, metadata (key, name, owner, lifecycle, labels, description, responsible, consulted, informed, traces) and spec; a JSON Schema per kind shipped with Checkli (`checkli schema`, `checkli kinds`); a project adds kinds as `.checkli/kinds/<Kind>.schema.json` | approved |
| 10.C2 | One YAML file per entity | CLI | one CSV file per kind | section 10.1: `.checkli/model/<folder>/<key>.yaml` in a strict subset read without dependencies, every value text until the schema types it; `.json` read as well; a file outside the subset, in the wrong folder or named other than its key is a problem with its line | approved |
| 10.C3 | Records as JSON Lines with a hash chain | CLI | records.csv | section 10.1: `.checkli/records.jsonl`, one decision a line with its `seq` and `prev`, the SHA-256 of the line before; a changed or removed line is a problem; `checkli record` appends; records.csv still read | approved |
| 10.C4 | Changes as entities | CLI | changes only in Markdown tables | section 10.1: kind `Change` (where, today, target, status, home); a chapter's Changes table written from them as a generated block; Markdown tables still read, and no change is read from inside a generated block | approved |
| 10.C5 | CSV import, export and migrate | CLI | CSV is the store | `checkli import` and `checkli export` per kind; `checkli migrate` moves the CSV tables to entity files (areas become capabilities of level 1, the scope a capability's `scope`, the responsibilities the items' R, C and I) and records.csv to the log; until then the tables are read as entities | approved |
| 10.C6 | Three stores, one interface | CLI, service | files only | section 10.2: files, SQLite from the standard library, Postgres with the `postgres` extra; one schema for both databases (entity, relation, record, audit); an entity's etag the same in every store | approved |
| 10.C7 | Sync and the source of truth | CLI, service | nothing | section 10.2: `checkli sync --to STORE` and `--from STORE`; `[workspace] truth` is `git` or `database`, with `store` or `CHECKLI_STORE`; in `database` every command reads the database | approved |
| 10.C8 | The read API, static-compatible | API, Pages | the site's pages are written in Python | section 10.3: every read a GET of a `.json` path under `/api/v1/`: the index, kinds and schemas, each kind, each entity with its relations both ways, changes, records, packages, problems, pages, the search index; `checkli build` writes them, the service answers them | approved |
| 10.C9 | One UI over the read API | Pages, service | the site's pages are written in Python | section 10.3: JavaScript modules in the package, no build step, the nalet design system's look; the same on GitHub Pages and in the service; every kind, the views of the project's packs and the specification's pages | approved |
| 10.C10 | Writes in the service | service | nothing | section 10.4: PUT, PATCH and DELETE with `If-Match` on the entity's etag; decisions as `POST /api/v1/records`; in `database` the write kept and audited; in `git` a branch with one commit, pushed when configured, and a link to open the pull request | approved |
| 10.C11 | Enterprise access | service | nothing | section 10.4: sign-in behind an authenticating proxy (headers trusted only from its addresses) or OIDC built in (code flow with PKCE, RS256 checked against the provider's keys); groups mapped to roles and teams; owners and those responsible edit what they own; only decision roles decide; every write audited | approved |
| 10.C12 | Search | Pages, service | nothing | an index searched in the browser on the static site; `/api/v1/search.json?q=` in the service, over the files or in the database | approved |
| 10.C13 | A meta model for a whole company | CLI | nine kinds made for one product | section 10.5: the core kinds (Role, Team, Goal, Capability in levels, Process, Component, Contract, Change) and the enterprise pack's (ValueStream, KPI, OrganisationUnit, BusinessObject, Technology, Location, Requirement, Risk, Control, Decision, Initiative), by layer, each with its schema and rules | approved |
| 10.C14 | Interchange | CLI | nothing | section 10.5: `checkli export --format archimate` or `bpmn`; `checkli import --format archimate`, `bpmn`, `openapi` or `asyncapi`; a contract's `definition` points at its OpenAPI or AsyncAPI file | approved |
