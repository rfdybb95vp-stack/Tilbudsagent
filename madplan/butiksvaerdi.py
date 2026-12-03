import json
from pathlib import Path
from madplan.indkoeb import hent_opskrifter
from madplan.ugeoptimering import optimer_uge


def vaelg_indkoebsstrategi(
    opskrifter, priser, dage, omkostning_oere
):
    muligheder = []

    antal_butikker = len({
        vare["butik"] for vare in priser
    })

    for maks in range(1, antal_butikker + 1):
        resultat = optimer_uge(
            opskrifter, priser, dage, maks
        )

        indkoeb = resultat["indkoeb"]
        pris = indkoeb["samlet_pris_oere"]
        antal = indkoeb["antal_butikker"]

        ekstra = max(0, antal - 1) * omkostning_oere

        muligheder.append({
            "resultat": resultat,
            "varepris_oere": pris,
            "ekstraomkostning_oere": ekstra,
            "effektiv_pris_oere": pris + ekstra,
            "antal_butikker": antal
        })

    return min(
        muligheder,
        key=lambda v: (
            v["effektiv_pris_oere"],
            v["antal_butikker"]
        )
    )


if __name__ == "__main__":
    priser = json.loads(
        Path("tests/varierede_testpriser.json").read_text()
    )

    opskrifter = hent_opskrifter()

    for omkostning in [0, 20, 40, 60]:
        bedste = vaelg_indkoebsstrategi(
            opskrifter, priser, 7,
            omkostning * 100
        )

        print()
        print("OMKOSTNING PR. EKSTRA BUTIK:", omkostning, "kr.")
        print("Anbefalet antal butikker:", bedste["antal_butikker"])
        print("Varepris:", bedste["varepris_oere"] / 100, "kr.")
        print("Ekstraomkostning:", bedste["ekstraomkostning_oere"] / 100, "kr.")
        print("Effektiv pris:", bedste["effektiv_pris_oere"] / 100, "kr.")

        forventet = {0: 3, 20: 3, 40: 2, 60: 1}
        assert bedste["antal_butikker"] == forventet[omkostning]

    print()
    print("SUCCESS: Oekonomisk butiksvalg fungerer")
