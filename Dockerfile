FROM python:3.12-slim
WORKDIR /app
COPY infrastructure/python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0 && useradd --create-home folio && mkdir instance && chown folio instance
# Existing Railway jobs still invoke python ingest.py from /app.
COPY services/importer/ingest.py ./
COPY folio/ ./folio/
USER folio
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-5055} --threads 4 --timeout 90 folio.web.app:app"]
