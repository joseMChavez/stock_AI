"""Contratto del modello IA: traduce domande in SQL e calcola embedding."""
from abc import ABC, abstractmethod


class IClientIA(ABC):

    @abstractmethod
    def genera_sql(self, domanda: str, errore_precedente: tuple[str, str] | None = None) -> str:
        """Una SELECT per la domanda. errore_precedente = (sql, messaggio): chiede di correggerla.

        Solleva ErroreIA se il modello non risponde o la risposta non è valida.
        """

    @abstractmethod
    def embedding(self, testo: str) -> list[float] | None:
        """Il vettore del testo, o None se il modello di embedding non è disponibile."""
