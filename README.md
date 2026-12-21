# Folio · Scholarship discovery and application tracking

[Open the live guest demo](https://folio-web-production-5e6b4bf9.up.railway.app/demo)

Folio matches student profiles against a stored scholarship catalog. Students can track deadlines and funding, draft essays and export applications. Search reads the local catalog, keeping feed requests separate from interactive use.

![Funding dashboard with fictional records](Dashboard.png)

## Personal edition on Windows

With Python 3.12 installed, `Start-Folio.cmd` creates a virtual environment, installs dependencies on first use and opens [local Folio](http://127.0.0.1:5055). The console runs the app until Ctrl+C. Registration closes after the first account. Returning users sign in with the same local credentials. There is no password reset.

The equivalent commands in an activated virtual environment are:

```sh
python -m pip install -r requirements.txt
python personal.py
```

Personal mode uses loopback and local SQLite only. Each installation folder stores its own `instance/folio.sqlite3`. This file is excluded from Git but **not encrypted**. A private copy of the database made while Folio is closed preserves the workspace.

## Application workflow

1. **Applicant profile** saves DOCX résumé text, achievements, academic goals and matching details. The original document stays on the computer.
2. **Update matches** reads the local catalog. The reader imports [Scholars4Dev](https://www.scholars4dev.com/feed/), [UW Graduate Funding](https://sites.uw.edu/gfis/feed/) and [Scholarship Region](https://www.scholarshipregion.com/feed/) at startup and daily while running. Each source has a durable 24-hour cooldown, including failures. Closing Folio stops the reader. Import dates appear above the results.
3. **Track award** saves an editable copy. Priority combines topic overlap, deadlines and amounts. Known GPA, level, state and citizenship conflicts exclude listings. Feeds include roundups and often omit deadlines, essay questions or eligibility terms. Only the sponsor can confirm eligibility.
4. **Essay studio** ranks profile excerpts against the question. The free guided draft combines selected facts with editable writing prompts. Optional AI drafting is intended only for sponsors that allow it.
5. **Application review** holds the official form URL and exports a private text packet. The essay also exports as DOCX or TXT. Attachments and final submission happen on the sponsor site. Recording a submission in Folio only updates the tracker.
6. **Deadlines** highlights overdue work and the coming week. Calendar exports include seven-day and one-day alarms. The calendar client controls delivery. Exports are snapshots.

## Optional Chrome or Edge helper

In the extensions manager, Developer mode → Load unpacked → `extension` installs the [helper](extension). It has active-tab access without persistent website permissions.

On a completed local application, the toolbar popup prepares the name, email, school, major, degree, GPA and essay in browser session memory. The official HTTPS application origin must match the destination tab. There the popup offers manual mapping to empty text fields. The site can read selected text immediately. Use only where permitted. The helper does not submit, attach files, sign attestations or operate inside embedded forms.

Packets expire for use after ten minutes. **Clear saved packet** removes the data immediately. Filling fields also clears the packet.

## Developer workspace

`python workspace.py` starts the original multi-account development server without scheduled imports. Railway stays in guest-only mode. The [guest preview](http://127.0.0.1:5055/demo) uses fictional applications.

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

The local command `python ingest.py all` imports each eligible feed. The Railway importer retains its single-source schedule. CSV fields include school, major, degree, region and citizenship. State and citizenship use two-letter codes. Multiple accepted values use a vertical bar such as `NC|VA`.

CSV imports replace only their own source. Tracked applications remain independent copies. Sponsor websites handle final submissions.

## Privacy and optional services

Manual editing requires no AI account. Optional drafting uses `OPENAI_API_KEY` and may incur charges. The browser requests confirmation before transmitting selected profile and award details. Existing essays stay outside that request.

The multi-account development server has open registration, account recovery is unavailable and stored application content lacks application-level encryption.

[Architecture and performance](ENGINEERING.md) · [Railway guest deployment](RAILWAY.md)
