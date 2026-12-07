# 10 Entities, stores and the service

Checkli runs in three ways with one interface: as files in git published as a
static site, on SQLite for one machine or a team, and as a service on Postgres
with the company's sign-in. Every item of the model is an entity with one
envelope, kept as one YAML file in git or one row in a database. The reasons,
the options weighed and what stays are in
[ADR-0001](../../docs/decisions/0001-entities-stores-and-the-service.md).

## 10.1 Entities

An entity has `apiVersion`, `kind`, `metadata` (key, name, owner, labels) and
`spec`. Each kind's fields are described by a JSON Schema that ships with
Checkli, and a project adds kinds with schemas of its own. In git an entity is
one file, `.checkli/model/<kind>/<key>.yaml`, in a strict subset of YAML that
Checkli reads without dependencies. Every value is text until the schema
types it. Records are an append-only log in JSON Lines, each line carrying the
hash of the line before it. CSV is for import and export.

## 10.2 Stores and the source of truth

The same entities are kept in files, in SQLite or in Postgres, behind one
interface and one schema. `checkli sync` copies between files and a database.
A workspace says which is its truth: `git`, where a write in the service
becomes a pull request, or `database`, where the files are an export.

## 10.3 The read API and the UI

Every read is a GET of a path ending in `.json` under `/api/v1/`, so a static
build can write it as a file and the service can answer it live. One UI reads
it, plain JavaScript modules without a build step, the same on GitHub Pages
and in the service.

## 10.4 The service and access

The service adds writes, checked against the entity's version, and decisions
as records. Sign-in is the company's: behind an authenticating proxy, or
built in with OIDC. The identity provider's groups map to Checkli's roles. A
role's members edit what the role owns, only the decision roles decide, and
every write is audited.

## 10.5 A whole company

The kinds follow the layers of ArchiMate:

- **Strategy:** goals, value streams, capabilities in levels with a depth, KPIs.
- **Business:** organisation units, roles, processes in four levels, business
  objects.
- **Application:** components and contracts.
- **Technology:** technologies and locations.
- **Governance:** requirements, risks, controls, decisions, initiatives and
  changes.

A model goes in and out as the ArchiMate exchange format, processes as BPMN
2.0, and contracts point at their OpenAPI or AsyncAPI definitions.

## 10.6 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 10.C1 | Entities with one envelope | CLI | items are rows of CSV tables, each kind with columns of its own | section 10.1: apiVersion, kind, metadata, spec; a JSON Schema per kind shipped with Checkli; a project adds kinds with schemas of its own | proposed |
| 10.C2 | One YAML file per entity | CLI | one CSV file per kind | section 10.1: `.checkli/model/<kind>/<key>.yaml` in a strict subset read without dependencies; `.json` read as well; a file outside the subset is a problem with its line | proposed |
| 10.C3 | Records as JSON Lines with a hash chain | CLI | records.csv | section 10.1: one decision a line, typed, each with the hash of the line before; a changed or removed line is a problem | proposed |
| 10.C4 | Changes as entities | CLI | changes only in Markdown tables | kind `Change`; a chapter's Changes table as a generated block; Markdown tables still read | proposed |
| 10.C5 | CSV import, export and migrate | CLI | CSV is the store | `checkli import` and `checkli export` per kind; `checkli migrate` moves a project's tables to entity files and its records to the log | proposed |
| 10.C6 | Three stores, one interface | CLI, service | files only | section 10.2: files, SQLite from the standard library, Postgres as an optional extra, one schema for both databases | proposed |
| 10.C7 | Sync and the source of truth | CLI, service | nothing | section 10.2: `checkli sync`; a workspace declares `git` or `database` | proposed |
| 10.C8 | The read API, static-compatible | API, Pages | the site's pages are written in Python | section 10.3: every read a GET of a `.json` path under `/api/v1/`; `checkli build` writes them, the service answers them | proposed |
| 10.C9 | One UI over the read API | Pages, service | the site's pages are written in Python | section 10.3: JavaScript modules in the package, no build step, the nalet design system's look | proposed |
| 10.C10 | Writes in the service | service | nothing | section 10.4: PUT, PATCH and DELETE with `If-Match` on the entity's version; decisions as `POST /api/v1/records`; in `git` mode a write becomes a pull request | proposed |
| 10.C11 | Enterprise access | service | nothing | section 10.4: sign-in behind an authenticating proxy, or OIDC built in as an extra; groups mapped to roles; owners edit what they own; only decision roles decide; every write audited | proposed |
| 10.C12 | Search | Pages, service | nothing | an index searched in the browser on the static site; full-text search in the database | proposed |
| 10.C13 | A meta model for a whole company | CLI | nine kinds made for one product | section 10.5: the kinds by layer, each with its schema | proposed |
| 10.C14 | Interchange | CLI | nothing | section 10.5: import and export of the ArchiMate exchange format and BPMN 2.0; OpenAPI and AsyncAPI as contract definitions | proposed |
