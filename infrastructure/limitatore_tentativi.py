"""Limita i tentativi (login falliti, registrazioni) per chiave in una finestra di tempo.

I tentativi stanno in utenti.db, così il limite resta anche se l'app si riavvia.
"""
import sqlite3
import time
from pathlib import Path

from application.servizio_autenticazione import LimitiAutenticazione
from domain.contracts.limitatore_tentativi import ILimitatoreTentativi
from infrastructure import config
from infrastructure.database_utenti import connessione_utenti


class LimitatoreTentativi(ILimitatoreTentativi):
    def __init__(self, massimo: int, finestra_secondi: int,
                 percorso: Path = config.DB_UTENTI, conn: sqlite3.Connection | None = None) -> None:
        self.massimo = massimo
        self.finestra = finestra_secondi
        self._conn = conn or connessione_utenti(percorso)

    def secondi_di_blocco(self, chiave: str) -> int:
        """0 se la chiave può riprovare; altrimenti i secondi da aspettare."""
        inizio = time.time() - self.finestra
        r = self._conn.execute(
            'SELECT COUNT(*) AS n, MIN(momento) AS primo FROM tentativi WHERE chiave = ? AND momento > ?',
            (chiave, inizio),
        ).fetchone()
        if r['n'] < self.massimo:
            return 0
        # Si sblocca quando il tentativo più vecchio della finestra esce dalla finestra.
        return max(1, int(r['primo'] + self.finestra - time.time()) + 1)

    def registra(self, chiave: str) -> None:
        adesso = time.time()
        with self._conn:
            self._conn.execute('INSERT INTO tentativi (chiave, momento) VALUES (?, ?)', (chiave, adesso))
            # Pulizia: i tentativi fuori dalla finestra non servono più.
            self._conn.execute('DELETE FROM tentativi WHERE chiave = ? AND momento <= ?',
                               (chiave, adesso - self.finestra))

    def azzera(self, chiave: str) -> None:
        with self._conn:
            self._conn.execute('DELETE FROM tentativi WHERE chiave = ?', (chiave,))


def limiti_autenticazione() -> LimitiAutenticazione:
    """I limitatori del login e della registrazione, con i valori della configurazione."""
    return LimitiAutenticazione(
        login_utente=LimitatoreTentativi(config.LOGIN_MAX_PER_UTENTE, config.LOGIN_FINESTRA),
        login_ip=LimitatoreTentativi(config.LOGIN_MAX_PER_IP, config.LOGIN_FINESTRA),
        registrazioni_ip=LimitatoreTentativi(config.REGISTRAZIONI_MAX_PER_IP, config.REGISTRAZIONI_FINESTRA),
    )
