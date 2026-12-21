"""Gunicorn and developer entry point."""
from folio.web.app import app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055)
