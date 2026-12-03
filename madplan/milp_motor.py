import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import lil_matrix
from madplan.indkoeb import samlet_behov


def optimer_milp(opskrifter, priser, dage=7,
                 maks_butikker=None, lager=None,
                 butiksomkostning_oere=0, kategorikrav=None, tidligere_ids=None, maks_gentagelser=None):

    lager = lager or {}
    if butiksomkostning_oere < 0:
        raise ValueError("Negativ butiksomkostning")
    behov = [samlet_behov([ret]) for ret in opskrifter]

    produkter = sorted({
        p for ret in behov for p in ret
    })

    priser = [
        v for v in priser
        if v["produkt"] in produkter
    ]

    butikker = sorted({
        v["butik"] for v in priser
    })

    nr = len(opskrifter)
    npakker = len(priser)
    nb = len(butikker)
    n = nr + npakker + nb

    if nr < dage:
        raise ValueError("For faa opskrifter")

    if maks_butikker is None:
        maks_butikker = nb

    c = np.zeros(n)
    upper = np.ones(n)

    for j, vare in enumerate(priser):
        gram = vare["pakningsmaengde"]
        pris = vare["pris_oere"]

        if gram <= 0 or pris <= 0:
            raise ValueError("Ugyldig pakning eller pris")

        c[nr + j] = pris

        maengder = sorted(
            [ret.get(vare["produkt"], 0)
             for ret in behov],
            reverse=True
        )

        upper[nr + j] = np.ceil(
            sum(maengder[:dage]) / gram
        )

    familier = {}
    for i, ret in enumerate(opskrifter):
        familie = ret.get("opskriftsfamilie")
        if not familie:
            raise ValueError("Mangler opskriftsfamilie")
        familier.setdefault(familie, []).append(i)

    c[nr + npakker:] = butiksomkostning_oere

    kategorikrav = kategorikrav or {}

    for kategori, krav in kategorikrav.items():
        minimum = krav.get("min", 0)
        maksimum = krav.get("maks", dage)

        if not 0 <= minimum <= maksimum <= dage:
            raise ValueError("Ugyldigt kategorikrav: " + kategori)

    antal_raekker = (
        2 + len(produkter) + npakker
        + len(familier) + len(kategorikrav)
    )

    tidligere_ids = set(tidligere_ids or [])

    if maks_gentagelser is not None:
        if not 0 <= maks_gentagelser <= dage:
            raise ValueError("Ugyldigt antal gentagelser")
        antal_raekker += 1

    A = lil_matrix((antal_raekker, n))
    nedre = np.full(antal_raekker, -np.inf)
    oevre = np.full(antal_raekker, np.inf)

    A[0, :nr] = 1
    nedre[0] = dage
    oevre[0] = dage

    A[1, nr + npakker:] = 1
    oevre[1] = maks_butikker

    for k, produkt in enumerate(produkter):
        r = 2 + k

        for i, ret in enumerate(behov):
            A[r, i] = -ret.get(produkt, 0)

        for j, vare in enumerate(priser):
            if vare["produkt"] == produkt:
                A[r, nr + j] = vare["pakningsmaengde"]

        nedre[r] = -lager.get(produkt, 0)

    for j, vare in enumerate(priser):
        r = 2 + len(produkter) + j
        b = butikker.index(vare["butik"])

        A[r, nr + j] = 1
        A[r, nr + npakker + b] = -upper[nr + j]
        oevre[r] = 0

    for k, indeks in enumerate(familier.values()):
        r = 2 + len(produkter) + npakker + k
        for i in indeks:
            A[r, i] = 1
        oevre[r] = 1

    for k, (kategori, krav) in enumerate(kategorikrav.items()):
        r = 2 + len(produkter) + npakker + len(familier) + k

        for i, ret in enumerate(opskrifter):
            if ret.get("hovedkategori") == kategori:
                A[r, i] = 1

        nedre[r] = krav.get("min", 0)
        oevre[r] = krav.get("maks", dage)

    if maks_gentagelser is not None:
        r = antal_raekker - 1

        for i, ret in enumerate(opskrifter):
            if ret["id"] in tidligere_ids:
                A[r, i] = 1

        oevre[r] = maks_gentagelser

    resultat = milp(
        c=c,
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), upper),
        constraints=LinearConstraint(
            A.tocsc(), nedre, oevre
        ),
        options={
            "time_limit": 120,
            "mip_rel_gap": 0.0
        }
    )

    if not resultat.success:
        raise RuntimeError(resultat.message)

    primaer_pris = round(resultat.fun)

    graense = LinearConstraint(
        c.reshape(1, -1),
        [primaer_pris], [primaer_pris]
    )

    butik_objective = np.zeros(n)
    butik_objective[nr + npakker:] = 1

    faelles = LinearConstraint(
        A.tocsc(), nedre, oevre
    )

    resultat2 = milp(
        c=butik_objective,
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), upper),
        constraints=[faelles, graense],
        options={"time_limit": 120, "mip_rel_gap": 0.0}
    )

    if not resultat2.success:
        raise RuntimeError(resultat2.message)

    antal_valgte_butikker = round(resultat2.fun)

    butik_graense = LinearConstraint(
        butik_objective.reshape(1, -1),
        [antal_valgte_butikker],
        [antal_valgte_butikker]
    )

    overskud_objective = np.zeros(n)

    for i, ret in enumerate(behov):
        overskud_objective[i] = -sum(ret.values())

    for j, vare in enumerate(priser):
        overskud_objective[nr + j] = vare["pakningsmaengde"]

    resultat3 = milp(
        c=overskud_objective,
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), upper),
        constraints=[faelles, graense, butik_graense],
        options={"time_limit": 120, "mip_rel_gap": 0.0}
    )

    if not resultat3.success:
        raise RuntimeError(resultat3.message)

    x = np.rint(resultat3.x).astype(int)

    retter = [
        ret for i, ret in enumerate(opskrifter)
        if x[i] == 1
    ]

    indkoeb = []

    for j, vare in enumerate(priser):
        antal = int(x[nr + j])

        if antal > 0:
            indkoeb.append({
                **vare,
                "antal": antal,
                "samlet_pris_oere": antal * vare["pris_oere"]
            })

    samlet_pris = sum(
        v["samlet_pris_oere"] for v in indkoeb
    )

    assert len(retter) == dage
    assert len({v["butik"] for v in indkoeb}) <= maks_butikker

    for produkt, gram in samlet_behov(retter).items():
        indkoebt = sum(
            v["antal"] * v["pakningsmaengde"]
            for v in indkoeb
            if v["produkt"] == produkt
        )

        assert indkoebt + lager.get(produkt, 0) >= gram

    antal_butikker = len({
        v["butik"] for v in indkoeb
    })

    ekstraomkostning = (
        max(0, antal_butikker - 1)
        * butiksomkostning_oere
    )

    assert abs(
        samlet_pris
        + antal_butikker * butiksomkostning_oere
        - primaer_pris
    ) < 0.01

    return {
        "retter": retter,
        "indkoeb": indkoeb,
        "samlet_pris_oere": samlet_pris,
        "antal_butikker": len({
            v["butik"] for v in indkoeb
        }),
        "ekstraomkostning_oere": ekstraomkostning,
        "effektiv_pris_oere": samlet_pris + ekstraomkostning,
        "optimal": True
    }
