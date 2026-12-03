import json
from pathlib import Path
from collections import defaultdict

ROD = Path(__file__).resolve().parent.parent


def hent_testpriser():
    return json.loads(
        (ROD / "tests/testpriser.json").read_text()
    )


def billigste_pakker(behov, alternativer):
    if behov <= 0:
        return {
            "pris_oere": 0,
            "indkoebt_gram": 0,
            "overskud_gram": 0,
            "pakker": []
        }

    if not alternativer:
        raise ValueError("Ingen prisalternativer")

    if any(
        v["pakningsmaengde"] <= 0 or
        v["pris_oere"] <= 0 or
        v["enhed"] != "g"
        for v in alternativer
    ):
        raise ValueError("Ugyldige pakningsdata")

    maks = behov + max(
        v["pakningsmaengde"] for v in alternativer
    ) - 1

    dp = {0: (0, [])}

    for gram in range(maks + 1):
        if gram not in dp:
            continue

        pris, pakker = dp[gram]

        for indeks, vare in enumerate(alternativer):
            ny_gram = gram + vare["pakningsmaengde"]
            ny_pris = pris + vare["pris_oere"]

            if ny_gram > maks:
                continue

            if ny_gram not in dp or ny_pris < dp[ny_gram][0]:
                dp[ny_gram] = (
                    ny_pris,
                    pakker + [indeks]
                )

    mulige = [
        (pris, gram, pakker)
        for gram, (pris, pakker) in dp.items()
        if gram >= behov
    ]

    pris, gram, pakker = min(
        mulige,
        key=lambda x: (x[0], x[1], len(x[2]))
    )

    antal = defaultdict(int)

    for indeks in pakker:
        antal[indeks] += 1

    indkoeb = [
        dict(alternativer[i], antal=n)
        for i, n in antal.items()
    ]

    return {
        "pris_oere": pris,
        "indkoebt_gram": gram,
        "overskud_gram": gram - behov,
        "pakker": indkoeb
    }


if __name__ == "__main__":
    priser = hent_testpriser()

    alternativer = [
        v for v in priser
        if v["produkt"] == "kyllingebryst"
    ]

    resultat = billigste_pakker(900, alternativer)

    assert resultat["pris_oere"] == 6080
    assert resultat["indkoebt_gram"] == 900
    assert resultat["overskud_gram"] == 0

    print(json.dumps(resultat, indent=2))
    print("SUCCESS: Pakkeoptimering fungerer")
