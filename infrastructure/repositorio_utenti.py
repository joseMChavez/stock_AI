"""Accesso alla tabella utenti (database separato dal catalogo)."""
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from domain.contracts.repositorio_utenti import IRepositorioUtenti
from domain.exceptions.exceptions import RuoloSconosciuto, UtenteEsistente
from domain.models.utente import Utente
from infrastructure import config
from infrastructure.database_utenti import connessione_utenti

_SELECT = """
SELECT u.id, u.utente_nome, u.nome, u.hash_pw, u.attivo, r.nome AS ruolo
FROM utenti u JOIN ruoli r ON r.id = u.ruolo_id
"""


def _da_riga(r: sqlite3.Row) -> Utente:
    return Utente(id=r['id'], utente_nome=r['utente_nome'], nome=r['nome'],
                  ruolo=r['ruolo'], attivo=bool(r['attivo']))


class RepositorioUtenti(IRepositorioUtenti):
    def __init__(self, percorso: Path = config.DB_UTENTI) -> None:
        self._conn = connessione_utenti(percorso)

    def per_id(self, id: int) -> Utente | None:
        r = self._conn.execute(_SELECT + 'WHERE u.id = ?', (id,)).fetchone()
        return _da_riga(r) if r else None

    def per_nome_utente(self, utente_nome: str) -> tuple[Utente, str] | None:
        """Restituisce (utente, hash della password), solo per l'autenticazione."""
        r = self._conn.execute(_SELECT + 'WHERE u.utente_nome = ?', (utente_nome,)).fetchone()
        return (_da_riga(r), r['hash_pw']) if r else None

    def crea(self, utente_nome: str, nome: str | None, hash_pw: str, ruolo: str) -> Utente:
        riga_ruolo = self._conn.execute('SELECT id FROM ruoli WHERE nome = ?', (ruolo,)).fetchone()
        if not riga_ruolo:
            raise RuoloSconosciuto(f'ruolo sconosciuto: {ruolo}')
        adesso = datetime.now(UTC).isoformat(timespec='seconds')
        try:
            with self._conn:
                cursore = self._conn.execute(
                    'INSERT INTO utenti (utente_nome, nome, hash_pw, ruolo_id, attivo, data_creazione)'
                    ' VALUES (?, ?, ?, ?, 1, ?)',
                    (utente_nome, nome, hash_pw, riga_ruolo['id'], adesso),
                )
        except sqlite3.IntegrityError as e:
            raise UtenteEsistente(f'il nome utente "{utente_nome}" esiste già') from e
        return Utente(id=cursore.lastrowid or 0, utente_nome=utente_nome, nome=nome, ruolo=ruolo)

    def elenco(self) -> list[Utente]:
        return [_da_riga(r) for r in self._conn.execute(_SELECT + 'ORDER BY u.utente_nome')]

    def imposta_attivo(self, utente_nome: str, attivo: bool) -> bool:
        with self._conn:
            cursore = self._conn.execute(
                'UPDATE utenti SET attivo = ? WHERE utente_nome = ?', (int(attivo), utente_nome))
        return cursore.rowcount > 0

    def imposta_ruolo(self, utente_nome: str, ruolo: str) -> bool:
        with self._conn:
            cursore = self._conn.execute(
                'UPDATE utenti SET ruolo_id = (SELECT id FROM ruoli WHERE nome = ?)'
                ' WHERE utente_nome = ? AND EXISTS (SELECT 1 FROM ruoli WHERE nome = ?)',
                (ruolo, utente_nome, ruolo))
        if cursore.rowcount == 0 and self._conn.execute(
                'SELECT 1 FROM ruoli WHERE nome = ?', (ruolo,)).fetchone() is None:
            raise RuoloSconosciuto(f'ruolo sconosciuto: {ruolo}')
        return cursore.rowcount > 0
