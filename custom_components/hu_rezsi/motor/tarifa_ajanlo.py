"""2.7.0: tarifa-ajánló – a fiók elmúlt 12 havi órás fogyasztása más díjszabással.

Az egész ház fogyasztására választható lakossági díjszabások: A1 (egyzónás) és A2 (csúcs/völgy, a völgy órák a
motor/zona szerint). A D (rugalmas) összevetését a fiók már meglévő „D-különbség” adata adja hozzá. A H, B és GEO
külön, vezérelt mérőkörre szól (fűtés, hőszivattyú, bojler), ezért nem az egész ház alternatívája – nem számoljuk.
Az alapdíj és a kedvezményes keret (12 hónapra) mindkét számításban ugyanúgy szerepel, így a különbség a fogyasztás
napszakos eloszlásából jön.
"""

from __future__ import annotations

import dataclasses
from datetime import date, datetime, timedelta
from decimal import Decimal

from .dijszabas import DijszabasTar
from .elszamolas import szamol
from .szamlalo import Pont, Szamlalo, nap_kezdete
from .tipusok import DijszabasHozzarendeles, Fiok
from .zona import napi_zonak

JELOLTEK = ("villany/a1", "villany/a2")
MIN_LEFEDETTSEG = 0.8  # ennél kevesebb órás adatnál (pl. új szenzor) nem ajánlunk


def szamlalo_orakbol(orak: list[tuple[datetime, Decimal]], tol: datetime) -> Szamlalo:
    """az órás fogyasztásokból (óra kezdete, kWh) egy kumulatív számláló a kezdettől."""
    pontok, ossz = [Pont(tol, Decimal(0), True)], Decimal(0)
    for t, q in sorted(orak):
        if t < tol:
            continue
        ossz += q
        pontok.append(Pont(t + timedelta(hours=1), ossz, False))
    return Szamlalo(pontok)


def ajanlas(fiok: Fiok, tar: DijszabasTar, jelenlegi: str, orak: list[tuple[datetime, Decimal]], ma: date,
            d_kulonbseg_12ho: int | None = None) -> dict:
    ig = ma
    tol = date(ig.year - 1, ig.month, ig.day) if not (ig.month == 2 and ig.day == 29) else date(ig.year - 1, 2, 28)
    t0, t1 = nap_kezdete(tol), nap_kezdete(ig)
    benne = [(t, q) for t, q in orak if t0 <= t < t1]
    lefed = len({t for t, _ in benne}) / max(1, int((t1 - t0).total_seconds() // 3600))
    ki: dict = {"tol": tol.isoformat(), "ig": ig.isoformat(), "jelenlegi": jelenlegi, "lefedettseg": round(lefed * 100, 1),
                "mennyiseg": round(float(sum((q for _, q in benne), Decimal(0))), 1), "tarifak": {}, "legolcsobb": None,
                "megtakaritas_ft": None}
    if lefed < MIN_LEFEDETTSEG:
        ki["hiba"] = f"kevés órás adat az elmúlt 12 hónapból ({ki['lefedettseg']} %; legalább {int(MIN_LEFEDETTSEG * 100)} % kell)"
        return ki
    sz = szamlalo_orakbol(benne, t0)
    for t in JELOLTEK:
        f = dataclasses.replace(fiok, dijszabasok=[DijszabasHozzarendeles(t, date(2000, 1, 1))], csatornak=fiok.csatornak[:1],
                                eves_bazis=tol, zona_napok=napi_zonak(benne) if t == "villany/a2" else {})
        ki["tarifak"][t] = int(szamol(f, tar, tol, ig, [sz], meres_vege=t1).osszesen_ft)
    if d_kulonbseg_12ho is not None and "villany/a1" in ki["tarifak"]:
        ki["tarifak"]["villany/d"] = ki["tarifak"]["villany/a1"] + int(d_kulonbseg_12ho)
    legjobb = min(ki["tarifak"], key=ki["tarifak"].get)
    ki["legolcsobb"] = legjobb
    if jelenlegi in ki["tarifak"]:
        ki["megtakaritas_ft"] = ki["tarifak"][jelenlegi] - ki["tarifak"][legjobb]
    return ki
