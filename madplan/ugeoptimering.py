import json
from itertools import combinations
from pathlib import Path
from madplan.indkoeb import hent_opskrifter
from madplan.prisoptimering import hent_testpriser
from madplan.butiksoptimering import optimer_butikker

ROD = Path(__file__).resolve().parent


def optimer_uge(opskrifter, priser, dage, maks_butikker, lager=None):
    bedste = None
    bedste_noegle = None
    analyserede = 0

    for retter in combinations(opskrifter, dage):
        analyserede += 1

        try:
            indkoeb = optimer_butikker(
                retter, priser, maks_butikker, lager=lager
            )
        except ValueError as fejl:
            if str(fejl) == "Ingen komplet indkoebskurv fundet":
                continue
            raise

        noegle = (
            indkoeb["samlet_pris_oere"],
            indkoeb["antal_butikker"],
            indkoeb["overskud_gram"]
        )

        if bedste is None or noegle < bedste_noegle:
            bedste_noegle = noegle
            bedste = {
                "retter": list(retter),
                "indkoeb": indkoeb
            }

    if bedste is None:
        raise ValueError("Ingen komplet madplan fundet")

    bedste["analyserede_madplaner"] = analyserede
    return bedste


if __name__ == "__main__":
    opskrifter = hent_opskrifter()
    priser = hent_testpriser()

    indstillinger = json.loads(
        (ROD / "indstillinger.json").read_text()
    )

    dage = indstillinger["madplan"]["antal_dage"]

    reference = None
    for maks in [1, 2, 3]:
        resultat = optimer_uge(
            opskrifter, priser, dage, maks
        )

        indkoeb = resultat["indkoeb"]
        pris = indkoeb["samlet_pris_oere"]

        if reference is None:
            reference = pris

        print()
        print("OPTIMERET UGE - MAKS", maks, "BUTIKKER")

        for dag, ret in enumerate(resultat["retter"], 1):
            print(dag, ret["navn"])

        print("Analyserede madplaner:",
              resultat["analyserede_madplaner"])
        print("Ugepris:", pris / 100, "kr.")
        print("Besparelse:", (reference - pris) / 100, "kr.")
        print("Butikker:",
              ", ".join(indkoeb["indkoebsliste"]))
        print("Overskud:", indkoeb["overskud_gram"], "g")

        assert len(resultat["retter"]) == dage
        assert indkoeb["antal_butikker"] <= maks
        assert pris <= reference

    print()
    print("SUCCESS: Samlet ugeoptimering fungerer")
