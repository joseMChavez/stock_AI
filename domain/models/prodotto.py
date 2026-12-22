from domain.models.categoria import Categoria
from domain.models.posizione import Posizione


class Prodotto:
    def __init__(self, id: int | None, nome: str, categoria: Categoria | None,
                 posizione: Posizione | None, quantita: int = 0,
                 descrizione: str | None = None) -> None:
        self.id = id  # None finché il prodotto non è salvato
        self.nome = nome
        self.categoria = categoria
        self.posizione = posizione
        self.quantita = quantita
        self.descrizione = descrizione

    @property
    def nome(self) -> str:
        return self._nome

    @nome.setter
    def nome(self, nome: str) -> None:
        if nome is None or not nome.strip():
            raise ValueError('nome non deve essere vuoto')
        self._nome = nome.strip()

    @property
    def quantita(self) -> int:
        return self._quantita

    @quantita.setter
    def quantita(self, quantita: int) -> None:
        if not isinstance(quantita, int) or quantita < 0:
            raise ValueError('quantità deve essere un intero >= 0')
        self._quantita = quantita
