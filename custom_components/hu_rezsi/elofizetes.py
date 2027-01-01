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

Deviza (2.13.0): a tétel összege lehet más pénznemben (pl. EUR). A forint az MNB hivatalos középárfolyamából jön
(`arf(penznem, nap)` → (Ft/egység, az árfolyam napja) vagy None; a lekérés az `arfolyam` modulban): a még el nem esett
díj a legutóbbi árfolyammal becsült, az elesett az esedékesség napján érvényes árfolyamon áll meg (ha az akkor még nem
volt meg, az első adandó alkalommal arra igazodik). A valódi terhelt forint kézzel megadható (`tarolt["tetel_terhelt"]`
sorszám → Ft) – az felülírja az árfolyamból számoltat.

Tiszta Python, Home Assistant-import nélkül (a tesztek a csomag mappájából közvetlenül töltik).
"""

from __future__ import annotations

import re
import uuid
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, Callable

FORRAS = "tetel"
GYAKORISAG: dict[str, int] = {"havi": 1, "negyedeves": 3, "feleves": 6, "eves": 12}
FIZETESI_MOD: dict[str, str] = {"beszedes": "csoportos beszedés", "kartya": "bankkártya", "atutalas": "átutalás"}
AUTO_MODOK = frozenset({"beszedes", "kartya"})
VISSZA_HONAP = 13  # az előállított számlák ablaka a múltba (a felvételkor legfeljebb ennyi hónapra vissza)
HUF = "HUF"
# 2.13.0: választható pénznemek (az MNB napi árfolyamlistájából a gyakoriak); a HUF az alap
PENZNEMEK: tuple[str, ...] = (HUF, "EUR", "USD", "GBP", "CHF", "CZK", "PLN", "RON", "SEK", "NOK", "DKK", "JPY", "CAD",
                              "AUD", "CNY", "TRY")
Arf = Callable[[str, date], "tuple[Decimal, date] | None"]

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
CONF_PENZNEM = "penznem"
TERHELT = "tetel_terhelt"  # tarolt-kulcs: sorszám → a valódi terhelt forint (devizás tételnél kézzel)
# 2.14.0: tarolt-kulcs: az előállított számla sorszáma → a biztosítói díjértesítő (e-mail) adatai
# {sorszam (a valódi számla sorszáma), osszeg, hatarido, kelte} – az értesítő összege és határideje az irányadó
ERTESITO = "tetel_ertesito"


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


def penznem(t: dict[str, Any]) -> str:
    return str(t.get(CONF_PENZNEM) or HUF)


def devizas(t: dict[str, Any]) -> bool:
    return penznem(t) != HUF


def ft(t: dict[str, Any], nap: date | None = None, arf: Arf | None = None) -> int | None:
    """Egy esedékesség forintban: forintos tételnél az összeg, devizásnál az összeg × a nap (jövőnél a legutóbbi)
    árfolyama; árfolyam híján None."""
    if not devizas(t):
        return int(Decimal(str(t[CONF_OSSZEG])))
    a = arf(penznem(t), nap or date.today()) if arf else None
    return int((Decimal(str(t[CONF_OSSZEG])) * a[0]).quantize(Decimal(1))) if a else None


def havi_atlag(t: dict[str, Any], arf: Arf | None = None, ma: date | None = None) -> int | None:
    """A tétel havi terhe (az éves díj tizenketted része), egész forintra kerekítve (devizásnál a mai árfolyamon)."""
    f = ft(t, ma, arf)
    return None if f is None else int((Decimal(f) / honapok(t[CONF_GYAKORISAG])).quantize(Decimal(1)))


def eves(t: dict[str, Any], arf: Arf | None = None, ma: date | None = None) -> int | None:
    """A tétel egy évre eső díja forintban."""
    f = ft(t, ma, arf)
    return None if f is None else int(Decimal(f) * 12 / honapok(t[CONF_GYAKORISAG]))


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
    pn = str(adat.get(CONF_PENZNEM) or HUF).upper()
    if pn not in PENZNEMEK:
        hibak[CONF_PENZNEM] = "penznem_rossz"
    elif pn != HUF:
        ki[CONF_PENZNEM] = pn
    try:
        osszeg = Decimal(str(adat.get(CONF_OSSZEG)).replace(" ", "").replace("\u00a0", "").replace(",", "."))
        if not osszeg.is_finite() or osszeg <= 0:
            raise InvalidOperation
        if pn not in (HUF,) and pn in PENZNEMEK:
            # devizában két tizedes (centre kerekítve), szövegként tárolva – a subentry-adat JSON
            if osszeg.quantize(Decimal("0.01")) <= 0:
                raise InvalidOperation
            ki[CONF_OSSZEG] = str(osszeg.quantize(Decimal("0.01")))
        else:
            ki[CONF_OSSZEG] = int(osszeg.quantize(Decimal(1)))
            if ki[CONF_OSSZEG] <= 0:
                raise InvalidOperation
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


def szamla(t: dict[str, Any], esedekesseg: date, arf: Arf | None = None, terhelt: int | None = None,
           ertesito: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Az előállított számla a tárolt számlák formájában (szamla_import.szamla_meta + fizetési adatok). Devizás tételnél
    az árfolyammal (vagy a kézzel megadott terhelt forinttal); árfolyam és terhelt összeg híján None (nem készül).
    ertesito (2.14.0): a biztosítói díjértesítő adatai – az összege és a határideje felülírja a tételét."""
    if ertesito:
        return ertesito_alkalmaz({
            "kelte": esedekesseg.isoformat(), "osszeg": str(int(t[CONF_OSSZEG])) if not devizas(t) else "0", "tipus": "egyeb",
            "forras": FORRAS, "fajl": "", "idoszak": None, "utolso_valodi_allas": None, "hatarido": esedekesseg.isoformat(),
            "fizetesi_mod": FIZETESI_MOD[t[CONF_FIZETESI_MOD]], "auto_fizetes": t[CONF_FIZETESI_MOD] in AUTO_MODOK,
            "tetel": t[CONF_KULCS], "nev": t.get("nev") or "", "szolgaltato": t.get(CONF_SZOLGALTATO) or "",
        }, ertesito)
    dev: dict[str, Any] = {}
    if devizas(t):
        a = arf(penznem(t), esedekesseg) if arf else None
        if a is None and terhelt is None:
            return None
        dev = {"deviza": str(t[CONF_OSSZEG]), "penznem": penznem(t),
               "arfolyam": str(a[0]) if a else None, "arfolyam_datum": a[1].isoformat() if a else None}
        osszeg = terhelt if terhelt is not None else int((Decimal(str(t[CONF_OSSZEG])) * a[0]).quantize(Decimal(1)))
        if terhelt is not None:
            dev["terhelt"] = True
    else:
        osszeg = int(t[CONF_OSSZEG])
    return {
        "kelte": esedekesseg.isoformat(), "osszeg": str(int(osszeg)), "tipus": "egyeb", "forras": FORRAS,
        "fajl": "", "idoszak": None, "utolso_valodi_allas": None, "hatarido": esedekesseg.isoformat(),
        "fizetesi_mod": FIZETESI_MOD[t[CONF_FIZETESI_MOD]], "auto_fizetes": t[CONF_FIZETESI_MOD] in AUTO_MODOK,
        "tetel": t[CONF_KULCS], "nev": t.get("nev") or "", "szolgaltato": t.get(CONF_SZOLGALTATO) or "", **dev,
    }


def ertesito_alkalmaz(x: dict[str, Any], e: dict[str, Any]) -> dict[str, Any]:
    """2.14.0: a díjértesítő adatai az előállított számlán: a valódi összeg (forintban), a határidő és a valódi számla
    sorszáma (ertesito_sorszam). A kelte (az esedékesség) marad: a sorszám és a hónap-besorolás nem változik."""
    uj = {k: v for k, v in x.items() if k not in ("deviza", "penznem", "arfolyam", "arfolyam_datum", "terhelt")}
    uj["osszeg"] = str(int(e["osszeg"]))
    if e.get("hatarido"):
        uj["hatarido"] = str(e["hatarido"])[:10]
    if e.get("sorszam"):
        uj["ertesito_sorszam"] = str(e["sorszam"])
    return uj


def _szavak(x: str) -> set[str]:
    return {w for w in re.findall(r"[0-9a-záéíóöőúüű]{3,}", (x or "").lower()) if w not in _ALTALANOS}


_ALTALANOS = frozenset({"biztosító", "biztosito", "zrt", "nyrt", "egyesület", "biztosítás", "biztositas", "kft"})


def ertesito_tetel(tetelek: list[dict[str, Any]], adat: dict[str, Any]) -> tuple[dict[str, Any], date] | None:
    """2.14.0: a biztosítói díjértesítő (e-mail) tétele és az az esedékessége, amelyikről szól. A tétel: a nevében vagy
    a szolgáltatójában szerepel a kötvényszám, ennek híján a biztosító neve (pl. „Generali”); több ilyen tételnél az
    összeg, majd a határidőhöz legközelebbi esedékesség dönt. Az esedékesség a határidőhöz legközelebbi (±62 napon
    belül). Nem egyértelmű vagy nincs ilyen tétel: None (ilyenkor nem találgatunk)."""
    hatarido = _d(adat.get("hatarido"))
    if hatarido is None:
        return None
    kotveny = re.sub(r"\D", "", str(adat.get("kotveny") or ""))
    nev = _szavak(str(adat.get("biztosito") or ""))

    def szoveg(t: dict[str, Any]) -> str:
        return f"{t.get('nev') or ''} {t.get(CONF_SZOLGALTATO) or ''}"

    jeloltek = [t for t in tetelek if kotveny and len(kotveny) >= 5 and kotveny in re.sub(r"\D", "", szoveg(t))]
    if not jeloltek and nev:
        jeloltek = [t for t in tetelek if nev & _szavak(szoveg(t))]
    if not jeloltek:
        return None

    def legkozelebbi(t: dict[str, Any]) -> date | None:
        tol = _d(t.get(CONF_TOL))
        e = [x for x in esedekessegek(t, hatarido - timedelta(days=62), hatarido + timedelta(days=62)) if not tol or x >= tol.replace(day=1)]
        return min(e, key=lambda x: (abs((x - hatarido).days), x)) if e else None

    parok = [(t, e) for t in jeloltek if (e := legkozelebbi(t)) is not None]
    if len(parok) > 1:
        osszeg = adat.get("osszeg")
        egyezo = [(t, e) for t, e in parok if not devizas(t) and osszeg is not None and int(t[CONF_OSSZEG]) == int(osszeg)]
        parok = egyezo or parok
    if len(parok) > 1:
        tav = sorted(parok, key=lambda p: abs((p[1] - hatarido).days))
        if abs((tav[0][1] - hatarido).days) == abs((tav[1][1] - hatarido).days):
            return None
        parok = tav[:1]
    return parok[0] if parok else None


def ertesito_rogzites(tarolt: dict[str, Any], tetelek: list[dict[str, Any]], adat: dict[str, Any]) -> str | None:
    """2.14.0: a díjértesítő rögzítése a tétel esedékességéhez (tarolt[ERTESITO]); a szinkron az előállított számlára
    viszi. Vissza: az előállított számla sorszáma, vagy None (nincs egyértelmű tétel)."""
    talalt = ertesito_tetel(tetelek, adat)
    if talalt is None:
        return None
    t, e = talalt
    s = sorszam(t[CONF_KULCS], e)
    tarolt.setdefault(ERTESITO, {})[s] = {"sorszam": str(adat.get("sorszam") or ""), "osszeg": int(adat["osszeg"]),
                                          "hatarido": str(adat.get("hatarido") or "")[:10] or None,
                                          "kelte": str(adat.get("kelte") or "")[:10] or None}
    return s


def legkorabbi(tetelek: list[dict[str, Any]], ma: date) -> date:
    """A legkorábbi nap, amelyre előállított számla készülhet (az árfolyam-lekérés kezdete)."""
    also = _honap_mulva(ma.replace(day=1), -VISSZA_HONAP)
    return max(also, min((_d(t.get(CONF_TOL)) or ma.replace(day=1) for t in tetelek), default=ma.replace(day=1)))


def _kivant(tetelek: list[dict[str, Any]], ma: date, arf: Arf | None = None,
            terhelt: dict[str, Any] | None = None, ertesito: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """A tételek szerint ma létező előállított számlák: a tol (legfeljebb VISSZA_HONAP hónapra vissza)-tól a folyó
    hónap végéig."""
    ki: dict[str, dict[str, Any]] = {}
    also = _honap_mulva(ma.replace(day=1), -VISSZA_HONAP)
    terhelt, ertesito = terhelt or {}, ertesito or {}
    for t in tetelek:
        tol = _d(t.get(CONF_TOL)) or ma.replace(day=1)
        for e in esedekessegek(t, max(tol, also), _ho_vege(ma)):
            s = sorszam(t[CONF_KULCS], e)
            if (x := szamla(t, e, arf, terhelt.get(s), ertesito.get(s))) is not None:
                ki[s] = x
    return ki


def _deviza_igazit(x: dict[str, Any], kelte: date, arf: Arf | None, terhelt: Any) -> dict[str, Any] | None:
    """Az elesett (befagyott) devizás számla forintja: a kézi terhelt összeg, ennek híján az esedékesség napján érvényes
    árfolyam (ha az a számla készültekor még nem volt meg). Vissza: az új számla, vagy None, ha nem kell változtatni."""
    if terhelt is not None:
        uj = {**x, "osszeg": str(int(terhelt)), "terhelt": True}
    else:
        a = arf(x["penznem"], kelte) if arf else None
        if a is None:
            return None
        uj = {k: v for k, v in x.items() if k != "terhelt"}
        uj.update(osszeg=str(int((Decimal(str(x["deviza"])) * a[0]).quantize(Decimal(1)))),
                  arfolyam=str(a[0]), arfolyam_datum=a[1].isoformat())
    return None if uj == x else uj


def szinkron(tarolt: dict[str, Any], tetelek: list[dict[str, Any]], ma: date, arf: Arf | None = None) -> bool:
    """Az előállított számlák igazítása a tételekhez. Vissza: változott-e valami (mentés kell)."""
    szamlak = tarolt.setdefault("szamlak", {})
    fizetesek = tarolt.get("fizetesek") or {}
    terhelt = tarolt.get(TERHELT) or {}
    ertesito = tarolt.get(ERTESITO) or {}
    kivant = _kivant(tetelek, ma, arf, terhelt, ertesito)
    valt = False

    def fagyott(s: str, x: dict[str, Any]) -> bool:
        return (_d(x.get("kelte")) or ma) <= ma or s in fizetesek

    for s, x in list(szamlak.items()):
        if x.get("forras") != FORRAS:
            continue
        if fagyott(s, x):
            # 2.14.0: a befagyott számlára utólag érkezett díjértesítő is rákerül (összeg, határidő, sorszám)
            if s in ertesito:
                if (uj := ertesito_alkalmaz(x, ertesito[s])) != x:
                    szamlak[s] = uj
                    valt = True
                continue
            # 2.13.0: a befagyott devizás díj forintja még igazodik (esedékesség napi árfolyam / kézi terhelt összeg)
            if x.get("penznem") and (uj := _deviza_igazit(x, _d(x.get("kelte")) or ma, arf, terhelt.get(s))) is not None:
                szamlak[s] = uj
                valt = True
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


def esedekes(tetelek: list[dict[str, Any]], tarolt: dict[str, Any], ma: date, arf: Arf | None = None) -> dict[str, Any] | None:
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
        "kovetkezo_osszeg": sum(f for d, t in kov if d == kd and (f := ft(t, d, arf)) is not None),
        "elmaradt": False,
        "e_havi_kiallitott": kiallitott,
        "e_havi_szamlak": [{"kelte": d.isoformat(), "osszeg": int(o), "sorszam": k} for d, o, k in e_havi],
        "e_havi_varhato": 0,
        "e_havi_osszesen": kiallitott,
    }


def tetel_lista(tetelek: list[dict[str, Any]], allapotok: dict[str, dict[str, Any]], ma: date, arf: Arf | None = None,
                szamlak: dict[str, dict[str, Any]] | None = None, honap: date | None = None) -> list[dict[str, Any]]:
    """honap (2.17.0): egy másik hónap (a kártya lapozásához) – az „e havi” mezők arra szólnak; múlt hónapban csak az a
    tétel esedékes, amelyikről számla készült, a jövőben az ütemezés szerint. Alapból a mostani hónap.
    Tételenként a megjelenítéshez (szenzor-attribútum, összesítés, panel): az alapadatok, a havi és éves díj, az e havi
    esedékesség és annak fizetési állapota, a következő esedékesség. Devizás tételnél az `osszeg_ft` az e havi díj
    forintja (ha van), különben a mai árfolyamon becsült; mellette `penznem`, `osszeg` (devizában), `arfolyam`."""
    ki = []
    szamlak = szamlak or {}
    eleje = (honap or ma).replace(day=1)
    masik = eleje != ma.replace(day=1)
    innen = eleje if masik else ma  # a következő esedékességet ettől keressük
    for t in sorted(tetelek, key=lambda x: (str(x.get("nev") or "").casefold(), x.get(CONF_KULCS, ""))):
        tol, kov_tol = _d(t.get(CONF_TOL)), innen
        e_havi_d = next(iter(esedekessegek(t, max(eleje, tol) if tol else eleje, _ho_vege(eleje))), None)
        if masik and eleje < ma and e_havi_d and sorszam(t[CONF_KULCS], e_havi_d) not in szamlak:
            e_havi_d, kov_tol = None, _honap_mulva(eleje, 1)  # nem volt díj: a következő a hónap után
        s = sorszam(t[CONF_KULCS], e_havi_d) if e_havi_d else None
        al = (allapotok.get(s) or {}) if s else {}
        dev: dict[str, Any] = {}
        osszeg_ft = ft(t, ma, arf)
        kov_ft = osszeg_ft  # a következő díj: devizásnál a mai árfolyamon
        if masik and s in szamlak and not devizas(t):
            osszeg_ft = int(Decimal(str(szamlak[s]["osszeg"])))  # az akkori díj
        if devizas(t):
            x = szamlak.get(s) if s else None
            a = arf(penznem(t), ma) if arf else None
            if x is not None:
                osszeg_ft = int(x["osszeg"])
            dev = {"penznem": penznem(t), "osszeg": float(Decimal(str(t[CONF_OSSZEG]))),
                   "arfolyam": float((x or {}).get("arfolyam") or (a[0] if a else 0)) or None,
                   "arfolyam_datum": (x or {}).get("arfolyam_datum") or (a[1].isoformat() if a else None),
                   "terhelt": bool((x or {}).get("terhelt")), "arfolyam_hiba": osszeg_ft is None}
        ki.append({
            "sid": t.get("sid"), "kulcs": t[CONF_KULCS], "nev": t.get("nev") or "", "szolgaltato": t.get(CONF_SZOLGALTATO) or "",
            "osszeg_ft": osszeg_ft, "kovetkezo_osszeg_ft": kov_ft, "gyakorisag": t[CONF_GYAKORISAG], "gyakorisag_honap": honapok(t[CONF_GYAKORISAG]),
            "nap": int(t[CONF_NAP]), "honap": t.get(CONF_HONAP), "fizetesi_mod": t[CONF_FIZETESI_MOD],
            "havi_ft": havi_atlag(t, arf, ma), "eves_ft": eves(t, arf, ma), **dev,
            "e_havi": e_havi_d is not None, "esedekes_datum": e_havi_d.isoformat() if e_havi_d else None,
            "kovetkezo_datum": (k.isoformat() if (k := kovetkezo(t, kov_tol, ma_is=True)) else None),
            "sorszam": s, "fizetve": bool(al.get("fizetve")), "fizetve_datum": al.get("datum") if al.get("fizetve") else None,
            "fizetve_forras": al.get("forras"), "lejart": bool(al.get("lejart")),
        })
    # 2.17.0: az ütemezés szerint – elöl az e havi esedékességek napja, utánuk a többi a következő esedékességével
    # (azonos napon név szerint, a bejárás sorrendjében); a lejárt (nincs több esedékessége) a végén.
    return sorted(ki, key=lambda x: (not x["e_havi"], x["esedekes_datum"] or x["kovetkezo_datum"] or "9999"))
