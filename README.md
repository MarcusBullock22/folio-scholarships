# Folio · Scholarship discovery and application tracking

[Open the live guest demo](https://folio-web-production-5e6b4bf9.up.railway.app/demo)

[Guest preview and Railway deployment](RAILWAY.md) · Open /demo locally to explore fictional applications without signing in.
Folio combines a scholarship catalog, student profiles, ranked recommendations, a funding dashboard and an essay editor. Each account has a private workspace. Discovery and manual writing work without any paid API.

![Funding dashboard shown with fictional records](Dashboard.png)

[Setup](#local-quick-start) · [PostgreSQL](#postgresql-with-docker-compose) · [Data imports](#catalog-imports) · [Architecture and performance](ENGINEERING.md)

## Local quick start

Use Python 3.12. From the repository root, create and activate a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python workspace.py
```

PowerShell activation uses `.\.venv\Scripts\Activate.ps1`. Open [Folio](http://127.0.0.1:5055) and choose **Create account**. The default SQLite database persists under instance/. Without a configured FOLIO_SECRET, restarting signs users out without deleting saved work.

1. Enter your study level, GPA and interests. Select **Update matches**.
2. Choose **Sample awards** to explore eight fictional examples. They never count toward the dashboard. Use **Public & partner feeds** after importing listings.
3. Track an award or create one with **New**. Confirm the deadline and enter the amount in whole USD. Import a résumé if desired. Write your essay and export it as DOCX or TXT.
4. Wait for **Saved**. Update the application status as you submit and hear back. Submission takes place on the sponsor's website.

Returning users of the browser-only edition can import their old drafts from the same browser and origin. Only import your own data, once. The original browser copy remains until you clear it. No server data is imported from old scripts.

## PostgreSQL with Docker Compose

Install Docker Compose. Create a local .env file in the repository root with POSTGRES_PASSWORD and FOLIO_SECRET set to two different random hexadecimal strings. Generate each with `python -c "import secrets; print(secrets.token_hex(32))"`. Leave this file out of Git.

```bash
docker compose up --build -d
docker compose exec web python ingest.py rss
```

Open the same local URL. The named database volume survives container recreation. Local SQLite and PostgreSQL are independent. For an existing database set DATABASE_URL to a PostgreSQL connection URI before starting Folio or its import commands. Use a dedicated database and restrict access. Schema creation runs on startup. Back up your database before upgrades.

## Catalog imports

Run these from the repository root with the same database environment as the web service. For Docker, prefix each command with `docker compose exec web` and copy any CSV into the container first.

| Command | Effect |
| --- | --- |
| `python ingest.py rss` | Refresh [Scholars4Dev](https://www.scholars4dev.com/feed/) public RSS leads. At most one attempted request per database per 24 hours. |
| `python ingest.py csv --file awards.csv` | Replace the partner catalog using a complete CSV snapshot matching [partner-template.csv](partner-template.csv). |
| `python ingest.py sample` | Reset sample deadlines relative to today. |

The RSS feed can contain roundups and expired offers. It indexes titles, links and topic words. Confirm eligibility, award value and dates directly with the sponsor. No automated login, crawling or submission occurs. The import command runs on demand. For ongoing updates, schedule the RSS command daily in your scheduler and reload the page after import.

Each CSV row requires a title and unique HTTPS URL. Optional fields include ISO date (YYYY-MM-DD), positive whole USD amount, minimum GPA on a four-point scale, level (High school, Undergraduate or Graduate), topic words and essay prompt. Blank fields signify unknown values. An import replaces only its own source. Tracked applications remain editable copies.

## Optional AI and privacy

Manual editing needs no AI account. Set OPENAI_API_KEY before startup to enable optional drafting. OPENAI_MODEL defaults to gpt-4.1-mini. Review the sponsor's rules, remove private information and verify factual claims. Charges may apply. The browser asks before sending award name, prompt, limit, story, goals and résumé excerpts. Existing essays stay out of that request. The previous AI-replaced draft can be restored.

The server processes Word uploads in memory. Profile, essay and application content is stored in the database without application-level encryption. Use only with trusted local users. This release has open registration, no email verification or password recovery, and process-local rate limits. Keep it on loopback. It needs a deployment review, HTTPS, shared quotas, access controls and a backup and privacy policy before public hosting. Never expose a shared paid key to untrusted users.

The original CLI and Tkinter entry points remain available via main.py and essay_builder_gui.py. They use separate file-based workflows and require an API key. Legacy Selenium scripts are outside the app and its dependencies.

## Verification

```bash
python test_suite.py
python benchmark.py
```

These commands use temporary SQLite by default. For PostgreSQL, set FOLIO_TEST_DB to a **disposable database only**. Tests replace feed data and create accounts. Never point FOLIO_TEST_DB at a real workspace.
