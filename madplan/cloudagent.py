import json
import math
from pathlib import Path
from madplan.prej_api import PrejAPI
from madplan import produktindsamling
from madplan import prisopdatering
from madplan import produktmatch
from madplan import prismotor

def main():
    katalog = json.loads(
        Path("data/prej/produktkandidater.json").read_text()
    )

    ids = {
        pid
        for varer in katalog.values()
        for pid in varer
    }

    # Maksimalt 20 kald i denne ko ersel.
    # Reserver plads til opdatering af eksisterende
    # produkter samt op til 2000 nye kandidater.
    reserve = math.ceil((len(ids) + 2000) / 500)
    soege_budget = max(0, min(15, 20 - reserve))

    api = PrejAPI(maks_kald=soege_budget)

    print("--- CLOUDAGENT ---")
    print("Eksisterende produkter:", len(ids))
    print("Soegebudget:", soege_budget)

    if soege_budget:
        produktindsamling.main(api=api)

    api.maks_kald = 20

    prisopdatering.opdater(test=False, api=api)

    produktmatch.main()
    prismotor.main()

    print("Samlet API-forbrug:", api.kald)
    print("Resterende dagskvote:", api.resterende)
    print("SUCCESS: Cloudagent gennemfoert")

if __name__ == "__main__":
    main()
