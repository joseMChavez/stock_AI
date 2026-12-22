"""Decoratori delle viste: richiedono login o un ruolo."""
from collections.abc import Callable
from functools import wraps

from flask import g, jsonify, redirect, request, url_for


def _non_autenticato():
    if request.path.startswith('/api/'):
        return jsonify(errore='accesso richiesto'), 401
    return redirect(url_for('auth.login', next=request.full_path.rstrip('?')))


def login_richiesto(vista: Callable):
    @wraps(vista)
    def protetta(*args, **kwargs):
        if g.utente is None:
            return _non_autenticato()
        return vista(*args, **kwargs)
    return protetta


def ruolo_richiesto(*ruoli: str):
    """Es. @ruolo_richiesto(RUOLO_MAGAZZINIERE) sulle viste che modificano i prodotti."""
    def decoratore(vista: Callable):
        @wraps(vista)
        def protetta(*args, **kwargs):
            if g.utente is None:
                return _non_autenticato()
            if not g.utente.ha_ruolo(*ruoli):
                return jsonify(errore='permesso negato'), 403
            return vista(*args, **kwargs)
        return protetta
    return decoratore