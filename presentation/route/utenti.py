"""Gestione degli utenti: solo per i magazzinieri."""
from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from application.servizio_autenticazione import OperazioneNonPermessa
from infrastructure.database_utenti import RUOLI, RUOLO_MAGAZZINIERE
from presentation.decoratori import ruolo_richiesto
from presentation.route.auth import servizio_autenticazione

utenti_bp = Blueprint('utenti', __name__)

NOMI_RUOLI = [nome for _, nome, _ in RUOLI]


@utenti_bp.get('/utenti')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def gestione_utenti():
    return render_template('utenti.html', utente=g.utente,
                           utenti=servizio_autenticazione().elenco_utenti(), ruoli=NOMI_RUOLI)


@utenti_bp.post('/utenti')
@ruolo_richiesto(RUOLO_MAGAZZINIERE)
def gestione_utenti_azione():
    autenticazione = servizio_autenticazione()
    f = request.form
    azione, utente_nome = f.get('azione'), f.get('utente_nome', '')
    try:
        if azione == 'crea':
            if f.get('ruolo') not in NOMI_RUOLI:
                raise ValueError('ruolo non valido')
            nuovo = autenticazione.registra(utente_nome, f.get('password', ''), f['ruolo'], f.get('nome'))
            flash(f'Utente "{nuovo.utente_nome}" creato come {nuovo.ruolo}.', 'ok')
        elif azione == 'ruolo':
            autenticazione.cambia_ruolo(g.utente, utente_nome, f.get('ruolo', ''))
            flash(f'Ruolo di "{utente_nome}" aggiornato.', 'ok')
        elif azione in ('attiva', 'disattiva'):
            autenticazione.imposta_attivo(g.utente, utente_nome, azione == 'attiva')
            flash(f'Utente "{utente_nome}" {"attivato" if azione == "attiva" else "disattivato"}.', 'ok')
        else:
            abort(400)
    except (ValueError, OperazioneNonPermessa) as e:
        flash(str(e).capitalize() + '.', 'errore')
    return redirect(url_for('utenti.gestione_utenti'))
