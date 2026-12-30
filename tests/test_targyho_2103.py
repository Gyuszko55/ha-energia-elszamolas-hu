"""2.10.3: az összesítés fiókonként a tárgyhónap számláját is megadja (kiállított számlák fizetési állapottal, illetve az
e hónapban esedékes, még nem érkezett összeg). 2.15.0 óta a tárolt számlákból, pénztárkönyv szerint. Futó HA nélkül,
kitalált adatokkal."""
from datetime import date
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import osszesites as O

MA = date(2026, 12, 25)


def _koord(szamlak=None, allapotok=None):
    return SimpleNamespace(tarolo=SimpleNamespace(fiok=lambda sid: {"szamlak": szamlak or {}}),
                           fizetes_allapotok=lambda sid: allapotok or {})


def _a(es, uton=None):
    return SimpleNamespace(esedekes=es, uton_szamlak=uton)


def test_kiallitott_es_fizetett_szamla():
    es = {"e_havi_szamlak": [{"kelte": "2026-12-05", "osszeg": 12000, "sorszam": "A-1"}], "e_havi_varhato": 0,
          "kovetkezo_datum": date(2027, 1, 5), "elmaradt": False}
    k = _koord({"A-1": {"kelte": "2026-12-05", "osszeg": 12000}}, {"A-1": {"fizetve": True, "datum": "2026-12-12", "forras": "dijnet",
                                                    "hatarido": "2026-12-20", "nincs_fizetendo": False, "lejart": False}})
    t = O.targyho(k, "s", _a(es), MA)
    assert t == {"ho": "2026-12", "varhato_ft": 0, "varhato_datum": None, "elmaradt": False,
                 "szamlak": [{"kelte": "2026-12-05", "osszeg_ft": 12000, "hatarido": "2026-12-20", "fizetve": True,
                              "fizetve_datum": "2026-12-12", "fizetve_forras": "dijnet", "nincs_fizetendo": False, "lejart": False}]}


def test_meg_nem_erkezett_esedekes_az_uton_levovel_egyutt():
    es = {"e_havi_szamlak": [], "e_havi_varhato": 3000, "kovetkezo_datum": date(2026, 12, 28), "elmaradt": False}
    t = O.targyho(_koord(), "s", _a(es, uton=[{"osszeg": 500}]), MA)
    assert t["szamlak"] == [] and t["varhato_ft"] == 3500 and t["varhato_datum"] == "2026-12-28"


def test_tobb_honapos_utem_nem_ebben_a_honapban():
    es = {"e_havi_szamlak": [], "e_havi_varhato": 0, "kovetkezo_datum": date(2027, 2, 1), "elmaradt": False}
    t = O.targyho(_koord(), "s", _a(es), MA)
    assert t["szamlak"] == [] and t["varhato_ft"] == 0 and t["varhato_datum"] is None


def test_storno_kimarad_es_hianyzo_adat():
    es = {"e_havi_szamlak": [{"kelte": "2026-12-03", "osszeg": 9000, "sorszam": "B-1"},
                             {"kelte": "2026-12-04", "osszeg": -9000, "sorszam": "B-2"},
                             {"kelte": "2026-12-06", "osszeg": 8800, "sorszam": "B-3"}],
          "e_havi_varhato": 0, "kovetkezo_datum": date(2027, 1, 3)}
    szamlak = {"B-1": {"kelte": "2026-12-03", "osszeg": 9000}, "B-2": {"kelte": "2026-12-04", "osszeg": -9000, "tipus": "storno", "sztornozott": "B-1"},
               "B-3": {"kelte": "2026-12-06", "osszeg": 8800}}
    t = O.targyho(_koord(szamlak), "s", _a(es), MA)
    assert [x["osszeg_ft"] for x in t["szamlak"]] == [8800]
    assert t["szamlak"][0]["fizetve"] is False
    assert O.targyho(_koord(), "s", _a(None), MA) is None
    assert O.targyho(_koord(), "s", None, MA) is None
