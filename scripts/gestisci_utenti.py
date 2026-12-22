"""Gestione degli utenti da terminale.

  python -m scripts.gestisci_utenti crea <utente_nome> <consultatore|magazziniere> [--nome "Nome Cognome"]
  python -m scripts.gestisci_utenti disattiva <utente_nome>
  python -m scripts.gestisci_utenti attiva <utente_nome>

La password si chiede in modo interattivo, così non resta nella cronologia della shell.
"""
import argparse
import getpass
import sys

from application.servizio_autenticazione import ServizioAutenticazione
from infrastructure.database_utenti import RUOLI, inizializza_utenti
from infrastructure.limitatore_tentativi import limiti_autenticazione
from infrastructure.repositorio_utenti import RepositorioUtenti


def main() -> int:
    parser = argparse.ArgumentParser(description='Gestione degli utenti del magazzino')
    comandi = parser.add_subparsers(dest='comando', required=True)
    crea = comandi.add_parser('crea', help='crea un utente')
    crea.add_argument('utente_nome')
    crea.add_argument('ruolo', choices=[nome for _, nome, _ in RUOLI])
    crea.add_argument('--nome', help='nome visualizzato')
    for comando in ('attiva', 'disattiva'):
        comandi.add_parser(comando, help=f'{comando} un utente').add_argument('utente_nome')
    args = parser.parse_args()

    inizializza_utenti()
    repo = RepositorioUtenti()

    if args.comando == 'crea':
        password = getpass.getpass('Password: ')
        if password != getpass.getpass('Ripeti la password: '):
            print('Le password non coincidono.', file=sys.stderr)
            return 1
        try:
            utente = ServizioAutenticazione(repo, limiti_autenticazione()).registra(args.utente_nome, password, args.ruolo, args.nome)
        except ValueError as e:
            print(f'Errore: {e}', file=sys.stderr)
            return 1
        print(f'Creato "{utente.utente_nome}" con ruolo {utente.ruolo}.')
        return 0

    if not repo.imposta_attivo(args.utente_nome, args.comando == 'attiva'):
        print(f'Utente "{args.utente_nome}" non trovato.', file=sys.stderr)
        return 1
    print(f'Utente "{args.utente_nome}" {"attivato" if args.comando == "attiva" else "disattivato"}.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
