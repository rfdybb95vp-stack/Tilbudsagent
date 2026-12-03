import json
from madplan.ernaering import (
    filtrer_ernaering, beregn_ugeernaering
)
from madplan.kostfilter import filtrer_opskrifter
from pathlib import Path
from madplan.indkoeb import hent_opskrifter
from madplan.milp_integration import optimer_uge_milp

ROD = Path(__file__).resolve().parent


def personlig_madplan(opskrifter, priser, krav, lager=None):
    afviste = []
    if krav.get("kostfilter_aktivt", True):
        register = json.loads(
            (ROD / "ingredienser.json").read_text()
        )
        opskrifter, afviste = filtrer_opskrifter(
            opskrifter, krav, register
        )

    register = json.loads(
        (ROD / "ingredienser.json").read_text()
    )
    opskrifter, afvist_ernaering = filtrer_ernaering(
        opskrifter, register, krav.get("ernaering", {})
    )
    dage = krav["antal_dage"]
    budget = krav.get("budget_kr")
    maks_tid = krav.get("maks_tilberedningstid_min")
    maks_butikker = krav.get("maks_butikker")

    if maks_butikker is None:
        maks_butikker = len({
            v["butik"] for v in priser
        })

    if maks_butikker < 1:
        raise ValueError("Mindst en butik skal tillades")

    if maks_tid is not None:
        opskrifter = [
            ret for ret in opskrifter
            if ret["tid_min"] <= maks_tid
        ]

    if len(opskrifter) < dage:
        raise ValueError(
            "For faa opskrifter opfylder tidskravet"
        )

    resultat = optimer_uge_milp(
        opskrifter, priser, dage,
        maks_butikker, lager=lager,
        butiksomkostning_oere=krav.get("butiksomkostning_oere", 0),
        kategorikrav=krav.get("kategorikrav", {}),
        tidligere_ids=krav.get("tidligere_ids"),
        maks_gentagelser=krav.get("maks_gentagelser")
    )

    pris = resultat["indkoeb"]["samlet_pris_oere"]

    resultat["afviste_opskrifter"] = afviste
    resultat["afvist_ernaering"] = afvist_ernaering
    resultat["ernaering"] = beregn_ugeernaering(
        resultat["retter"], register
    )
    resultat["budget_kr"] = budget
    resultat["budget_overholdt"] = (
        None if budget is None
        else pris <= round(budget * 100)
    )

    resultat["budgetoverskridelse_kr"] = (
        0 if budget is None
        else max(0, pris - round(budget * 100)) / 100
    )

    return resultat


if __name__ == "__main__":
    priser = json.loads(
        (ROD.parent / "tests/varierede_testpriser.json").read_text()
    )

    opskrifter = hent_opskrifter()

    indstillinger = json.loads(
        (ROD / "indstillinger.json").read_text()
    )

    for budget in [250, 350, 450]:
        krav = dict(indstillinger["madplan"])
        krav["budget_kr"] = budget
        krav["maks_butikker"] = 2
        krav["maks_tilberedningstid_min"] = 35

        resultat = personlig_madplan(
            opskrifter, priser, krav
        )

        assert len(resultat["retter"]) == 7
        assert resultat["indkoeb"]["antal_butikker"] <= 2
        assert all(
            ret["tid_min"] <= 35
            for ret in resultat["retter"]
        )

        assert resultat["budget_overholdt"] == (
            budget >= 350
        )

        print()
        print("BUDGET:", budget, "kr.")
        print("Billigste madplan:",
              resultat["indkoeb"]["samlet_pris_oere"] / 100,
              "kr.")
        print("Budget overholdt:",
              resultat["budget_overholdt"])
        print("Budgetoverskridelse:",
              resultat["budgetoverskridelse_kr"], "kr.")

    print()
    print("SUCCESS: Personlige madplanskrav fungerer")
