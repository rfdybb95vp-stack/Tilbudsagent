import json
from pathlib import Path
from datetime import datetime, date
from zoneinfo import ZoneInfo
from collections import Counter, defaultdict

from madplan.indkoeb import hent_opskrifter
from madplan.ugeplan import generer_ugeplan
from madplan.rester import beregn_rester

MAPPE = Path("data/madplan")

def gem(navn, data):
    MAPPE.mkdir(parents=True, exist_ok=True)
    sti = MAPPE / navn
    tmp = sti.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        data, ensure_ascii=False, indent=2
    ))
    tmp.replace(sti)

def filtrer_priser(priser, idag):
    gyldige = []
    afvist = Counter()
    for vare in priser:
        if (
            vare.get("syntetisk") is not False
            or vare.get("datakilde") != "Prej"
        ):
            afvist["ikke_faktisk_pris"] += 1
            continue

        try:
            prisdato = date.fromisoformat(
                vare["pris_dato"]
            )
            if prisdato != idag:
                afvist["ikke_dagens_pris"] += 1
                continue

            if (
                vare.get("er_tilbud")
                or vare.get("maengdetilbud")
                or vare.get("tilbud_starter")
                or vare.get("tilbud_slutter")
            ):
                if not (
                    date.fromisoformat(vare["tilbud_starter"])
                    <= idag
                    <= date.fromisoformat(vare["tilbud_slutter"])
                ):
                    afvist["ugyldigt_tilbud"] += 1
                    continue

            if (
                type(vare["pris_oere"]) is not int
                or vare["pris_oere"] <= 0
                or vare["pakningsmaengde"] <= 0
                or vare["enhed"] != "g"
                or not vare["varenavn"]
            ):
                afvist["ugyldig_vare"] += 1
                continue

        except (KeyError, ValueError, TypeError):
            afvist["manglende_dokumentation"] += 1
            continue

        gyldige.append(vare)

    # Undgaa samme produkt-ID som flere ingredienser.
    relationer = defaultdict(set)
    for vare in gyldige:
        relationer[vare["produkt_id"]].add(vare["produkt"])

    resultat = []
    set_noegler = set()

    for vare in gyldige:
        if len(relationer[vare["produkt_id"]]) > 1:
            afvist["tvetydigt_produktmatch"] += 1
            continue

        noegle = (
            vare["produkt_id"],
            vare["butik"],
            vare["produkt"],
            vare["pakningsmaengde"],
            vare["pris_oere"],
            vare["pakker_pr_koeb"]
        )

        if noegle not in set_noegler:
            resultat.append(vare)
            set_noegler.add(noegle)

    return resultat, dict(afvist)

def daekning(opskrifter, priser):
    tilgaengelige = {v["produkt"] for v in priser}
    komplette = []
    mangler = Counter()

    for ret in opskrifter:
        krav = {
            v["produkt"] for v in ret["ingredienser"]
        }
        ukendte = krav - tilgaengelige

        if ukendte:
            mangler.update(ukendte)
        else:
            komplette.append(ret)

    return komplette, mangler

def main():
    nu = datetime.now(ZoneInfo("Europe/Copenhagen"))
    idag = nu.date()

    MAPPE.mkdir(parents=True, exist_ok=True)

    for navn in [
        "seneste_faktiske_madplan.json",
        "seneste_faktiske_madplan.txt"
    ]:
        (MAPPE / navn).unlink(missing_ok=True)

    indstillinger = json.loads(
        Path("madplan/indstillinger.json").read_text()
    )
    krav = dict(indstillinger["madplan"])

    if krav.get("allergier"):
        raise ValueError(
            "Allergenvalidering er endnu ikke implementeret"
        )

    opskrifter = hent_opskrifter()

    priser = json.loads(
        (MAPPE / "faktiske_testpriser.json").read_text()
    )

    priser, afvist = filtrer_priser(priser, idag)

    butikker = {
        "bilkatogo" if b == "bilka" else b
        for b in indstillinger["butikker"]
    }

    priser = [
        v for v in priser if v["butik"] in butikker
    ]

    komplette, mangler = daekning(opskrifter, priser)

    familier = {
        r["opskriftsfamilie"] for r in komplette
    }

    status = {
        "dato": idag.isoformat(),
        "opskrifter_i_alt": len(opskrifter),
        "opskrifter_med_priser": len(komplette),
        "komplette_opskriftsfamilier": len(familier),
        "ingredienser_med_priser": len({
            v["produkt"] for v in priser
        }),
        "prisalternativer": len(priser),
        "manglende_ingredienser": dict(
            mangler.most_common()
        ),
        "afviste_priser": afvist,
        "produktion": False,
        "status": "afventer_prisdaekning"
    }

    gem("madplanstatus.json", status)

    print(json.dumps(
        status, ensure_ascii=False, indent=2
    ))

    if len(familier) < krav["antal_dage"]:
        print("AFVENTER: Ikke nok komplette opskrifter")
        return

    # Ingen antagelser om varer i hjemmet.
    lager = {}

    try:
        resultat = generer_ugeplan(
            komplette, priser, krav,
            lager=lager, gem=False
        )
    except RuntimeError as fejl:
        status["status"] = "optimering_ikke_gennemfoert"
        status["fejl"] = str(fejl)
        gem("madplanstatus.json", status)
        print(status)
        return

    indkoeb = resultat["indkoeb"]

    resultat["rester"] = beregn_rester(
        resultat["retter"], indkoeb
    )

    resultat["genereret"] = nu.isoformat()
    resultat["indkoebsdato"] = idag.isoformat()
    resultat["datakilde"] = "Prej"
    resultat["produktion"] = False
    resultat["datakvalitet"] = (
        "Faktiske priser, foreloebige produktmatch, "
        "vaegtestimater og ernaeringsdata"
    )

    assert len(resultat["retter"]) == krav["antal_dage"]
    assert resultat["optimal"] is True

    varer = [
        v
        for liste in indkoeb["indkoebsliste"].values()
        for v in liste
    ]

    assert all(v["syntetisk"] is False for v in varer)
    assert sum(
        v["samlet_pris_oere"] for v in varer
    ) == indkoeb["samlet_pris_oere"]

    linjer = [
        "MADPLAN MED FAKTISKE PRISER - BETA",
        "Indkoebsdato: " + idag.isoformat(),
        "Priser fra Prej. Produktmatch og vaegte er foreloebige.",
        "Alle ingredienser medregnes som nye indkoeb.",
        ""
    ]

    for nr, ret in enumerate(resultat["retter"], 1):
        linjer.append(
            f"Dag {nr}: {ret['navn']} "
            f"({ret['tid_min']} min.)"
        )

    linjer.extend([
        "",
        f"Samlet pris: {indkoeb['samlet_pris_oere']/100:.2f} kr.",
        f"Butikker: {indkoeb['antal_butikker']}",
        f"Beregnede rester: {indkoeb['overskud_gram']} g",
        "",
        "INDKOEBSLISTE"
    ])

    for butik, liste in sorted(
        indkoeb["indkoebsliste"].items()
    ):
        linjer.append("\n" + butik.upper())

        for v in liste:
            pakker = v["antal"] * v["pakker_pr_koeb"]

            linjer.append(
                f"- {v['varenavn']}: {pakker} pakker "
                f"a {v['oprindelig_maengde']} "
                f"{v['oprindelig_enhed']} "
                f"= {v['samlet_pris_oere']/100:.2f} kr."
            )

            if v.get("maengdetilbud"):
                linjer.append(
                    f"  Maengdetilbud: {v['pakker_pr_koeb']} "
                    f"pakker for {v['pris_oere']/100:.2f} kr."
                )

            if v.get("tilbud_slutter"):
                linjer.append(
                    "  Tilbud slutter: " + v["tilbud_slutter"]
                )

    linjer.append("\nOPSKRIFTER")

    for ret in resultat["retter"]:
        linjer.append("\n" + ret["navn"])
        for v in ret["ingredienser"]:
            linjer.append(
                f"- {v['produkt']}: {v['maengde']} g"
            )
        for nr, trin in enumerate(
            ret.get("fremgangsmaade", []), 1
        ):
            linjer.append(f"{nr}. {trin}")

    linjer.append("\nBEREGNEDE RESTER")

    for v in resultat["rester"]:
        linjer.append(
            f"- {v['produkt']}: {v['overskud_gram']} g"
            f" | {v['handling']}"
        )

    linjer.append("\nESTIMERET ERNAERING PR. PORTION")

    for navn, vaerdi in resultat["ernaering"].items():
        linjer.append(f"{navn}: {vaerdi}")

    gem("seneste_faktiske_madplan.json", resultat)

    (MAPPE / "seneste_faktiske_madplan.txt").write_text(
        "\n".join(linjer)
    )

    status["status"] = "madplan_genereret_beta"
    status["samlet_pris_oere"] = indkoeb["samlet_pris_oere"]
    gem("madplanstatus.json", status)

    print("\n".join(linjer))
    print("SUCCESS: Faktisk madplan genereret")

if __name__ == "__main__":
    main()
