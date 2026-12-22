"""Contratto del limitatore di tentativi (login falliti, registrazioni) per chiave."""
from abc import ABC, abstractmethod


class ILimitatoreTentativi(ABC):

    @abstractmethod
    def secondi_di_blocco(self, chiave: str) -> int:
        """0 se la chiave può riprovare; altrimenti i secondi da aspettare."""

    @abstractmethod
    def registra(self, chiave: str) -> None:
        """Conta un tentativo per la chiave."""

    @abstractmethod
    def azzera(self, chiave: str) -> None:
        """Dimentica i tentativi della chiave (es. dopo un login riuscito)."""
