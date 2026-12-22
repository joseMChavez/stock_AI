class Posizione:
    """Posizione fisica di un prodotto: magazzino, corridoio, blocco, fila e livello."""

    def __init__(self, magazzino: str, corridoio: str, blocco: str, fila: int,
                 livello: int | None = None, id: int | None = None) -> None:
        self.id = id  # None finché la posizione non è salvata
        self.magazzino = magazzino
        self.corridoio = corridoio
        self.blocco = blocco
        self.fila = fila
        self.livello = livello

    @property
    def fila(self) -> int:
        return self._fila

    @fila.setter
    def fila(self, fila: int) -> None:
        if not isinstance(fila, int):
            raise TypeError('fila non è un numero intero')
        if fila <= 0:
            raise ValueError('fila non può essere minore di 1.')
        self._fila = fila

    @property
    def blocco(self) -> str:
        return self._blocco

    @blocco.setter
    def blocco(self, blocco: str) -> None:
        if blocco is None or not blocco.strip():
            raise ValueError('blocco non deve essere vuoto')
        self._blocco = blocco.strip().upper()

    def descrizione(self) -> str:
        testo = f'{self.magazzino}, corridoio {self.corridoio}, blocco {self.blocco}, fila {self.fila}'
        if self.livello is not None:
            testo += f', livello {self.livello}'
        return testo

    def __str__(self) -> str:
        return self.descrizione()
