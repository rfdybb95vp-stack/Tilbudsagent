
from madplan.personlig import personlig_madplan
from madplan.historik import tidligere_retter


def madplan_med_historik(
    opskrifter,
    priser,
    krav,
    historik,
    strategi="billigst",
    antal_uger=2,
    maks_merpris_oere=3000,
    lager=None,
    foer_uge=None
):
    if strategi not in [
        "billigst", "balanceret", "maksimal_variation"
    ]:
        raise ValueError("Ukendt strategi")

    if maks_merpris_oere < 0:
        raise ValueError("Ugyldig merpris")

    if krav.get("butiksomkostning_oere", 0):
        raise ValueError(
            "Variation med butiksomkostning er endnu ikke understottet"
        )

    tidligere = tidligere_retter(
        historik, antal_uger, foer_uge
    )

    basis_krav = dict(krav)
    basis_krav.pop("tidligere_ids", None)
    basis_krav.pop("maks_gentagelser", None)

    basis = personlig_madplan(
        opskrifter, priser, basis_krav, lager=lager
    )

    basispris = basis["indkoeb"]["samlet_pris_oere"]

    def gentagelser(resultat):
        return sum(
            ret["id"] in tidligere
            for ret in resultat["retter"]
        )

    valgt = basis
    status = "billigste_madplan"

    if strategi != "billigst" and gentagelser(basis):
        start = gentagelser(basis) - 1

        graenser = (
            [0] if strategi == "maksimal_variation"
            else range(start, -1, -1)
        )

        for maksimum in graenser:
            nye_krav = {
                **basis_krav,
                "tidligere_ids": list(tidligere),
                "maks_gentagelser": maksimum
            }

            try:
                kandidat = personlig_madplan(
                    opskrifter, priser,
                    nye_krav, lager=lager
                )
            except RuntimeError as fejl:
                if "infeasible" not in str(fejl).lower():
                    raise
                break

            merpris = (
                kandidat["indkoeb"]["samlet_pris_oere"]
                - basispris
            )

            if (
                strategi == "balanceret"
                and merpris > maks_merpris_oere
            ):
                break

            valgt = kandidat
            status = "optimeret_variation"

    if strategi == "maksimal_variation":
        if gentagelser(valgt):
            raise ValueError(
                "Madplan uden gentagelser er ikke mulig"
            )
        status = "uden_gentagelser"

    valgt["variation"] = {
        "strategi": strategi,
        "status": status,
        "historik_uger": antal_uger,
        "tidligere_retter": len(tidligere),
        "gentagelser": gentagelser(valgt),
        "gentagelser_billigste": gentagelser(basis),
        "nye_retter": len(valgt["retter"]) - gentagelser(valgt),
        "billigste_pris_oere": basispris,
        "merpris_oere": (
            valgt["indkoeb"]["samlet_pris_oere"]
            - basispris
        )
    }

    return valgt
