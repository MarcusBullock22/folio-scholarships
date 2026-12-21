# Folio

**A local scholarship workspace for finding awards, preparing essays and tracking applications.**

[Try the public demo](https://folio-web-production-5e6b4bf9.up.railway.app/demo) · [Architecture](docs/architecture.md) · [Deployment](docs/deployment.md)

Folio brings scholarship leads into a local catalog and ranks them against an applicant profile. Each tracked award gets a workspace for the official link, deadline, essay, word limit and submission record. The applicant submits through the sponsor's website.

| Edition | Where it runs | What persists |
| --- | --- | --- |
| Personal | [Local browser](http://127.0.0.1:5055) | Profile, tracked awards, drafts and imported listings in SQLite |
| [Guest demo](https://folio-web-production-5e6b4bf9.up.railway.app/demo) | Railway | Shared catalog only. Fictional applications reset on reload. |

## Run the personal edition

**Windows** · With Python 3.12 installed, double-click [services/personal/Start-Folio.cmd](services/personal/Start-Folio.cmd). The launcher prepares a virtual environment, installs dependencies and opens Folio. Closing the server stops background imports.

**Terminal** · From the repository root with an activated Python 3.12 virtual environment:

```sh
python -m pip install -r infrastructure/python/requirements.txt
python -m folio.personal
```

The first account closes registration in personal mode. Future launches use the same login. There is no password reset. The server listens on `127.0.0.1:5055` and refuses an external database configuration.

**Data location** · The database remains at `instance/folio.sqlite3` across in-place updates. It is excluded from Git and stored unencrypted. A separate installation folder starts with a separate database. A private copy of the database taken while Folio is closed preserves the workspace.

## From discovery to submission

1. **Build a profile.** Study level, GPA, location and citizenship inform eligibility checks. Interests, field of study, degree, goals and achievements inform ranking. A DOCX résumé can supply editable text for essays.
2. **Find opportunities.** Update matches reads the local catalog. Known conflicts and past deadlines are filtered out. Each card explains matched criteria and missing information. A high score means the opportunity ranks well against the profile. Only the sponsor can confirm eligibility.
3. **Track an award.** Folio copies the listing into an editable application. Later catalog refreshes leave that copy intact. Many feeds link to summaries, so the official application URL, deadline and essay question may need to come from the sponsor.
4. **Prepare an essay.** Essay Studio suggests relevant excerpts from the saved résumé and achievements. The free guided draft combines selected facts with writing prompts. Optional AI drafting requires an OpenAI key and explicit confirmation. Sponsor rules may restrict AI assistance.
5. **Apply on the sponsor site.** Folio exports a review packet and DOCX or TXT essay. The optional [browser helper](docs/extension.md) fills selected text fields on supported forms. The applicant uploads documents, signs and submits. **Record completed submission** updates the tracker only.
6. **Track outcomes.** The dashboard separates open funding, submitted applications and awarded amounts. The acceptance rate counts decisions only. Calendar exports include reminders seven days and one day before upcoming deadlines. Calendar files are snapshots and notification delivery depends on the calendar app.

## Where the listings come from

Personal mode checks [Scholars4Dev](https://www.scholars4dev.com/feed/), [UW Graduate Funding](https://sites.uw.edu/gfis/feed/) and [Scholarship Region](https://www.scholarshipregion.com/feed/) at startup and daily while running. Each source has a 24-hour cooldown, including failed attempts. Searches and filters never contact publishers.

A failed refresh preserves the last successful snapshot. Feeds can include roundups, expired awards with missing dates and opportunities limited to particular institutions. Sample awards are fictional and excluded from personal funding totals.

| Command | Purpose |
| --- | --- |
| `python -m folio.catalog.ingest all` | Refresh eligible RSS sources |
| `python -m folio.catalog.ingest rss` | Refresh Scholars4Dev only |
| `python -m folio.catalog.ingest csv --file awards.csv` | Replace the partner catalog using the [CSV schema](folio/catalog/data/partner-template.csv) |
| `python -m folio.catalog.ingest sample` | Regenerate fictional deadlines |

CSV rows require a title and HTTPS URL. Optional fields include an ISO deadline, whole-dollar amount, minimum GPA, study level, topic tags, prompt, school, major, degree, region and citizenship. Region and citizenship use two-letter codes. Multiple accepted values use a vertical bar such as `NC|VA`.

## Where to edit the code

| Change | Starting point |
| --- | --- |
| Personal startup and daily refresh | [Personal launcher](folio/personal.py) |
| Publisher parsing and import rules | [Feed adapters](folio/catalog/feeds.py) · [Importer](folio/catalog/ingest.py) |
| Matching and funding totals | [Eligibility](folio/domain/eligibility.py) · [Ranking](folio/domain/matching.py) |
| Accounts, sessions and routes | [Web application](folio/web/app.py) · [Accounts](folio/web/accounts.py) |
| Data storage and concurrent saves | [Schema](folio/storage/database.py) · [Application writes](folio/storage/applications.py) |
| Dashboard, profile and deadlines | [Dashboard scripts](folio/web/static/dashboard) · [Templates](folio/web/templates) |
| Essays and application review | [Editor scripts](folio/web/static/editor) · [Document processing](folio/writing/documents.py) |
| Browser helper | [Extension](extension) |
| Regression coverage and performance | [Tests](tests) · [Benchmark](tools/benchmark.py) |

The hosted demo runs with private endpoints disabled. The local development server, PostgreSQL configuration and optional drafting settings are described in [deployment modes](docs/deployment.md).

## Service boundaries

Folio shares one Python package and one database schema. Each process has a separate startup path. Business rules stay in [folio](folio/) so the personal server and scheduled importer apply the same rules.

| Process | Startup and configuration | Responsibility |
| --- | --- | --- |
| Personal | [Windows launcher](services/personal/Start-Folio.cmd) · [Python startup](folio/personal.py) | Serve the private workspace on loopback and refresh feeds daily |
| Web | [Development server](services/web/__main__.py) · [Railway settings](services/web/railway.toml) | Serve requests and report database readiness |
| Importer | [Railway launcher](services/importer/ingest.py) · [Job settings](services/importer/railway.toml) | Import a catalog once and exit |

[Python dependencies](infrastructure/python/requirements.txt) and [local PostgreSQL Compose settings](infrastructure/docker/compose.yaml) live under infrastructure. The [Dockerfile](Dockerfile) stays at the root for Railway discovery. See [deployment modes](docs/deployment.md) for commands.
