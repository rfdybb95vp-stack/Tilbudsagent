
import sqlite3
import sys
from datetime import date

DATABASE = "data/priser.db"
IDAG = date.today().isoformat()

if len(sys.argv) < 2:
    print('Brug: python3 soeg_tilbud.py "Pepsi Max"')
    sys.exit(1)

soegning = " ".join(sys.argv[1:])

db = sqlite3.connect(DATABASE)

seneste_dato = db.execute(
    "SELECT MAX(dato) FROM priser"
).fetchone()[0]

if not seneste_dato:
    print("Databasen er tom.")
    db.close()
    sys.exit(1)

query = """
SELECT butik, produkt, pris, maengde, enhed,
       tilbud_slutter, dato
FROM priser
WHERE LOWER(produkt) LIKE ?
AND dato <= ?
AND (tilbud_slutter IS NULL OR tilbud_slutter >= ?)
ORDER BY dato DESC
"""

varer = db.execute(
    query,
    ("%" + soegning.lower() + "%", IDAG, IDAG)
).fetchall()

db.close()

print()
print("TILBUDSSOEGNING:", soegning.upper())
print("Dagens dato:", IDAG)
print("Seneste registrering:", seneste_dato)
print("-" * 60)

if seneste_dato != IDAG:
    print("ADVARSEL: Databasen er ikke opdateret i dag.")
    print("Priserne er ikke bekraeftet som aktuelle.")
    print("-" * 60)

resultater = []

for butik, produkt, pris, maengde, enhed, slutter, dato in varer:

    stykpris = pris / 100
    enhedspris = None
    enhedsnavn = ""

    if maengde and maengde > 0:
        if enhed and enhed.lower() == "ml":
            enhedspris = stykpris * 1000 / maengde
            enhedsnavn = "kr./liter"

        elif enhed and enhed.lower() == "g":
            enhedspris = stykpris * 1000 / maengde
            enhedsnavn = "kr./kg"

    resultater.append((
        enhedspris,
        butik,
        produkt,
        stykpris,
        maengde,
        enhed,
        enhedsnavn,
        slutter,
        dato
    ))

resultater.sort(
    key=lambda x: (
        x[0] is None,
        x[0] if x[0] is not None else 0
    )
)

if not resultater:
    print("Ingen registrerede, ikke-udloebne tilbud fundet.")

else:
    print("Fundne tilbud:", len(resultater))

    for r in resultater:
        (
            enhedspris, butik, produkt, pris,
            maengde, enhed, enhedsnavn, slutter, dato
        ) = r

        print()
        print(produkt)
        print("Butik:", butik.upper())
        print("Pris: {:.2f} kr.".format(pris))

        if maengde:
            print("Maengde:", maengde, enhed)

        if enhedspris is not None:
            print("Enhedspris: {:.2f} {}".format(
                enhedspris, enhedsnavn
            ))

        print("Registreret:", dato)
        print("Tilbud slutter:", slutter or "Ukendt")

print()
print("OBS: Kun registrerede tilbud sammenlignes.")
print("Priser er ikke live-bekraeftede.")
print("Pant og medlemskrav er ikke kontrolleret.")

