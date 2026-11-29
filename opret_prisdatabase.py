import json
import sqlite3
from pathlib import Path
from datetime import date

Path("data").mkdir(exist_ok=True)

db = sqlite3.connect("data/priser.db")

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

with open("data/rema_tilbud.json") as fil:
    tilbud = json.load(fil)

dato = date.today().isoformat()

for vare in tilbud:
    db.execute("""
    INSERT OR REPLACE INTO priser
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        dato,
        vare["product_id"],
        vare["name"],
        vare["chain_slug"],
        vare["price"],
        vare.get("normal_price"),
        vare.get("discount_pct"),
        vare.get("quantity"),
        vare.get("unit"),
        vare.get("offer_ends")
    ))

db.commit()

antal = db.execute(
    "SELECT COUNT(*) FROM priser"
).fetchone()[0]

print("Prisdatabase oprettet!")
print("Priser gemt:", antal)
print("Database: data/priser.db")

db.close()

