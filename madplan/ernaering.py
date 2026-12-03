import json
from pathlib import Path
from madplan.indkoeb import hent_opskrifter

ROD = Path(__file__).resolve().parent

PARAMETRE = [
    "kcal",
    "protein_g",
    "kulhydrat_g",
    "fedt_g",
    "kostfibre_g"
]


def beregn_ernaering(ret, register):
    samlet = {p: 0.0 for p in PARAMETRE}

    for vare in ret["ingredienser"]:
        produkt = vare["produkt"]

        if vare["enhed"] != "g":
            raise ValueError("Ukendt enhed: " + produkt)

        info = register.get(produkt, {})
        data = info.get("ernaering_pr_100g")

        if data is None:
            raise ValueError(
                "Mangler ernaeringsdata: " + produkt
            )

        faktor = vare["maengde"] / 100

        for parameter in PARAMETRE:
            samlet[parameter] += data[parameter] * faktor

    portioner = ret["portioner"]

    if portioner <= 0:
        raise ValueError("Ugyldigt antal portioner")

    return {
        p: round(v / portioner, 2)
        for p, v in samlet.items()
    }


def beregn_ugeernaering(opskrifter, register):
    if not opskrifter:
        raise ValueError("Ingen opskrifter")

    retter = [
        beregn_ernaering(ret, register)
        for ret in opskrifter
    ]

    return {
        p: round(
            sum(ret[p] for ret in retter) / len(retter),
            2
        )
        for p in PARAMETRE
    }



def filtrer_ernaering(opskrifter, register, krav):
    godkendte = []
    afviste = []

    for ret in opskrifter:
        data = beregn_ernaering(ret, register)
        konflikter = []

        for parameter, graenser in krav.items():
            vaerdi = data[parameter]
            minimum = graenser.get("min")
            maksimum = graenser.get("maks")

            if minimum is not None and vaerdi < minimum:
                konflikter.append(parameter + ": under minimum")

            if maksimum is not None and vaerdi > maksimum:
                konflikter.append(parameter + ": over maksimum")

        if konflikter:
            afviste.append({
                "navn": ret["navn"],
                "aarsager": konflikter
            })
        else:
            godkendte.append(ret)

    return godkendte, afviste


if __name__ == "__main__":
    register = json.loads(
        (ROD / "ingredienser.json").read_text()
    )

    opskrifter = hent_opskrifter()

    for ret in opskrifter:
        data = beregn_ernaering(ret, register)

        assert data["kcal"] > 0
        assert data["protein_g"] > 0

        print()
        print(ret["navn"].upper())
        print("Energi:", data["kcal"], "kcal")
        print("Protein:", data["protein_g"], "g")
        print("Kulhydrat:", data["kulhydrat_g"], "g")
        print("Fedt:", data["fedt_g"], "g")
        print("Kostfibre:", data["kostfibre_g"], "g")

    gennemsnit = beregn_ugeernaering(
        opskrifter[:7], register
    )

    print()
    print("GENNEMSNIT PR. AFTENSMAALTID")

    for parameter, vaerdi in gennemsnit.items():
        print(parameter, ":", vaerdi)

    print()
    print("SUCCESS: Ernaeringsberegning fungerer")
