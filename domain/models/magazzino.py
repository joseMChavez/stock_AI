class Magazzino:
    def __init__(self, id: int, nome: str, indirizzo: str | None = None) -> None:
        self.id = id
        self.nome = nome
        self.indirizzo = indirizzo

    @property
    def id(self) -> int:
        return self._id

    @id.setter
    def id(self, id: int) -> None:
        if not isinstance(id, int):
            raise TypeError('id non è un numero intero')
        if id <= 0:
            raise ValueError('id non può essere minore di 1.')
        self._id = id

    @property
    def nome(self) -> str:
        return self._nome

    @nome.setter
    def nome(self, nome: str) -> None:
        if nome is None or not nome.strip():
            raise ValueError('nome non deve essere vuoto')
        self._nome = nome.strip().title()
