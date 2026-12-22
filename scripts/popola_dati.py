"""Crea il catalogo con dati di esempio. Uso: python -m scripts.popola_dati"""
from infrastructure.database import connessione_scrittura, inizializza_catalogo

MAGAZZINI = [(1, 'Magazzino Centrale', 'Via Roma 10'), (2, 'Magazzino Nord', 'Via Milano 4')]
CATEGORIE = [(1, 'Ferramenta'), (2, 'Elettricità'), (3, 'Idraulica'), (4, 'Vernici'), (5, 'Utensili')]
# (id, magazzino_id, corridoio, blocco, fila, livello)
POSIZIONI = [
    (1, 1, '1', 'A', 1, 1), (2, 1, '1', 'A', 2, 2), (3, 1, '3', 'F', 2, 1), (4, 1, '3', 'F', 4, 3),
    (5, 1, '5', 'C', 1, 2), (6, 2, '2', 'B', 3, 1), (7, 2, '4', 'D', 1, 1), (8, 2, '4', 'E', 2, 2),
]
# (nome, descrizione, categoria_id, posizione_id, quantita)
PRODOTTI = [
    ('Chiodi 50 mm', 'Chiodi in acciaio zincato, confezione da 500 g', 1, 3, 120),
    ('Chiodi 30 mm', 'Chiodi a testa piana', 1, 3, 80),
    ('Viti per legno 4x40', 'Viti autofilettanti per legno', 1, 4, 300),
    ('Tasselli 8 mm', 'Tasselli in nylon per muratura', 1, 4, 450),
    ('Martello da carpentiere', 'Martello 500 g con manico in fibra', 5, 1, 15),
    ('Cacciavite a croce PH2', 'Cacciavite con impugnatura ergonomica', 5, 2, 40),
    ('Lampadina LED E27', 'Lampadina LED 10 W luce calda', 2, 5, 200),
    ('Cavo elettrico 2.5 mm²', 'Matassa da 100 m', 2, 6, 25),
    ('Interruttore unipolare', 'Interruttore da incasso bianco', 2, 6, 60),
    ('Tubo PVC 32 mm', 'Tubo per scarico, barra da 2 m', 3, 7, 70),
    ('Rubinetto miscelatore', 'Miscelatore per lavabo cromato', 3, 7, 12),
    ('Vernice bianca 5 L', 'Idropittura lavabile per interni', 4, 8, 30),
    ('Pennello 50 mm', 'Pennello in setola naturale', 4, 8, 90),
]


def main() -> None:
    inizializza_catalogo()
    with connessione_scrittura() as conn:
        conn.execute('DELETE FROM prodotti')
        conn.execute('DELETE FROM posizioni')
        conn.execute('DELETE FROM categorie')
        conn.execute('DELETE FROM magazzini')
        conn.executemany('INSERT INTO magazzini VALUES (?, ?, ?)', MAGAZZINI)
        conn.executemany('INSERT INTO categorie VALUES (?, ?)', CATEGORIE)
        conn.executemany('INSERT INTO posizioni VALUES (?, ?, ?, ?, ?, ?)', POSIZIONI)
        conn.executemany(
            'INSERT INTO prodotti (nome, descrizione, categoria_id, posizione_id, quantita)'
            ' VALUES (?, ?, ?, ?, ?)', PRODOTTI)
    print(f'Catalogo creato: {len(PRODOTTI)} prodotti.')


if __name__ == '__main__':
    main()
