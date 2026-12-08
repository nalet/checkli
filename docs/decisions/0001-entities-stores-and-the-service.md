# ADR-0001: Entities in YAML, three stores, one read API

**Status:** accepted, 2026-12-08. Proposed 2026-12-07; the owner then handed the decision over: "build it as it should be, approve yourself". The six open questions were settled as recommended, and [what building it settled](#what-building-it-settled) is at the end.
**Amends:** decision 1 of [the concept](../concept.md#the-decisions-taken), "standard library only": it holds for files, SQLite and the static site, and Postgres and built-in single sign-on become optional extras.

## Context

Checkli keeps its model in CSV files today, one file per kind (`capabilities.csv`, `contracts.csv` …), and its changes in Markdown tables. That was enough to specify Checkli itself: 127 rows in 9 tables. It is not enough for what Checkli is now meant to be:

- **A whole company in one model.** That means thousands to tens of thousands of items: capabilities, processes in four levels, applications, contracts, organisation units, risks and controls. Many of them need nested attributes: a contract's operations and service levels, a process step's inputs and outputs, a capability's assessments over time.
- **Many editors.** Architects and business owners edit the model, and agents do too, at the same time.
- **Enterprise access.** The model has to be reachable with single sign-on, with rights per role, and with an audit of every write.
- **Three ways to run it, with one interface:** a static site (GitHub Pages), a single-machine or team server on SQLite, and a service on Postgres.

## Is CSV the right format?

CSV is still current for flat data: spreadsheets, exports, data packages, bulk loads into SQL. It is the wrong *canonical* format for this model:

| Need | CSV, one file per kind | YAML, one file per entity |
|---|---|---|
| Nested attributes (a contract's operations, a step's inputs) | no: `;` inside a cell, or another table | yes |
| Long text with line breaks | quoted cells; one change makes the whole row differ | block text, a line-by-line diff |
| Comments | no | yes |
| Types | none: everything is text | the kind's schema types every field |
| Many editors at once | every edit touches the same file, so merge conflicts pile up | one file per entity, so conflicts happen only when two people edit the same entity |
| Ownership in git (CODEOWNERS), history per item (`git log` on a file) | per kind only | per entity |
| Adding a field | rewrites every row | touches only the entities that use it |
| Edited in a spreadsheet | yes, and spreadsheets mangle dates, leading zeros, separators and encodings | no, so import and export it as CSV |
| Loaded into a database | trivial | trivial: one entity is one row with JSON |

The modern convention for "as code" catalogues is one document per entity with a fixed envelope: Kubernetes resources, the software catalogues of developer portals, and API descriptions (OpenAPI, AsyncAPI) all work this way. It maps one to one onto a database row (kind, key, metadata, spec as JSON) and onto a REST resource.

The other candidates:

- **JSON per entity:** in the standard library and strict, but no comments and noisy to write by hand. Accepted as an alternative file form.
- **TOML:** fine for configuration, awkward for nested lists at scale, and no writer in the standard library.
- **Markdown with front matter:** right for decision records and chapters (prose with a little metadata), wrong for structured entities.
- **The database only:** good for a service, but it loses review in pull requests and the static mode. It stays available as a mode, not as the only one.

## Why CSV is there, and why files at all

**CSV was never chosen for the target.** The bootstrap needed a format the standard library reads and writes, and CSV was the quickest. After this decision it remains only as import and export for people who work in spreadsheets, and a project can do without it.

**Files are the default, not a requirement.** A workspace can have the database as its truth (point 7). Files in git are the default because only they give what governance as code rests on:

- **Review before the change, not a log after it.** A pull request shows the diff of every entity, and CI runs `checkli check` before the merge.
- **History, blame and ownership per entity**, from git and CODEOWNERS, with no audit machinery of its own.
- **Branches.** A target architecture or a reorganisation is modelled on a branch and compared with the baseline before anyone decides.
- **Agents work with files.** An agent edits an entity, runs the check and opens a pull request, without a running service or an API client.
- **The static mode.** GitHub Pages builds from files; there is no server to ask.
- **No lock-in, and it works offline.** The model can be read without Checkli, every clone is a backup, and nothing needs a network.

A SQLite database is a local file as well, but a binary one: git stores it and cannot diff, review or merge it. That is why SQLite is a store next to the files and not a replacement for them in git.

The database is the better truth when many people who never open a pull request model a company in the browser at the same time, with rights per entity and live search over tens of thousands of entities. Then the files are an export, for review, for the static site and for agents.

## Decision

1. **Entities.** Every item of the model is an entity with one envelope, its kind's fields described by a JSON Schema that ships with Checkli. Kinds are extensible: a project adds a schema and has a new kind.

   ```yaml
   apiVersion: checkli/v1
   kind: Contract
   metadata:
     key: search-api
     name: The search API
     owner: platform-team          # a role: the one accountable
     labels: {domain: retail}
   spec:
     type: api
     provider: search-service
     consumers: [web, phone]
     version: 2.3.0
     definition: apis/search/openapi.yaml
     status: active
     changes: [3.C1]
   ```

2. **Files.** In git, one YAML file per entity: `.checkli/model/<kind>/<key>.yaml`. Checkli reads a *strict subset* of YAML with its own parser, so files and SQLite stay without dependencies. The subset allows block mappings and sequences, short `[a, b]` lists, quoted text, `|` and `>` blocks, and comments. It forbids anchors, tags and several documents in one file. Every value is text until the schema types it, so `NO` stays `NO` and `2.10` stays `2.10`. A file outside the subset is a problem with its line. `.json` files are read as well.
3. **Records** become an append-only log in JSON Lines (`.checkli/records.jsonl`), typed, one decision per line. Each line carries the hash of the line before it, so a changed or removed record shows.
4. **Changes** can be entities too (`kind: Change`); a chapter's Changes table is then a generated block. Markdown tables stay supported for small projects.
5. **CSV** stays as import and export: `checkli import`/`export` per kind, for spreadsheets and bulk work. `checkli migrate` turns today's tables into entity files.
6. **Three stores behind one interface:** files (the git working tree), SQLite (standard library, with JSON functions) and Postgres (an optional extra). The schema is the same in both databases: an `entity` table (kind, key, name, owner, metadata and spec as JSON, a version number, who changed it and when), a `relation` table derived from the references for graph queries, and `change` and `record`. `checkli sync` copies between files and a database.
7. **Who is the source of truth** is declared per workspace:
   - `git`: the files are the truth. A write in the service becomes a pull request, and approval stays in the review.
   - `database`: the database is the truth, which suits business users who model a company in the browser. The files are an export.
8. **One read API, static-compatible.** Every read is a GET of a path ending in `.json`:
   - `/api/v1/index.json`: the kinds, counts, the mode and the version
   - `/api/v1/<kind>.json`: every entity of a kind, paged as `<kind>/page-N.json` when large
   - `/api/v1/<kind>/<key>.json`: one entity, with its relations resolved
   - `/api/v1/changes.json`, `/api/v1/records.json`, `/api/v1/problems.json`
   - `/api/v1/search-index.json`: the index for search in the browser

   `checkli build` writes these files for GitHub Pages. The service answers the same paths live, and also adds `?q=` search, `PUT`/`PATCH`/`DELETE` with `If-Match` on the entity's version, and `POST /api/v1/records` for decisions. The CLI, MCP and the UI all use this one layer.
9. **One UI** that is a client of the read API: plain JavaScript modules shipped inside the package, with no build step and the nalet design system's look. It runs the same from GitHub Pages and from the service. In the service it also shows the edit forms a user has the right to use.
10. **Enterprise access.**
    - **Sign-in:** behind an authenticating proxy (OIDC or SAML at the proxy, which passes the user and their groups), or with Checkli's own OIDC sign-in as an optional extra.
    - **Rights:** IdP groups are mapped to Checkli's roles. A role's members may edit the entities the role owns. Only the decision roles approve, withdraw, verify and waive. Every write is a record of who, when, what, and the version before and after.
    - **Provisioning:** SCIM provisioning later.
11. **A model for a whole company.** The kinds follow ArchiMate's layers so a model can be exchanged:
    - **strategy:** goals, value streams, capabilities in levels with a declared depth, KPIs
    - **business:** organisation units, roles, processes in four levels, business objects
    - **application:** components, contracts
    - **technology:** technologies, locations
    - **governance:** requirements, risks, controls, decisions, initiatives, changes

    Import and export cover the ArchiMate exchange format, BPMN 2.0 for processes, developer-portal catalogue entities, and OpenAPI and AsyncAPI as contract definitions.

```mermaid
flowchart LR
  files["files in git<br/>.checkli/model/kind/key.yaml"] -->|checkli build| static["static site<br/>GitHub Pages<br/>/api/v1/*.json files"]
  files <-->|checkli sync| sqlite["SQLite<br/>one machine or a team"]
  files <-->|checkli sync| pg["Postgres<br/>the service"]
  sqlite --> svc["checkli serve<br/>same paths, live, plus writes"]
  pg --> svc
  static --> ui["one UI<br/>reads /api/v1"]
  svc --> ui
  svc --> mcp["MCP and CLI"]
```

## Consequences

- Review in pull requests, ownership through CODEOWNERS and the history of each entity become finer, and merge conflicts rarer.
- Checkli carries a parser for a YAML subset and its tests. That is a few hundred lines against one dependency.
- The service needs a Postgres driver and, for its own sign-in, a library that verifies signed tokens. Both are optional extras; the static mode, the files and SQLite need neither.
- The website moves from pages written in Python to a UI that reads JSON. The pages written today become the first version of that UI.
- Today's CSV files, the Markdown Changes tables and records.csv stay readable until `checkli migrate` has moved a project, and the checks run the same on both forms.

## The questions, as settled

| No. | Question | Settled |
|---|---|---|
| 1 | The file format of entities | YAML, a strict subset, one file per entity; JSON accepted |
| 2 | Records | JSON Lines with a hash chain |
| 3 | The source of truth by default | `git`; `database` per workspace for business modelling |
| 4 | Sign-in for the service | an authenticating proxy first, built-in OIDC as an extra |
| 5 | The UI | plain JavaScript modules in the package, no build step, the nalet design system's look |
| 6 | The order of the work | entities and files first, then the stores and sync, then the API and UI, then the service and access |

## What building it settled

Decided while building, within the decision above:

- **Changes are entities of the kind `Change`.** The databases need no `change` table of their own.
- **The meta model became one model of kinds.** Areas are capabilities of level 1. The scope of a capability is its `scope` field, and the responsibilities are the R, C and I in each item's metadata. A capability serves `goals`, a list, so a company's many-to-many fits.
- **`Team` is a core kind** next to `Role`, so ownership by a team needs no pack.
- **An entity's etag is the SHA-256 of its canonical JSON**, the same in files and both databases. The databases keep a version number beside it.
- **The databases keep each record's line as written.** The chain still holds after a sync, in both directions.
- **A write must hold before it is kept.** The service types a written entity by its schema and resolves its references. One that does not hold is refused with the problems, code by code. A delete is refused while something still names the entity.
- **Writes are guarded beyond the etag.** A write must be sent as JSON (`Content-Type: application/json`) and from the service's own origin. The session cookie is `SameSite=Lax`. Every page is served with a Content-Security-Policy that allows scripts only from the service itself and the diagram library's CDN, so the UI has no inline scripts.
- **Proxy headers are believed only from `trusted_proxies`.** The same headers from any other address count as nobody signed in.
- **A decision on a change kept as an entity also sets its status** (approved, verified, withdrawn) in the same request. A change in a Markdown table keeps its status in its table.
- **OIDC is built in without dependencies.** RS256 is checked by comparing the whole PKCS#1 v1.5 encoding, without parsing it. Only RS256 is accepted, `none` and HMAC algorithms never.
- **The exchange formats are checked against their official schemas:** ArchiMate 3.1 (Open Exchange Format) and BPMN 2.0. In ArchiMate, a reference becomes a relationship and a plain field a property, so the model comes back as it went out.
- **Reading needs sign-in under `proxy` and `oidc`,** unless `[access] public_read` is set. Only the UI's own files, which hold no data, and `me.json` are served to anyone.
- **Only admins write teams.** A team's `group` and `roles` decide who acts as whom, so writing a team would otherwise let someone give themselves a role.
- **Without sign-in (`none`) the service answers only to `localhost`, `127.0.0.1` and `[::1]`,** so a web page cannot reach it under another name (DNS rebinding).
- **A record and the status it sets are one transaction** in the databases. A proposal's branch carries a random suffix and is never overwritten.
