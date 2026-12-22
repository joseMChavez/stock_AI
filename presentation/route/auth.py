"""Sessione, protezione CSRF, login, logout e registrazione pubblica."""
import secrets
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from application.servizio_autenticazione import ServizioAutenticazione, TroppiTentativi
from infrastructure.database_utenti import RUOLO_MAGAZZINIERE
from presentation.decoratori import login_richiesto

auth_bp = Blueprint('auth', __name__)


def servizio_autenticazione() -> ServizioAutenticazione:
    """Il servizio è composto in app.py e registrato in app.extensions."""
    return current_app.extensions['autenticazione']


# ---------------------------------------------------------------- sessione
# before_app_request / app_context_processor: valgono per tutta l'app, non solo per
# le rotte di questo blueprint.

@auth_bp.before_app_request
def carica_utente() -> None:
    """Ad ogni richiesta rilegge l'utente: se è stato disattivato, esce subito."""
    id = session.get('utente_id')
    g.utente = servizio_autenticazione().utente_attivo(id) if isinstance(id, int) else None
    if id is not None and g.utente is None:
        session.pop('utente_id', None)


# I moduli HTML portano un token legato alla sessione: un altro sito non può conoscerlo,
# quindi non può inviare moduli a nome dell'utente (CSRF). Le API JSON non ne hanno
# bisogno: un altro sito non può inviare JSON senza il permesso CORS.
def token_csrf() -> str:
    if 'csrf' not in session:
        session['csrf'] = secrets.token_urlsafe(32)
    return session['csrf']


@auth_bp.app_context_processor
def inietta_token_csrf() -> dict:
    return {'token_csrf': token_csrf}


@auth_bp.before_app_request
def verifica_csrf() -> None:
    if request.method == 'POST' and not request.path.startswith('/api/'):
        inviato = request.form.get('csrf', '').encode()
        atteso = session.get('csrf', '').encode()
        if not inviato or not secrets.compare_digest(inviato, atteso):
            abort(400, 'Modulo scaduto: ricarica la pagina e riprova.')


# ---------------------------------------------------------------- aiuti

def _ip() -> str:
    # Dietro un proxy (nginx…) servirebbe werkzeug.middleware.proxy_fix.ProxyFix.
    return request.remote_addr or ''


def _nuova_sessione(utente_id: int) -> None:
    session.clear()  # sessione nuova a ogni login: anche il token CSRF cambia
    session['utente_id'] = utente_id


def _destinazione_sicura(next: str | None) -> str:
    """Solo percorsi interni: evita i redirect verso altri siti (open redirect)."""
    if next and next.startswith('/') and not next.startswith('//') and not urlsplit(next).netloc:
        return next
    return url_for('index.pagina_principale')


# ---------------------------------------------------------------- rotte

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.utente is not None:
        return redirect(url_for('index.pagina_principale'))
    if request.method == 'GET':
        return render_template('login.html')
    utente_nome = request.form.get('utente_nome', '')
    try:
        utente = servizio_autenticazione().autentica(
            utente_nome, request.form.get('password', ''), _ip())
    except TroppiTentativi as e:
        return render_template('login.html', errore=str(e), utente_nome=utente_nome), 429
    if utente is None:
        return render_template('login.html', errore='Nome utente o password non corretti.',
                               utente_nome=utente_nome), 401
    _nuova_sessione(utente.id)
    return redirect(_destinazione_sicura(request.args.get('next')))


@auth_bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))


@auth_bp.route('/registro', methods=['GET', 'POST'])
def registro():
    """Registrazione pubblica: crea sempre un consultatore."""
    if g.utente is not None:
        return redirect(url_for('index.pagina_principale'))
    if request.method == 'GET':
        return render_template('registro.html', dati={})
    dati = request.form
    if dati.get('password', '') != dati.get('conferma', ''):
        return render_template('registro.html', errore='Le password non coincidono.', dati=dati), 400
    try:
        utente = servizio_autenticazione().registrazione_pubblica(
            dati.get('utente_nome', ''), dati.get('password', ''), dati.get('nome'), _ip())
    except TroppiTentativi as e:
        return render_template('registro.html', errore=str(e), dati=dati), 429
    except ValueError as e:
        return render_template('registro.html', errore=str(e).capitalize() + '.', dati=dati), 400
    _nuova_sessione(utente.id)
    return redirect(url_for('index.pagina_principale'))


@auth_bp.get('/api/sessione')
@login_richiesto
def sessione_corrente():
    u = g.utente
    return jsonify(utente_nome=u.utente_nome, nome=u.nome, ruolo=u.ruolo,
                   puo_modificare=u.ha_ruolo(RUOLO_MAGAZZINIERE))
