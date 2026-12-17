"""2.7.0: fogyasztói részszámla – almérő a fiók mögött (fűtés, töltő): mennyiség, költség a fiók átlagárán, részarány."""

import asyncio

import pytest
from datetime import date, datetime
from decimal import Decimal as D
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import koordinator as K
from custom_components.hu_rezsi import reszszamla_ha as R


def test_szorzo():
    assert R.szorzo("m³", "m³") == 1 and R.szorzo("Wh", "kWh") == D("0.001") and R.szorzo("kWh", "kWh") == 1
    assert R.szorzo("L", "m³") == D("0.001")
    assert R.szorzo("kWh", "m³") is None and R.szorzo(None, "kWh") is None


def test_novekmeny_visszaeseskor_az_uj_allas_szamit():
    t = lambda h: datetime(2026, 12, 1, h)
    sor = [(t(0), D(100)), (t(1), D(101)), (t(2), D(103)), (t(3), D(1)), (t(4), D(2))]
    assert R.novekmeny(sor, t(0)) == 3 + 1 + 1
    assert R.novekmeny(sor, t(2)) == 1 + 1
    assert R.novekmeny(sor, t(5)) == 0
    assert R.novekmeny([(t(3), D(10)), (t(4), D(12))], t(0)) == 2  # a forrás később indult: az első pont az alap


def _allapot(eddig_ft="20000", eddig_m="200", egyseg="m³", ar="99.16"):
    a = K.FiokAllapot(egyseg=egyseg, tol=date(2026, 11, 1), ig=date(2027, 10, 31), aktualis_ar=D(ar))
    a.nyitott = SimpleNamespace(eddig=SimpleNamespace(osszesen_ft=D(eddig_ft), mennyiseg=D(eddig_m)))
    return a


SUB = SimpleNamespace(title="Fűtés", data={"fiok": "gaz", "forras": "sensor.hc_futes"}, subentry_type="reszszamla")


def test_eredmeny():
    e = R.eredmeny(SUB, _allapot(), D(150), D(80), D(1), "Gáz")
    assert e["hiba"] is None and e["mennyiseg"] == 150 and e["honap_mennyiseg"] == 80
    assert e["atlagar"] == 100.0 and e["koltseg_ft"] == 15000 and e["honap_koltseg_ft"] == 8000
    assert e["reszarany"] == 75.0 and e["aktualis_ar"] == 99.16 and e["fiok"] == "Gáz"
    assert e["idoszak"] == ["2026-11-01", "2027-10-31"]
    assert R.eredmeny(SUB, _allapot(), D(500), D(0), D(1), "Gáz")["reszarany"] == 100.0  # az almérő nem lehet több


def test_eredmeny_hibak():
    assert R.eredmeny(SUB, None, None, None, D(1), None)["hiba"]
    assert "mértékegység" in R.eredmeny(SUB, _allapot(), D(1), D(1), None, "Gáz")["hiba"]
    assert R.eredmeny(SUB, _allapot(), None, None, D(1), "Gáz")["hiba"]
    nulla = R.eredmeny(SUB, _allapot(eddig_m="0"), D(1), D(1), D(1), "Gáz")
    assert nulla["koltseg_ft"] is None and nulla["reszarany"] is None


def test_szamol_a_koordinatorral():
    a = _allapot()
    sorok = [(datetime(2026, 10, 30), D(10)), (datetime(2026, 11, 2), D(12)), (datetime(2026, 12, 3), D(20)),
             (datetime(2026, 12, 17, 12), D(30))]

    async def _sorozat(eid, tol, most):
        return sorok

    koord = SimpleNamespace(
        fiokok=lambda: {"gaz": SimpleNamespace(title="Gáz")},
        hass=SimpleNamespace(states=SimpleNamespace(get=lambda e: SimpleNamespace(attributes={"unit_of_measurement": "m³"}))),
        _sorozat=_sorozat,
        config_entry=SimpleNamespace(subentries={"r1": SUB}),
    )
    ki = asyncio.run(R.szamol_mind(koord, {"gaz": a}, datetime(2026, 12, 17, 12)))
    e = ki["r1"]
    assert e["mennyiseg"] == 20 and e["honap_mennyiseg"] == 18 and e["koltseg_ft"] == 2000 and e["reszarany"] == 10.0


# --- napelem: önfogyasztás, önellátás, többlet ---------------------------------------------------------------------

from custom_components.hu_rezsi.motor import napelem as N  # noqa: E402


def _n(mod="brutto", vetel="300", betap="200"):
    return N.NapelemEredmeny(mod=mod, tol=date(2026, 12, 1), ig=date(2027, 1, 1), vetelezes=D(vetel), betaplalas=D(betap),
                             elszamolt_vetelezes=D(vetel), tobblet=D(0), energia_ft=D(0), alapdij_ft=D(0),
                             jovairas_ft=D(0), becsult=False)


def test_onfogyasztas():
    x = N.onfogyasztas(_n(), D(500), D("1.5"), D("36.2"), D("5.25"))
    assert x["termeles"] == 500 and x["onfogyasztas"] == 300 and x["onellatas"] == 50.0
    assert x["tobblet_kw"] == 1.5 and x["tobblet_haszon_ft_kwh"] == 30.95 and x["onfogyasztas_ertek_ft"] == 10860
    y = N.onfogyasztas(_n(), None, None, None, None)  # termelés-számláló nélkül csak a többlet (itt az sem)
    assert y["onfogyasztas"] is None and y["tobblet_kw"] is None and y["tobblet_haszon_ft_kwh"] is None
    z = N.onfogyasztas(_n(vetel="0", betap="10"), D(5), D("-1"), None, None)  # mérési zaj: nem negatív
    assert z["onfogyasztas"] == 0 and z["onellatas"] is None and z["tobblet_kw"] == 0


def test_betap_ar_szaldonal_amig_a_vetel_tobb_a_veteli_ar():
    tar = SimpleNamespace(felold=lambda *a: SimpleNamespace(dijak={"betaplalas_brutto": D("5.25"), "szaldo_tobblet": D(1)}))
    fiok = SimpleNamespace(szolgaltato="mvm_demasz", feluliras=None)
    assert N.betap_ar(fiok, tar, _n("szaldo", "300", "200"), date(2026, 12, 17), D(36)) == 36
    assert N.betap_ar(fiok, tar, _n("szaldo", "100", "200"), date(2026, 12, 17), D(36)) == 1
    assert N.betap_ar(fiok, tar, _n("brutto"), date(2026, 12, 17), D(36)) == D("5.25")


# --- tarifa-ajánló --------------------------------------------------------------------------------------------------

from datetime import timedelta  # noqa: E402
from pathlib import Path  # noqa: E402

from custom_components.hu_rezsi.motor import tarifa_ajanlo as T  # noqa: E402
from custom_components.hu_rezsi.motor.dijszabas import DijszabasTar  # noqa: E402
from custom_components.hu_rezsi.motor.tipusok import Csatorna, DijszabasHozzarendeles, Fiok  # noqa: E402

TAR = DijszabasTar.mappabol(Path(K.__file__).parent / "dijszabasok")


def _orak(volgy_kwh, csucs_kwh, ma=date(2026, 12, 17)):
    """egy év órás fogyasztása: völgyórában (22–06) és csúcsban más-más kWh/óra."""
    t, vege, ki = datetime(ma.year - 1, ma.month, ma.day), datetime(ma.year, ma.month, ma.day), []
    while t < vege:
        ki.append((t, D(volgy_kwh) if t.hour >= 22 or t.hour < 6 else D(csucs_kwh)))
        t += timedelta(hours=1)
    return ki


def _fiok():
    return Fiok(kozmu="villany", szolgaltato="mvm_demasz", dijszabasok=[DijszabasHozzarendeles("villany/a1", date(2024, 1, 1))],
                csatornak=[Csatorna()])


def test_tarifa_ajanlo_ejszakai_fogyasztonal_a2():
    e = T.ajanlas(_fiok(), TAR, "villany/a1", _orak("1.0", "0.1"), date(2026, 12, 17))
    assert e["lefedettseg"] == 100.0 and set(e["tarifak"]) == {"villany/a1", "villany/a2"}
    assert e["legolcsobb"] == "villany/a2" and e["megtakaritas_ft"] > 0
    assert e["mennyiseg"] == pytest.approx(365 * (8 * 1.0 + 16 * 0.1), abs=1)


def test_tarifa_ajanlo_nappali_fogyasztonal_a1_es_d():
    e = T.ajanlas(_fiok(), TAR, "villany/a2", _orak("0.05", "0.4"), date(2026, 12, 17), d_kulonbseg_12ho=-5000)
    assert e["tarifak"]["villany/d"] == e["tarifak"]["villany/a1"] - 5000
    assert e["legolcsobb"] in ("villany/a1", "villany/d") and e["megtakaritas_ft"] > 0


def test_tarifa_ajanlo_keves_adat():
    e = T.ajanlas(_fiok(), TAR, "villany/a1", _orak("1", "1")[:1000], date(2026, 12, 17))
    assert e["hiba"] and e["legolcsobb"] is None and e["tarifak"] == {}
