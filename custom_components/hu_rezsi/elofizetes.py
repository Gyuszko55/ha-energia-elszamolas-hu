"""Rezsikövető – tételes fiók: előfizetések és biztosítások (07b E1).

Egy „Előfizetések és biztosítások” fiókban nincs mérő és nincs beolvasott számla: a fiók tételekből áll (Netflix,
lakásbiztosítás, KGFB…), mindegyik saját összeggel, gyakorisággal (havi / negyedéves / féléves / éves), esedékességi
nappal (és nem havinál az első esedékesség hónapjával), fizetési móddal és szolgáltatóval.

A modul minden tételből és minden esedékességre egy „előállított számlát” ír a fiók tárolt számlái közé (sorszám
`T-<kulcs>-<ÉÉÉÉ-HH>`, forrás `tetel`). Így a fizetési állapot, a kézi „Fizetve” jelölés, a fizetendő összeg, a
tárgyhavi összesítés, a folyószámla, a CSV és a mentés ugyanúgy működik rájuk, mint a valódi számlákra. Csoportos
beszedésnél és bankkártyánál a tétel az esedékesség napján magától fizetett (`auto_fizetes`), átutalásnál kézzel kell
jelölni.

Szinkron: az előállított számla „befagy”, ha az esedékessége elmúlt (vagy ma van), illetve ha kézi fizetés tartozik
hozzá – ezt a tétel későbbi módosítása vagy törlése nem írja át (az előzmény megmarad). A még el nem esett e havi
számlát a szinkron a tétel szerint frissíti, ill. törli.

Tiszta Python, Home Assistant-import nélkül (a tesztek a csomag mappájából közvetlenül töltik).
"""

from __future__ import annotations

import uuid
from calendar import monthrange
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

FORRAS = "tetel"
GYAKORISAG: dict[str, int] = {"havi": 1, "negyedeves": 3, "feleves": 6, "eves": 12}
FIZETESI_MOD: dict[str, str] = {"beszedes": "csoportos beszedés", "kartya": "bankkártya", "atutalas": "átutalás"}
AUTO_MODOK = frozenset({"beszedes", "kartya"})
VISSZA_HONAP = 13  # az előállított számlák ablaka a múltba (a felvételkor legfeljebb ennyi hónapra vissza)

# Mezőnevek (a tétel alárendelt bejegyzés adatai; a név a bejegyzés címe)
CONF_FIOK = "fiok"
CONF_KULCS = "kulcs"
CONF_SZOLGALTATO = "szolgaltato"
CONF_OSSZEG = "osszeg"
CONF_GYAKORISAG = "gyakorisag"
CONF_NAP = "nap"
CONF_HONAP = "honap"
CONF_FIZETESI_MOD = "fizetesi_mod"
CONF_TOL = "tol"


def _d(x: Any) -> date | None:
    if x is None or x == "":
        return None
    return x if isinstance(x, date) else date.fromisoformat(str(x)[:10])


def _honap_mulva(d: date, n: int) -> date:
    ev, ho = divmod(d.month - 1 + n, 12)
    ev, ho = d.year + ev, ho + 1
    return d.replace(year=ev, month=ho, day=min(d.day, monthrange(ev, ho)[1]))


def _ho_vege(d: date) -> date:
    return d.replace(day=monthrange(d.year, d.month)[1])


def honapok(gyakorisag: str) -> int:
    """Hány havonta esedékes (havi 1, negyedéves 3, féléves 6, éves 12)."""
    return GYAKORISAG[gyakorisag]


def _nap(ev: int, ho: int, nap: int) -> date:
    """A hónap `nap`. napja; rövidebb hónapban a hónap utolsó napja (31-e februárban: 28. / 29.)."""
    return date(ev, ho, min(int(nap), monthrange(ev, ho)[1]))


def esedekes_honap(t: dict[str, Any], ev: int, ho: int) -> bool:
    """Esedékes-e a tétel az adott hónapban (a gyakoriság és az első esedékesség hónapja szerint)."""
    n = honapok(t[CONF_GYAKORISAG])
    if n == 1:
        return True
    return (ho - int(t[CONF_HONAP])) % n == 0


def esedekessegek(t: dict[str, Any], tol: date, ig: date) -> list[date]:
    """A tétel esedékességei tol és ig között (mindkettő beleértve)."""
    ki, d = [], tol.replace(day=1)
    while d <= ig:
        if esedekes_honap(t, d.year, d.month):
            e = _nap(d.year, d.month, t[CONF_NAP])
            if tol <= e <= ig:
                ki.append(e)
        d = _honap_mulva(d, 1)
    return ki


def kovetkezo(t: dict[str, Any], ma: date, ma_is: bool = False) -> date | None:
    """A következő esedékesség ma után (ma_is: a mai napot is beleértve)."""
    tol = _d(t.get(CONF_TOL))
    kezd = max(ma, tol) if tol else ma
    for e in esedekessegek(t, kezd, _honap_mulva(kezd, 13)):
        if e > ma or (ma_is and e == ma):
            return e
    return None


def havi_atlag(t: dict[str, Any]) -> int:
    """A tétel havi terhe (az éves díj tizenketted része), egész forintra kerekítve."""
    return int((Decimal(t[CONF_OSSZEG]) / honapok(t[CONF_GYAKORISAG])).quantize(Decimal(1)))


def eves(t: dict[str, Any]) -> int:
    """A tétel egy évre eső díja."""
    return int(Decimal(t[CONF_OSSZEG]) * 12 / honapok(t[CONF_GYAKORISAG]))


def ervenyesit(adat: dict[str, Any], ma: date | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    """A tétel adatainak ellenőrzése és egységesítése – közös a HA-űrlap és a panel között.

    Vissza: (tiszta adat, hibák mezőnként – üres, ha rendben). A kulcs létrehozáskor keletkezik, módosításkor marad;
    a `tol` alapértéke a folyó hónap 1-je (így az e havi, már elmúlt esedékesség is számít)."""
    hibak: dict[str, str] = {}
    ki: dict[str, Any] = {}
    if adat.get(CONF_FIOK):
        ki[CONF_FIOK] = str(adat[CONF_FIOK])
    ki[CONF_KULCS] = str(adat.get(CONF_KULCS) or uuid.uuid4().hex[:10])
    ki[CONF_SZOLGALTATO] = str(adat.get(CONF_SZOLGALTATO) or "").strip()
    try:
        osszeg = Decimal(str(adat.get(CONF_OSSZEG)).replace(" ", "").replace(",", "."))
        if not osszeg.is_finite() or osszeg <= 0:
            raise InvalidOperation
        ki[CONF_OSSZEG] = int(osszeg.quantize(Decimal(1)))
    except (InvalidOperation, ValueError, TypeError):
        hibak[CONF_OSSZEG] = "osszeg_rossz"
    gy = adat.get(CONF_GYAKORISAG)
    if gy not in GYAKORISAG:
        hibak[CONF_GYAKORISAG] = "gyakorisag_rossz"
    else:
        ki[CONF_GYAKORISAG] = gy
    try:
        nap = int(adat.get(CONF_NAP))
        if not 1 <= nap <= 31:
            raise ValueError
        ki[CONF_NAP] = nap
    except (ValueError, TypeError):
        hibak[CONF_NAP] = "nap_rossz"
    if gy in GYAKORISAG and gy != "havi":
        try:
            ho = int(adat.get(CONF_HONAP))
            if not 1 <= ho <= 12:
                raise ValueError
            ki[CONF_HONAP] = ho
        except (ValueError, TypeError):
            hibak[CONF_HONAP] = "honap_kell"
    mod = adat.get(CONF_FIZETESI_MOD)
    if mod not in FIZETESI_MOD:
        hibak[CONF_FIZETESI_MOD] = "fizetesi_mod_rossz"
    else:
        ki[CONF_FIZETESI_MOD] = mod
    try:
        tol = _d(adat.get(CONF_TOL)) or (ma or date.today()).replace(day=1)
        ki[CONF_TOL] = tol.isoformat()
    except ValueError:
        hibak[CONF_TOL] = "datum_rossz"
    return ki, hibak


def sorszam(kulcs: str, esedekesseg: date) -> str:
    """Az előállított számla sorszáma: tételenként és hónaponként egy."""
    return f"T-{kulcs}-{esedekesseg:%Y-%m}"


def szamla(t: dict[str, Any], esedekesseg: date) -> dict[str, Any]:
    """Az előállított számla a tárolt számlák formájában (szamla_import.szamla_meta + fizetési adatok)."""
    return {
        "kelte": esedekesseg.isoformat(), "osszeg": str(int(t[CONF_OSSZEG])), "tipus": "egyeb", "forras": FORRAS,
        "fajl": "", "idoszak": None, "utolso_valodi_allas": None, "hatarido": esedekesseg.isoformat(),
        "fizetesi_mod": FIZETESI_MOD[t[CONF_FIZETESI_MOD]], "auto_fizetes": t[CONF_FIZETESI_MOD] in AUTO_MODOK,
        "tetel": t[CONF_KULCS], "nev": t.get("nev") or "", "szolgaltato": t.get(CONF_SZOLGALTATO) or "",
    }


def _kivant(tetelek: list[dict[str, Any]], ma: date) -> dict[str, dict[str, Any]]:
    """A tételek szerint ma létező előállított számlák: a tol (legfeljebb VISSZA_HONAP hónapra vissza)-tól a folyó
    hónap végéig."""
    ki: dict[str, dict[str, Any]] = {}
    also = _honap_mulva(ma.replace(day=1), -VISSZA_HONAP)
    for t in tetelek:
        tol = _d(t.get(CONF_TOL)) or ma.replace(day=1)
        for e in esedekessegek(t, max(tol, also), _ho_vege(ma)):
            ki[sorszam(t[CONF_KULCS], e)] = szamla(t, e)
    return ki


def szinkron(tarolt: dict[str, Any], tetelek: list[dict[str, Any]], ma: date) -> bool:
    """Az előállított számlák igazítása a tételekhez. Vissza: változott-e valami (mentés kell)."""
    szamlak = tarolt.setdefault("szamlak", {})
    fizetesek = tarolt.get("fizetesek") or {}
    kivant = _kivant(tetelek, ma)
    valt = False

    def fagyott(s: str, x: dict[str, Any]) -> bool:
        return (_d(x.get("kelte")) or ma) <= ma or s in fizetesek

    for s, x in list(szamlak.items()):
        if x.get("forras") != FORRAS or fagyott(s, x):
            continue
        if s not in kivant:
            del szamlak[s]
            valt = True
        elif x != kivant[s]:
            szamlak[s] = kivant[s]
            valt = True
    for s, x in kivant.items():
        if s not in szamlak:
            szamlak[s] = x
            valt = True
    return valt


def esedekes(tetelek: list[dict[str, Any]], tarolt: dict[str, Any], ma: date) -> dict[str, Any] | None:
    """A fiók esedékessége a szamla_import.esedekes alakjában (ugyanazok a kulcsok): az e havi számlák (előállított és
    kézi) a kiállított rész, várható nincs (minden tétel előre ismert), a következő a legkorábbi jövőbeli esedékesség."""
    ho_eleje = ma.replace(day=1)
    ho_vege = _ho_vege(ma)
    e_havi = []
    for k, x in (tarolt.get("szamlak") or {}).items():
        kelte = _d(x.get("kelte"))
        if not kelte or not ho_eleje <= kelte <= ho_vege or x.get("tipus") == "storno":
            continue
        try:
            o = Decimal(str(x.get("osszeg")))
        except InvalidOperation:
            continue
        if o != 0:
            e_havi.append((kelte, o, k))
    e_havi.sort()
    kov = [(d, t) for t in tetelek if (d := kovetkezo(t, ma))]
    if not kov and not e_havi:
        return None
    kd = min((d for d, _ in kov), default=None)
    kiallitott = int(sum((o for _, o, _ in e_havi), Decimal(0)))
    return {
        "periodus_honap": 1,
        "kovetkezo_datum": kd,
        "kovetkezo_osszeg": sum(int(t[CONF_OSSZEG]) for d, t in kov if d == kd),
        "elmaradt": False,
        "e_havi_kiallitott": kiallitott,
        "e_havi_szamlak": [{"kelte": d.isoformat(), "osszeg": int(o), "sorszam": k} for d, o, k in e_havi],
        "e_havi_varhato": 0,
        "e_havi_osszesen": kiallitott,
    }


def tetel_lista(tetelek: list[dict[str, Any]], allapotok: dict[str, dict[str, Any]], ma: date) -> list[dict[str, Any]]:
    """Tételenként a megjelenítéshez (szenzor-attribútum, összesítés, panel): az alapadatok, a havi és éves díj, az e havi
    esedékesség és annak fizetési állapota, a következő esedékesség."""
    ki = []
    for t in sorted(tetelek, key=lambda x: (str(x.get("nev") or "").casefold(), x.get(CONF_KULCS, ""))):
        tol = _d(t.get(CONF_TOL))
        e_havi_d = next(iter(esedekessegek(t, max(ma.replace(day=1), tol) if tol else ma.replace(day=1), _ho_vege(ma))), None)
        s = sorszam(t[CONF_KULCS], e_havi_d) if e_havi_d else None
        al = (allapotok.get(s) or {}) if s else {}
        ki.append({
            "sid": t.get("sid"), "kulcs": t[CONF_KULCS], "nev": t.get("nev") or "", "szolgaltato": t.get(CONF_SZOLGALTATO) or "",
            "osszeg_ft": int(t[CONF_OSSZEG]), "gyakorisag": t[CONF_GYAKORISAG], "gyakorisag_honap": honapok(t[CONF_GYAKORISAG]),
            "nap": int(t[CONF_NAP]), "honap": t.get(CONF_HONAP), "fizetesi_mod": t[CONF_FIZETESI_MOD],
            "havi_ft": havi_atlag(t), "eves_ft": eves(t),
            "e_havi": e_havi_d is not None, "esedekes_datum": e_havi_d.isoformat() if e_havi_d else None,
            "kovetkezo_datum": (k.isoformat() if (k := kovetkezo(t, ma, ma_is=True)) else None),
            "sorszam": s, "fizetve": bool(al.get("fizetve")), "fizetve_datum": al.get("datum") if al.get("fizetve") else None,
            "fizetve_forras": al.get("forras"), "lejart": bool(al.get("lejart")),
        })
    return ki
