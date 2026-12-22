from dataclasses import dataclass


@dataclass(frozen=True)
class Utente:
    """Utente autenticato. La password non fa parte del modello: resta nel repositorio."""
    id: int
    utente_nome: str
    nome: str | None
    ruolo: str
    attivo: bool = True

    def ha_ruolo(self, *ruoli: str) -> bool:
        return self.ruolo in ruoli
