import json
import math
from pathlib import Path
from datetime import datetime, date
from zoneinfo import ZoneInfo
from collections import Counter

BUTIKKER = {
    "rema1000", "netto", "lidl",
    "365discount", "meny", "fotex",
    "bilkatogo", "kvickly", "superbrugsen"
}

# Foreloebig spiselig vaegt pr. stk.
STYKVAEGT = {}

STYKVAEGT = {
    "aeble": 130,
    "aeg": 50,
    "agurk": 280,
    "aubergine": 220,
    "avocado": 100,
    "blomkaal": 400,
    "broccoli": 250,
    "citron": 70,
    "dild": 15,
    "foraarsloeg": 80
}

# Foreloebige densiteter: gram pr. ml.
DENSITET = {
    "floede": 1.0,
    "balsamico": 1.0,
    "maelk": 1.03,
    "kokosmaelk": 1.0,
    "rapsolie": 0.92,
    "sojasauce": 1.1
}

# Foreloebige udbyttefaktorer ved vaegtangivelse.
UDBYTTE = {
    "aeble": 0.90,
    "agurk": 0.95,
    "asparges": 0.80,
    "aubergine": 0.95,
    "avocado": 0.65,
    "blomkaal": 0.65,
    "broccoli": 0.80,
    "citron": 0.65,
    "foraarsloeg": 0.85
}

# Kraever yderligere dokumentation.
AFVENT_VAEGT = {
    "ananas", "majs", "kikaerter",
    "kidneyboenner", "hvide_boenner",
    "sorte_boenner", "oliven",
    "kapers", "kyllingelaar", "edamame",
    "svinekoteletter"
}

def positiv(tal):
    return (
        type(tal) in (int, float)
        and math.isfinite(tal)
        and tal > 0
    )

def omregn(ingrediens, vare, pris):
    enhed = pris.get("unit")
    antal = pris.get("quantity")
    navn = (vare.get("name") or "").lower()

    if not positiv(antal):
        return None, "manglende_maengde"

    if ingrediens in AFVENT_VAEGT:
        return None, "afventer_spiselig_vaegt"

    if enhed == "stk":
        if ingrediens not in STYKVAEGT:
            return None, "ukendt_stykvaegt"

        if antal != int(antal) or antal > 60:
            return None, "mistænkeligt_stykantal"

        if any(ordet in navn for ordet in (
            "mini", "baby", "skole", "snack"
        )):
            return None, "afvigende_stykstoerrelse"

        gram = antal * STYKVAEGT[ingrediens]
        kvalitet = "estimeret_stykvaegt"

    elif enhed in ("g", "kg"):
        if ingrediens == "aeg":
            return None, "aeg_uden_stykantal"

        gram = antal * (1000 if enhed == "kg" else 1)
        gram *= UDBYTTE.get(ingrediens, 1)
        kvalitet = (
            "estimeret_udbytte"
            if ingrediens in UDBYTTE
            else "registreret_nettovaegt"
        )

    elif enhed in ("ml", "l"):
        if ingrediens not in DENSITET:
            return None, "ukendt_densitet"

        gram = antal * (1000 if enhed == "l" else 1)
        gram *= DENSITET[ingrediens]
        kvalitet = "estimeret_densitet"

    else:
        return None, "ukendt_enhed"

    if not 1 <= gram <= 5000:
        return None, "mistænkelig_pakningsvaegt"

    return math.floor(gram), kvalitet


def bygg_priser(katalog, match, indkoebsdato,
                 maks_alder=1):

    resultat = []
    afvist = Counter()
    statistik = Counter()

    for ingrediens, grupper in match.items():
        for kandidat in grupper["godkendt"]:
            vare = katalog[ingrediens][str(kandidat["id"])]

            for pris in vare.get("prices", []):
                butik = pris.get("chain_slug")

                if butik not in BUTIKKER:
                    afvist["udenfor_valgte_butikker"] += 1
                    continue

                try:
                    sidst = date.fromisoformat(
                        pris["last_seen_date"]
                    )
                    alder = (indkoebsdato - sidst).days
                except (KeyError, ValueError, TypeError):
                    afvist["ugyldig_prisdato"] += 1
                    continue

                if not 0 <= alder <= maks_alder:
                    afvist["foraeldet_pris"] += 1
                    continue

                beloeb = pris.get("price")

                if type(beloeb) is not int or beloeb <= 0:
                    afvist["ugyldig_pris"] += 1
                    continue

                tilbud = pris.get("is_offer") is True
                multi = pris.get("multi_buy")
                start = pris.get("offer_starts")
                slut = pris.get("offer_ends")

                if tilbud and (start or slut):
                    try:
                        gyldig = (
                            date.fromisoformat(start)
                            <= indkoebsdato
                            <= date.fromisoformat(slut)
                        )
                    except (ValueError, TypeError):
                        gyldig = False

                    if not gyldig:
                        afvist["tilbud_ikke_gyldigt"] += 1
                        continue

                elif tilbud and not multi:
                    afvist["udateret_tilbud"] += 1
                    continue

                # Undgaa usikre pakningsstoerrelser.
                if (
                    vare.get("unit") == pris.get("unit")
                    and positiv(vare.get("quantity"))
                    and positiv(pris.get("quantity"))
                    and vare["quantity"] != pris["quantity"]
                ):
                    afvist["modstridende_pakningsdata"] += 1
                    continue

                gram, kvalitet = omregn(
                    ingrediens, vare, pris
                )

                if gram is None:
                    afvist[kvalitet] += 1
                    continue

                grundlag = {
                    "produkt": ingrediens,
                    "produkt_id": vare["id"],
                    "varenavn": vare["name"],
                    "butik": butik,
                    "enhed": "g",
                    "syntetisk": False,
                    "datakilde": "Prej",
                    "pris_dato": sidst.isoformat(),
                    "tilbud_starter": start,
                    "tilbud_slutter": slut,
                    "vaegtkvalitet": kvalitet,
                    "produktmatch_valideret": False,
                    "oprindelig_enhed": pris["unit"],
                    "oprindelig_maengde": pris["quantity"]
                }

                # Normalpris opfindes aldrig.
                normalpris = (
                    beloeb if not tilbud else None
                )

                resultat.append({
                    **grundlag,
                    "pakningsmaengde": gram,
                    "pris_oere": beloeb,
                    "normalpris_oere": normalpris,
                    "er_tilbud": tilbud and not bool(multi),
                    "maengdetilbud": False,
                    "pakker_pr_koeb": 1
                })

                statistik["enkeltpakker"] += 1

                if multi:
                    n = multi.get("quantity")
                    total = multi.get("price")

                    if (
                        type(n) is int
                        and 2 <= n <= 20
                        and type(total) is int
                        and 0 < total < n * beloeb
                    ):
                        resultat.append({
                            **grundlag,
                            "pakningsmaengde": gram * n,
                            "pris_oere": total,
                            "normalpris_oere": None,
                            "er_tilbud": True,
                            "maengdetilbud": True,
                            "pakker_pr_koeb": n
                        })
                        statistik["maengdetilbud"] += 1

    return resultat, afvist, statistik


def main():
    katalog = json.load(open(
        "data/prej/produktkandidater.json"
    ))
    match = json.load(open(
        "data/madplan/produktmatch.json"
    ))

    idag = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).date()

    priser, afvist, statistik = bygg_priser(
        katalog, match, idag
    )

    sti = Path("data/madplan/faktiske_testpriser.json")
    sti.parent.mkdir(parents=True, exist_ok=True)

    tmp = sti.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        priser, ensure_ascii=False, indent=2
    ))
    tmp.replace(sti)

    print("--- PRISMOTOR ---")
    print("Indkoebsdato:", idag)
    print("Prisalternativer:", len(priser))
    print("Enkeltpakker:", statistik["enkeltpakker"])
    print("Maengdetilbud:", statistik["maengdetilbud"])
    print("Ingredienser:", len({
        p["produkt"] for p in priser
    }))
    print("Butikker:", len({
        p["butik"] for p in priser
    }))

    print("\n--- AFVISTE PRISDATA ---")
    for aarsag, antal in afvist.most_common():
        print(aarsag, ":", antal)

    print("\n--- PRISER PR. INGREDIENS ---")
    for navn, antal in sorted(Counter(
        p["produkt"] for p in priser
    ).items()):
        print(navn, ":", antal)

    print("\n--- VA EGTDATA ---")
    print(dict(Counter(
        p["vaegtkvalitet"] for p in priser
    )))

    assert all(
        p["pris_oere"] > 0
        and p["pakningsmaengde"] > 0
        for p in priser
    )

    print("\nAPI-kald: 0")
    print("Produktion: False")
    print("SUCCESS: Prismotor gennemfoert")


if __name__ == "__main__":
    main()
