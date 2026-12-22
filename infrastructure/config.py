"""Configurazione letta dalle variabili d'ambiente (con valori predefiniti)."""
import os
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent

DB_CATALOGO = Path(os.getenv('DB_CATALOGO', RADICE / 'dati' / 'catalogo.db'))
DB_CONSULTE = Path(os.getenv('DB_CONSULTE', RADICE / 'dati' / 'consulte.db'))
# Separato dal catalogo: le query generate dall'IA non devono poter leggere gli utenti.
DB_UTENTI = Path(os.getenv('DB_UTENTI', RADICE / 'dati' / 'utenti.db'))

# Limiti contro i tentativi a forza bruta (finestra in secondi).
LOGIN_MAX_PER_UTENTE = int(os.getenv('LOGIN_MAX_PER_UTENTE', '5'))
LOGIN_MAX_PER_IP = int(os.getenv('LOGIN_MAX_PER_IP', '20'))
LOGIN_FINESTRA = int(os.getenv('LOGIN_FINESTRA', '900'))            # 15 minuti
REGISTRAZIONI_MAX_PER_IP = int(os.getenv('REGISTRAZIONI_MAX_PER_IP', '5'))
REGISTRAZIONI_FINESTRA = int(os.getenv('REGISTRAZIONI_FINESTRA', '3600'))  # 1 ora

# Chiave che firma il cookie di sessione. Senza SECRET_KEY se ne genera una e si salva
# in dati/ (fuori da git), così le sessioni sopravvivono ai riavvii.
FILE_CHIAVE_SEGRETA = RADICE / 'dati' / 'chiave_segreta'


def chiave_segreta() -> str:
    if chiave := os.getenv('SECRET_KEY'):
        return chiave
    if FILE_CHIAVE_SEGRETA.exists():
        return FILE_CHIAVE_SEGRETA.read_text().strip()
    import secrets
    FILE_CHIAVE_SEGRETA.parent.mkdir(parents=True, exist_ok=True)
    chiave = secrets.token_hex(32)
    FILE_CHIAVE_SEGRETA.write_text(chiave)
    FILE_CHIAVE_SEGRETA.chmod(0o600)
    return chiave
# ochio LM Studio, se puo cambiare per OLLAMAs
LMSTUDIO_URL = os.getenv('LMSTUDIO_URL', 'http://localhost:1234/v1')
LMSTUDIO_MODELLO = os.getenv('LMSTUDIO_MODELLO', 'nvidia/nemotron-3-nano-4b')
LMSTUDIO_MODELLO_EMBEDDING = os.getenv('LMSTUDIO_MODELLO_EMBEDDING', 'text-embedding-nomic-embed-text-v1.5')

# Similarità minima (coseno, calcolata sulle parole chiave) per riutilizzare una consulta
# simile senza chiamare il modello.
SOGLIA_SIMILARITA = float(os.getenv('SOGLIA_SIMILARITA', '0.85'))
MAX_RISULTATI = int(os.getenv('MAX_RISULTATI', '50'))
