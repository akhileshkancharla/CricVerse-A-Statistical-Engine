# Data model and identity safety

## PostgreSQL schemas

| Schema | Purpose | Principal tables |
| --- | --- | --- |
| `raw_staging` | Reproducibility and quarantine | `source_files`, `import_runs`, `validation_findings` |
| `core` | Canonical cricket facts and approved identities | `players`, aliases, provider identities/candidates/resolutions, teams, venues, matches, innings, deliveries |
| `analytics_core` | Rebuildable, versioned derivatives | player PRS, pressure splits, venue profiles |
| `app_state` | Application operational state | `job_runs` |

Alembic revisions in `backend/db_handler/alembic/versions/` are the only schema authority. Never use manual dashboard DDL to “fix” a production database; add a migration, test it on an empty database, then apply it through the release process.

## Canonical event flow

`pipeline.parser` supports historical and current Cricsheet layouts. `pipeline.ingest` records a source path, SHA-256 hash, parser version and raw payload before creating core rows. Each YAML file runs in its own transaction:

- unchanged path/hash: skipped safely;
- invalid file: a `validation_findings` record is created and the wider import continues;
- same path with changed hash: rejected as an immutable-source change, rather than silently overwriting a historical fact.

Deliveries retain sequence, legal-ball count, runs/extras, wickets and inning context. Derived scores must use these fields, not imported aggregate statistics.

## Player identity model

The JSON snapshot is an external identity source, not a player master.

```text
provider record
  → SourceIdentity (provenance payload)
  → IdentityCandidate (rule/evidence only)
  → IdentityReviewTask
  → IdentityResolution (human approved, immutable)
  → PlayerAlias + public metadata visibility
```

`Player.cricsheet_id` remains the strongest canonical player key when provided by the match registry. Candidate proposal uses only exact normalized names in the bulk metadata workflow. Fuzzy or weak candidates must never be auto-applied. A mapping that cannot be defended stays unresolved.

## Metadata visibility

The PRS explorer joins metadata only through `IdentityResolution`. Therefore an unresolved provider record cannot attach a wrong portrait or role to a player. This is intentional even when it leaves metadata blank.

## Analytics versioning

`PlayerPrs` and `PlayerPressureSplit` include `algorithm_version`; `VenueProfile` includes its algorithm version. A new rule set must receive a new version string and coexist with older outputs until validation/backtesting approves the replacement.
