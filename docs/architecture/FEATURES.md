# CricVerse feature guide

## Data foundation

Cricsheet YAML is the source of record for matches, innings, deliveries, and derived cricket statistics. The checked-in provider snapshot is used only for player metadata. A provider record is never joined to a Cricsheet player automatically: imports create external identities, candidate generation creates review tasks, and an operator approves a mapping.

## Search and Player Insight Hub

Global search is debounced and keyboard accessible. It searches canonical player names, approved aliases, venue names, and venue cities. Player dashboards show delivery-derived career KPIs, latest appearances, PRS values, and pressure-zone activity.

## Pressure Resistance Model (PRM)

`/prm` presents a player-first, versioned PRS explorer. It has batting and bowling score donuts, pressure sample counts, optional head-to-head comparison, and approved provider metadata. It deliberately does not use leader bar charts. A score is not shown until the PRS recomputation job has produced it.

## Venue & Pitch Profiler

Venue dashboards show first/second-innings averages, highest observed score, profile sample size, score-band distributions, season first-innings trend, toss signal, and completed-chase rate. Its Scoring, Toss & chase, and Method controls change presentation only; all values remain derived from the same observed delivery and innings data.

## Tactical XI and Fantasy Assist

Both workflows require a user-selected team, opposition, venue, and at least eleven eligible players. Tactical XI can additionally accept an optional opposition squad: only then does it surface direct historical batter–bowler evidence. It reports selection reasons and sample-size risks, not an invented probability of winning. Fantasy separates captain candidates, core picks, differentials, risk watch, and squad balance. Outputs are recommendation scenarios based on stored evidence, not external live squads or fixtures.

## Claim Tester

Claim Tester evaluates a stored player or venue metric against a selected threshold. It returns `INCONCLUSIVE` where the available sample is inadequate instead of inventing a conclusion.

## Operating jobs

1. `ingest`: imports YAML one source file at a time and quarantines invalid files.
2. `import_player_metadata_file`: registers provider identities and metadata without merging them.
3. `propose_metadata_candidates`: creates exact-name candidates and review tasks only.
4. `normalize_reference_data`: merges controlled spelling/punctuation ground aliases and source-name team aliases into canonical reference records.
5. `recompute_prs` and `recompute_venues`: rebuild versioned derived analytics.

Run jobs outside the API process with `python -m backend.tools.worker` or `make worker`.

## Curated metadata review

`backend.tools.apply_curated_player_metadata` and `backend.tools.apply_popular_initial_surname_metadata` are operator-only, auditable curation tools. Both have a dry-run default; `--apply` writes immutable reviewed resolutions. The second tool permits only one non-placeholder provider profile with the same surname and first initial, ranks candidates by canonical event participation, and leaves ambiguous identities unresolved.
