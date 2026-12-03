import json
from itertools import combinations
from pathlib import Path
from madplan.indkoeb import (
    hent_opskrifter,
    optimer_indkoeb
)
from madplan.prisoptimering import hent_testpriser

ROD = Path(__file__).resolve().parent


def generer_madplan(opskrifter, priser, antal_dage=7):
    if len(opskrifter) < antal_dage:
        raise ValueError("For faa opskrifter")

    bedste = None
    bedste_noegle = None
    analyserede = 0

    for kombination in combinations(
        opskrifter, antal_dage
    ):
        resultat = optimer_indkoeb(
            kombination, priser
        )

        analyserede += 1

        noegle = (
            resultat["samlet_pris_oere"],
            resultat["overskud_gram"],
            resultat["antal_butikker"]
        )

        if bedste is None or noegle < bedste_noegle:
            bedste_noegle = noegle
            bedste = {
                "retter": list(kombination),
                "indkoeb": resultat
            }

    bedste["analyserede_madplaner"] = analyserede

    return bedste


if __name__ == "__main__":
    opskrifter = hent_opskrifter()
    priser = hent_testpriser()

    indstillinger = json.loads(
        (ROD / "indstillinger.json").read_text()
    )

    dage = indstillinger["madplan"]["antal_dage"]

    reference = optimer_indkoeb(
        opskrifter[:dage], priser
    )

    bedste = generer_madplan(
        opskrifter, priser, dage
    )

    indkoeb = bedste["indkoeb"]
    pris = indkoeb["samlet_pris_oere"]
    besparelse = reference["samlet_pris_oere"] - pris

    assert len(bedste["retter"]) == dage
    assert besparelse >= 0

    print("OPTIMERET MADPLAN")
    print()

    for dag, ret in enumerate(bedste["retter"], 1):
        print(dag, ret["navn"])

    print()
    print("Analyserede madplaner:",
          bedste["analyserede_madplaner"])
    print("Samlet pris:", pris / 100, "kr.")
    print("Besparelse:", besparelse / 100, "kr.")
    print("Pris pr. dag:", round(pris / 100 / dage, 2), "kr.")
    print("Overskud:", indkoeb["overskud_gram"], "g")
    print("Antal butikker:", indkoeb["antal_butikker"])
    print("SUCCESS: Automatisk madplansoptimering fungerer")
