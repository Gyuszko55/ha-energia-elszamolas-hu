"""2.14.0 – pénztárkönyv-szemlélet: egy számla abba a hónapba tartozik, amikor kifizették.

Háztartásban nem a számla kelte (és nem a fizetési határideje) a költség hónapja, hanem a kifizetés napja: a
hónap 30-án kifizetett, 2-i határidejű számla az adott hónap kiadása. A határidő csak arra kell, hogy látszódjon, nincs-e
késésben a fizetés (fizetes.allapot „lejart”).

Egy számla hónapja:
- kifizetett: a kifizetés napjának hónapja (kézi jelölés, Díjnet, csoportos beszedés / bankkártya a határidő napján,
  állandó átutalás napja – a fizetes.allapot „datum”-a); dátum nélküli „fizetve” jelölésnél a határidő, ennek híján a kelte;
- kifizetetlen és friss (a határideje – ennek híján a kelte – a legutóbbi `NAPOK` napon belül vagy később): a fizetési
  határidő hónapja (állandó átutalásnál az átutalás napjáé), ha az későbbi hónap (2.17.0); különben – e havi határidő,
  lejárt vagy határidő nélküli – a mostani hónap;
- kifizetetlen, régebbi (a fizetésről nincs adat, pl. a Díjnet előtti számlák): feltételezzük, hogy határidőre kifizették
  – a határidő, ennek híján a kelte hónapja;
- nincs fizetendő (nulla / mínusz, túlfizetésből rendezett, stornó): nem mozgott pénz – a kelte hónapja, a havi
  „fizetendő” összegben nem szerepel;
- később sztornózott, de a sztornó előtt ténylegesen kifizetett számla (2.17.0): a kifizetés hónapjában számít – a pénz
  akkor ment ki, a helyette kiállított számla már csak a különbözetről szól;
- lezárt (megszüntetett) fiók mínuszos végszámlája (2.17.0): valódi visszatérítés, mínuszként számít – a jóváírás
  napjának, ennek híján a határidőnek (vagy a keltének) a hónapjában. Más mínuszos számla nem számít.

Tiszta Python, Home Assistant-import nélkül.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

NAPOK = 90  # a fizetes.osszesito ablaka: ennél régebbi kifizetetlen számláról nem feltételezünk tartozást


def _d(x: Any) -> date | None:
    if not x:
        return None
    return x if isinstance(x, date) else date.fromisoformat(str(x)[:10])


def _ho(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def visszaterites(szamla: dict[str, Any], allapot: dict[str, Any] | None, megszunt: dict[str, Any] | None) -> bool:
    """2.17.0: lezárt (megszüntetett) fiók mínuszos végszámlája – a lezárás napján vagy utána kelt, nem stornó."""
    kelte, veg = _d(szamla.get("kelte")), _d((megszunt or {}).get("datum"))
    if kelte is None or veg is None or kelte < veg or szamla.get("tipus") == "storno" or (allapot or {}).get("sztornozva"):
        return False
    return _osszeg(szamla, allapot) < 0


def fizetett_sztorno(szamla: dict[str, Any], allapot: dict[str, Any] | None) -> bool:
    """2.17.0: utóbb sztornózott, de (kézi jelölés vagy a Díjnet szerint) kifizetett számla – valódi kiadás."""
    a = allapot or {}
    return bool(a.get("sztornozva") and szamla.get("tipus") != "storno" and a.get("fizetve") and a.get("datum")
                and a.get("forras") in ("kezi", "dijnet") and _osszeg(szamla, a) > 0)


def besorolas(szamla: dict[str, Any], allapot: dict[str, Any] | None, ma: date,
              megszunt: dict[str, Any] | None = None) -> tuple[str | None, str]:
    """A számla pénztári hónapja (ÉÉÉÉ-HH) és a jellege: kifizetve | nyitott | feltetelezett | nincs_fizetendo.
    megszunt: a fiók lezárása ({datum}), ha megszüntették. Kelte nélküli számlánál (None, …)."""
    kelte = _d(szamla.get("kelte"))
    a = allapot or {}
    hatarido = _d(a.get("hatarido") or szamla.get("hatarido"))
    if visszaterites(szamla, a, megszunt):
        nap = (_d(a.get("datum")) if a.get("fizetve") else None) or hatarido or kelte
        return _ho(nap), "kifizetve" if a.get("fizetve") or nap <= ma else "nyitott"
    if fizetett_sztorno(szamla, a):
        return _ho(_d(a["datum"])), "kifizetve"
    if szamla.get("tipus") == "storno" or a.get("nincs_fizetendo") or a.get("sztornozva"):
        return (_ho(kelte) if kelte else None), "nincs_fizetendo"
    if a.get("fizetve"):
        nap = _d(a.get("datum")) or hatarido or kelte
        return (_ho(nap) if nap else None), "kifizetve"
    ref = hatarido or kelte
    if ref is None:
        return None, "nyitott"
    if ref >= ma - timedelta(days=NAPOK):
        # a jövő hónapban esedékes (vagy a jövő hónapra előállított tételdíj) ott, minden más most fizetendő
        esedekes = _d(a.get("utemezett")) or hatarido
        for nap in (esedekes, kelte):
            if nap and nap > _ho_vege(ma):
                return _ho(nap), "nyitott"
        return _ho(ma), "nyitott"
    return _ho(ref), "feltetelezett"


def _ho_vege(d: date) -> date:
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)


def _osszeg(szamla: dict[str, Any], allapot: dict[str, Any] | None) -> int:
    """A ténylegesen fizetendő (a fizetes.allapot „osszeg”-e – MVM közös folyószámlánál a tételekkel), különben a számla összege."""
    o = (allapot or {}).get("osszeg")
    if o is None:
        try:
            o = int(float(str(szamla.get("osszeg"))))
        except (TypeError, ValueError):
            o = 0
    return int(o)


def havi_osszeg(szamla: dict[str, Any], allapot: dict[str, Any] | None, jelleg: str) -> int:
    """2.17.0: ennyivel számít a számla a hónapjában – a nincs fizetendő (nulla, mínusz, stornó) nullával."""
    return 0 if jelleg == "nincs_fizetendo" else _osszeg(szamla, allapot)


def honap(szamlak: dict[str, dict[str, Any]], allapotok: dict[str, dict[str, Any]], ma: date,
          kihagy: set[str] | frozenset[str] = frozenset(), nem_szamlazott: int = 0,
          megszunt: dict[str, Any] | None = None) -> dict[str, Any]:
    """A fiók mostani hónapja pénztárkönyv szerint: az e hónapban kifizetett és az e hónapban fizetendő (e havi határidejű
    vagy lejárt), még kifizetetlen számlák, valamint a még nem érkezett (becsült) összeg. osszesen = kifizetett + kifizetetlen + még nem érkezett."""
    ho = _ho(ma)
    kifizetett, nyitott = [], []
    for k, x in (szamlak or {}).items():
        a = allapotok.get(k)
        if (k in kihagy and not fizetett_sztorno(x, a)) or not x.get("kelte"):
            continue
        h, jelleg = besorolas(x, a, ma, megszunt)
        if h != ho or jelleg not in ("kifizetve", "nyitott"):
            continue
        sor = {"sorszam": k, "kelte": str(x["kelte"])[:10], "osszeg": _osszeg(x, a),
               "hatarido": (a or {}).get("hatarido") or x.get("hatarido"), "nev": x.get("nev") or None}
        if jelleg == "kifizetve":
            kifizetett.append(sor | {"datum": (a or {}).get("datum"), "forras": (a or {}).get("forras")})
        else:
            nyitott.append(sor | {"lejart": bool((a or {}).get("lejart"))})
    kifizetett.sort(key=lambda s: (s.get("datum") or s["kelte"], s["sorszam"]))
    nyitott.sort(key=lambda s: (s.get("hatarido") or s["kelte"], s["sorszam"]))
    kf, ny = sum(s["osszeg"] for s in kifizetett), sum(s["osszeg"] for s in nyitott)
    return {"ho": ho, "kifizetett": kifizetett, "nyitott": nyitott, "kifizetett_ft": kf, "nyitott_ft": ny,
            "nem_szamlazott_ft": int(nem_szamlazott or 0), "osszesen": kf + ny + int(nem_szamlazott or 0)}
