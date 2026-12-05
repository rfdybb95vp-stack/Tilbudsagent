import json
import re
from pathlib import Path
from collections import Counter

KATALOG = Path("data/prej/produktkandidater.json")
RESULTAT = Path("data/madplan/produktmatch.json")

REGLER = {
    "aeble": (
        ["aeble"],
        r"æble",
        r"juice|mos|marmelade|eddike|tørret|kiks"
    ),
    "aeg": (
        ["aeg", "oeko-aeg", "frilandsaeg"],
        r"\bæg\b",
        r"chokolade|nudler|pasta|salat|kogte|æggehvide|æggeblomme"
    ),
    "aerter": (
        ["frost-aerter"],
        r"ærter",
        r"blanding|sukkerærter|kikærter|gule|suppe"
    ),
    "agurk": (
        ["agurk"],
        r"agurk",
        r"sylt|cornichon|frø|plante|salt|dild"
    ),
    "ananas": (
        ["ananas"],
        r"ananas",
        r"juice|sauce|salsa|is\b|tørret|sirup|dåse"
    ),
    "asparges": (
        ["asparges"],
        r"asparges",
        r"kartof|broccoli|suppe|rejer|høns|vinaigrette"
    ),
    "aubergine": (
        ["aubergine"],
        r"aubergin",
        r"dip|pickle|grillet|pålæg|ærter|frø"
    ),
    "avocado": (
        ["avocado"],
        r"avocado",
        r"ranch|kit\b|dip|olie|guacamole|dressing"
    ),
    "bacon": (
        ["bacon"],
        r"bacon",
        r"stegt|hot honey|postej|sauce|salat|kalkun|kylling|vegansk"
    ),
    "bagepulver": (
        ["bagepulver"],
        r"bagepulver",
        r"brunt|krydderier"
    ),
    "balsamico": (
        ["balsamico"],
        r"balsamico",
        r"glaze|crema|dressing|honning|hindbær|appelsin|granatæble"
    ),
    "blomkaal": (
        ["blomkaal"],
        r"blomkål",
        r"blanding|mix\b|broccoli|gratin|fermenteret|blomkålsris|salat"
    ),
    "broccoli": (
        ["broccoli", "frost-broccoli"],
        r"broccoli",
        r"blanding|mix\b|blomkål|gulerod|gratin|pasta|tærte|salat"
    ),
    "bulgur": (
        ["bulgur"],
        r"bulgur",
        r"quinoa|pasta|kylling|salat|meatballs|gyros|kogt|bønner"
    )
}

KATEGORIER = {
    "aeble": ["frugt-og-groent"],
    "aeg": ["mejeri-og-koel"],
    "aerter": ["frost"],
    "agurk": ["frugt-og-groent"],
    "ananas": ["frugt-og-groent"],
    "asparges": ["frugt-og-groent"],
    "aubergine": ["frugt-og-groent"],
    "avocado": ["frugt-og-groent"],
    "bacon": ["koed-og-fisk", "mejeri-og-koel"],
    "bagepulver": ["kolonial"],
    "balsamico": ["kolonial"],
    "blomkaal": ["frugt-og-groent", "frost"],
    "broccoli": ["frugt-og-groent", "frost"],
    "bulgur": ["kolonial"]
}

from madplan.matchregler import REGLER, KATEGORIER

def klassificer(ingrediens, vare):
    navn = str(vare.get("name") or "").casefold()
    kategori = vare.get("category_slug")
    under = vare.get("sub_subcategory_slug")
    mellem = vare.get("subcategory_slug")

    if ingrediens not in REGLER:
        return "uafklaret", "Mangler specifik regel"

    tilladte, positiv, negativ = REGLER[ingrediens]

    if kategori not in KATEGORIER[ingrediens]:
        return "afvist", "Forkert hovedkategori"

    if re.search(negativ, navn):
        return "afvist", "Uoensket produkttype"

    if mellem in {
        "faerdigretter",
        "frost-faerdigretter",
        "salat-og-kaalblandinger",
        "faerdigretter-paa-koel"
    }:
        return "afvist", "Blandet produkt"

    if not re.search(positiv, navn):
        return "uafklaret", "Navn matcher ikke sikkert"

    if under not in tilladte:
        return "uafklaret", "Usikker underkategori"

    return "godkendt", "Navn og kategori matcher"

def main():
    katalog = json.loads(KATALOG.read_text())
    resultat = {}
    samlet = Counter()

    for ingrediens, varer in katalog.items():
        grupper = {
            "godkendt": [],
            "afvist": [],
            "uafklaret": []
        }

        for pid, vare in varer.items():
            status, grund = klassificer(ingrediens, vare)

            grupper[status].append({
                "id": pid,
                "navn": vare.get("name"),
                "grund": grund
            })

            samlet[status] += 1

        resultat[ingrediens] = grupper

        print(
            ingrediens,
            "| Godkendt:", len(grupper["godkendt"]),
            "| Afvist:", len(grupper["afvist"]),
            "| Uafklaret:", len(grupper["uafklaret"])
        )

    RESULTAT.parent.mkdir(parents=True, exist_ok=True)
    tmp = RESULTAT.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        resultat, indent=2, ensure_ascii=False
    ))
    tmp.replace(RESULTAT)

    print("\n--- SAMLET RESULTAT ---")
    print("Ingrediensregler:", len(REGLER))
    print("Godkendte:", samlet["godkendt"])
    print("Afviste:", samlet["afvist"])
    print("Uafklarede:", samlet["uafklaret"])
    print("API-kald: 0")
    print("SUCCESS: Produktmatchning gennemfoert")

if __name__ == "__main__":
    main()
