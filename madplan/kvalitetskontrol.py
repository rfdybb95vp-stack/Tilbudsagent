import json
from pathlib import Path

ROD = Path(__file__).resolve().parent


def kontroller_opskrifter(opskrifter, register):
    rapport = {
        "antal_opskrifter": len(opskrifter),
        "teknisk_godkendte": 0,
        "komplette": 0,
        "fejl": [],
        "mangler": [],
        "ingredienser": [],
        "opskriftsfamilier": []
    }

    ids = set()
    navne = set()
    ingredienser = set()
    familier = set()

    for ret in opskrifter:
        fejl = []
        mangler = []

        navn = ret.get("navn", "Ukendt")
        identitet = ret.get("id")

        if identitet is None or identitet in ids:
            fejl.append("Manglende eller dubleret ID")

        ids.add(identitet)

        navn_noegle = navn.strip().lower()

        if not navn_noegle or navn_noegle in navne:
            fejl.append("Manglende eller dubleret navn")

        navne.add(navn_noegle)

        if ret.get("portioner") != 4:
            fejl.append("Forkert antal portioner")

        if ret.get("tid_min", 0) <= 0:
            fejl.append("Ugyldig tilberedningstid")

        familie = ret.get("opskriftsfamilie")

        if not familie:
            fejl.append("Mangler opskriftsfamilie")
        else:
            familier.add(familie)

        if not ret.get("ingredienser"):
            fejl.append("Mangler ingredienser")

        for vare in ret.get("ingredienser", []):
            produkt = vare.get("produkt")

            if not produkt:
                fejl.append("Mangler produktnavn")
                continue

            ingredienser.add(produkt)

            if vare.get("maengde", 0) <= 0:
                fejl.append("Ugyldig maengde: " + produkt)

            if vare.get("enhed") != "g":
                fejl.append("Ugyldig enhed: " + produkt)

            info = register.get(produkt)

            if info is None:
                fejl.append("Ukendt ingrediens: " + produkt)
                continue

            if "kostkategorier" not in info:
                fejl.append("Mangler kostkategori: " + produkt)

            if "ernaering_pr_100g" not in info:
                fejl.append("Mangler ernaering: " + produkt)

            if "opbevaringskategori" not in info:
                mangler.append("Mangler opbevaring: " + produkt)

        if not ret.get("fremgangsmaade"):
            mangler.append("Mangler fremgangsmaade")

        if not ret.get("hovedkategori"):
            mangler.append("Mangler hovedkategori")

        if not ret.get("opbevaring"):
            mangler.append("Mangler opbevaringsvejledning")

        if not fejl:
            rapport["teknisk_godkendte"] += 1

        if not fejl and not mangler:
            rapport["komplette"] += 1

        if fejl:
            rapport["fejl"].append({
                "opskrift": navn,
                "fejl": fejl
            })

        if mangler:
            rapport["mangler"].append({
                "opskrift": navn,
                "mangler": mangler
            })

    rapport["ingredienser"] = sorted(ingredienser)
    rapport["opskriftsfamilier"] = sorted(familier)

    return rapport


def main():
    opskrifter = json.loads(
        (ROD / "opskrifter.json").read_text()
    )

    register = json.loads(
        (ROD / "ingredienser.json").read_text()
    )

    rapport = kontroller_opskrifter(
        opskrifter, register
    )

    print("OPSKRIFTSDATABASE - KVALITETSKONTROL")
    print()
    print("Antal opskrifter:", rapport["antal_opskrifter"])
    print("Teknisk godkendte:", rapport["teknisk_godkendte"])
    print("Komplette:", rapport["komplette"])
    print("Unikke ingredienser:", len(rapport["ingredienser"]))
    print("Opskriftsfamilier:", len(rapport["opskriftsfamilier"]))
    print("Tekniske fejl:", len(rapport["fejl"]))
    print()

    for ret in rapport["mangler"]:
        print(ret["opskrift"])
        for mangel in ret["mangler"]:
            print(" -", mangel)

    assert not rapport["fejl"], rapport["fejl"]

    print()
    print("SUCCESS: Kvalitetskontrol etableret")


if __name__ == "__main__":
    main()
