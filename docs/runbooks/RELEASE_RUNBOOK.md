# CricVerse release runbook

## Before deployment

1. Set `CRICVERSE_ENVIRONMENT=production`, a unique `CRICVERSE_OPERATOR_TOKEN`, the Supabase pooler/direct database URL, and only the deployed frontend origin in `CRICVERSE_CORS_ORIGINS`. By default the production compose file reads the root `.env`; its path may be changed with `CRICVERSE_ENV_FILE`.
2. Create a point-in-time backup in Supabase and retain the backup identifier with the release record.
3. Run `make verify-release` against a disposable PostgreSQL database. It upgrades from blank schema, runs the backend and browser suites, and builds both deployables.

## Deploy

1. In Render, choose **New → Blueprint**, select the repository, and use the committed root `render.yaml`. Set its four secret placeholders. This creates the Docker API service and runs `python -m alembic upgrade head` as its pre-deploy task. Render pre-deploy commands require a paid service plan; if using a free preview service, run the identical command locally against the target database before first traffic instead.
2. Deploy the API. Its `/health` endpoint proves process liveness; `/ready` proves database connectivity. Record the resulting `https://<service>.onrender.com` URL.
3. In Cloudflare Pages, import the same repository. Set **Root directory** to `frontend`, **Build command** to `npm ci && npm run build`, **Build output directory** to `dist`, and production variable `VITE_API_BASE_URL=https://<service>.onrender.com/api/v1`. Deploy once, copy the Pages URL, then set Render `CRICVERSE_CORS_ORIGINS` to that exact origin and redeploy the API.
4. The deployed tab title is `CricVerse — Cricket Intelligence`; the favicon is the repository-owned cricket-ball mark, so no external icon or image configuration is needed.
5. Start `Dockerfile.worker` for each queued ingestion, analytics, or metadata job. It deliberately includes the checked-in `data/` snapshot. For a long-running production pipeline, replace this release bootstrap with object storage plus a monitored scheduler. Never run jobs inside HTTP requests.

## Public discovery and SEO

The public Pages deployment includes `robots.txt`, `sitemap.xml`, canonical links, route-level titles/descriptions, and Open Graph/Twitter metadata. For the current resume deployment these use `https://cricverse-97b.pages.dev`. If a custom domain is added later, set `VITE_SITE_URL` to that origin in Cloudflare Pages, update the sitemap and robots files, then redeploy before submitting the new sitemap to Google Search Console.

Google Search Console ownership is verified by the checked-in `frontend/public/google744bd9197bd74ee8.html` file. Keep this file deployed permanently. After Google confirms ownership, submit `https://cricverse-97b.pages.dev/sitemap.xml` in Search Console.

## Database access

- Keep the migration credential separate from the runtime API/worker credential.
- Runtime credentials require only schema usage plus `SELECT`, `INSERT`, `UPDATE`, and `DELETE` on the four CricVerse schemas; they must not own the database or have Supabase dashboard access.
- Rotate operator and database credentials after any exposure. Use Supabase's managed backups/PITR policy; a logical export is supplementary, not a substitute.

## Rollback and incident response

1. Stop new operator jobs, retain `app_state.job_runs` and raw provenance records.
2. Roll back only application images first. Do not downgrade or manually edit a migration unless the release owner approves a tested downgrade plan.
3. Use the backup identifier plus the source YAML manifest to reproduce and investigate a data issue. Quarantined files and provider identity review tasks must remain visible; do not force-match people by name.
