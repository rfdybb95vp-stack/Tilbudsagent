from itertools import combinations
from madplan.indkoeb import (
    hent_opskrifter,
    optimer_indkoeb
)
from madplan.prisoptimering import hent_testpriser


def optimer_butikker(opskrifter, priser, maks_butikker, lager=None):
    butikker = sorted({
        vare["butik"] for vare in priser
    })

    bedste = None
    bedste_noegle = None

    for antal in range(
        1, min(maks_butikker, len(butikker)) + 1
    ):
        for kombination in combinations(butikker, antal):
            try:
                resultat = optimer_indkoeb(
                    opskrifter,
                    priser,
                    butikker=kombination,
                    lager=lager
                )
            except ValueError as fejl:
                if str(fejl).startswith("Mangler pris paa:"):
                    continue
                raise

            noegle = (
                resultat["samlet_pris_oere"],
                resultat["antal_butikker"],
                resultat["overskud_gram"]
            )

            if bedste is None or noegle < bedste_noegle:
                bedste = resultat
                bedste_noegle = noegle

    if bedste is None:
        raise ValueError("Ingen komplet indkoebskurv fundet")

    return bedste


if __name__ == "__main__":
    opskrifter = hent_opskrifter()[:7]
    priser = hent_testpriser()

    reference = None
    for maks in [1, 2, 3]:
        resultat = optimer_butikker(
            opskrifter, priser, maks
        )

        pris = resultat["samlet_pris_oere"]

        if reference is None:
            reference = pris

        print()
        print("MAKS BUTIKKER:", maks)
        print("Valgte butikker:",
              ", ".join(resultat["indkoebsliste"]))
        print("Samlet pris:", pris / 100, "kr.")
        print("Besparelse mod en butik:",
              (reference - pris) / 100, "kr.")
        print("Faktisk antal butikker:",
              resultat["antal_butikker"])

        assert resultat["antal_butikker"] <= maks
        assert pris <= reference

    print()
    print("SUCCESS: Butiksoptimering fungerer")
