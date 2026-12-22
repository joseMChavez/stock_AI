"""Caso d'uso principale: "dove si trova X?".

Ordine di risoluzione (dal più veloce al più lento):
  1. ID della consulta (hash del testo normalizzato) già presente in cache -> riusa la SQL.
  2. Ricerca diretta delle parole chiave in nome/descrizione (senza IA)    -> SQL deterministica.
  3. Consulta semanticamente simile (embedding)                           -> riusa la SQL.
  4. Altrimenti il modello IA genera una SQL nuova, che viene validata e salvata.
La SQL viene sempre rieseguita sul catalogo, quindi posizioni e quantità sono sempre aggiornate.
"""
import hashlib
import logging
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, field

from domain.contracts.client_ia import IClientIA
from domain.contracts.repositorio_consulte import IRepositorioConsulte
from domain.models.consulta import Consulta
from infrastructure import config
from infrastructure.database import SqlNonValida, esegui_query_sicura

log = logging.getLogger(__name__)

# Errori attesi quando una SQL (generata o in cache) non è eseguibile sul catalogo.
# Qualsiasi altra eccezione è un bug e deve propagarsi con il suo traceback.
ERRORI_SQL = (SqlNonValida, sqlite3.Error)

COLONNE_POSIZIONE = {'magazzino', 'corridoio', 'blocco', 'fila'}


# Parole che non cambiano il significato della ricerca (italiano, spagnolo, inglese).
PAROLE_VUOTE = {"dove", "trovo", "trova", "trovano", "trovare", "si", "sono", "e", "sta", "stanno", "il", "lo", "la", "i", "gli", "le", "un", "una", "uno", "di", "del", "della", "dei", "delle", "in", "nel", "nella", "per", "posso", "cerco", "cercare", "mi", "ci", "c", "puoi", "dimmi", "vorrei", "che", "quale", "quali", "donde", "esta", "estan", "encuentro", "encuentra", "encuentran", "el", "los", "las", "unos", "unas", "de",  "en", "por", "puedo", "busco", "me", "dime", "quiero", "que", "cual", "cuales", "hay", "where", "is", "are", "find", "can",   "the", "a", "an", "of", "to", "do", "you"}


def normalizza(testo: str) -> str:
    """Minuscole, senza accenti né punteggiatura e senza parole vuote: è la base dell'ID."""
    testo = unicodedata.normalize('NFKD', testo.lower())
    testo = ''.join(c for c in testo if not unicodedata.combining(c))
    parole = re.sub(r'[^\w\s]', ' ', testo).split()
    chiave = [p for p in parole if p not in PAROLE_VUOTE]
    return ' '.join(chiave or parole)


def radice(parola: str) -> str:
    """Toglie l'ultima lettera (es. 'trapani' -> 'trapan', 'viti' -> 'vit'): copre singolare e plurale."""
    return parola[:-1] if len(parola) >= 4 and not parola.isdigit() else parola


def sql_ricerca_testuale(testo_normalizzato: str) -> str:
    """SQL deterministica, senza IA: ogni parola chiave deve comparire nel nome o nella descrizione.

    Le parole normalizzate contengono solo caratteri \\w, quindi non possono chiudere la stringa;
    l'escape degli apici è solo una garanzia in più.
    """
    condizioni = []
    for parola in testo_normalizzato.split():
        r = radice(parola).replace("'", "''")
        condizioni.append(f"(instr(lower(prodotto), '{r}') > 0"
                          f" OR instr(lower(coalesce(descrizione, '')), '{r}') > 0)")
    return 'SELECT * FROM vista_prodotti WHERE ' + ' AND '.join(condizioni)


def id_consulta(testo_normalizzato: str) -> str:
    return hashlib.sha256(testo_normalizzato.encode()).hexdigest()[:16]


@dataclass
class Risultato:
    id_consulta: str
    domanda: str
    origine: str                # 'cache' | 'testo' | 'semantica' | 'ia'
    sql: str
    colonne: list[str]
    righe: list[dict]
    messaggio: str
    similarita: float | None = None
    indicazioni: list[str] = field(default_factory=list)
    # Una voce per riga con posizione: permette al magazziniere di caricare/scaricare
    # direttamente dal risultato (prodotto_id è None se la SQL non l'ha selezionato).
    voci: list[dict] = field(default_factory=list)


class ErroreRicerca(RuntimeError):
    pass


def descrivi_posizione(r: dict) -> str:
    parti = [r.get('magazzino') or 'Magazzino ?',
             f"corridoio {r.get('corridoio')}", f"blocco {r.get('blocco')}", f"fila {r.get('fila')}"]
    if r.get('livello') is not None:
        parti.append(f"livello {r['livello']}")
    return ', '.join(parti)


def voci_posizione(colonne: list[str], righe: list[dict]) -> list[dict]:
    if not COLONNE_POSIZIONE.issubset(colonne):
        return []
    return [{'prodotto_id': r.get('prodotto_id'), 'prodotto': r.get('prodotto') or 'Prodotto',
             'quantita': r.get('quantita'), 'posizione': descrivi_posizione(r)} for r in righe]


def componi_messaggio(colonne: list[str], righe: list[dict]) -> tuple[str, list[str]]:
    if not righe:
        return 'Nessun prodotto trovato.', []
    if COLONNE_POSIZIONE.issubset(colonne):
        indicazioni = []
        for r in righe:
            nome = r.get('prodotto') or 'Prodotto'
            quantita = f" ({r['quantita']} pz)" if r.get('quantita') is not None else ''
            indicazioni.append(f'{nome}{quantita} → {descrivi_posizione(r)}')
        intestazione = 'Ecco dove si trova:' if len(righe) == 1 else f'Trovati {len(righe)} prodotti:'
        return intestazione, indicazioni
    return f'{len(righe)} risultati.', []


class ServizioRicerca:
    def __init__(self, repositorio: IRepositorioConsulte,
                 client_ia: IClientIA) -> None:
        self._repo = repositorio
        self._ia = client_ia

    # --- API pubblica -------------------------------------------------------------
    def cerca(self, domanda: str) -> Risultato:
        domanda = (domanda or '').strip()
        if not domanda:
            raise ErroreRicerca('la domanda è vuota')
        normalizzata = normalizza(domanda)
        id = id_consulta(normalizzata)

        # 1. Cache esatta per ID
        consulta = self._repo.per_id(id)
        if consulta:
            risultato = self._esegui_da_cache(consulta, domanda, 'cache')
            if risultato:
                return risultato

        # 2. Ricerca diretta per nome/descrizione: se l'utente scrive il nome del prodotto
        #    non serve il modello (che con nomi nuovi può sbagliare la radice o lo schema).
        risultato = self._ricerca_testuale(id, domanda, normalizzata)
        if risultato:
            return risultato

        # 3. Consulta semanticamente simile
        embedding = self._ia.embedding(normalizzata)
        if embedding:
            simile = self._repo.piu_simile(embedding)
            if simile and simile[1] >= config.SOGLIA_SIMILARITA:
                risultato = self._esegui_da_cache(simile[0], domanda, 'semantica', simile[1])
                if risultato:
                    return risultato

        # 4. Il modello genera una query nuova (con un secondo tentativo se la SQL è sbagliata)
        sql, colonne, righe = self._genera_ed_esegui(domanda)
        if not righe:
            # Non si salva: una query senza risultati potrebbe essere sbagliata.
            vuota = Consulta(id, domanda, normalizzata, sql, None, 0, '', '')
            return self._risultato(vuota, domanda, 'ia', colonne, righe)

        consulta = self._repo.salva(id, domanda, normalizzata, sql, embedding)
        if consulta is None:
            # Il salvataggio non ha restituito la consulta: si rispondono comunque i risultati.
            log.warning('consulta %s non trovata dopo il salvataggio', id)
            consulta = Consulta(id, domanda, normalizzata, sql, embedding, 1, '', '')
        return self._risultato(consulta, domanda, 'ia', colonne, righe)

    def cerca_per_id(self, id: str) -> Risultato:
        """Riesegue una consulta salvata senza passare dal modello (es. click sulla top 10)."""
        consulta = self._repo.per_id(id)
        if not consulta:
            raise ErroreRicerca(f'consulta {id} non trovata')
        risultato = self._esegui_da_cache(consulta, consulta.testo, 'cache')
        if not risultato:
            raise ErroreRicerca(f'la query salvata per {id} non è più valida')
        return risultato

    def top10(self) -> list[dict]:
        return [{'id': c.id, 'testo': c.testo, 'contatore': c.contatore, 'ultimo_uso': c.ultimo_uso}
                for c in self._repo.top(10)]

    # --- interni ------------------------------------------------------------------
    def _ricerca_testuale(self, id: str, domanda: str, normalizzata: str) -> Risultato | None:
        sql = sql_ricerca_testuale(normalizzata)
        try:
            colonne, righe = esegui_query_sicura(sql)
        except ERRORI_SQL as e:
            log.warning('ricerca testuale non valida per %r: %s: %s', domanda, type(e).__name__, e)
            return None
        if not righe:
            return None
        # Salvata senza embedding: si riusa solo con la stessa domanda (cache per ID),
        # non come "consulta simile" per prodotti diversi.
        consulta = self._repo.salva(id, domanda, normalizzata, sql, None)
        if consulta is None:
            consulta = Consulta(id, domanda, normalizzata, sql, None, 1, '', '')
        return self._risultato(consulta, domanda, 'testo', colonne, righe)

    def _genera_ed_esegui(self, domanda: str) -> tuple[str, list[str], list[dict]]:
        errore_precedente: tuple[str, str] | None = None
        ultima_eccezione: Exception | None = None
        for tentativo in range(1, 3):
            sql = self._ia.genera_sql(domanda, errore_precedente)
            try:
                colonne, righe = esegui_query_sicura(sql)
                return sql, colonne, righe
            except ERRORI_SQL as e:
                log.warning('SQL generata non valida (tentativo %d) per %r: %s: %s\n%s',
                            tentativo, domanda, type(e).__name__, e, sql)
                errore_precedente = (sql, str(e))
                ultima_eccezione = e
        sql_fallita, messaggio = errore_precedente or ('', 'errore sconosciuto')
        raise ErroreRicerca(f'il modello ha generato una query non valida: '
                            f'{messaggio}\n{sql_fallita}') from ultima_eccezione

    def _esegui_da_cache(self, consulta: Consulta, domanda: str, origine: str,
                         similarita: float | None = None) -> Risultato | None:
        try:
            colonne, righe = esegui_query_sicura(consulta.sql_generata)
        except ERRORI_SQL as e:
            # La query salvata non funziona più (es. schema cambiato): si rigenera.
            log.warning('SQL in cache %s non più valida, viene eliminata: %s: %s\n%s',
                        consulta.id, type(e).__name__, e, consulta.sql_generata)
            self._repo.elimina(consulta.id)
            return None
        self._repo.registra_uso(consulta.id)
        return self._risultato(consulta, domanda, origine, colonne, righe, similarita)

    @staticmethod
    def _risultato(consulta: Consulta, domanda: str, origine: str, colonne: list[str],
                   righe: list[dict], similarita: float | None = None) -> Risultato:
        messaggio, indicazioni = componi_messaggio(colonne, righe)
        return Risultato(id_consulta=consulta.id, domanda=domanda, origine=origine,
                         sql=consulta.sql_generata, colonne=colonne, righe=righe,
                         messaggio=messaggio, similarita=similarita, indicazioni=indicazioni,
                         voci=voci_posizione(colonne, righe))
