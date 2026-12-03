import json
from pathlib import Path
from datetime import date
from collections import Counter

HISTORIKFIL = Path("data/madplan/historik.json")


def hent_historik(sti=HISTORIKFIL):
    sti = Path(sti)

    if not sti.exists():
        return []

    data = json.loads(sti.read_text())

    if not isinstance(data, list):
        raise ValueError("Ugyldig historik")

    return data


def gem_madplan(retter, uge=None, sti=HISTORIKFIL):
    sti = Path(sti)

    if uge is None:
        aar, ugenr, _ = date.today().isocalendar()
        uge = f"{aar}-W{ugenr:02d}"

    historik = hent_historik(sti)

    historik = [
        h for h in historik
        if h["uge"] != uge
    ]

    historik.append({
        "uge": uge,
        "retter": [
            {
                "id": ret["id"],
                "navn": ret["navn"],
                "opskriftsfamilie": ret["opskriftsfamilie"]
            }
            for ret in retter
        ]
    })

    historik.sort(key=lambda h: h["uge"])

    sti.parent.mkdir(parents=True, exist_ok=True)

    temp = sti.with_suffix(".tmp")
    temp.write_text(json.dumps(historik, indent=2))
    temp.replace(sti)

    return historik


def tidligere_retter(historik, antal_uger=2, foer_uge=None):
    if antal_uger < 0:
        raise ValueError("Ugyldigt antal uger")

    if antal_uger == 0:
        return set()

    historik = sorted(historik, key=lambda h: h["uge"])

    if foer_uge is not None:
        historik = [
            h for h in historik
            if h["uge"] < foer_uge
        ]

    return {
        ret["id"]
        for uge in historik[-antal_uger:]
        for ret in uge["retter"]
    }


def gentagelsesstatistik(historik):
    return dict(Counter(
        ret["opskriftsfamilie"]
        for uge in historik
        for ret in uge["retter"]
    ))
