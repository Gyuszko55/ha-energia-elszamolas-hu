"""2.13.0: devizás előfizetési tétel (MNB-árfolyam) és az árfolyam-modul. Kitalált adatokkal, hálózat nélkül."""
from datetime import date, datetime
from decimal import Decimal

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import arfolyam as A
import elofizetes as E

MA = date(2026, 12, 10)
NAPOK = {"2026-12-01": {"EUR": "400"}, "2026-12-04": {"EUR": "402.5", "JPY": "2.5"}, "2026-12-09": {"EUR": "405"}}


def arf(pn, nap):
    return A.keres(NAPOK, pn, nap)


def _t(**o):
    return {"kulcs": "k1", "nev": "Felhő", "osszeg": "10.00", "penznem": "EUR", "gyakorisag": "havi", "nap": 5,
            "fizetesi_mod": "kartya", "tol": "2026-11-01"} | o


def test_mnb_valasz_feldolgozasa():
    xml = ('<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body><GetExchangeRatesResponse '
           'xmlns="http://www.mnb.hu/webservices/"><GetExchangeRatesResult>&lt;MNBExchangeRates&gt;&lt;Day date="2026-12-23"&gt;'
           '&lt;Rate unit="1" curr="EUR"&gt;366,98000&lt;/Rate&gt;&lt;Rate unit="100" curr="JPY"&gt;212,28&lt;/Rate&gt;'
           '&lt;/Day&gt;&lt;/MNBExchangeRates&gt;</GetExchangeRatesResult></GetExchangeRatesResponse></s:Body></s:Envelope>')
    assert A.feldolgoz(xml) == {"2026-12-23": {"EUR": "366.98", "JPY": "2.1228"}}
    for rossz in ("<html>hiba</html>", xml.replace("366,98000", "-1"), xml.replace("366,98000", "abc"),
                  xml.replace('date="2026-12-23"', 'date="x"'), xml.replace("MNBExchangeRates", "Mas")):
        try:
            A.feldolgoz(rossz)
        except ValueError:
            continue
        raise AssertionError(rossz[:60])
    assert "<currencyNames>EUR,USD</currencyNames>" in A.keres_xml(date(2026, 1, 1), date(2026, 1, 2), ["USD", "EUR"])


def test_arfolyam_keresese_napra():
    assert arf("EUR", date(2026, 12, 6)) == (Decimal("402.5"), date(2026, 12, 4))  # hétvége: az előző közzététel
    assert arf("EUR", date(2026, 12, 9)) == (Decimal("405"), date(2026, 12, 9))
    assert arf("EUR", date(2027, 1, 5))[1] == date(2026, 12, 9)  # jövő: a legutóbbi
    assert arf("EUR", date(2026, 11, 1))[1] == date(2026, 12, 1)  # a tár eleje előtt: az első
    assert arf("USD", MA) is None


def test_ervenyesites_devizaban():
    ki, h = E.ervenyesit({"osszeg": "12,999", "penznem": "eur", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya"}, MA)
    assert not h and ki["penznem"] == "EUR" and ki["osszeg"] == "13.00"
    ki, h = E.ervenyesit({"osszeg": "4490.4", "penznem": "HUF", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya"}, MA)
    assert not h and "penznem" not in ki and ki["osszeg"] == 4490
    _, h = E.ervenyesit({"osszeg": 5, "penznem": "XYZ", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya"}, MA)
    assert h == {"penznem": "penznem_rossz"}
    _, h = E.ervenyesit({"osszeg": "0.001", "penznem": "EUR", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya"}, MA)
    assert h == {"osszeg": "osszeg_rossz"}  # 0,001 → 0,00: nem pozitív
    assert E.ervenyesit({"osszeg": "0.4", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya"}, MA)[1] == {"osszeg": "osszeg_rossz"}


def test_szamla_es_atlag_arfolyammal():
    t = _t()
    x = E.szamla(t, date(2026, 12, 5), arf)
    assert x["osszeg"] == "4025" and x["deviza"] == "10.00" and x["penznem"] == "EUR" and x["arfolyam_datum"] == "2026-12-04"
    assert E.szamla(t, date(2026, 12, 5), None) is None  # árfolyam nélkül nem készül
    assert E.szamla(t, date(2026, 12, 5), None, terhelt=4100)["osszeg"] == "4100"
    assert E.havi_atlag(_t(gyakorisag="eves", honap=3, osszeg="120.00"), arf, MA) == 4050  # 120 × 405 / 12
    assert E.havi_atlag(t, None, MA) is None
    assert E.ft(_t(penznem=None, osszeg=990), MA) == 990


def test_szinkron_befagyott_dij_az_esedekesseg_napi_arfolyamra_igazodik():
    t = _t(nap=9)
    tarolt = {}
    regi = {"2026-12-01": {"EUR": "400"}}
    # dec. 8-án: a dec. 9-i díj még jövőbeli → a legutóbbi (dec. 1.) árfolyam
    assert E.szinkron(tarolt, [t], date(2026, 12, 8), lambda p, n: A.keres(regi, p, n))
    assert tarolt["szamlak"]["T-k1-2026-12"]["osszeg"] == "4000"
    # dec. 9-én befagy; a dec. 9-i árfolyam megjött → arra igazodik, egyszer
    assert E.szinkron(tarolt, [t], date(2026, 12, 9), arf)
    x = tarolt["szamlak"]["T-k1-2026-12"]
    assert x["osszeg"] == "4050" and x["arfolyam_datum"] == "2026-12-09"
    assert not E.szinkron(tarolt, [t], date(2026, 12, 10), arf)
    # a tétel későbbi módosítása az elesett díjat nem írja át (csak az árfolyamot igazítaná)
    assert not E.szinkron(tarolt, [_t(nap=9, osszeg="99.00")], date(2026, 12, 10), arf)
    assert tarolt["szamlak"]["T-k1-2026-12"]["deviza"] == "10.00"
    # kézi terhelt összeg felülírja; törlésekor vissza az árfolyamhoz
    tarolt[E.TERHELT] = {"T-k1-2026-12": 4111}
    assert E.szinkron(tarolt, [t], date(2026, 12, 10), arf)
    assert tarolt["szamlak"]["T-k1-2026-12"]["osszeg"] == "4111" and tarolt["szamlak"]["T-k1-2026-12"]["terhelt"]
    tarolt[E.TERHELT] = {}
    assert E.szinkron(tarolt, [t], date(2026, 12, 10), arf)
    assert tarolt["szamlak"]["T-k1-2026-12"]["osszeg"] == "4050" and "terhelt" not in tarolt["szamlak"]["T-k1-2026-12"]


def test_tetel_lista_devizas_mezoi():
    tarolt = {}
    t = _t()
    E.szinkron(tarolt, [t], MA, arf)
    lista = E.tetel_lista([t], {}, MA, arf, tarolt["szamlak"])
    x = lista[0]
    assert x["penznem"] == "EUR" and x["osszeg"] == 10.0 and x["osszeg_ft"] == 4025 and x["arfolyam_datum"] == "2026-12-04"
    assert x["havi_ft"] == 4050 and not x["arfolyam_hiba"]
    ures = E.tetel_lista([t], {}, MA, None, {})[0]
    assert ures["osszeg_ft"] is None and ures["arfolyam_hiba"] and ures["havi_ft"] is None
    # forintos tétel változatlan
    assert "penznem" not in E.tetel_lista([_t(penznem=None, osszeg=1500)], {}, MA)[0]
    es = E.esedekes([t, _t(kulcs="k2", nap=12, osszeg="1.00")], tarolt, MA, arf)
    assert es["kovetkezo_osszeg"] == 405  # dec. 12., 1 EUR a legutóbbi árfolyamon


def test_lekeres_utemezese():
    a = A.Arfolyamok.__new__(A.Arfolyamok)
    a.napok, a.lekerve, a.probalva = dict(NAPOK), {}, None
    most = datetime(2026, 12, 10, 12, 0)
    assert a._kell({"EUR"}, date(2026, 11, 1), most) == (date(2026, 12, 10), ["EUR"])  # a mai még nincs: dec. 10-től
    assert a._kell({"EUR", "USD"}, date(2026, 11, 1), most) == (date(2026, 11, 1), ["EUR", "USD"])  # új pénznem: tol-tól
    a.napok["2026-12-10"] = {"EUR": "406"}
    assert a._kell({"EUR"}, date(2026, 11, 1), most) is None
    a.napok.pop("2026-12-10")
    a.probalva = datetime(2026, 12, 10, 11, 0)
    assert a._kell({"EUR"}, date(2026, 11, 1), most) is None  # 3 órán belül nem próbálja újra


def test_penznem_forditas_kisbetus_kulcs():
    """hassfest: a fordítási kulcs csak [a-z0-9-_]; az űrlap kisbetűs értéket küld, az ervenyesit nagybetűsít."""
    import json
    from pathlib import Path
    for nyelv in ("hu", "en"):
        t = json.loads((Path(E.__file__).parent / "translations" / f"{nyelv}.json").read_text(encoding="utf-8"))
        assert set(t["selector"]["tetel_penznem"]["options"]) == {p.lower() for p in E.PENZNEMEK}
    assert E.ervenyesit({"osszeg": 5, "penznem": "huf", "gyakorisag": "havi", "nap": 1, "fizetesi_mod": "kartya"}, MA)[0].get("penznem") is None
