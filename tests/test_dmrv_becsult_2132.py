"""2.13.2: DMRV becsült állású elszámoló számla (#4). Diktálás nélkül a DMRV nem részszámlát, hanem becsült állással
elszámoló számlát ad ki, és felsorolja benne az elszámolt részszámlákat. A minta szerkezete egy valódi számláé, minden
azonosító és összeg kitalált (a 2.4.8-as DMRV-minta átírásával)."""
from datetime import date
from decimal import Decimal as D

import tests.conftest  # noqa: F401
from szamlak import dmrv_levont, dmrv_szoveg, szamla_teljes_dija
from tests.test_dmrv_248 import DMRV

RESZEK = """
Az elszámoló számlában elszámolt részszámlák sorszámai és a számlák végösszegei:
9900112230 számú számla :2 850 Ft
9900112231 számú számla :0 Ft
Átutalással történő számla kiegyenlítés esetén a közlemény rovatban tüntesse fel a 123 befizető azonosítót!
"""

BECSULT = DMRV.replace("Leolvasás módja: Dikt - fogyasztó által diktált", "Leolvasás módja: Becs - Becsült") + RESZEK


def test_becsult_elszamolo_nem_mert():
    """Elszámoló marad, de a mennyiség átalány (becsült), és a becsült állás nem valódi mérőállás."""
    sz = dmrv_szoveg(BECSULT, "x.pdf")
    assert sz.tipus == "elszamolo"
    assert sz.elszamolt_viz["atalany"] is True and sz.elszamolt_viz["ivoviz"] == D(11)
    assert sz.meroallasok and all(m.lm == "Becs" and not m.valodi for m in sz.meroallasok)


def test_diktalt_elszamolo_mert_marad():
    sz = dmrv_szoveg(DMRV, "x.pdf")
    assert sz.elszamolt_viz["atalany"] is False and sz.levont_szamlak == []


def test_levont_reszszamlak():
    assert dmrv_levont(RESZEK) == [("9900112230", D(2850)), ("9900112231", D(0))]
    assert dmrv_levont("nincs ilyen szakasz") == []
    assert dmrv_szoveg(BECSULT, "x.pdf").levont_szamlak == [("9900112230", D(2850)), ("9900112231", D(0))]


def test_teljes_dij_a_levont_reszszamlaval():
    """A teljes díj = a számla értéke + a benne levont részszámlák (a felsorolás szerint, tárolt részszámla nélkül is)."""
    sz = dmrv_szoveg(BECSULT, "x.pdf")
    x = {"tipus": "elszamolo", "kelte": sz.kelte.isoformat(), "idoszak": [d.isoformat() for d in sz.idoszak],
         "szamlaertek": str(sz.szamlaertek), "osszeg": str(sz.osszeg),
         "levont_szamlak": [(s, str(o)) for s, o in sz.levont_szamlak]}
    assert szamla_teljes_dija(x, {"9900112233": x}) == (7485 + 2850, "szamlaertek+levont")
