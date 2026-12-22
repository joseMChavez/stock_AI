
from dataclasses import asdict

from flask import Blueprint, g, jsonify, render_template, request

from application.servizio_ricerca import ErroreRicerca, ServizioRicerca
from domain.exceptions.exceptions import ErroreIA
from infrastructure.client_ia import ClientIA
from infrastructure.repositorio_consulte import RepositorioConsulte
from presentation.decoratori import login_richiesto

servizio = ServizioRicerca(RepositorioConsulte(), ClientIA())
index_bp = Blueprint('index', __name__)
@index_bp.get('/')
@login_richiesto
def pagina_principale():
    return render_template('index.html', utente=g.utente)


@index_bp.post('/api/cerca')
@login_richiesto
def cerca():
    dati = request.get_json(silent=True) or {}
    try:
        return jsonify(asdict(servizio.cerca(dati.get('domanda', ''))))
    except ErroreRicerca as e:
        return jsonify(errore=str(e)), 400
    except ErroreIA as e:
        return jsonify(errore=str(e)), 503


@index_bp.get('/api/consulte/<id>')
@login_richiesto
def consulta_per_id(id: str):
    try:
        return jsonify(asdict(servizio.cerca_per_id(id)))
    except ErroreRicerca as e:
        return jsonify(errore=str(e)), 404


@index_bp.get('/api/top10')
@login_richiesto
def top10():
    return jsonify(servizio.top10())   
