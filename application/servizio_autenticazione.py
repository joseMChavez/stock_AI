"""Casi d'uso: login (con limite di tentativi), registrazione e gestione degli utenti."""
import re
from dataclasses import dataclass
 
from werkzeug.security import check_password_hash, generate_password_hash

from domain.contracts.limitatore_tentativi import ILimitatoreTentativi
from domain.contracts.repositorio_utenti import IRepositorioUtenti
from domain.exceptions.exceptions import (
    DatiNonValidi,
    OperazioneNonPermessa,
    PasswordNonValida,
    TroppiTentativi,
)
from domain.models.utente import Utente
from infrastructure.database_utenti import RUOLO_CONSULTATORE

LUNGHEZZA_MINIMA_PASSWORD = 8
FORMATO_NOME_UTENTE = re.compile(r'[A-Za-z0-9._-]{3,30}')

# Hash fittizio: se l'utente non esiste si verifica comunque una password,
# così il tempo di risposta non rivela quali nomi utente esistono.
_HASH_FITTIZIO = generate_password_hash('password-fittizia-per-tempo-costante')




@dataclass
class LimitiAutenticazione:
    login_utente: ILimitatoreTentativi
    login_ip: ILimitatoreTentativi
    registrazioni_ip: ILimitatoreTentativi


class ServizioAutenticazione:
    def __init__(self, repo: IRepositorioUtenti, limiti: LimitiAutenticazione) -> None:
        self._repo = repo
        self._limiti = limiti

    # ------------------------------------------------------------ login

    def autentica(self, utente_nome: str, password: str, ip: str = '') -> Utente | None:
        """Restituisce l'utente se nome e password sono corretti e l'utente è attivo.

        Solleva TroppiTentativi se il nome utente o l'IP hanno superato il limite di
        tentativi falliti: in quel caso la password non viene nemmeno verificata.
        """
        utente_nome = utente_nome.strip()
        chiave_utente = f'login-utente:{utente_nome.lower()}'
        chiave_ip = f'login-ip:{ip}'
        attesa = max(self._limiti.login_utente.secondi_di_blocco(chiave_utente),
                     self._limiti.login_ip.secondi_di_blocco(chiave_ip))
        if attesa:
            raise TroppiTentativi(attesa)

        utente = self._verifica(utente_nome, password)
        if utente is None:
            self._limiti.login_utente.registra(chiave_utente)
            self._limiti.login_ip.registra(chiave_ip)
            return None
        self._limiti.login_utente.azzera(chiave_utente)
        return utente

    def _verifica(self, utente_nome: str, password: str) -> Utente | None:
        trovato = self._repo.per_nome_utente(utente_nome)
        if trovato is None:
            check_password_hash(_HASH_FITTIZIO, password)
            return None
        utente, hash_pw = trovato
        if not check_password_hash(hash_pw, password) or not utente.attivo:
            return None
        return utente

    def utente_attivo(self, id: int) -> Utente | None:
        """Ricarica l'utente della sessione: se è stato disattivato, la sessione non vale più."""
        utente = self._repo.per_id(id)
        return utente if utente and utente.attivo else None

    # ------------------------------------------------------------ registrazione

    def registra(self, utente_nome: str, password: str, ruolo: str, nome: str | None = None) -> Utente:
        """Crea un utente con qualsiasi ruolo: per il magazziniere e per lo script da terminale."""
        utente_nome = utente_nome.strip()
        if not FORMATO_NOME_UTENTE.fullmatch(utente_nome):
            raise DatiNonValidi('il nome utente deve avere 3-30 caratteri tra lettere, numeri, . _ -')
        if len(password) < LUNGHEZZA_MINIMA_PASSWORD:
            raise PasswordNonValida(f'la password deve avere almeno {LUNGHEZZA_MINIMA_PASSWORD} caratteri')
        nome = (nome or '').strip() or None
        return self._repo.crea(utente_nome, nome, generate_password_hash(password), ruolo)

    def registrazione_pubblica(self, utente_nome: str, password: str, nome: str | None, ip: str) -> Utente:
        """Registrazione aperta a tutti: crea sempre un consultatore. Limitata per IP."""
        chiave = f'registrazione-ip:{ip}'
        attesa = self._limiti.registrazioni_ip.secondi_di_blocco(chiave)
        if attesa:
            raise TroppiTentativi(attesa)
        utente = self.registra(utente_nome, password, RUOLO_CONSULTATORE, nome)
        self._limiti.registrazioni_ip.registra(chiave)
        return utente

    # ------------------------------------------------------------ gestione (magazziniere)

    def elenco_utenti(self) -> list[Utente]:
        return self._repo.elenco()

    def cambia_ruolo(self, chi: Utente, utente_nome: str, ruolo: str) -> None:
        if utente_nome == chi.utente_nome:
            raise OperazioneNonPermessa('non puoi cambiare il tuo ruolo')
        if not self._repo.imposta_ruolo(utente_nome, ruolo):
            raise DatiNonValidi(f'utente "{utente_nome}" non trovato')

    def imposta_attivo(self, chi: Utente, utente_nome: str, attivo: bool) -> None:
        if utente_nome == chi.utente_nome and not attivo:
            raise OperazioneNonPermessa('non puoi disattivare il tuo account')
        if not self._repo.imposta_attivo(utente_nome, attivo):
            raise DatiNonValidi(f'utente "{utente_nome}" non trovato')

     