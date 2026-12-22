class UtenteEsistente(ValueError):
    pass


class RuoloSconosciuto(ValueError):
    pass


class ErroreIA(RuntimeError):
    """Il modello IA non è raggiungibile o ha dato una risposta non valida."""

class DatiNonValidi(ValueError):
    pass


class PasswordNonValida(DatiNonValidi):
    pass


class TroppiTentativi(Exception):
    def __init__(self, secondi: int) -> None:
        self.secondi = secondi
        minuti = (secondi + 59) // 60
        super().__init__(f'Troppi tentativi. Riprova tra {minuti} minut{"o" if minuti == 1 else "i"}.')


class OperazioneNonPermessa(Exception):
    pass


class ProdottoNonTrovato(LookupError):
    pass


class StockInsufficiente(ValueError):
    pass
class SqlNonValida(ValueError):
    pass