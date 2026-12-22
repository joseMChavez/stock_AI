"""Manutenzione del magazzino: elenco, creazione, modifica e stock dei prodotti.

Solo per i magazzinieri.
"""
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from application.servizio_prodotti import ServizioProdotti
from domain.exceptions.exceptions import DatiNonValidi, ProdottoNonTrovato, StockInsufficiente
from infrastructure.database_utenti import RUOLO_MAGAZZINIERE
from presentation.decoratori import ruolo_richiesto

prodotti_bp = Blueprint('prodotti', __name__, url_prefix='/prodotti')
# Stesse operazioni in JSON, per la pagina di ricerca. Sotto /api/ non serve il token CSRF:
# accetta solo application/json, che un altro sito non può inviare senza il permesso CORS.
api_prodotti_bp = Blueprint('api_prodotti', __name__, url_prefix='/api/prodotti')


def servizio_prodotti() -> ServizioProdotti:
    """Il servizio è composto in app.py e registrato in app.extensions."""
    return current_app.extensions['prodotti']


def _intero(nome: str, obbligatorio: bool = True) -> int | None:
    valore = request.form.get(nome, '').strip()
    if not valore:
        if obbligatorio:
            raise DatiNonValidi(f'il campo {nome} è obbligatorio')
        return None
    try:
        return int(valore)
    except ValueError:
        raise DatiNonValidi(f'il campo {nome} deve essere un numero intero') from None


def _messaggio(e: Exception) -> str:
    testo = str(e)
    return testo[:1].upper() + testo[1:] + '.'


def _modulo(prodotto=None, dati=None, errore: str | None = None, stato: int = 200):
    servizio = servizio_prodotti()
    return render_template('prodotto.html', utente=g.utente, prodotto=prodotto, dati=dati or {},
                           categorie=servizio.categorie(), posizioni=servizio.posizioni(),
                           errore=errore), stato


# ---------------------------------------------------------------- elenco e ricerca

@prodotti_bp.get('')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def elenco():
    q = request.args.get('q', '')
    return render_template('prodotti.html', utente=g.utente, q=q,
                           prodotti=servizio_prodotti().cerca(q))


# ---------------------------------------------------------------- creazione

@prodotti_bp.route('/nuovo', methods=['GET', 'POST'])
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def nuovo():
    if request.method == 'GET':
        return _modulo()
    f = request.form
    try:
        prodotto = servizio_prodotti().crea(
            f.get('nome', ''), f.get('descrizione'), _intero('categoria', False),
            _intero('posizione', False), _intero('quantita', False) or 0)
    except DatiNonValidi as e:
        return _modulo(dati=f, errore=_messaggio(e), stato=400)
    flash(f'Prodotto "{prodotto.nome}" creato.', 'ok')
    return redirect(url_for('prodotti.scheda', id=prodotto.id))


# ---------------------------------------------------------------- modifica

@prodotti_bp.get('/<int:id>')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def scheda(id: int):
    try:
        return _modulo(prodotto=servizio_prodotti().prodotto(id))
    except ProdottoNonTrovato:
        abort(404)


@prodotti_bp.post('/<int:id>')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def modifica(id: int):
    servizio = servizio_prodotti()
    f = request.form
    try:
        prodotto = servizio.modifica(id, f.get('nome', ''), f.get('descrizione'),
                                     _intero('categoria', False), _intero('posizione', False))
    except ProdottoNonTrovato:
        abort(404)
    except DatiNonValidi as e:
        return _modulo(prodotto=servizio.prodotto(id), dati=f, errore=_messaggio(e), stato=400)
    flash(f'Prodotto "{prodotto.nome}" aggiornato.', 'ok')
    return redirect(url_for('prodotti.scheda', id=id))


# ---------------------------------------------------------------- stock

def _movimento(id: int, azione: str | None, quantita: int):
    """Applica carico o scarico e restituisce (prodotto, messaggio). None se l'azione non esiste."""
    servizio = servizio_prodotti()
    if azione == 'aumenta':
        prodotto = servizio.aumenta_stock(id, quantita)
        return prodotto, f'"{prodotto.nome}": +{quantita} pezzi, ora {prodotto.quantita}.'
    if azione == 'diminuisci':
        prodotto = servizio.diminuisci_stock(id, quantita)
        return prodotto, f'"{prodotto.nome}": −{quantita} pezzi, ora {prodotto.quantita}.'
    return None


@prodotti_bp.post('/<int:id>/stock')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def stock(id: int):
    """Carico (azione=aumenta) o scarico (azione=diminuisci), dall'elenco o dalla scheda."""
    try:
        quantita = _intero('quantita')
        assert quantita is not None
        esito = _movimento(id, request.form.get('azione'), quantita)
        if esito is None:
            abort(400)
        flash(esito[1], 'ok')
    except ProdottoNonTrovato:
        abort(404)
    except (DatiNonValidi, StockInsufficiente) as e:
        flash(_messaggio(e), 'errore')

    # Torna dove si trovava: l'elenco (con la stessa ricerca) o la scheda del prodotto.
    if request.form.get('da') == 'elenco':
        q = request.form.get('q', '')
        return redirect(url_for('prodotti.elenco', q=q) if q else url_for('prodotti.elenco'))
    return redirect(url_for('prodotti.scheda', id=id))


@api_prodotti_bp.post('/<int:id>/stock')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def stock_json(id: int):
    """Carico o scarico dalla pagina di ricerca: {"azione": "aumenta"|"diminuisci", "quantita": n}."""
    dati = request.get_json(silent=True)  # None se il Content-Type non è application/json
    if not isinstance(dati, dict):
        return jsonify(errore='richiesta non valida'), 400
    quantita = dati.get('quantita')
    if not isinstance(quantita, int) or isinstance(quantita, bool):
        return jsonify(errore='La quantità deve essere un numero intero.'), 400
    try:
        esito = _movimento(id, dati.get('azione'), quantita)
    except ProdottoNonTrovato:
        return jsonify(errore='Prodotto non trovato.'), 404
    except (DatiNonValidi, StockInsufficiente) as e:
        return jsonify(errore=_messaggio(e)), 400
    if esito is None:
        return jsonify(errore='azione non valida'), 400
    prodotto, messaggio = esito
    return jsonify(prodotto_id=prodotto.id, quantita=prodotto.quantita, messaggio=messaggio)
