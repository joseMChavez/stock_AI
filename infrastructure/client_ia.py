"""Client verso LM Studio (API compatibile OpenAI) per generare SQL ed embedding."""
import json
import re

from openai import APIError, OpenAI
from openai.types.chat import ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONSchema

from domain.contracts.client_ia import IClientIA
from domain.exceptions.exceptions import ErroreIA
from infrastructure import config
from infrastructure.database import SCHEMA_PER_MODELLO

ISTRUZIONI = f"""Sei l'assistente di un magazzino intelligente.
Traduci la domanda dell'utente (in qualsiasi lingua) in UNA sola query SQLite di sola lettura.

Schema disponibile (usa SOLO questa vista):
{SCHEMA_PER_MODELLO}

Regole:
- Solo SELECT su vista_prodotti. Mai INSERT, UPDATE, DELETE, DROP, PRAGMA o più istruzioni.
- Usa ESATTAMENTE i nomi di colonna dello schema (sono in italiano), anche se la domanda è
  in un'altra lingua: prodotto, descrizione, categoria, quantita, magazzino, corridoio, blocco, fila, livello.
- Quando si chiede dove si trova un prodotto, usa SELECT * per includere la posizione completa.
- Prima traduci il prodotto in italiano (es. 'clavos'/'nails' -> 'chiodi', 'tornillos' -> 'viti').
- Cerca con LIKE usando la radice: la parola italiana senza l'ultima lettera
  (es. 'chiodi' -> '%chiod%', 'viti' -> '%vit%', 'lampadine' -> '%lampadin%').
  Cerca in prodotto OR descrizione; usa categoria solo se la domanda chiede una categoria.
- Rispondi solo con JSON: {{"sql": "..."}}
"""

_FORMATO: ResponseFormatJSONSchema = {
    'type': 'json_schema',
    'json_schema': {
        'name': 'query_sql',
        'strict': True,
        'schema': {
            'type': 'object',
            'properties': {'sql': {'type': 'string'}},
            'required': ['sql'],
            'additionalProperties': False,
        },
    },
}


class ClientIA(IClientIA):
    def __init__(self) -> None:
        self._client = OpenAI(base_url=config.LMSTUDIO_URL, api_key='lm-studio', timeout=120)

    def genera_sql(self, domanda: str, errore_precedente: tuple[str, str] | None = None) -> str:
        """errore_precedente = (sql, messaggio): si chiede al modello di correggere la query."""
        messaggi: list[ChatCompletionMessageParam] = [
            {'role': 'system', 'content': ISTRUZIONI},
            {'role': 'user', 'content': domanda},
        ]
        if errore_precedente:
            sql, errore = errore_precedente
            messaggi.extend([
                {'role': 'assistant', 'content': json.dumps({'sql': sql})},
                {'role': 'user', 'content': f'La query ha dato errore: {errore}. Correggila.'},
            ])
        try:
            risposta = self._client.chat.completions.create(
                model=config.LMSTUDIO_MODELLO,
                messages=messaggi,
                temperature=0,
                response_format=_FORMATO,
            )
        except APIError as e:  # rete, timeout, modello non caricato, ecc.
            raise ErroreIA(f'LM Studio non raggiungibile: {e}') from e

        contenuto = risposta.choices[0].message.content or ''
        try:
            sql = json.loads(contenuto)['sql']
        except (json.JSONDecodeError, KeyError, TypeError):
            # Ripiego: estrae la SELECT dal testo libero.
            trovato = re.search(r'(?is)\b(select|with)\b.*', contenuto)
            if not trovato:
                raise ErroreIA(f'risposta del modello non valida: {contenuto[:200]}')
            sql = trovato.group(0)
        return sql.strip().strip('`').strip()

    def embedding(self, testo: str) -> list[float] | None:
        """Restituisce None se il modello di embedding non è disponibile."""
        try:
            risposta = self._client.embeddings.create(
                model=config.LMSTUDIO_MODELLO_EMBEDDING, input=testo
            )
            return list(risposta.data[0].embedding)
        except APIError:
            return None
