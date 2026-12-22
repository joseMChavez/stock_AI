"""Casi d'uso della manutenzione del magazzino: prodotti e stock."""
from domain.contracts.repositorio_prodotti import IRepositorioProdotti
from domain.exceptions.exceptions import DatiNonValidi, ProdottoNonTrovato, StockInsufficiente
from domain.models.categoria import Categoria
from domain.models.posizione import Posizione
from domain.models.prodotto import Prodotto

LUNGHEZZA_MASSIMA_NOME = 120
LUNGHEZZA_MASSIMA_DESCRIZIONE = 500
MOVIMENTO_MASSIMO = 1_000_000  # pezzi per singolo carico o scarico


class ServizioProdotti:
    def __init__(self, repo: IRepositorioProdotti) -> None:
        self._repo = repo

    # ------------------------------------------------------------ lettura

    def cerca(self, testo: str = '') -> list[Prodotto]:
        """Tutti i prodotti, o quelli il cui nome o descrizione contiene il testo."""
        testo = testo.strip()
        return self._repo.per_nome_prodotto(testo) if testo else self._repo.elenco()

    def prodotto(self, id: int) -> Prodotto:
        prodotto = self._repo.per_id(id)
        if prodotto is None:
            raise ProdottoNonTrovato(f'prodotto {id} non trovato')
        return prodotto

    def categorie(self) -> list[Categoria]:
        return self._repo.elenco_categorie()

    def posizioni(self) -> list[Posizione]:
        return self._repo.elenco_posizioni()

    # ------------------------------------------------------------ creazione e modifica

    def crea(self, nome: str, descrizione: str | None, categoria_id: int | None,
             posizione_id: int | None, quantita: int = 0) -> Prodotto:
        if quantita < 0 or quantita > MOVIMENTO_MASSIMO:
            raise DatiNonValidi(f'la quantità iniziale deve essere tra 0 e {MOVIMENTO_MASSIMO}')
        prodotto = self._componi(None, nome, descrizione, categoria_id, posizione_id, quantita)
        return self._repo.crea(prodotto)

    def modifica(self, id: int, nome: str, descrizione: str | None, categoria_id: int | None,
                 posizione_id: int | None) -> Prodotto:
        """Aggiorna i dati del prodotto. La quantità si cambia solo con carico e scarico."""
        attuale = self.prodotto(id)
        prodotto = self._componi(id, nome, descrizione, categoria_id, posizione_id, attuale.quantita)
        return self._repo.modifica(prodotto)

    def _componi(self, id: int | None, nome: str, descrizione: str | None,
                 categoria_id: int | None, posizione_id: int | None, quantita: int) -> Prodotto:
        nome = (nome or '').strip()
        if not nome:
            raise DatiNonValidi('il nome del prodotto è obbligatorio')
        if len(nome) > LUNGHEZZA_MASSIMA_NOME:
            raise DatiNonValidi(f'il nome può avere al massimo {LUNGHEZZA_MASSIMA_NOME} caratteri')
        descrizione = (descrizione or '').strip() or None
        if descrizione and len(descrizione) > LUNGHEZZA_MASSIMA_DESCRIZIONE:
            raise DatiNonValidi(
                f'la descrizione può avere al massimo {LUNGHEZZA_MASSIMA_DESCRIZIONE} caratteri')
        return Prodotto(id=id, nome=nome, descrizione=descrizione, quantita=quantita,
                        categoria=self._categoria(categoria_id),
                        posizione=self._posizione(posizione_id))

    def _categoria(self, id: int | None) -> Categoria | None:
        if id is None:
            return None
        for categoria in self._repo.elenco_categorie():
            if categoria.id == id:
                return categoria
        raise DatiNonValidi('categoria inesistente')

    def _posizione(self, id: int | None) -> Posizione | None:
        if id is None:
            return None
        for posizione in self._repo.elenco_posizioni():
            if posizione.id == id:
                return posizione
        raise DatiNonValidi('posizione inesistente')

    # ------------------------------------------------------------ stock

    def aumenta_stock(self, id: int, quantita: int) -> Prodotto:
        """Carico: aggiunge pezzi. Restituisce il prodotto con la quantità aggiornata."""
        self._valida_movimento(quantita)
        if not self._repo.aumentare_stock(id, quantita):
            raise ProdottoNonTrovato(f'prodotto {id} non trovato')
        return self.prodotto(id)

    def diminuisci_stock(self, id: int, quantita: int) -> Prodotto:
        """Scarico: toglie pezzi. Solleva StockInsufficiente se non ce ne sono abbastanza."""
        self._valida_movimento(quantita)
        if not self._repo.diminuire_stock(id, quantita):
            disponibile = self.prodotto(id).quantita  # solleva ProdottoNonTrovato se non esiste
            raise StockInsufficiente(
                f'impossibile togliere {quantita} pezzi: ne restano solo {disponibile}')
        return self.prodotto(id)

    @staticmethod
    def _valida_movimento(quantita: int) -> None:
        if not isinstance(quantita, int) or not 0 < quantita <= MOVIMENTO_MASSIMO:
            raise DatiNonValidi(f'la quantità deve essere un intero tra 1 e {MOVIMENTO_MASSIMO}')
