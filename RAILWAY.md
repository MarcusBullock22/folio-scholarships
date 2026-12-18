# Publishing the Folio guest demo

The local app at / still supports accounts. Open /demo for an isolated preview. The Railway web service runs in public demo mode on both / and /demo. Only the public catalog, demo interface, static assets and health check are exposed. No OpenAI key is needed. Keep a separate database for the demo. Use fictional data only.

![Guest workspace](Guest.png)

## Deploy from MarcusBullock22/folio-scholarships

Deploy the repository root. Exclude instance/, .env, uploads, personal documents and local drafts. Review Railway usage pricing before provisioning. Create one PostgreSQL service and two GitHub-backed services in the same project. Both app services use the main branch and root directory /.

| Setting | Web | Scheduled import |
| --- | --- | --- |
| Config file path from repository root | /railway-web.toml | /railway-import.toml |
| DATABASE_URL | Reference the Postgres service DATABASE_URL | Same database reference |
| FOLIO_PUBLIC | 1 | Not needed |
| Public network | Generate a Railway domain | None |
| Health check | /healthz | None |
| Start | Dockerfile, Gunicorn binds PORT | python ingest.py rss |

Use Railway's variable reference picker for the private connection string. Do not put it in Vercel. Let web initialize schema first. Railway supplies RAILWAY_PUBLIC_DOMAIN. If using a custom domain set FOLIO_HOST to its bare hostname and redeploy. Use a single canonical HTTPS origin. Never set an OpenAI key on either service.

Run the import once and check its logs. The schedule is 04:17 UTC daily. The cooldown requires 24 elapsed hours even after failure. A delayed previous job can make the following run skip. A skipped or invalid refresh leaves the previous snapshot available. No import occurs when a guest opens the page.

## Connect the portfolio

The companion archive is for the Vite portfolio root. Merge src/data/projects.js with any newer work. Set VITE_FOLIO_URL in Vercel to the HTTPS origin with no path, then deploy the portfolio. The project card adds /demo automatically. Until configured, the card only links to GitHub.

## Smoke checks

- Confirm /healthz returns HTTP 200 and /demo shows the funding dashboard without authentication.
- Track an award and edit its essay. Refresh to confirm guest changes disappear. Check the public and partner source after ingestion.
- Confirm /state returns 404 on the public service. Never connect a publicly registered user database to this preview.
- Confirm the project card opens /demo in another tab. To disable the link, remove VITE_FOLIO_URL and rebuild the portfolio.
