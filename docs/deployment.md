# Deployment modes

| Entry point | Runtime |
| --- | --- |
| `services/personal/Start-Folio.cmd` or `python -m folio.personal` | Windows launcher or cross-platform personal server with a daily feed reader |
| `python -m services.web` | Local development server with open registration and no scheduled imports |
| `folio.web.app:app` | Gunicorn application used by the [Dockerfile](../Dockerfile) |
| `python -m folio.catalog.ingest rss` | Existing Railway importer |

Run commands from the repository root. The container also installs a compatibility launcher at `/app/ingest.py` for Railway’s existing start command. The service TOML files are templates. Moving them does not change live Railway settings.

## PostgreSQL development

Use `--project-directory .` to preserve the original build context, environment file and Compose volume name.

[Compose](../infrastructure/docker/compose.yaml) runs the development web service on loopback and PostgreSQL in a named volume. It expects separate random values for `POSTGRES_PASSWORD` and `FOLIO_SECRET` in the process environment or an untracked local `.env` file.

```sh
docker compose --project-directory . -f infrastructure/docker/compose.yaml up --build -d
docker compose --project-directory . -f infrastructure/docker/compose.yaml exec web python -m folio.catalog.ingest all
```

The site runs at [127.0.0.1:5055](http://127.0.0.1:5055). The volume and the personal SQLite database are independent. For an existing PostgreSQL database, both the web process and importer use the same `DATABASE_URL`. Schema initialization runs automatically.

## Public guest service

Railway environment detection or `FOLIO_PUBLIC=1` selects guest mode. This mode requires PostgreSQL. The [web service](../services/web/railway.toml) exposes the guest interface, guest matches, static assets and a database health check at `/healthz`. Account access, private drafts and document endpoints are unavailable.

[Import configuration](../services/importer/railway.toml) schedules Scholars4Dev at 04:17 UTC. The 24-hour cooldown is based on elapsed time. A delayed previous run can cause a scheduled attempt to skip. The portfolio links to the guest service using its public origin and the `/demo` path.

## Optional configuration

| Variable | Effect |
| --- | --- |
| `FOLIO_SECRET` | Stable session signing key. Without it a restart invalidates sessions. |
| `FOLIO_HOST` | Bare canonical hostname for a custom deployment. Railway supplies a default domain. |
| `COOKIE_SECURE=1` | Requires HTTPS cookies. Guest mode enables this automatically. |
| `OPENAI_API_KEY` | Enables optional AI drafting for signed-in users. An API request may incur charges. |
| `OPENAI_MODEL` | Overrides the default drafting model. |

In the personal web interface, a confirmed drafting request sends the award name, question, word limit, selected excerpts, experience and goals. Existing essays are excluded. Manual writing and guided drafts run without an API key.
