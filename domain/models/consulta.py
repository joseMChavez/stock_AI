from dataclasses import dataclass


@dataclass
class Consulta:
    """Consulta salvata in cache: testo della domanda -> SQL generata dall'IA."""
    id: str                     # hash del testo normalizzato
    testo: str                  # prima formulazione ricevuta
    testo_normalizzato: str
    sql_generata: str
    embedding: list[float] | None
    contatore: int
    creata_il: str
    ultimo_uso: str
