FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn==23.0.0 && useradd --create-home folio && mkdir instance && chown folio instance
COPY *.py examples.csv ./
COPY static ./static
COPY templates ./templates
USER folio
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-5055} --threads 4 --timeout 90 workspace:app"]
