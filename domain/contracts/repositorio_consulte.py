"""Contratto della cache delle consulte (testo -> SQL generata dall'IA)."""
from abc import ABC, abstractmethod

from domain.models.consulta import Consulta


class IRepositorioConsulte(ABC):

    @abstractmethod
    def per_id(self, id: str) -> Consulta | None:
        """La consulta con quell'id, o None se non è in cache."""

    @abstractmethod
    def piu_simile(self, embedding: list[float]) -> tuple[Consulta, float] | None:
        """(consulta, similarità) della consulta più vicina all'embedding; None se non ce ne sono."""

    @abstractmethod
    def salva(self, id: str, testo: str, testo_normalizzato: str, sql: str,
              embedding: list[float] | None) -> Consulta | None:
        """Salva una consulta nuova e la restituisce."""

    @abstractmethod
    def registra_uso(self, id: str) -> None:
        """Incrementa il contatore e aggiorna l'ultimo uso."""

    @abstractmethod
    def elimina(self, id: str) -> None:
        """Elimina la consulta (es. la sua SQL non è più valida)."""

    @abstractmethod
    def top(self, n: int = 10) -> list[Consulta]:
        """Le n consulte più usate."""
