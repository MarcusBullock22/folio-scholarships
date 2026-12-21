"""Run with a private SQLite file or explicitly supplied disposable Postgres DB."""

import os
import tempfile
import unittest

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        os.environ["DATABASE_URL"] = os.getenv(
            "FOLIO_TEST_DB", f"sqlite:///{temp}/test.sqlite"
        )
        os.environ["FOLIO_TESTING"] = "1"
        suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        from folio.storage.database import engine

        engine.dispose()
        raise SystemExit(not result.wasSuccessful())
