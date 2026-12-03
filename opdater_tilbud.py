
import json
import sqlite3
import subprocess
import getpass
import os
import time
import sys
from pathlib import Path
from datetime import date

API_URL = "https://api.prej.app/v1/offers"
DATABASE = "data/priser.db"
CACHE = Path("data/cache")
LOGFIL = Path("data/api_forbrug.json")

MAX_KALD = 20
SIDE_STOERRELSE = 100

BUTIKKER = ["rema1000", "meny", "netto", "lidl"]

CACHE.mkdir(parents=True, exist_ok=True)


def hent_json(sti):
    with open(sti, encoding="utf-8") as fil:
        return json.load(fil)


def gem_json(sti, data):
    sti = Path(sti)
    sti.parent.mkdir(parents=True, exist_ok=True)
    midlertidig = sti.with_suffix(sti.suffix + ".tmp")

    with open(midlertidig, "w", encoding="utf-8") as fil:
        json.dump(data, fil, ensure_ascii=False, indent=2)

    os.replace(str(midlertidig), str(sti))


def hent_log():
    if LOGFIL.exists():
        return hent_json(LOGFIL)
    return {}


def hent_fra_api(butik, side, noegle):
    kommando = [
        "curl", "-fsS",
        "--connect-timeout", "10",
        "--max-time", "40",
        "-G", API_URL,
        "-H", "Authorization: Bearer " + noegle,
        "--data-urlencode", "chain=" + butik,
        "--data-urlencode", "limit=100",
        "--data-urlencode", "page=" + str(side)
    ]

    resultat = subprocess.run(
        kommando,
        capture_output=True,
        text=True
    )

    if resultat.returncode != 0:
        fejl = resultat.stderr.strip()
        if "429" in fejl:
            raise RuntimeError("API_KVOTE_OPBRUGT")
        raise RuntimeError(fejl)

    return json.loads(resultat.stdout)


def find_lokal_fil(butik, side, idag):
    cachefil = CACHE / (butik + "_" + idag + "_" + str(side) + ".json")

    if cachefil.exists():
        data = hent_json(cachefil)
        if data.get("as_of") == idag and isinstance(data.get("offers"), list):
            return data, "cache"

    if butik == "meny" and side == 1:
        sti = Path("data/meny_100.json")

        if sti.exists():
            data = hent_json(sti)
            if data.get("as_of") == idag and len(data.get("offers", [])) == 100:
                gem_json(cachefil, data)
                return data, "eksisterende fil"

    if butik == "rema1000":
        sti = Path("data/rema_tilbud.json")

        if sti.exists():
            tilbud = hent_json(sti)

            if isinstance(tilbud, list):
                # Brug dokumenteret indsamlingsdato.
                metadatafil = CACHE / (
                    "rema1000_2026-11-21_metadata.json"
                )
                dokumenteret = False

                if metadatafil.exists():
                    metadata = hent_json(metadatafil)
                    dokumenteret = (
                        metadata.get("chain") == butik
                        and metadata.get("as_of") == idag
                        and metadata.get("total") == len(tilbud)
                    )

                if dokumenteret:
                    start = (side - 1) * SIDE_STOERRELSE
                    slut = start + SIDE_STOERRELSE
                    udsnit = tilbud[start:slut]

                    if udsnit:
                        data = {
                            "as_of": idag,
                            "total": len(tilbud),
                            "offers": udsnit
                        }
                        gem_json(cachefil, data)
                        return data, "eksisterende fil"

    return None, None


def gem_priser(db, tilbud, datadato):
    antal = 0

    for vare in tilbud:
        start = vare.get("offer_starts")
        slut = vare.get("offer_ends")

        if start and start > datadato:
            continue

        if slut and slut < datadato:
            continue

        db.execute("""
            INSERT OR REPLACE INTO priser
            (dato, produkt_id, produkt, butik, pris,
             normalpris, rabat, maengde, enhed, tilbud_slutter)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datadato,
            vare["product_id"],
            vare["name"],
            vare["chain_slug"],
            vare["price"],
            vare.get("normal_price"),
            vare.get("discount_pct"),
            vare.get("quantity"),
            vare.get("unit"),
            slut
        ))

        antal += 1

    db.commit()
    return antal


def main():
    idag = date.today().isoformat()
    log = hent_log()
    brugte = log.get(idag, 0)
    fejlbutikker = set()
    noegle = os.environ.get("PREJ_API_KEY")

    if os.environ.get("GITHUB_ACTIONS") == "true" and not noegle:
        raise RuntimeError("PREJ_API_KEY mangler i GitHub Secrets.")


    if not noegle:
        resultat = subprocess.run(
            [
                "security",
                "find-generic-password",
                "-a", os.environ.get("USER", ""),
                "-s", "tilbudsagent-prej-api",
                "-w"
            ],
            capture_output=True,
            text=True
        )

        if resultat.returncode == 0:
            noegle = resultat.stdout.strip()
            if noegle:
                print("API-noegle hentet fra macOS Noeglering.")

    db = sqlite3.connect(DATABASE)

    print()
    print("AUTOMATISK TILBUDSINDSAMLING")
    print("Dato:", idag)
    print("API-kald registreret i dag:", brugte)

    try:
        for butik in BUTIKKER:
            print()
            print("BUTIK:", butik.upper())

            side = 1
            samlet = 0

            while True:
                data, kilde = find_lokal_fil(
                    butik, side, idag
                )

                if data is None:
                    if brugte >= MAX_KALD:
                        fejlbutikker.add(butik)
                        print("API-graense naaet.")
                        break

                    if not noegle:
                        noegle = getpass.getpass(
                            "Prej API-noegle: "
                        )

                    # Tael kald foer det sendes.
                    brugte += 1
                    log[idag] = brugte
                    gem_json(LOGFIL, log)

                    data = None

                    for forsoeg in range(3):
                        if forsoeg > 0:
                            if brugte >= MAX_KALD:
                                break
                            brugte += 1
                            log[idag] = brugte
                            gem_json(LOGFIL, log)
                            time.sleep(5 * forsoeg)

                        try:
                            data = hent_fra_api(
                                butik, side, noegle
                            )
                            break

                        except Exception as fejl:
                            besked = str(fejl)

                            if besked == "API_KVOTE_OPBRUGT":
                                print("Prej-kvote opbrugt.")
                                raise SystemExit(2)

                            if "401" in besked or "403" in besked:
                                print("API-adgang afvist.")
                                raise SystemExit(3)

                            if "curl: (6)" in besked:
                                brugte -= 1
                                log[idag] = brugte
                                gem_json(LOGFIL, log)

                            print("API-fejl:", besked)

                    if data is None:
                        fejlbutikker.add(butik)
                        break

                    if not isinstance(data, dict):
                        fejlbutikker.add(butik)
                        print("Ugyldigt API-svar.")
                        break

                    if not isinstance(data.get("offers"), list):
                        fejlbutikker.add(butik)
                        print("Tilbudsdata mangler.")
                        break

                    if data.get("as_of") != idag:
                        fejlbutikker.add(butik)
                        print("API-data har forkert dato.")
                        break

                    cachefil = CACHE / (
                        butik + "_" + idag + "_" +
                        str(side) + ".json"
                    )
                    gem_json(cachefil, data)
                    kilde = "API"

                tilbud = data.get("offers", [])
                total = data.get("total", 0)
                datadato = data.get("as_of")

                if datadato != idag:
                    fejlbutikker.add(butik)
                    print("Data er ikke fra i dag.")
                    break

                antal = gem_priser(
                    db, tilbud, datadato
                )
                samlet += antal

                print(
                    "Side", side,
                    "| Kilde:", kilde,
                    "| Gemt:", antal
                )

                if not tilbud:
                    break

                if side * SIDE_STOERRELSE >= total:
                    break

                side += 1

            print("Registreringer:", samlet)

        print()
        if fejlbutikker:
            print("STATUS: DELVIST GENNEMFOERT")
            print("Ikke faerdige butikker:",
                  ", ".join(sorted(fejlbutikker)))
        else:
            print("STATUS: SUCCESS")
        print("API-kald brugt af programmet:", brugte)
        print(
            "Priser i databasen:",
            db.execute(
                "SELECT COUNT(*) FROM priser"
            ).fetchone()[0]
        )

        if fejlbutikker:
            raise SystemExit(1)

    finally:
        db.close()


if __name__ == "__main__":
    main()

