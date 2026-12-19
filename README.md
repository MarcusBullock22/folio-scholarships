# Folio · Scholarship discovery and application tracking

[Open the live guest demo](https://folio-web-production-5e6b4bf9.up.railway.app/demo)

Folio matches student profiles against a stored scholarship catalog. Students can track deadlines and funding, draft essays and export applications. Search reads the local catalog, keeping feed requests separate from interactive use.

![Funding dashboard with fictional records](Dashboard.png)

## Local run

From the repository root in a Python 3.12 virtual environment:

```sh
python -m pip install -r requirements.txt
python workspace.py
```

[Guest mode](http://127.0.0.1:5055/demo) uses fictional applications. The [local workspace](http://127.0.0.1:5055) stores accounts in SQLite under `instance/`. A persistent `FOLIO_SECRET` keeps sessions valid across restarts.

## PostgreSQL

Docker Compose reads distinct random values for `POSTGRES_PASSWORD` and `FOLIO_SECRET` from a private local `.env`. The database volume is independent of the SQLite workspace.

```sh
docker compose up --build -d
docker compose exec web python ingest.py rss
```

An existing PostgreSQL installation uses `DATABASE_URL` for both the web process and imports.

## Catalog ingestion

| Command | Effect |
| --- | --- |
| `python ingest.py rss` | Refresh [Scholars4Dev](https://www.scholars4dev.com/feed/) public RSS leads. At most one attempted request per database per 24 hours. |
| `python ingest.py csv --file awards.csv` | Replace the partner catalog using a complete CSV snapshot matching [partner-template.csv](partner-template.csv). |
| `python ingest.py sample` | Reset sample deadlines relative to today. |

The RSS feed can contain roundups and expired offers. It indexes titles, links and topic words. 

CSV imports replace only their own source. Tracked applications remain independent copies. Sponsor websites handle final submissions.

## Privacy and optional services

Manual editing requires no AI account. Optional drafting uses `OPENAI_API_KEY` and may incur charges. The browser requests confirmation before transmitting selected profile and award details. Existing essays stay outside that request.

The account-enabled workspace is intended for trusted local use. Registration is open, account recovery is unavailable and stored application content lacks application-level encryption.

[Architecture and performance](ENGINEERING.md) · [Railway guest deployment](RAILWAY.md)
