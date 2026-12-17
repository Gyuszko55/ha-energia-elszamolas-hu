"""2.6.0: árgörbe és legolcsóbb időablak villanyfiókhoz – minden tarifára ugyanaz az alak.

Az árgörbe negyedóránként a „következő kWh” bruttó ára (Ft/kWh, a rendszerhasználati díjjal és ÁFÁ-val), helyi
(naiv) időben. Tarifánként:

- egyzónás (A1, B, H, GEO, HMKE): a kedvezményes ár a keret átlépéséig, utána a keret feletti (piaci) ár;
- A2: a kedvezményes keretig csúcs- és völgyár a völgyórák szerint (motor/zona.py), felette a piaci ár;
- D: a keretig az A1 kedvezményes ára, felette a negyedórás rugalmas ár (MVM-lista vagy HUPX-ból számolt) +
  rendszerhasználati díj, ÁFÁ-val; ahol még nincs ár, a díjszabás tartalék piaci ára („tartalek”).

A keret átlépését a nyitott időszak várható keretátlépési napja adja (napi pontossággal). Az ütemező, a fűtésvezérlő
és a kártya így tarifát nem ismer: csak a görbét olvassa. A legolcsóbb ablak keresése tisztán ezen a görbén fut.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from .zona import volgy_ora

NEGYED = timedelta(minutes=15)


@dataclass(frozen=True)
class Pont:
    tol: datetime  # a negyedóra kezdete, helyi (naiv) idő
    ar: Decimal | None  # bruttó Ft/kWh; None: nem ismert
    forras: str  # kedvezmenyes | csucs | volgy | piaci | fix | mvm | hupx | ora | tartalek


def negyed_kezdete(ido: datetime) -> datetime:
    return ido.replace(minute=ido.minute // 15 * 15, second=0, microsecond=0)


def gorbe(
    tol: datetime,
    ig: datetime,
    *,
    kedvezmenyes: Decimal,
    piaci: Decimal,
    keretes: bool,
    keret_felett: bool = False,
    keretatlepes: date | None = None,
    zonak: tuple[Decimal, Decimal] | None = None,
    rugalmas: Callable[[str], tuple[float | None, str | None]] | None = None,
    rugalmas_potlek: Decimal = Decimal(0),
    szorzo: Decimal = Decimal(1),
) -> list[Pont]:
    """Negyedórás pontok [tol, ig) között. zonak: (csúcs, völgy) bruttó kedvezményes ár; rugalmas: a negyedóra
    („ÉÉÉÉ-HH-NNTÓÓ:PP”) nettó rugalmas ára és forrása; rugalmas_potlek: a rugalmas árhoz adandó nettó díj
    (rendszerhasználati), szorzo: 1 + ÁFA."""
    ki: list[Pont] = []
    t = negyed_kezdete(tol)
    while t < ig:
        kedv_meg = keretes and not keret_felett and (keretatlepes is None or t.date() < keretatlepes)
        if kedv_meg:
            if zonak:
                volgy = volgy_ora(t.replace(minute=0))
                ki.append(Pont(t, zonak[1] if volgy else zonak[0], "volgy" if volgy else "csucs"))
            else:
                ki.append(Pont(t, kedvezmenyes, "kedvezmenyes"))
        elif rugalmas is not None:
            v, forras = rugalmas(t.strftime("%Y-%m-%dT%H:%M"))
            if v is None:
                ki.append(Pont(t, piaci, "tartalek"))
            else:
                ki.append(Pont(t, (Decimal(str(v)) + rugalmas_potlek) * szorzo, forras or "hupx"))
        else:
            ki.append(Pont(t, piaci if keretes else kedvezmenyes, "piaci" if keretes else "fix"))
        t += NEGYED
    return ki


@dataclass(frozen=True)
class Ablak:
    kezdes: datetime
    vege: datetime
    atlag_ar: Decimal  # bruttó Ft/kWh, az ablak negyedóráinak átlaga (egyenletes fogyasztásnál)
    most_atlag_ar: Decimal | None  # ugyanilyen hosszú, azonnal induló (összefüggő) futás átlagára
    szakaszok: list[tuple[datetime, datetime]]

    @property
    def megtakaritas(self) -> Decimal | None:
        """Ft/kWh-ban, ennyivel olcsóbb, mint azonnal indítani (0, ha most a legolcsóbb)."""
        return None if self.most_atlag_ar is None else self.most_atlag_ar - self.atlag_ar


def _osszefuggo(pontok: list[Pont]) -> list[list[Pont]]:
    """Ismert árú, időben egymást követő pontok futamai."""
    futamok: list[list[Pont]] = []
    for p in pontok:
        if p.ar is None:
            futamok.append([])
            continue
        if futamok and futamok[-1] and futamok[-1][-1].tol + NEGYED == p.tol:
            futamok[-1].append(p)
        else:
            futamok.append([p])
    return [f for f in futamok if f]


def legolcsobb(
    pontok: list[Pont],
    hossz: timedelta,
    tol: datetime | None = None,
    hatarido: datetime | None = None,
    darabolhato: bool = False,
) -> Ablak | None:
    """A legolcsóbb `hossz` hosszú ablak a [tol, hatarido] között (a futásnak a határidőig be kell fejeződnie).
    Összefüggő ablaknál a legkisebb átlagár, egyenlőségnél a legkorábbi; darabolhatónál a legolcsóbb negyedórák
    (egyenlőségnél a korábbiak), időrendben, szomszédosak összevonva. None: nincs elég ismert árú negyedóra."""
    n = max(1, -(-int(hossz.total_seconds()) // 900))  # felfelé kerekítve negyedórára
    tol = negyed_kezdete(tol) if tol else None
    jo = [p for p in pontok if (tol is None or p.tol >= tol) and (hatarido is None or p.tol + NEGYED <= hatarido)]
    futamok = _osszefuggo(jo)
    elso = futamok[0] if futamok else []
    most = (sum((p.ar for p in elso[:n]), Decimal(0)) / n) if len(elso) >= n else None
    if darabolhato:
        ismert = [p for f in futamok for p in f]
        if len(ismert) < n:
            return None
        valasztott = sorted(sorted(ismert, key=lambda p: (p.ar, p.tol))[:n], key=lambda p: p.tol)
        szakaszok: list[tuple[datetime, datetime]] = []
        for p in valasztott:
            if szakaszok and szakaszok[-1][1] == p.tol:
                szakaszok[-1] = (szakaszok[-1][0], p.tol + NEGYED)
            else:
                szakaszok.append((p.tol, p.tol + NEGYED))
        atlag = sum((p.ar for p in valasztott), Decimal(0)) / n
        return Ablak(szakaszok[0][0], szakaszok[-1][1], atlag, most, szakaszok)
    legjobb: tuple[Decimal, datetime] | None = None
    for f in futamok:
        if len(f) < n:
            continue
        osszeg = sum((p.ar for p in f[:n]), Decimal(0))
        for i in range(len(f) - n + 1):
            if i:
                osszeg += f[i + n - 1].ar - f[i - 1].ar
            if legjobb is None or osszeg < legjobb[0]:
                legjobb = (osszeg, f[i].tol)
    if legjobb is None:
        return None
    kezdes = legjobb[1]
    return Ablak(kezdes, kezdes + n * NEGYED, legjobb[0] / n, most, [(kezdes, kezdes + n * NEGYED)])
