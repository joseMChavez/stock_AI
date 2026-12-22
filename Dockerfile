FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY application/ application/
COPY domain/ domain/
COPY infrastructure/ infrastructure/
COPY presentation/ presentation/
COPY scripts/ scripts/

# Utente senza privilegi. dati/ di solito è un volume montato (vedi docker-compose.yml).
RUN useradd --uid 1000 --create-home magazzino && mkdir -p dati && chown magazzino:magazzino dati
USER magazzino

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/login', timeout=4)"

# Un solo processo con più thread: le connessioni SQLite si aprono all'avvio e non
# vanno condivise tra processi; con un processo anche la chiave di sessione è una sola.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "8", \
     "--timeout", "180", "--access-logfile", "-", "presentation.app:app"]
