"""07b E1: az előfizetéses (tételes) fiók számoló modulja – esedékességek, havi és éves díj, ellenőrzés, előállított
számlák szinkronja, esedékesség a szamla_import.esedekes alakjában, automatikus fizetve. Kitalált adatokkal."""
from datetime import date
from decimal import Decimal

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import elofizetes as E
import fizetes
import szamla_import

MA = date(2026, 12, 10)


def _t(kulcs="k1", nev="Streaming", osszeg=4490, gyak="havi", nap=15, honap=None, mod="kartya", tol="2026-12-01", szolg="Példa Kft."):
    t = {"kulcs": kulcs, "nev": nev, "osszeg": osszeg, "gyakorisag": gyak, "nap": nap, "fizetesi_mod": mod, "tol": tol,
         "szolgaltato": szolg}
    if honap is not None:
        t["honap"] = honap
    return t


# --- esedékességek, díjak --------------------------------------------------------------------------------------------

def test_havi_negyedeves_feleves_eves_sorozat():
    tol, ig = date(2026, 1, 1), date(2026, 12, 31)
    assert len(E.esedekessegek(_t(), tol, ig)) == 12
    assert [d.month for d in E.esedekessegek(_t(gyak="negyedeves", honap=2), tol, ig)] == [2, 5, 8, 11]
    assert [d.month for d in E.esedekessegek(_t(gyak="feleves", honap=9), tol, ig)] == [3, 9]
    assert E.esedekessegek(_t(gyak="eves", honap=3, nap=15), tol, ig) == [date(2026, 3, 15)]


def test_31_februarban_a_honap_utolso_napja():
    d = E.esedekessegek(_t(nap=31), date(2026, 2, 1), date(2027, 2, 28))
    assert d[0] == date(2026, 2, 28) and date(2026, 4, 30) in d and date(2027, 2, 28) in d
    assert E.esedekessegek(_t(nap=31), date(2028, 2, 1), date(2028, 2, 29)) == [date(2028, 2, 29)]


def test_havi_es_eves_dij():
    assert E.havi_atlag(_t(osszeg=60000, gyak="eves", honap=3)) == 5000
    assert E.eves(_t(osszeg=4490)) == 53880
    assert E.eves(_t(osszeg=15000, gyak="negyedeves", honap=1)) == 60000


def test_kovetkezo():
    assert E.kovetkezo(_t(), MA) == date(2026, 12, 15)
    assert E.kovetkezo(_t(nap=10), MA) == date(2027, 1, 10)
    assert E.kovetkezo(_t(nap=10), MA, ma_is=True) == MA
    assert E.kovetkezo(_t(gyak="eves", honap=3), MA) == date(2027, 3, 15)


# --- ellenőrzés ------------------------------------------------------------------------------------------------------

def test_ervenyesit_rendben_es_alapertekek():
    ki, h = E.ervenyesit({"osszeg": "4 490", "gyakorisag": "havi", "nap": 15, "fizetesi_mod": "kartya", "fiok": "F1"}, MA)
    assert h == {}
    assert ki["osszeg"] == 4490 and ki["tol"] == "2026-12-01" and ki["fiok"] == "F1" and len(ki["kulcs"]) == 10
    assert "honap" not in ki
    ki2, _ = E.ervenyesit({**ki, "osszeg": 5000}, MA)
    assert ki2["kulcs"] == ki["kulcs"], "módosításkor a kulcs marad"


def test_ervenyesit_hibak():
    _, h = E.ervenyesit({"osszeg": 0, "gyakorisag": "eves", "nap": 32, "fizetesi_mod": "csekk"}, MA)
    assert h == {"osszeg": "osszeg_rossz", "nap": "nap_rossz", "honap": "honap_kell", "fizetesi_mod": "fizetesi_mod_rossz"}
    _, h2 = E.ervenyesit({"osszeg": 100, "gyakorisag": "hetente", "nap": 1, "fizetesi_mod": "kartya"}, MA)
    assert h2 == {"gyakorisag": "gyakorisag_rossz"}


# --- szinkron --------------------------------------------------------------------------------------------------------

def test_szinkron_letrehozza_a_felvetel_honapjatol():
    tarolt = {}
    assert E.szinkron(tarolt, [_t(nap=5), _t(kulcs="k2", gyak="eves", honap=3, mod="atutalas")], MA)
    sz = tarolt["szamlak"]
    assert list(sz) == ["T-k1-2026-12"], "az e havi, már elmúlt esedékesség is (tol = a hónap 1-je); az éves márciusi még nincs"
    x = sz["T-k1-2026-12"]
    assert x["kelte"] == x["hatarido"] == "2026-12-05" and x["osszeg"] == "4490" and x["forras"] == "tetel"
    assert x["auto_fizetes"] is True and x["fizetesi_mod"] == "bankkártya" and x["nev"] == "Streaming"
    assert not E.szinkron(tarolt, [_t(nap=5), _t(kulcs="k2", gyak="eves", honap=3, mod="atutalas")], MA), "második kör: nincs változás"


def test_szinkron_a_kovetkezo_honapban_ujat_ir_a_regit_megtartja():
    tarolt = {}
    E.szinkron(tarolt, [_t()], MA)
    E.szinkron(tarolt, [_t()], date(2027, 1, 2))
    assert sorted(tarolt["szamlak"]) == ["T-k1-2026-12", "T-k1-2027-01"]


def test_osszegvaltozas_csak_a_jovobelit_irja_at():
    tarolt = {}
    E.szinkron(tarolt, [_t(kulcs="a", nap=5), _t(kulcs="b", nap=20)], MA)
    assert E.szinkron(tarolt, [_t(kulcs="a", nap=5, osszeg=5990), _t(kulcs="b", nap=20, osszeg=5990)], MA)
    assert tarolt["szamlak"]["T-a-2026-12"]["osszeg"] == "4490", "a már elesett befagyott"
    assert tarolt["szamlak"]["T-b-2026-12"]["osszeg"] == "5990", "a még el nem esett frissül"


def test_torolt_tetel_elozmenye_marad_a_jovobeli_torlodik():
    tarolt = {}
    E.szinkron(tarolt, [_t(kulcs="a", nap=5), _t(kulcs="b", nap=20)], MA)
    assert E.szinkron(tarolt, [], MA)
    assert list(tarolt["szamlak"]) == ["T-a-2026-12"]


def test_kezzel_fizetett_jovobeli_sem_valtozik():
    tarolt = {}
    E.szinkron(tarolt, [_t(nap=20, mod="atutalas")], MA)
    tarolt["fizetesek"] = {"T-k1-2026-12": {"fizetve": True, "datum": "2026-12-09"}}
    assert not E.szinkron(tarolt, [_t(nap=20, mod="atutalas", osszeg=9999)], MA)
    assert not E.szinkron(tarolt, [], MA)
    assert tarolt["szamlak"]["T-k1-2026-12"]["osszeg"] == "4490"


def test_szinkron_nem_nyul_a_mas_forrasu_szamlahoz():
    tarolt = {"szamlak": {"kezi-2026-12-20-1": {"kelte": "2026-12-20", "osszeg": "1000", "tipus": "resz", "forras": "kezi"}}}
    E.szinkron(tarolt, [], MA)
    assert "kezi-2026-12-20-1" in tarolt["szamlak"]


def test_regebbi_tol_legfeljebb_13_honapra_vissza():
    tarolt = {}
    E.szinkron(tarolt, [_t(tol="2020-01-01")], MA)
    assert min(tarolt["szamlak"]) == "T-k1-2025-11" and len(tarolt["szamlak"]) == 14


# --- esedékesség (a szamla_import.esedekes alakjában) ----------------------------------------------------------------

def test_esedekes_kulcsai_azonosak_es_ertekek():
    tarolt = {"szamlak": {"x1": {"kelte": "2026-11-01", "osszeg": "1000", "tipus": "resz"}}}
    regi = szamla_import.esedekes(tarolt, MA, 1, Decimal(1000))
    tet = [_t(nap=5), _t(kulcs="k2", nap=20, osszeg=1500, mod="beszedes"), _t(kulcs="k3", gyak="eves", honap=3, osszeg=52000)]
    E.szinkron(tarolt, tet, MA)
    es = E.esedekes(tet, tarolt, MA)
    assert set(es) == set(regi)
    assert es["e_havi_kiallitott"] == es["e_havi_osszesen"] == 5990 and es["e_havi_varhato"] == 0
    assert [x["sorszam"] for x in es["e_havi_szamlak"]] == ["T-k1-2026-12", "T-k2-2026-12"]
    assert es["kovetkezo_datum"] == date(2026, 12, 20) and es["kovetkezo_osszeg"] == 1500
    assert E.esedekes([], {}, MA) is None


# --- fizetési állapot ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mod,forras", [("kartya", "kartya"), ("beszedes", "beszedes")])
def test_kartyas_es_beszedeses_a_napjan_fizetett(mod, forras):
    x = E.szamla(_t(mod=mod), date(2026, 12, 15))
    elotte = fizetes.allapot("T-k1-2026-12", x, None, None, date(2026, 12, 14))
    assert elotte["fizetve"] is False and elotte["lejart"] is False
    napjan = fizetes.allapot("T-k1-2026-12", x, None, None, date(2026, 12, 15))
    assert napjan["fizetve"] is True and napjan["forras"] == forras and napjan["datum"] == "2026-12-15"


def test_atutalasos_lejar_kezzel_fizetheto():
    x = E.szamla(_t(mod="atutalas"), date(2026, 12, 15))
    a = fizetes.allapot("T-k1-2026-12", x, None, None, date(2026, 12, 16))
    assert a["fizetve"] is False and a["lejart"] is True and a["osszeg"] == 4490
    b = fizetes.allapot("T-k1-2026-12", x, {"fizetve": True, "datum": "2026-12-16"}, None, date(2026, 12, 16))
    assert b["fizetve"] is True and b["forras"] == "kezi"
    o = fizetes.osszesito([a], date(2026, 12, 16))
    assert o["lejart_db"] == 1 and o["lejart_ft"] == 4490


def test_valodi_bankkartyas_szamla_viselkedese_nem_valtozik():
    # valódi (nem előállított) számlán a „bankkártya” fizetési mód nem jelent automatikus fizetést
    x = {"kelte": "2026-12-01", "osszeg": "1000", "hatarido": "2026-12-05", "fizetesi_mod": "bankkártya"}
    assert fizetes.allapot("S1", x, None, None, MA)["fizetve"] is False


# --- tétellista -------------------------------------------------------------------------------------------------------

def test_tetel_lista():
    tet = [_t(nap=5, nev="Streaming"), _t(kulcs="k2", nev="Lakásbiztosítás", gyak="eves", honap=3, osszeg=52000, mod="atutalas")]
    tarolt = {}
    E.szinkron(tarolt, tet, MA)
    allap = {s: fizetes.allapot(s, x, None, None, MA) for s, x in tarolt["szamlak"].items()}
    l = E.tetel_lista(tet, allap, MA)
    assert [x["nev"] for x in l] == ["Streaming", "Lakásbiztosítás"], "az ütemezés szerint"
    st, lb = l
    assert lb["e_havi"] is False and lb["sorszam"] is None and lb["havi_ft"] == 4333 and lb["eves_ft"] == 52000
    assert lb["kovetkezo_datum"] == "2027-03-15" and lb["fizetve"] is False
    assert st["e_havi"] is True and st["esedekes_datum"] == "2026-12-05" and st["sorszam"] == "T-k1-2026-12"
    assert st["fizetve"] is True and st["fizetve_forras"] == "kartya" and st["kovetkezo_datum"] == "2027-01-05"
