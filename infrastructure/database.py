"""Database del catalogo (prodotti e posizioni fisiche)."""
import sqlite3
from pathlib import Path

from domain.exceptions.exceptions import SqlNonValida
from infrastructure import config

SCHEMA_CATALOGO = """
CREATE TABLE IF NOT EXISTS magazzini (
    id        INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL UNIQUE,
    indirizzo TEXT
);
CREATE TABLE IF NOT EXISTS categorie (
    id   INTEGER PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS posizioni (
    id           INTEGER PRIMARY KEY,
    magazzino_id INTEGER NOT NULL REFERENCES magazzini(id),
    corridoio    TEXT NOT NULL,
    blocco       TEXT NOT NULL,
    fila         INTEGER NOT NULL,
    livello      INTEGER,
    UNIQUE (magazzino_id, corridoio, blocco, fila, livello)
);
CREATE TABLE IF NOT EXISTS prodotti (
    id           INTEGER PRIMARY KEY,
    nome         TEXT NOT NULL,
    descrizione  TEXT,
    categoria_id INTEGER REFERENCES categorie(id),
    posizione_id INTEGER REFERENCES posizioni(id),
    quantita     INTEGER NOT NULL DEFAULT 0
);
CREATE VIEW IF NOT EXISTS vista_prodotti AS
SELECT p.id          AS prodotto_id,
       p.nome        AS prodotto,
       p.descrizione AS descrizione,
       c.nome        AS categoria,
       p.quantita    AS quantita,
       m.nome        AS magazzino,
       po.corridoio  AS corridoio,
       po.blocco     AS blocco,
       po.fila       AS fila,
       po.livello    AS livello
FROM prodotti p
LEFT JOIN categorie c  ON c.id  = p.categoria_id
LEFT JOIN posizioni po ON po.id = p.posizione_id
LEFT JOIN magazzini m  ON m.id  = po.magazzino_id;
"""

# Schema mostrato al modello: solo la vista, così genera query semplici.
SCHEMA_PER_MODELLO = """
VIEW vista_prodotti(
    prodotto_id INTEGER,
    prodotto    TEXT,     -- nome del prodotto, es. 'Chiodi 50 mm'
    descrizione TEXT,
    categoria   TEXT,     -- es. 'Ferramenta', 'Elettricità'
    quantita    INTEGER,  -- pezzi disponibili
    magazzino   TEXT,     -- es. 'Magazzino Centrale'
    corridoio   TEXT,
    blocco      TEXT,     -- lettera, es. 'F'
    fila        INTEGER,
    livello     INTEGER
)
"""


def connessione_scrittura(percorso: Path = config.DB_CATALOGO,
                          condivisa: bool = False) -> sqlite3.Connection:
    """condivisa=True: la connessione resta aperta e la usano i thread del server."""
    percorso.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(percorso, check_same_thread=not condivisa)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def connessione_sola_lettura(percorso: Path = config.DB_CATALOGO) -> sqlite3.Connection:
    """Connessione usata per eseguire le query generate dall'IA: non può modificare nulla."""
    conn = sqlite3.connect(f'file:{percorso}?mode=ro', uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA query_only = ON')
    return conn


def inizializza_catalogo(percorso: Path = config.DB_CATALOGO) -> None:
    with connessione_scrittura(percorso) as conn:
        conn.executescript(SCHEMA_CATALOGO)


def esegui_query_sicura(sql: str, limite: int = config.MAX_RISULTATI) -> tuple[list[str], list[dict]]:
    """Esegue una SELECT in sola lettura e restituisce (colonne, righe)."""
    valida_sql(sql)
    conn = connessione_sola_lettura()
    try:
        cursore = conn.execute(sql)
        colonne = [d[0] for d in cursore.description or []]
        righe = [dict(r) for r in cursore.fetchmany(limite)]
        return colonne, righe
    finally:
        conn.close()

 
def valida_sql(sql: str) -> None:
    pulita = sql.strip().rstrip(';').strip()
    if not pulita:
        raise SqlNonValida('query vuota')
    if ';' in pulita:
        raise SqlNonValida('è permessa una sola istruzione')
    primo = pulita.split(None, 1)[0].upper()
    if primo not in ('SELECT', 'WITH'):
        raise SqlNonValida('sono permesse solo query SELECT')
