import json
import math
from pathlib import Path
from madplan.prej_api import PrejAPI
from madplan import produktindsamling
from madplan import prisopdatering
from madplan import produktmatch
from madplan import prismotor

KVOTESTOP = {
    "API_RATE_LIMIT",
    "API_KVOTE_OPBRUGT",
    "API-reserve naaet",
    "LOKAL_KALDSGRAENSE",
    "Lokalt API-budget naaet"
}

def main():
    katalog = json.loads(
        Path("data/prej/produktkandidater.json").read_text()
    )

    ids = {
        pid
        for varer in katalog.values()
        for pid in varer
    }

    behov = math.ceil(len(ids) / 500)
    api = PrejAPI(maks_kald=20)
    fuld_opdatering = False

    print("--- CLOUDAGENT ---")
    print("Eksisterende produkter:", len(ids))
    print("Prisopdateringsbehov:", behov)

    try:
        prisopdatering.opdater(test=False, api=api)
        fuld_opdatering = True

        resterende = 20 - api.kald

        if api.resterende is not None:
            resterende = min(
                resterende,
                max(0, api.resterende - 3)
            )
        else:
            resterende = 0

        print("Budget til nye produkter:", resterende)

        if resterende > 0:
            api.maks_kald = api.kald + resterende
            produktindsamling.main(api=api)

    except RuntimeError as fejl:
        if str(fejl) not in KVOTESTOP:
            raise
        print("KVOTESTOP:", fejl)
        print("Fremskridt bevaret til naeste ko ersel")

    produktmatch.main()
    prismotor.main()

    status = {
        "fuld_prisopdatering": fuld_opdatering,
        "api_kald": api.kald,
        "resterende_dagskvote": api.resterende,
        "produktion": False
    }

    Path("data/madplan/cloudstatus.json").write_text(
        json.dumps(status, indent=2)
    )

    print(status)
    print("SUCCESS: Cloudagent afsluttet")

if __name__ == "__main__":
    main()
