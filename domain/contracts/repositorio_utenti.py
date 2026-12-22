"""Contratto del repositorio degli utenti: l'applicazione dipende da questo, non da SQLite."""
from abc import ABC, abstractmethod

from domain.models.utente import Utente


class IRepositorioUtenti(ABC):

    @abstractmethod
    def per_id(self, id: int) -> Utente | None:
        """L'utente con quell'id, o None se non esiste."""

    @abstractmethod
    def per_nome_utente(self, utente_nome: str) -> tuple[Utente, str] | None:
        """(utente, hash della password), solo per l'autenticazione; None se non esiste."""

    @abstractmethod
    def crea(self, utente_nome: str, nome: str | None, hash_pw: str, ruolo: str) -> Utente:
        """Crea l'utente. Solleva UtenteEsistente o RuoloSconosciuto."""

    @abstractmethod
    def elenco(self) -> list[Utente]:
        """Tutti gli utenti, ordinati per nome utente."""

    @abstractmethod
    def imposta_attivo(self, utente_nome: str, attivo: bool) -> bool:
        """False se l'utente non esiste."""

    @abstractmethod
    def imposta_ruolo(self, utente_nome: str, ruolo: str) -> bool:
        """False se l'utente non esiste. Solleva RuoloSconosciuto."""
