import json
from collections import defaultdict
from madplan.lager import fratraek_lager
from pathlib import Path
from madplan.prisoptimering import (
    billigste_pakker,
    hent_testpriser
)

ROD = Path(__file__).resolve().parent


def hent_opskrifter():
    return json.loads(
        (ROD / "opskrifter.json").read_text()
    )


def samlet_behov(opskrifter):
    behov = defaultdict(int)

    for ret in opskrifter:
        for vare in ret["ingredienser"]:
            if vare["enhed"] != "g":
                raise ValueError("Ukendt enhed")

            behov[vare["produkt"]] += vare["maengde"]

    return dict(behov)


def optimer_indkoeb(opskrifter, priser, butikker=None, lager=None):
    behov = samlet_behov(opskrifter)
    behov, anvendt_lager = fratraek_lager(behov, lager or {})

    samlet_pris = 0
    samlet_overskud = 0
    indkoebsliste = defaultdict(list)

    for produkt, gram in sorted(behov.items()):
        alternativer = [
            v for v in priser
            if v["produkt"] == produkt
            and (
                butikker is None
                or v["butik"] in butikker
            )
        ]

        if not alternativer:
            raise ValueError(
                "Mangler pris paa: " + produkt
            )

        resultat = billigste_pakker(
            gram, alternativer
        )

        samlet_pris += resultat["pris_oere"]
        samlet_overskud += resultat["overskud_gram"]

        for pakke in resultat["pakker"]:
            indkoebsliste[pakke["butik"]].append({
                "produkt": produkt,
                "antal": pakke["antal"],
                "gram_pr_pakke": pakke["pakningsmaengde"],
                "pris_pr_pakke_oere": pakke["pris_oere"],
                "samlet_pris_oere": (
                    pakke["antal"] * pakke["pris_oere"]
                )
            })

    return {
        "anvendt_lager": anvendt_lager,
        "samlet_pris_oere": samlet_pris,
        "overskud_gram": samlet_overskud,
        "antal_butikker": len(indkoebsliste),
        "indkoebsliste": dict(indkoebsliste)
    }


if __name__ == "__main__":
    opskrifter = hent_opskrifter()[:7]
    priser = hent_testpriser()

    resultat = optimer_indkoeb(opskrifter, priser)

    print("MADPLAN - 7 DAGE")

    for dag, ret in enumerate(opskrifter, 1):
        print(dag, ret["navn"])

    for butik, varer in resultat["indkoebsliste"].items():
        print()
        print("BUTIK:", butik.upper())

        for vare in varer:
            print(
                vare["produkt"],
                "|", vare["antal"], "pakker",
                "|", vare["gram_pr_pakke"], "g pr. pakke",
                "|", vare["samlet_pris_oere"] / 100, "kr."
            )

    kontrolpris = sum(
        vare["samlet_pris_oere"]
        for varer in resultat["indkoebsliste"].values()
        for vare in varer
    )

    assert kontrolpris == resultat["samlet_pris_oere"]

    print()
    print("Samlet pris:", resultat["samlet_pris_oere"] / 100, "kr.")
    print("Pris pr. dag:", round(resultat["samlet_pris_oere"] / 700, 2), "kr.")
    print("Overskydende ingredienser:", resultat["overskud_gram"], "g")
    print("Antal butikker:", resultat["antal_butikker"])
    print("SUCCESS: Samlet indkoebsoptimering fungerer")
