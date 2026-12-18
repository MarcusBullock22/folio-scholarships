# How Folio handles data and requests

## Request boundaries

| Module | Responsibility |
| --- | --- |
| workspace.py | Flask configuration, request guards, upload, export and optional drafting |
| accounts.py | Account access, validation and workspace routes |
| application_store.py | Optimistic revision check, batched application changes and metric inputs |
| database.py | SQLAlchemy engine and schema shared by web and import processes |
| ingest.py | Extract, validate, deduplicate and atomically replace one source |
| discovery.py | Versioned public catalog snapshots |
| matching.py | Local topic matching, ranking and funding calculations |
| static/store.js | Request handling and delayed, serialized saves |
| static/overview.js | Dashboard, local search, discovery and paging |
| static/app.js | Editor state and application selection |

## Why repeated views stay local

The web request path never calls a scholarship provider. The separate RSS command claims a row in refreshes before network I/O. A unique source key protects the first request and a conditional update protects future claims. A second caller exits immediately after the database resolves the claim. An invalid or empty response leaves the last committed catalog intact. An unsuccessful attempt consumes the cooldown too. This avoids retry loops during an outage.

The import transaction replaces one source and appends an imports entry. Its ID invalidates the next server read of the public snapshot. The process holds at most two catalog snapshots and 8,192 parsed topic sets. The client reuses results for the current profile and filters titles locally. A reload picks up new listings. Only the first 20 cards render until the user asks for more. The API returns the entire ranked result in one response. For much larger catalogs, move filtering and pagination to the server.

Editor input waits 600 ms after typing stops. Only changed application positions and the profile are sent. A second save waits until the first completes. A stale revision produces HTTP 409. Export unsaved text before reloading. Deleting a record can shift subsequent positions. Each account currently supports up to 300 applications. Save requests are limited to 5 MiB.

## Ranking and analytics

Known expired listings and explicit GPA or level conflicts are excluded. Missing requirements remain visible for verification. Topic similarity uses cosine similarity of binary concept sets. A small synonym map groups terms such as coding and programming. This is a transparent English-language heuristic with limited vocabulary. No model inference, external embeddings or private essay text is used for discovery.

Priority is rounded to the nearest point. Topic overlap contributes up to 65 points, urgency up to 20 across the next 60 days, and USD value up to 15 capped at $10,000. Unknown dates and amounts earn zero for those components. A score is a sorting aid, never an acceptance probability. Break ties by deadline then title.

The dashboard excludes blank titles and sample records. Open funding counts researching, drafting and submitted awards. Acceptance is awarded divided by awarded plus declined. With no decisions it displays a dash.

## Verification and limitations

Use python test_suite.py for isolated integration tests. The feed overlap test launches four concurrent invocations with an injected fetch function. The suite also verifies failed snapshot preservation, account isolation, stale saves, financial totals, matching, Word round-trips and consent. AI calls are mocked.

Run python benchmark.py for a local Flask test-client smoke test. It adds 1,000 synthetic listings, warms each route once and records 30 requests with a fresh account. An example PostgreSQL run measured 8.32 ms median and 15.56 ms p95 for /matches, with approximately 253 KB per response. The empty /state request measured 3.14 ms median. These figures include local database access and serialization. They exclude network transfer, rendering, external imports and concurrent load. Repeat on deployment hardware before setting latency objectives.
