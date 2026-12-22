"""Contratto del repositorio dei prodotti: l'applicazione dipende da questo, non da SQLite."""
from abc import ABC, abstractmethod

from domain.models.categoria import Categoria
from domain.models.posizione import Posizione
from domain.models.prodotto import Prodotto


class IRepositorioProdotti(ABC):

    @abstractmethod
    def per_id(self, id: int) -> Prodotto | None:
        """Il prodotto con quell'id, o None se non esiste."""

    @abstractmethod
    def per_nome_prodotto(self, testo: str) -> list[Prodotto]:
        """I prodotti il cui nome o descrizione contiene il testo, ordinati per nome."""

    @abstractmethod
    def crea(self, prodotto: Prodotto) -> Prodotto:
        """Crea il prodotto e lo restituisce con il suo id. Solleva DatiNonValidi."""

    @abstractmethod
    def modifica(self, prodotto: Prodotto) -> Prodotto:
        """Aggiorna nome, descrizione, categoria e posizione (non la quantità).

        Solleva ProdottoNonTrovato o DatiNonValidi.
        """

    @abstractmethod
    def cambia_posizione(self, prodotto_id: int, posizione_id: int) -> bool:
        """Sposta il prodotto in un'altra posizione (anche di un altro magazzino).

        False se il prodotto non esiste. Solleva DatiNonValidi se la posizione non esiste.
        """

    @abstractmethod
    def aumentare_stock(self, prodotto_id: int, quantita: int) -> bool:
        """Aggiunge quantita allo stock. False se il prodotto non esiste."""

    @abstractmethod
    def diminuire_stock(self, prodotto_id: int, quantita: int) -> bool:
        """Toglie quantita dallo stock, in modo atomico.

        False se il prodotto non esiste o lo stock non basta (lo stock non cambia).
        """

    @abstractmethod
    def elenco(self) -> list[Prodotto]:
        """Tutti i prodotti, ordinati per nome."""

    @abstractmethod
    def elenco_categorie(self) -> list[Categoria]:
        """Le categorie, per scegliere quella di un prodotto."""

    @abstractmethod
    def elenco_posizioni(self) -> list[Posizione]:
        """Le posizioni (con id) di tutti i magazzini, per collocare un prodotto."""
