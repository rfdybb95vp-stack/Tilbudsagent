import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import Counter
from madplan.prej_api import PrejAPI

KATALOG = Path("data/prej/produktkandidater.json")

def gem(data):
    tmp = KATALOG.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        data, ensure_ascii=False, indent=2
    ))
    tmp.replace(KATALOG)

def opdater(test=True, api=None):
    katalog = json.loads(KATALOG.read_text())

    ids = sorted({
        int(pid)
        for varer in katalog.values()
        for pid in varer
    })

    batches = [
        ids[i:i+500]
        for i in range(0, len(ids), 500)
    ]

    print("Unikke produkter:", len(ids))
    print("Noedvendige API-kald:", len(batches))

    if test:
        print("Testtilstand: True")
        print("API-kald: 0")
        print("SUCCESS: Prisopdatering klar")
        return

    api = api or PrejAPI(maks_kald=5)
    idag = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).date().isoformat()

    statistik = Counter()

    for batch in batches:
        if api.kald >= api.maks_kald:
            raise RuntimeError("Lokalt API-budget naaet")

        if (
            api.resterende is not None
            and api.resterende <= 3
        ):
            raise RuntimeError("API-reserve naaet")

        svar = api.batch(batch)

        if svar.get("as_of") != idag:
            raise RuntimeError("Forældede API-data")

        produkter = svar.get("products")

        if not isinstance(produkter, list):
            raise RuntimeError("Ugyldigt API-svar")

        nye = {}

        for vare in produkter:
            pid = int(vare["id"])

            if pid not in batch or str(pid) in nye:
                raise RuntimeError("Uventet produkt-ID")

            if not isinstance(vare.get("prices"), list):
                raise RuntimeError("Manglende prisdata")

            nye[str(pid)] = vare

        mangler = set(map(str, batch)) - set(nye)
        for pid in mangler:
            for varer in katalog.values():
                if pid in varer:
                    varer[pid]["prices"] = []
            statistik["utilgaengelige_produkter"] += 1
        for varer in katalog.values():
            for pid in varer:
                if pid in nye:
                    varer[pid] = nye[pid]

        gem(katalog)

        statistik["opdaterede_produkter"] += len(nye)

        print(
            "Opdateret:", len(nye),
            "| API-kald:", api.kald,
            "| Resterende:", api.resterende,
            flush=True
        )

    print(dict(statistik))
    print("API-kald:", api.kald)
    print("SUCCESS: Prisopdatering gennemfoert")

if __name__ == "__main__":
    import sys
    opdater(test="--live" not in sys.argv)
