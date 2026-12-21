"""Loopback-only workspace. No scheduled tasks or external hosting required."""

import os
import threading
import webbrowser
from time import sleep


def refresh_daily():
    from folio.catalog.ingest import refresh_all

    while True:
        print(refresh_all(), flush=True)
        sleep(86400)


def main():
    if (
        os.getenv("RAILWAY_ENVIRONMENT_ID")
        or os.getenv("FOLIO_PUBLIC") == "1"
        or os.getenv("DATABASE_URL")
    ):
        raise SystemExit(
            "Personal mode requires a local database and no hosting settings."
        )
    os.environ["FOLIO_SINGLE_USER"] = "1"
    from werkzeug.serving import make_server

    from folio.web.app import app

    server = make_server("127.0.0.1", 5055, app, threaded=True)
    threading.Thread(target=refresh_daily, daemon=True).start()
    print("Folio is running at http://127.0.0.1:5055. Ctrl+C stops it.")
    threading.Timer(0.5, webbrowser.open, args=("http://127.0.0.1:5055",)).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
