"""2.15.0: az összesítés `honap` paramétere – a fiókok havi számlái bármelyik múlt hónapra és a következőre,
pénztárkönyv szerint (a Ház és rezsi kártya Költségek oldalának hónaplapozásához). Kitalált adatokkal."""
from datetime import date
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import osszesites as O
from homeassistant.exceptions import ServiceValidationError

MA = date(2026, 12, 30)


def _koord(szamlak=None, allapotok=None):
    return SimpleNamespace(tarolo=SimpleNamespace(fiok=lambda sid: {"szamlak": szamlak or {}}),
                           fizetes_allapotok=lambda sid: allapotok or {})


def _a(es=None, uton=None):
    return SimpleNamespace(esedekes=es if es is not None else {"e_havi_varhato": 0}, uton_szamlak=uton, hiba=None)


def _fiz(datum, **x):
    return {"fizetve": True, "datum": datum, "forras": "kezi", **x}


SZ = {"N-1": {"kelte": "2026-11-05", "osszeg": "10000"},           # novemberben fizetve
      "N-2": {"kelte": "2026-11-20", "osszeg": "4000"},            # decemberben fizetve → decemberi kiadás
      "D-1": {"kelte": "2026-12-08", "osszeg": "5000"},            # kifizetetlen → a mostani hónapé
      "J-1": {"kelte": "2027-01-03", "osszeg": "1500", "forras": "tetel", "nev": "Lakás", "tetel": "t1"}}  # előre kiállított tételdíj
AL = {"N-1": _fiz("2026-11-10"), "N-2": _fiz("2026-12-02")}


def test_mult_honap_a_kifizetes_szerint():
    t = O.targyho(_koord(SZ, AL), "s", _a(), MA, "2026-11")
    assert [x["osszeg_ft"] for x in t["szamlak"]] == [10000] and t["szamlak"][0]["fizetve"]
    assert t["varhato_ft"] == 0 and t["ho"] == "2026-11"


def test_mostani_honap_a_decemberben_fizetett_novemberi_es_a_kifizetetlen():
    t = O.targyho(_koord(SZ, AL), "s", _a({"e_havi_varhato": 700}), MA)
    assert [x["osszeg_ft"] for x in t["szamlak"]] == [4000, 5000]
    assert [x["fizetve"] for x in t["szamlak"]] == [True, False] and t["varhato_ft"] == 700


def test_kovetkezo_honap_elore_kiallitott_tetel_es_varhato():
    f = {"idoszak": {"tol": "2026-12-01", "ig": "2027-01-01"}, "varhato": {"osszeg": 6200}, "esedekes": {}, "szamlazasi": {}}
    t = O.targyho(_koord(SZ, AL), "s", _a(), MA, "2027-01", lambda: f)
    assert [(x["osszeg_ft"], x["nev"], x["tetel"]) for x in t["szamlak"]] == [(1500, "Lakás", "t1")]
    assert t["varhato_ft"] == 6200 and t["varhato_datum"][:7] == "2027-01"


def test_kovetkezo_honap_havi_utemnel_ha_a_mostani_is_csak_varhato():
    f = {"fix_dij": True, "esedekes": {"kovetkezo_datum": "2026-12-31", "kovetkezo_osszeg": 3000},
         "utem": {"szamlazas_honap": 1}, "szamlazasi": {}}
    t = O.targyho(_koord(), "s", _a(), MA, "2027-01", lambda: f)
    assert t["varhato_ft"] == 3000 and t["varhato_datum"] == "2027-01-28"


def test_regi_jeloletlen_szamla_feltetelezetten_fizetett():
    sz = {"R-1": {"kelte": "2026-05-02", "osszeg": "8000", "hatarido": "2026-05-20"}}
    t = O.targyho(_koord(sz), "s", _a(), MA, "2026-05")
    assert t["szamlak"][0]["fizetve"] and t["szamlak"][0]["feltetelezett"] and not t["szamlak"][0]["lejart"]


def test_legelso_honap_es_parameter():
    assert O.legelso_honap(_koord(SZ, AL), "s", MA) == "2026-11"
    assert O.legelso_honap(_koord(), "s", MA) is None
    assert O._honap_param(None, MA) == "2026-12" and O._honap_param("2027-01", MA) == "2027-01"
    assert O._ho_plusz("2026-12", 1) == "2027-01" and O._ho_plusz("2027-01", -1) == "2026-12"
    for rossz in ("2027-02", "2026-13", "dec"):
        with pytest.raises(ServiceValidationError):
            O._honap_param(rossz, MA)
