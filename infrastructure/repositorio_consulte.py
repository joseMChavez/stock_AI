"""Cache delle consulte: testo -> SQL generata dall'IA, con contatore per la top 10."""
import json
import math
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from domain.contracts.repositorio_consulte import IRepositorioConsulte
from domain.models.consulta import Consulta
from infrastructure import config

SCHEMA_CONSULTE = """
CREATE TABLE IF NOT EXISTS consulte (
    id                 TEXT PRIMARY KEY,   -- hash del testo normalizzato
    testo              TEXT NOT NULL,      -- prima formulazione ricevuta
    testo_normalizzato TEXT NOT NULL,
    sql_generata       TEXT NOT NULL,
    embedding          TEXT,               -- vettore JSON per la ricerca semantica
    contatore          INTEGER NOT NULL DEFAULT 1,
    creata_il          TEXT NOT NULL,
    ultimo_uso         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_consulte_contatore ON consulte(contatore DESC);
"""


def _adesso() -> str:
    return datetime.now(UTC).isoformat(timespec='seconds')


def _da_riga(r: sqlite3.Row) -> Consulta:
    return Consulta(
        id=r['id'], testo=r['testo'], testo_normalizzato=r['testo_normalizzato'],
        sql_generata=r['sql_generata'],
        embedding=json.loads(r['embedding']) if r['embedding'] else None,
        contatore=r['contatore'], creata_il=r['creata_il'], ultimo_uso=r['ultimo_uso'],
    )


def similarita_coseno(a: list[float], b: list[float]) -> float:
    prodotto = sum(x * y for x, y in zip(a, b))
    norma = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return prodotto / norma if norma else 0.0


class RepositorioConsulte(IRepositorioConsulte):
    def __init__(self, percorso: Path = config.DB_CONSULTE) -> None:
        percorso.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(percorso, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA_CONSULTE)

    def per_id(self, id: str) -> Consulta | None:
        r = self._conn.execute('SELECT id,testo,testo_normalizzato,sql_generata,embedding,contatore,creata_il,ultimo_uso FROM consulte WHERE id = ?', (id,)).fetchone()
        return _da_riga(r) if r else None

    def piu_simile(self, embedding: list[float]) -> tuple[Consulta, float] | None:
        migliore: tuple[Consulta, float] | None = None
        for r in self._conn.execute('SELECT id,testo,testo_normalizzato,sql_generata,embedding,contatore,creata_il,ultimo_uso FROM consulte WHERE embedding IS NOT NULL'):
            c = _da_riga(r)
            if c.embedding is None:   
                continue
            s = similarita_coseno(embedding, c.embedding)
            if migliore is None or s > migliore[1]:
                migliore = (c, s)
        return migliore

    def salva(self, id: str, testo: str, testo_normalizzato: str, sql: str,
              embedding: list[float] | None) -> Consulta | None:
        adesso = _adesso()
        with self._conn:
            self._conn.execute(
                'INSERT INTO consulte (id, testo, testo_normalizzato, sql_generata, embedding,'
                ' contatore, creata_il, ultimo_uso) VALUES (?, ?, ?, ?, ?, 1, ?, ?)',
                (id, testo, testo_normalizzato, sql,
                 json.dumps(embedding) if embedding else None, adesso, adesso),
            )
        return self.per_id(id)

    def registra_uso(self, id: str) -> None:
        with self._conn:
            self._conn.execute(
                'UPDATE consulte SET contatore = contatore + 1, ultimo_uso = ? WHERE id = ?',
                (_adesso(), id),
            )

    def elimina(self, id: str) -> None:
        with self._conn:
            self._conn.execute('DELETE FROM consulte WHERE id = ?', (id,))

    def top(self, n: int = 10) -> list[Consulta]:
        righe = self._conn.execute(
            'SELECT * FROM consulte ORDER BY contatore DESC, ultimo_uso DESC LIMIT ?', (n,)
        )
        return [_da_riga(r) for r in righe]
