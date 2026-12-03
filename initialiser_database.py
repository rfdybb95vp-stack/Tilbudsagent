import sqlite3
from pathlib import Path

Path("data").mkdir(exist_ok=True)

with sqlite3.connect("data/priser.db") as db:
    db.execute("""
        CREATE TABLE IF NOT EXISTS priser (
            dato TEXT NOT NULL,
            produkt_id INTEGER NOT NULL,
            produkt TEXT,
            butik TEXT NOT NULL,
            pris INTEGER NOT NULL,
            normalpris INTEGER,
            rabat INTEGER,
            maengde REAL,
            enhed TEXT,
            tilbud_slutter TEXT,
            PRIMARY KEY (dato, produkt_id, butik)
        )
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_priser_produkt
        ON priser (produkt)
    """)

    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_priser_butik_dato
        ON priser (butik, dato)
    """)

    antal = db.execute(
        "SELECT COUNT(*) FROM priser"
    ).fetchone()[0]

    print("SUCCESS: Prisdatabase klar")
    print("Eksisterende prisregistreringer:", antal)
