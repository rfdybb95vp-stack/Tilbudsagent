import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from madplan.prej_api import PrejAPI

REGISTER = Path("madplan/produktregister.json")
KATALOG = Path("data/prej/produktkandidater.json")

def gem(sti, data):
    sti.parent.mkdir(parents=True, exist_ok=True)
    tmp = sti.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        data, ensure_ascii=False, indent=2
    ))
    tmp.replace(sti)

def main(api=None):
    from collections import Counter
    frekvens = Counter()
    for ret in json.loads(Path("madplan/opskrifter.json").read_text()):
        frekvens.update({
            v["produkt"] for v in ret["ingredienser"]
        })

    register = json.loads(REGISTER.read_text())
    katalog = json.loads(KATALOG.read_text()) if KATALOG.exists() else {}

    api = api or PrejAPI(maks_kald=15)
    idag = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).date().isoformat()

    antal = 0

    while api.kald < api.maks_kald:
        if api.resterende is not None and api.resterende <= 3:
            break

        afventer = [
            (k, v) for k, v in register.items()
            if not v["soegning_faerdig"]
        ]

        if not afventer:
            break

        afventer.sort(key=lambda x: (-frekvens.get(x[0], 0), x[1]["soegeforsog"], x[0]))

        produkt, info = afventer[0]
        indeks = info["soegeindeks"]
        side = info["naeste_side"]
        ordet = info["soegeord"][indeks]

        filtre = {
            k: v for k, v in {
                "category": info["kategori"],
                "subcategory": info["underkategori"],
                "sub_subcategory": info["under_underkategori"]
            }.items() if v
        }

        try:
            svar = api.soeg(ordet, side, filtre)
        except RuntimeError as fejl:
            print("STOP:", fejl)
            raise

        if svar.get("as_of") != idag:
            raise RuntimeError("PRISDATA_IKKE_OPDATERET")

        produkter = svar["products"]
        total = svar["total"]
        limit = svar["limit"]

        assert isinstance(produkter, list)
        assert svar["page"] == side
        assert limit > 0
        assert total >= 0
        assert produkter or (side - 1) * limit >= total

        kandidater = katalog.setdefault(produkt, {})

        for vare in produkter:
            kandidater[str(vare["id"])] = vare

        info["seneste_soegning"] = idag
        info["soegeforsog"] += 1
        info["status"] = "kandidater_indhentes"

        if side * limit >= total:
            info["soegeindeks"] += 1
            info["naeste_side"] = 1

            if info["soegeindeks"] >= len(info["soegeord"]):
                info["soegning_faerdig"] = True
                info["status"] = "afventer_produktmatch"
        else:
            info["naeste_side"] += 1

        gem(KATALOG, katalog)
        gem(REGISTER, register)

        antal += len(produkter)

        print(
            produkt, "|", ordet,
            "| side", side,
            "| fundet:", len(produkter),
            "| resterende kald:", api.resterende,
            flush=True
        )

    print("\n--- STATUS ---")
    print("API-kald:", api.kald)
    print("Produkter hentet:", antal)
    print("Unikke produkt-ID'er:", len({
        pid for varer in katalog.values()
        for pid in varer
    }))
    print("Ingredienser med kandidater:", sum(
        bool(v) for v in katalog.values()
    ))
    print("Faerdigsoegte ingredienser:", sum(
        v["soegning_faerdig"]
        for v in register.values()
    ))
    print("Resterende dagskvote:", api.resterende)
    print("SUCCESS: Produktindsamling gemt")

if __name__ == "__main__":
    main()
