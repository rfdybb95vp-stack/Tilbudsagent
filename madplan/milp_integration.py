
from collections import defaultdict
from madplan.milp_motor import optimer_milp
from madplan.indkoeb import samlet_behov
from madplan.lager import fratraek_lager


def optimer_uge_milp(opskrifter, priser, dage,
                     maks_butikker, lager=None,
                     butiksomkostning_oere=0, kategorikrav=None, tidligere_ids=None, maks_gentagelser=None):

    resultat = optimer_milp(
        opskrifter,
        priser,
        dage=dage,
        maks_butikker=maks_butikker,
        lager=lager,
        butiksomkostning_oere=butiksomkostning_oere,
        kategorikrav=kategorikrav,
        tidligere_ids=tidligere_ids,
        maks_gentagelser=maks_gentagelser
    )

    behov, anvendt_lager = fratraek_lager(
        samlet_behov(resultat["retter"]),
        lager or {}
    )

    indkoebsliste = defaultdict(list)
    indkoebt = defaultdict(int)

    for vare in resultat["indkoeb"]:
        produkt = vare["produkt"]
        antal = vare["antal"]
        gram = vare["pakningsmaengde"]

        indkoebt[produkt] += antal * gram

        indkoebsliste[vare["butik"]].append({
            **vare,
            "produkt": produkt,
            "antal": antal,
            "gram_pr_pakke": gram,
            "pris_pr_pakke_oere": vare["pris_oere"],
            "samlet_pris_oere": vare["samlet_pris_oere"]
        })

    overskud = sum(
        gram - behov.get(produkt, 0)
        for produkt, gram in indkoebt.items()
    )

    return {
        "retter": resultat["retter"],
        "optimal": resultat["optimal"],
        "optimeringsmotor": "MILP",
        "indkoeb": {
            "samlet_pris_oere": resultat["samlet_pris_oere"],
            "effektiv_pris_oere": resultat["effektiv_pris_oere"],
            "ekstraomkostning_oere": resultat["ekstraomkostning_oere"],
            "antal_butikker": resultat["antal_butikker"],
            "overskud_gram": overskud,
            "anvendt_lager": anvendt_lager,
            "indkoebsliste": dict(indkoebsliste)
        }
    }
