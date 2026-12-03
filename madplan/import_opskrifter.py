import json
import argparse
from pathlib import Path
from collections import Counter
from madplan.kvalitetskontrol import kontroller_opskrifter

ROD = Path(__file__).resolve().parent
PROJEKT = ROD.parent


def importer_opskrifter(nye, gem=False):
    sti = ROD / "opskrifter.json"

    eksisterende = json.loads(sti.read_text())

    register = json.loads(
        (ROD / "ingredienser.json").read_text()
    )

    priskataloger = [
        json.loads((PROJEKT / fil).read_text())
        for fil in [
            "tests/testpriser.json",
            "tests/varierede_testpriser.json"
        ]
    ]

    prisprodukter = set.intersection(*[
        {v["produkt"] for v in priser}
        for priser in priskataloger
    ])

    navne = {
        r["navn"].strip().casefold()
        for r in eksisterende
    }

    familier = {
        r["opskriftsfamilie"]
        for r in eksisterende
    }

    naeste_id = max(
        (r["id"] for r in eksisterende),
        default=0
    ) + 1

    godkendte = []
    afviste = []

    for ret in nye:
        ret = dict(ret)
        navn = ret.get("navn", "").strip()
        familie = ret.get("opskriftsfamilie", "")
        fejl = []

        if not navn:
            fejl.append("Mangler navn")

        if navn.casefold() in navne:
            fejl.append("Dubleret navn")

        if not familie:
            fejl.append("Mangler opskriftsfamilie")

        if familie in familier:
            fejl.append("Eksisterende opskriftsfamilie")

        if ret.get("hovedkategori") not in [
            "kylling", "oksekoed",
            "grisekoed", "vegetar", "kalkun"
        ]:
            fejl.append("Ukendt hovedkategori")

        ingredienser = ret.get("ingredienser", [])

        produkter = [
            v.get("produkt") for v in ingredienser
        ]

        if len(produkter) != len(set(produkter)):
            fejl.append("Dublerede ingredienser")

        for produkt in produkter:
            if produkt not in register:
                fejl.append(
                    "Ukendt ingrediens: " + str(produkt)
                )

            if produkt not in prisprodukter:
                fejl.append(
                    "Mangler testpris: " + str(produkt)
                )

            kategorier = register.get(
                produkt, {}
            ).get("kostkategorier", [])

            if set(kategorier) & {
                "fisk",
                "skaldyr",
                "syrnede_maelkeprodukter"
            }:
                fejl.append(
                    "Udelukket ingrediens: " + str(produkt)
                )

        ret["id"] = naeste_id
        ret["portioner"] = 4
        ret["datakvalitet"] = (
            "opskrift_ikke_praktisk_testet"
        )

        rapport = kontroller_opskrifter(
            [ret], register
        )

        if rapport["komplette"] != 1:
            fejl.append("Kvalitetskontrol ikke bestaaet")

        if fejl:
            afviste.append({
                "navn": navn,
                "fejl": fejl
            })
            continue

        godkendte.append(ret)
        navne.add(navn.casefold())
        familier.add(familie)
        naeste_id += 1

    samlet = eksisterende + godkendte

    rapport = kontroller_opskrifter(
        samlet, register
    )

    assert not rapport["fejl"]
    assert rapport["komplette"] == len(samlet)

    if gem and not afviste:
        temp = sti.with_suffix(".tmp")
        temp.write_text(json.dumps(samlet, indent=2))
        temp.replace(sti)

    return {
        "eksisterende": len(eksisterende),
        "godkendte": len(godkendte),
        "afviste": afviste,
        "samlet": len(samlet),
        "gemt": gem and not afviste,
        "kategorier": dict(Counter(
            r["hovedkategori"] for r in samlet
        ))
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fil")
    parser.add_argument("--gem", action="store_true")
    args = parser.parse_args()

    nye = json.loads(Path(args.fil).read_text())

    resultat = importer_opskrifter(
        nye, gem=args.gem
    )

    print(json.dumps(resultat, indent=2))

    if resultat["afviste"]:
        raise SystemExit(1)
