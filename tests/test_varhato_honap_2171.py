"""2.17.1: a várható számla az ütem szerinti érkezés hónapjában (foglalt hónapnál a határidőében), a folyószámla
túlfizetésének levonásával. Kitalált adatokkal."""
from datetime import date
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import fizetes
from custom_components.hu_rezsi import osszesites as O
from varhato_szamlak import havi_varhato

MA = date(2026, 12, 20)


def _sz(kelte, osszeg, hatarido):
    return {"kelte": kelte, "osszeg": str(osszeg), "tipus": "resz", "hatarido": hatarido}


def _al(szl, fizetve=()):
    return {k: fizetes.allapot(k, x, {"fizetve": True, "datum": fizetve[k]} if k in fizetve else None, None, MA) for k, x in szl.items()}


def _fix(kelte, osszeg, **es):
    return {"fix_dij": True, "esedekes": {"kovetkezo_datum": kelte, "kovetkezo_osszeg": osszeg, **es}, "szamlazasi": {}}


def test_az_erkezes_honapjaban_ha_ott_nincs_szamla():
    szl = {"A": _sz("2026-10-12", 5000, "2026-11-01")}
    v = havi_varhato(_fix("2027-01-12", 5000), szl, _al(szl, {"A": "2026-10-30"}), MA)[0]
    assert (v["honap"], v["hatarido"]) == ("2027-01", "2027-02-01")


def test_foglalt_honapnal_a_hatarido_honapjaban_fizetes_utan_is():
    szl = {"A": _sz("2026-12-18", 11000, "2027-01-05")}
    f = _fix("2027-01-18", 11000)
    assert havi_varhato(f, szl, _al(szl), MA)[0]["honap"] == "2027-02"
    # decemberben kifizetve a január szabad
    assert havi_varhato(f, szl, _al(szl, {"A": "2026-12-19"}), MA)[0]["honap"] == "2027-01"


def test_nincs_fizetendo_szamla_nem_foglal():
    szl = {"A": _sz("2027-01-02", -9000, "2027-01-20")}
    assert havi_varhato(_fix("2027-01-18", 11000), szl, _al(szl), MA)[0]["honap"] == "2027-01"


def test_tulfizetes_egyszer_jon_le():
    f = {"idoszak": {"tol": "2026-12-01", "ig": "2027-01-01"}, "varhato": {"osszeg": 7000}, "szamlazasi": {},
         "utem": {"szamlazas_honap": 1},
         "esedekes": {"kovetkezo_datum": "2027-01-15", "kovetkezo_osszeg": 1000, "kovetkezo_osszeg_brutto": 7000}}
    v = havi_varhato(f, {}, {}, MA)[0]
    assert (v["osszeg"], v["osszeg_brutto"], v["honap"]) == (1000, 7000, "2027-01")
    assert O._jovo_varhato(f, {}, MA, "2027-01") == (1000, "2027-01-15")
    # már a levont összeggel számoló forrásnál (fix díj) nem vonja le újra
    assert havi_varhato(_fix("2027-01-15", 1000, kovetkezo_osszeg_brutto=7000), {}, {}, MA)[0]["osszeg"] == 1000


def test_mostani_honap_nem_szamlazott():
    szl = {"A": _sz("2026-11-22", 9000, "2026-12-08")}
    a = SimpleNamespace(esedekes={"e_havi_varhato": 9000, "kovetkezo_datum": date(2026, 12, 22)}, uton_szamlak=None)
    k = SimpleNamespace()
    # a novemberi számla decemberben fizetve: a dec. 22-i a januári hónapé; novemberben fizetve decemberi
    assert O.e_havi_nem_szamlazott(k, "s", a, szl, MA, _al(szl, {"A": "2026-12-04"}))["osszesen"] == 0
    assert O.e_havi_nem_szamlazott(k, "s", a, szl, MA, _al(szl, {"A": "2026-11-30"}))["osszesen"] == 9000


def test_devizas_tetel_kovetkezo_dija_mai_arfolyamon():
    import elofizetes as E
    from decimal import Decimal

    t = {"kulcs": "a", "nev": "Felhő", "osszeg": 10, "penznem": "EUR", "gyakorisag": "havi", "nap": 3, "fizetesi_mod": "kartya", "tol": "2026-01-01"}
    szl = {E.sorszam("a", date(2026, 12, 3)): {"kelte": "2026-12-03", "osszeg": "4100", "arfolyam": "410", "arfolyam_datum": "2026-12-03"}}
    l = E.tetel_lista([t], {}, MA, lambda p, n: (Decimal(400), n), szl)
    assert l[0]["osszeg_ft"] == 4100 and l[0]["kovetkezo_osszeg_ft"] == 4000
    v = havi_varhato({"teteles": True, "esedekes": {"kovetkezo_datum": "2027-01-03"}, "tetelek": l}, szl, {}, MA)
    assert [(x["honap"], x["osszeg"]) for x in v] == [("2027-01", 4000)]
