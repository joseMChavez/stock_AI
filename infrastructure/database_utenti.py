"""Database degli utenti e dei ruoli, separato dal catalogo.

Sta in un file a parte perché le query generate dall'IA girano sul catalogo:
così non possono mai leggere utenti o password.
"""
import sqlite3
from pathlib import Path

from infrastructure import config

RUOLO_CONSULTATORE = 'consultatore'
RUOLO_MAGAZZINIERE = 'magazziniere'

# (id, nome, descrizione): i ruoli sono fissi, il codice li controlla per nome.
RUOLI = [
    (1, RUOLO_CONSULTATORE, 'Può cercare prodotti e posizioni'),
    (2, RUOLO_MAGAZZINIERE, 'Può anche aggiornare quantità e disponibilità dei prodotti'),
]

SCHEMA_UTENTI = """
CREATE TABLE IF NOT EXISTS ruoli (
    id          INTEGER PRIMARY KEY,
    nome        TEXT NOT NULL UNIQUE,
    descrizione TEXT
);
CREATE TABLE IF NOT EXISTS utenti (
    id             INTEGER PRIMARY KEY,
    nome           TEXT,
    utente_nome    TEXT NOT NULL UNIQUE,
    hash_pw        TEXT NOT NULL,
    ruolo_id       INTEGER NOT NULL REFERENCES ruoli(id),
    attivo         INTEGER NOT NULL DEFAULT 1,
    data_creazione TEXT NOT NULL
);
-- Tentativi falliti di login e registrazioni, per limitarne il numero.
CREATE TABLE IF NOT EXISTS tentativi (
    chiave  TEXT NOT NULL,   -- es. 'login-utente:mario', 'login-ip:10.0.0.5'
    momento REAL NOT NULL    -- secondi epoch
);
CREATE INDEX IF NOT EXISTS idx_tentativi_chiave ON tentativi(chiave, momento);
"""


def connessione_utenti(percorso: Path = config.DB_UTENTI) -> sqlite3.Connection:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(percorso, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def inizializza_utenti(percorso: Path = config.DB_UTENTI) -> None:
    conn = connessione_utenti(percorso)
    try:
        with conn:
            conn.executescript(SCHEMA_UTENTI)
            conn.executemany('INSERT OR IGNORE INTO ruoli (id, nome, descrizione) VALUES (?, ?, ?)', RUOLI)
    finally:
        conn.close()
