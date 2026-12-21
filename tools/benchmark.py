"""Request latency smoke test. The database must be disposable."""

import os
import tempfile
from statistics import median
from time import perf_counter
from uuid import uuid4


def measure(client, headers, path):
    samples = []
    for step in range(31):
        start = perf_counter()
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        if step:
            samples.append((perf_counter() - start) * 1000)
    print(
        f"{path} median {median(samples):.2f} ms, p95 {sorted(samples)[28]:.2f} ms, {len(response.data)} bytes"
    )


def run():
    from folio.catalog.ingest import load
    from folio.storage.database import engine
    from folio.web.app import app

    load(
        "Benchmark",
        (
            {
                "title": f"Data fellowship {i}",
                "url": f"https://example.org/{i}",
                "tags": "python analytics",
                "amount": "5000",
            }
            for i in range(1000)
        ),
    )
    client = app.test_client()
    headers = {"Origin": "http://localhost", "X-Workspace": "1"}
    client.post(
        "/register",
        json={"name": uuid4().hex, "password": "benchmark only!"},
        headers=headers,
    )
    with client.session_transaction() as sess:
        headers["X-Account"] = str(sess["uid"])
    for path in ["/state", "/matches"]:
        measure(client, headers, path)
    engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"] = os.getenv(
            "FOLIO_TEST_DB", f"sqlite:///{tmp}/bench.sqlite"
        )
        run()
