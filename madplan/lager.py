import json
from pathlib import Path
from collections import defaultdict

LAGERFIL = Path("data/madplan_lager.json")


def hent_lager(sti=LAGERFIL):
    if not sti.exists():
        return {}

    return json.loads(sti.read_text())


def gem_lager(lager, sti=LAGERFIL):
    sti.parent.mkdir(parents=True, exist_ok=True)
    midlertidig = sti.with_suffix(".tmp")

    midlertidig.write_text(
        json.dumps(lager, indent=2)
    )

    midlertidig.replace(sti)


def fratraek_lager(behov, lager):
    indkoebsbehov = {}
    anvendt_lager = {}

    for produkt, gram in behov.items():
        tilgaengelig = lager.get(produkt, 0)

        if gram < 0 or tilgaengelig < 0:
            raise ValueError("Negativ varemaengde")

        anvendt = min(gram, tilgaengelig)
        mangler = gram - anvendt

        if mangler > 0:
            indkoebsbehov[produkt] = mangler

        if anvendt > 0:
            anvendt_lager[produkt] = anvendt

    return indkoebsbehov, anvendt_lager


if __name__ == "__main__":
    testlager = {
        "ris": 450,
        "pasta": 300,
        "havregryn": 950,
        "roede_linser": 300
    }

    behov = {
        "ris": 850,
        "pasta": 700,
        "havregryn": 50,
        "roede_linser": 200,
        "kyllingebryst": 900
    }

    indkoeb, anvendt = fratraek_lager(
        behov, testlager
    )

    assert indkoeb["ris"] == 400
    assert indkoeb["pasta"] == 400
    assert "havregryn" not in indkoeb
    assert "roede_linser" not in indkoeb
    assert indkoeb["kyllingebryst"] == 900

    print("ANVENDT FRA EKSISTERENDE LAGER")

    for produkt, gram in anvendt.items():
        print(produkt, gram, "g")

    print()
    print("MANGLER AT BLIVE KOEBT")

    for produkt, gram in indkoeb.items():
        print(produkt, gram, "g")

    print()
    print("Sparet indkoebsbehov:",
          sum(anvendt.values()), "g")

    print("SUCCESS: Lagerberegning fungerer")
