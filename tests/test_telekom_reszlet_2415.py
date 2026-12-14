"""2.4.15 (#8): Telekom-számla havi eszközrészlete („Tárgyhónapban esedékes eszközrészletek összege”).

A számla értéke a szolgáltatások díja marad (a rezsiköltségben ez számít), a fizetendő a részlettel együtt; a részlet
egyéb tétel: a folyószámlán követelés, a befizetés (a teljes fizetendő) kiegyenlíti. Minden adat kitalált."""
from datetime import date
from decimal import Decimal as D

import tests.conftest  # noqa: F401

import fizetes
import folyoszamla
from szamla_import import sajat_ertek, szamla_meta
from szamlak import TELEKOM_ESZKOZRESZLET, telekom_pdf

LAYOUT = """Magyar Telekom Nyrt.
               Számla sorszám                      5374000000000777                     Minta Elek
               Számla kelte                        2026.12.08.                          Fő utca 1
               Elszámolási idõszak                 2026.11.01. - 2026.11.30.
                                                                                Beérkezési határidõ    2026.12.28.
                  A szolgáltatások fizetendõ összege*                                       12.345 Ft
                                                                                Fizetés módja          Banki átutalás
               Jelenlegi számla összesen       Nettó összeg 9.720,47 Ft     ÁFA 2.624,53 Ft      Bruttó összeg 12.345,00 Ft

               Befizetések (köszönjük!)                                                                -20.000,00 Ft

               Tárgyhónapban esedékes eszközrészletek összege                                          10.000 Ft
"""

PLAIN = """Magyar Telekom Nyrt.
Számla sorszám 5374000000000777
Számla kelte 2026.12.08.
Elszámolási idõszak 2026.11.01. - 2026.11.30.
A szolgáltatások fizetendõ összege*
Beérkezési határidõ 2026.12.28.
Fizetés módja Banki átutalás
12.345 Ft
Jelenlegi számla összesen Nettó összeg 9.720,47 Ft ÁFA 2.624,53 Ft Bruttó összeg 12.345,00 Ft
Befizetések (köszönjük!) -20.000,00 Ft
Tárgyhónapban esedékes eszközrészletek összege 10.000 Ft
Köszönjük, hogy igénybe vette szolgáltatásainkat!
"""


def test_eszkozreszlet_layout_es_plain():
    for szoveg in (LAYOUT, PLAIN):
        sz = telekom_pdf(szoveg, "x.pdf")
        assert sz.szamlaertek == D("12345.00")
        assert sz.osszeg == D("22345.00")
        assert sz.egyeb_tetelek == [(TELEKOM_ESZKOZRESZLET, D("10000"))]
        assert (sz.kelte, sz.hatarido, sz.idoszak) == (date(2026, 12, 8), date(2026, 12, 28), (date(2026, 11, 1), date(2026, 11, 30)))


def test_reszlet_nelkul_valtozatlan():
    sz = telekom_pdf(LAYOUT.split("               Befizetések")[0], "x.pdf")
    assert sz.osszeg == sz.szamlaertek == D("12345.00") and sz.egyeb_tetelek == []


def test_fizetendo_koltseg_es_folyoszamla():
    sz = telekom_pdf(LAYOUT, "x.pdf")
    x = szamla_meta(sz)
    # Költség: csak a szolgáltatás díja; fizetendő: a részlettel együtt.
    assert sajat_ertek(x) == D("12345.00")
    allapot = fizetes.allapot(sz.sorszam, x, {"fizetve": True, "datum": "2026-12-20"}, None, date(2026, 12, 30))
    assert D(str(allapot["osszeg"])) == D("22345.00")
    # Folyószámla: számla (12 345) + eszközrészlet (10 000) követelés, a 22 345-ös befizetés kiegyenlíti.
    k = folyoszamla.kivonat("s1", {"s1": ("Telekom", {sz.sorszam: x})}, {sz.sorszam: allapot}, None, date(2026, 12, 30))
    kovetel = sum(t["kovetel"] for t in k["tetelek"])
    tartozik = sum(t["tartozik"] for t in k["tetelek"])
    assert kovetel == 22345.0 and tartozik == 22345.0
    assert any(t["fajta"] == "egyeb" and t["megnevezes"] == TELEKOM_ESZKOZRESZLET and t["kovetel"] == 10000.0 for t in k["tetelek"])
