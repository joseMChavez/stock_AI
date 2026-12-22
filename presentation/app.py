"""API web del magazzino intelligente. Avvio: python -m presentation.app"""
 
from flask import Flask

from application.servizio_autenticazione import ServizioAutenticazione
from application.servizio_prodotti import ServizioProdotti
from infrastructure import config
from infrastructure.database import inizializza_catalogo
from infrastructure.database_utenti import inizializza_utenti
from infrastructure.limitatore_tentativi import limiti_autenticazione
from infrastructure.repositorio_prodotti import RepositorioProdotti
from infrastructure.repositorio_utenti import RepositorioUtenti
from presentation.route.auth import auth_bp
from presentation.route.index import index_bp
from presentation.route.prodotti import api_prodotti_bp, prodotti_bp
from presentation.route.utenti import utenti_bp

app = Flask(__name__)
app.config.update(
    SECRET_KEY=config.chiave_segreta(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',  # il cookie non parte nei POST da altri siti (CSRF)
)
inizializza_catalogo()
inizializza_utenti()
# Composizione: qui si scelgono le implementazioni concrete dei contratti del dominio.

app.extensions['autenticazione'] = ServizioAutenticazione(RepositorioUtenti(), limiti_autenticazione())
app.extensions['prodotti'] = ServizioProdotti(RepositorioProdotti())

app.register_blueprint(auth_bp)
app.register_blueprint(utenti_bp)
app.register_blueprint(index_bp)
app.register_blueprint(prodotti_bp)
app.register_blueprint(api_prodotti_bp)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
