from datetime import date
from madplan.historik import (
    HISTORIKFIL,
    hent_historik,
    gem_madplan
)
from madplan.variation import madplan_med_historik


def generer_ugeplan(
    opskrifter,
    priser,
    krav,
    lager=None,
    uge=None,
    historiksti=HISTORIKFIL,
    gem=False
):
    if uge is None:
        aar, nr, _ = date.today().isocalendar()
        uge = f"{aar}-W{nr:02d}"

    historik = hent_historik(historiksti)

    indstillinger = krav.get("variation", {})

    resultat = madplan_med_historik(
        opskrifter,
        priser,
        krav,
        historik,
        strategi=indstillinger.get(
            "strategi", "billigst"
        ),
        antal_uger=indstillinger.get(
            "historik_uger", 2
        ),
        maks_merpris_oere=indstillinger.get(
            "maks_merpris_oere", 0
        ),
        lager=lager,
        foer_uge=uge
    )

    resultat["uge"] = uge
    resultat["historik_gemt"] = False

    if gem:
        gem_madplan(
            resultat["retter"],
            uge,
            historiksti
        )
        resultat["historik_gemt"] = True

    return resultat
