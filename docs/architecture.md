# How Folio handles a scholarship

## Request boundaries

[Web startup](../folio/web/app.py) configures Flask, registers the account, document and guest blueprints, and enforces origin and session checks. The three root Python files preserve existing command and deployment names. Application logic lives under [folio](../folio).

- **Discovery** reads a versioned catalog snapshot and one account profile. Only the importer contacts publishers. [FeedAdapter](../folio/catalog/feeds.py) owns link validation, metadata extraction and deadline parsing. GraduateFunding specializes criteria. ScholarshipRegion specializes title filtering.
- **Persistence** replaces each source in a transaction and records an import version. The reader caches two snapshots and up to 8,192 topic sets. A malformed or empty import leaves the prior snapshot available.
- **Matching** uses normalized links to merge duplicates, preferring structured partner records. Known deadline, GPA, level, state and citizenship conflicts remove listings. Uncertain school, degree and major differences remain visible. Priority combines up to 65 points for topic similarity, 20 for urgency and 15 for award size.
- **Editing** batches changes after 600 ms of inactivity. Writes carry the account ID and revision. A stale revision returns HTTP 409. The server limits snapshots to 300 applications and requests to 5 MiB.
- **Documents** separates HTTP handlers from DOCX processing and optional provider calls. Browser modules handle editable evidence, draft recovery, downloads and application review.

## Debugging by symptom

| Symptom | First files to inspect |
| --- | --- |
| Missing or stale listing | [Cooldown](../folio/storage/refreshes.py), [import transaction](../folio/catalog/ingest.py), [catalog cache](../folio/catalog/discovery.py) |
| Unexpected match | [Criterion evaluation](../folio/domain/eligibility.py), [scoring](../folio/domain/matching.py) |
| Unsaved edits | [Browser queue](../folio/web/static/store.js), [snapshot validation](../folio/domain/validation.py), [transaction](../folio/storage/applications.py) |
| Missing draft or export | [Editor](../folio/web/static/editor/documents.js), [HTTP handlers](../folio/web/documents.py) |
| Broken page | [Templates](../folio/web/templates), [browser entry point](../folio/web/static/app.js) |

## Development commands

| Command | Coverage |
| --- | --- |
| `python -m tests.run` | Isolated SQLite integration tests, including imports, sessions, account isolation and document handling |
| `node tests/deadlines.mjs` | Deadline calculations and calendar alarms |
| `python -m tests.browser` | Chromium walkthrough using fictional data and a temporary database |
| `python -m tools.benchmark` | Flask test-client latency with 1,000 synthetic listings |

The browser suite uses optional development dependencies installed with `python -m pip install playwright` and `python -m playwright install chromium`. An existing Chromium binary can be selected with `CHROMIUM_PATH`.

The Python suite and benchmark accept `FOLIO_TEST_DB` for a **disposable** PostgreSQL database. They create accounts and replace catalog entries. AI calls are mocked. The [legacy tools](../folio/legacy) retain the former Tk and console essay clients separately from the web application.
