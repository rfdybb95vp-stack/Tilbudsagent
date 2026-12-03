
def filtrer_opskrifter(opskrifter, krav, register):
    undgaa = set(krav.get("undgaa", []))
    godkendte = []
    afviste = []

    for ret in opskrifter:
        konflikter = set()

        for vare in ret["ingredienser"]:
            produkt = vare["produkt"]
            info = register.get(produkt)

            if info is None or "kostkategorier" not in info:
                konflikter.add("Ukendt ingrediens: " + produkt)
                continue

            kategorier = set(info["kostkategorier"])
            konflikter.update(kategorier & undgaa)

        if konflikter:
            afviste.append({
                "navn": ret["navn"],
                "aarsager": sorted(konflikter)
            })
        else:
            godkendte.append(ret)

    return godkendte, afviste
