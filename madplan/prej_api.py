import os
import json
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone


class PrejAPI:

    def __init__(self, maks_kald=20):
        self.maks_kald = maks_kald
        self.kald = 0
        self.resterende = None

    def _noegle(self):
        noegle = os.environ.get("PREJ_API_KEY")
        if noegle:
            return noegle.strip()

        return subprocess.check_output(
            [
                "security",
                "find-generic-password",
                "-a", os.environ["USER"],
                "-s", "tilbudsagent-prej-api",
                "-w"
            ],
            text=True
        ).strip()

    def hent(self, endpoint, parametre=None):

        if self.kald >= self.maks_kald:
            raise RuntimeError("LOKAL_KALDSGRAENSE")

        if self.resterende is not None and self.resterende <= 0:
            raise RuntimeError("API_KVOTE_OPBRUGT")

        noegle = self._noegle()

        with tempfile.TemporaryDirectory() as mappe:
            headers = Path(mappe) / "headers.txt"

            kommando = [
                "curl", "-sS", "-G",
                "--connect-timeout", "10",
                "--max-time", "60",
                "-D", str(headers),
                "-H", "Authorization: Bearer " + noegle,
                "https://api.prej.app" + endpoint
            ]

            for navn, vaerdi in (parametre or {}).items():
                kommando.extend([
                    "--data-urlencode",
                    f"{navn}={vaerdi}"
                ])

            self.kald += 1

            svar = subprocess.run(
                kommando,
                capture_output=True,
                text=True
            )

            if svar.returncode != 0:
                raise RuntimeError("NETVAERKSFEJL")

            status = None

            for linje in headers.read_text().splitlines():
                if linje.startswith("HTTP/"):
                    status = int(linje.split()[1])

                if linje.lower().startswith(
                    "x-ratelimit-remaining-day:"
                ):
                    self.resterende = int(
                        linje.split(":", 1)[1].strip()
                    )

            if status == 429:
                raise RuntimeError("API_RATE_LIMIT")

            if status in (401, 403):
                raise RuntimeError("API_ADGANG_AFVIST")

            if status != 200:
                raise RuntimeError(f"HTTP_FEJL_{status}")

            data = json.loads(svar.stdout)

            if not isinstance(data, dict):
                raise RuntimeError("UGYLDIGT_API_SVAR")

            return data

    def soeg(self, soegeord, side=1, filtre=None):
        parametre = {
            "q": soegeord,
            "page": side,
            "limit": 100,
            "grocery": 1,
            "exclude_border_trade": 1
        }

        parametre.update(filtre or {})

        return self.hent("/v1/products", parametre)

    def batch(self, produkt_ids):
        ids = sorted(set(produkt_ids))

        if not ids or len(ids) > 500:
            raise ValueError("Batch skal indeholde 1-500 ID'er")

        return self.hent(
            "/v1/products/batch",
            {"ids": ",".join(map(str, ids))}
        )


if __name__ == "__main__":
    api = PrejAPI(maks_kald=1)

    data = api.batch([
        24605,
        119455,
        290164,
        39506,
        24493
    ])

    produkter = data["products"]

    assert len(produkter) == 5

    print("PRISDATA FRA:", data["as_of"])
    print("PRODUKTER:", len(produkter))
    print("PRISREGISTRERINGER:", sum(
        len(p["prices"]) for p in produkter
    ))
    print("API-KALD:", api.kald)
    print("RESTERENDE DAGSKVOTE:", api.resterende)
    print("SUCCESS: Prej API-motor fungerer")
