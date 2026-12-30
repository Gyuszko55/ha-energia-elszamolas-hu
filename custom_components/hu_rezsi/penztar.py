"""2.14.0 – pénztárkönyv-szemlélet: egy számla abba a hónapba tartozik, amikor kifizették.

Háztartásban nem a számla kelte (és nem a fizetési határideje) a költség hónapja, hanem a kifizetés napja: a
hónap 30-án kifizetett, 2-i határidejű számla az adott hónap kiadása. A határidő csak arra kell, hogy látszódjon, nincs-e
késésben a fizetés (fizetes.allapot „lejart”).

Egy számla hónapja:
- kifizetett: a kifizetés napjának hónapja (kézi jelölés, Díjnet, csoportos beszedés / bankkártya a határidő napján,
  állandó átutalás napja – a fizetes.allapot „datum”-a); dátum nélküli „fizetve” jelölésnél a határidő, ennek híján a kelte;
- kifizetetlen és friss (a határideje – ennek híján a kelte – a legutóbbi `NAPOK` napon belül vagy később): a mostani
  hónap – ebben a hónapban kell kifizetni, akármikor jár le;
- kifizetetlen, régebbi (a fizetésről nincs adat, pl. a Díjnet előtti számlák): feltételezzük, hogy határidőre kifizették
  – a határidő, ennek híján a kelte hónapja;
- nincs fizetendő (nulla / mínusz, túlfizetésből rendezett, stornó): nem mozgott pénz – a kelte hónapja, a havi
  „fizetendő” összegben nem szerepel.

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


def besorolas(szamla: dict[str, Any], allapot: dict[str, Any] | None, ma: date) -> tuple[str | None, str]:
    """A számla pénztári hónapja (ÉÉÉÉ-HH) és a jellege: kifizetve | nyitott | feltetelezett | nincs_fizetendo.
    Kelte nélküli számlánál (None, …)."""
    kelte = _d(szamla.get("kelte"))
    a = allapot or {}
    hatarido = _d(a.get("hatarido") or szamla.get("hatarido"))
    if szamla.get("tipus") == "storno" or a.get("nincs_fizetendo") or a.get("sztornozva"):
        return (_ho(kelte) if kelte else None), "nincs_fizetendo"
    if a.get("fizetve"):
        nap = _d(a.get("datum")) or hatarido or kelte
        return (_ho(nap) if nap else None), "kifizetve"
    ref = hatarido or kelte
    if ref is None:
        return None, "nyitott"
    if ref >= ma - timedelta(days=NAPOK):
        # a mostani hónapban kell kifizetni (a jövő hónapra előállított tételdíj nem: az ott marad)
        if kelte and kelte > _ho_vege(ma):
            return _ho(kelte), "nyitott"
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


def honap(szamlak: dict[str, dict[str, Any]], allapotok: dict[str, dict[str, Any]], ma: date,
          kihagy: set[str] | frozenset[str] = frozenset(), nem_szamlazott: int = 0) -> dict[str, Any]:
    """A fiók mostani hónapja pénztárkönyv szerint: az e hónapban kifizetett és a még kifizetetlen számlák, valamint a
    még nem érkezett (becsült) összeg. osszesen = kifizetett + kifizetetlen + még nem érkezett."""
    ho = _ho(ma)
    kifizetett, nyitott = [], []
    for k, x in (szamlak or {}).items():
        if k in kihagy or not x.get("kelte"):
            continue
        a = allapotok.get(k)
        h, jelleg = besorolas(x, a, ma)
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
