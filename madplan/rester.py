import json
from pathlib import Path
from collections import defaultdict
from madplan.indkoeb import (
    hent_opskrifter,
    samlet_behov
)
from madplan.ugeoptimering import optimer_uge

ROD = Path(__file__).resolve().parent


def beregn_rester(opskrifter, indkoeb):
    register = json.loads(
        (ROD / "ingredienser.json").read_text()
    )

    behov = samlet_behov(opskrifter)
    indkoebt = defaultdict(int)

    for varer in indkoeb["indkoebsliste"].values():
        for vare in varer:
            indkoebt[vare["produkt"]] += (
                vare["antal"] * vare["gram_pr_pakke"]
            )

    for produkt, gram in indkoeb.get("anvendt_lager", {}).items():
        indkoebt[produkt] += gram

    rester = []

    for produkt, gram in sorted(indkoebt.items()):
        overskud = gram - behov.get(produkt, 0)

        if overskud <= 0:
            continue

        info = register[produkt]

        if info["kan_overfoeres_til_naeste_uge"]:
            handling = "Gem som toervare"
        elif info["fryseegnet"]:
            handling = "Genbrug eller frys rettidigt"
        else:
            handling = "Kontroller holdbarhed og genbrug"

        rester.append({
            "produkt": produkt,
            "overskud_gram": overskud,
            "handling": handling,
            "automatisk_overfoersel": False
        })

    return rester


if __name__ == "__main__":
    priser = json.loads(
        (ROD.parent / "tests/varierede_testpriser.json").read_text()
    )

    resultat = optimer_uge(
        hent_opskrifter(), priser, 7, 3
    )

    rester = beregn_rester(
        resultat["retter"],
        resultat["indkoeb"]
    )

    print("OVERSKYDENDE INGREDIENSER")
    print()

    for vare in rester:
        print(
            vare["produkt"],
            "|", vare["overskud_gram"], "g",
            "|", vare["handling"]
        )

    samlet = sum(
        v["overskud_gram"] for v in rester
    )

    assert samlet == resultat["indkoeb"]["overskud_gram"]

    print()
    print("Samlet overskud:", samlet, "g")
    print("Antal forskellige rester:", len(rester))
    print("SUCCESS: Restberegning fungerer")
