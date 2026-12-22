"""Accesso ai prodotti del catalogo (SQLite)."""
import sqlite3
from pathlib import Path

from domain.contracts.repositorio_prodotti import IRepositorioProdotti
from domain.exceptions.exceptions import DatiNonValidi, ProdottoNonTrovato
from domain.models.categoria import Categoria
from domain.models.posizione import Posizione
from domain.models.prodotto import Prodotto
from infrastructure import config
from infrastructure.database import connessione_scrittura

_SELECT = """
SELECT p.id, p.nome, p.descrizione, p.quantita,
       c.id  AS categoria_id,  c.nome AS categoria,
       po.id AS posizione_id,  m.nome AS magazzino,
       po.corridoio, po.blocco, po.fila, po.livello
FROM prodotti p
LEFT JOIN categorie c  ON c.id  = p.categoria_id
LEFT JOIN posizioni po ON po.id = p.posizione_id
LEFT JOIN magazzini m  ON m.id  = po.magazzino_id
"""

_SELECT_POSIZIONI = """
SELECT po.id, m.nome AS magazzino, po.corridoio, po.blocco, po.fila, po.livello
FROM posizioni po JOIN magazzini m ON m.id = po.magazzino_id
"""


def _posizione(r: sqlite3.Row, colonna_id: str = 'id') -> Posizione:
    return Posizione(magazzino=r['magazzino'], corridoio=r['corridoio'], blocco=r['blocco'],
                     fila=r['fila'], livello=r['livello'], id=r[colonna_id])


def _da_riga(r: sqlite3.Row) -> Prodotto:
    categoria = Categoria(r['categoria_id'], r['categoria']) if r['categoria_id'] is not None else None
    posizione = _posizione(r, 'posizione_id') if r['posizione_id'] is not None else None
    return Prodotto(id=r['id'], nome=r['nome'], categoria=categoria, posizione=posizione,
                    quantita=r['quantita'], descrizione=r['descrizione'])


def _riferimenti(prodotto: Prodotto) -> tuple[int | None, int | None]:
    return (prodotto.categoria.id if prodotto.categoria else None,
            prodotto.posizione.id if prodotto.posizione else None)


class RepositorioProdotti(IRepositorioProdotti):
    def __init__(self, percorso: Path = config.DB_CATALOGO) -> None:
        self._conn = connessione_scrittura(percorso, condivisa=True)

    def per_id(self, id: int) -> Prodotto | None:
        r = self._conn.execute(_SELECT + 'WHERE p.id = ?', (id,)).fetchone()
        return _da_riga(r) if r else None

    def per_nome_prodotto(self, testo: str) -> list[Prodotto]:
        # instr invece di LIKE: '%' e '_' scritti dall'utente non diventano caratteri jolly.
        righe = self._conn.execute(
            _SELECT + 'WHERE instr(lower(p.nome), lower(?)) > 0'
                      " OR instr(lower(coalesce(p.descrizione, '')), lower(?)) > 0"
                      ' ORDER BY p.nome COLLATE NOCASE',
            (testo, testo))
        return [_da_riga(r) for r in righe]

    def crea(self, prodotto: Prodotto) -> Prodotto:
        categoria_id, posizione_id = _riferimenti(prodotto)
        try:
            with self._conn:
                cursore = self._conn.execute(
                    'INSERT INTO prodotti (nome, descrizione, categoria_id, posizione_id, quantita)'
                    ' VALUES (?, ?, ?, ?, ?)',
                    (prodotto.nome, prodotto.descrizione, categoria_id, posizione_id, prodotto.quantita))
        except sqlite3.IntegrityError as e:
            raise DatiNonValidi('categoria o posizione inesistente') from e
        prodotto.id = cursore.lastrowid
        return prodotto

    def modifica(self, prodotto: Prodotto) -> Prodotto:
        if prodotto.id is None:
            raise ProdottoNonTrovato('il prodotto non è ancora stato creato')
        categoria_id, posizione_id = _riferimenti(prodotto)
        try:
            with self._conn:
                cursore = self._conn.execute(
                    'UPDATE prodotti SET nome = ?, descrizione = ?, categoria_id = ?, posizione_id = ?'
                    ' WHERE id = ?',
                    (prodotto.nome, prodotto.descrizione, categoria_id, posizione_id, prodotto.id))
        except sqlite3.IntegrityError as e:
            raise DatiNonValidi('categoria o posizione inesistente') from e
        if cursore.rowcount == 0:
            raise ProdottoNonTrovato(f'prodotto {prodotto.id} non trovato')
        aggiornato = self.per_id(prodotto.id)
        assert aggiornato is not None
        return aggiornato

    def cambia_posizione(self, prodotto_id: int, posizione_id: int) -> bool:
        try:
            with self._conn:
                cursore = self._conn.execute(
                    'UPDATE prodotti SET posizione_id = ? WHERE id = ?', (posizione_id, prodotto_id))
        except sqlite3.IntegrityError as e:
            raise DatiNonValidi('posizione inesistente') from e
        return cursore.rowcount > 0

    def aumentare_stock(self, prodotto_id: int, quantita: int) -> bool:
        with self._conn:
            cursore = self._conn.execute(
                'UPDATE prodotti SET quantita = quantita + ? WHERE id = ?', (quantita, prodotto_id))
        return cursore.rowcount > 0

    def diminuire_stock(self, prodotto_id: int, quantita: int) -> bool:
        # Controllo e sottrazione nella stessa istruzione: due prelievi contemporanei
        # non possono portare lo stock sotto zero.
        with self._conn:
            cursore = self._conn.execute(
                'UPDATE prodotti SET quantita = quantita - ? WHERE id = ? AND quantita >= ?',
                (quantita, prodotto_id, quantita))
        return cursore.rowcount > 0

    def elenco(self) -> list[Prodotto]:
        return [_da_riga(r) for r in self._conn.execute(_SELECT + 'ORDER BY p.nome COLLATE NOCASE')]

    def elenco_categorie(self) -> list[Categoria]:
        return [Categoria(r['id'], r['nome'])
                for r in self._conn.execute('SELECT id, nome FROM categorie ORDER BY nome')]

    def elenco_posizioni(self) -> list[Posizione]:
        righe = self._conn.execute(
            _SELECT_POSIZIONI + 'ORDER BY m.nome, po.corridoio, po.blocco, po.fila, po.livello')
        return [_posizione(r) for r in righe]
