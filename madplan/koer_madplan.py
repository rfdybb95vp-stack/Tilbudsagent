import json
from pathlib import Path
from datetime import datetime
from madplan.personlig import personlig_madplan
from madplan.indkoeb import hent_opskrifter
from madplan.lager import hent_lager
from madplan.rester import beregn_rester

ROD = Path(__file__).resolve().parent.parent


def main():
    indstillinger = json.loads(
        (ROD / "madplan/indstillinger.json").read_text()
    )

    krav = indstillinger["madplan"]

    priser = json.loads(
        (ROD / "tests/varierede_testpriser.json").read_text()
    )

    opskrifter = hent_opskrifter()
    lager = hent_lager()

    resultat = personlig_madplan(
        opskrifter, priser, krav, lager=lager
    )

    indkoeb = resultat["indkoeb"]

    resultat["rester"] = beregn_rester(
        resultat["retter"], indkoeb
    )

    resultat["genereret"] = datetime.now().isoformat()
    resultat["datakilde"] = "SYNTESTISKE TESTPRISER"
    resultat["produktion"] = False

    mappe = ROD / "data/madplan"
    mappe.mkdir(parents=True, exist_ok=True)

    (mappe / "seneste_testmadplan.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    dage = [
        "Mandag", "Tirsdag", "Onsdag",
        "Torsdag", "Fredag", "Loerdag", "Soendag"
    ]

    linjer = [
        "UGENS MADPLAN - TEST",
        "Baseret paa fiktive priser",
        ""
    ]

    for dag, ret in zip(dage, resultat["retter"]):
        linjer.append(
            f"{dag}: {ret['navn']} ({ret['tid_min']} min.)"
        )

    linjer.extend([
        "",
        f"Samlet pris: {indkoeb['samlet_pris_oere']/100:.2f} kr.",
        f"Antal butikker: {indkoeb['antal_butikker']}",
        "",
        "INDKOEBSLISTE"
    ])

    for butik, varer in sorted(
        indkoeb["indkoebsliste"].items()
    ):
        linjer.append("")
        linjer.append(butik.upper())

        for vare in varer:
            linjer.append(
                f"- {vare['produkt']}: "
                f"{vare['antal']} x "
                f"{vare['gram_pr_pakke']} g "
                f"({vare['samlet_pris_oere']/100:.2f} kr.)"
            )

    linjer.extend(["", "OVERSKYDENDE INGREDIENSER"])

    for vare in resultat["rester"]:
        linjer.append(
            f"- {vare['produkt']}: "
            f"{vare['overskud_gram']} g"
            f" | {vare['handling']}"
        )

    linjer.extend(["", "GENNEMSNITLIG ERNAERING PR. PORTION"])

    for navn, vaerdi in resultat["ernaering"].items():
        linjer.append(f"{navn}: {vaerdi}")

    tekst = "\n".join(linjer)

    (mappe / "seneste_testmadplan.txt").write_text(
        tekst, encoding="utf-8"
    )

    print(tekst)
    print()
    print("SUCCESS: Madplan genereret og gemt automatisk")


if __name__ == "__main__":
    main()
