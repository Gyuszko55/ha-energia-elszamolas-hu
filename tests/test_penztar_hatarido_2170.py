"""2.17.0: kifizetetlen számla a határidő hónapjában; a mínuszos számla nem számít, csak a lezárt fiók végszámlája.
Kitalált adatokkal."""
from datetime import date
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import fizetes
import penztar as P
from custom_components.hu_rezsi import osszesites as O

MA = date(2026, 12, 15)
LEZARVA = {"datum": "2026-12-01", "allas": None}


def _sz(kelte, osszeg, hatarido=None, tipus="resz"):
    return {"kelte": kelte, "osszeg": str(osszeg), "tipus": tipus, "hatarido": hatarido}


def _al(sz, kezi=None, utalas_nap=None):
    return fizetes.allapot("A", sz, kezi, None, MA, utalas_nap)


def _koord(szamlak, megszunt=None):
    return SimpleNamespace(tarolo=SimpleNamespace(fiok=lambda sid: {"szamlak": szamlak, "megszunt": megszunt}),
                           fizetes_allapotok=lambda sid: {k: _al(x) for k, x in szamlak.items()})


def test_kifizetve_visszakerul_a_kifizetes_honapjaba():
    sz = _sz("2026-12-10", 11000, "2027-01-14")
    assert P.besorolas(sz, _al(sz), MA) == ("2027-01", "nyitott")
    assert P.besorolas(sz, _al(sz, {"fizetve": True, "datum": "2026-12-15"}), MA) == ("2026-12", "kifizetve")


def test_allando_atutalas_az_atutalas_honapjaban():
    sz = _sz("2026-12-10", 11000, "2027-01-14")
    assert P.besorolas(sz, _al(sz, utalas_nap=20), MA) == ("2026-12", "nyitott")


def test_minuszos_elszamolo_nem_szamit():
    sz = _sz("2026-12-05", -9000, "2027-01-05", "elszamolo")
    a = _al(sz)
    ho, jelleg = P.besorolas(sz, a, MA)
    assert jelleg == "nincs_fizetendo" and P.havi_osszeg(sz, a, jelleg) == 0
    # a lezárás előtt kelt mínuszos számla sem
    korabbi = _sz("2026-11-20", -9000, "2026-12-05", "elszamolo")
    assert P.besorolas(korabbi, _al(korabbi), MA, LEZARVA)[1] == "nincs_fizetendo"


def test_lezart_fiok_vegszamlaja_minuszkent_szamit():
    sz = _sz("2026-12-05", -9000, "2026-12-12", "elszamolo")
    a = _al(sz)
    assert P.besorolas(sz, a, MA, LEZARVA) == ("2026-12", "kifizetve") and P.havi_osszeg(sz, a, "kifizetve") == -9000
    assert P.honap({"A": sz}, {"A": a}, MA, megszunt=LEZARVA)["osszesen"] == -9000
    jovo = _sz("2026-12-05", -9000, "2027-01-12", "elszamolo")
    assert P.besorolas(jovo, _al(jovo), MA, LEZARVA) == ("2027-01", "nyitott")
    storno = _sz("2026-12-05", -9000, None, "storno")
    assert P.besorolas(storno, _al(storno), MA, LEZARVA)[1] == "nincs_fizetendo"


def test_osszesites_targyho_a_kovetkezo_honapban():
    a = SimpleNamespace(esedekes={}, uton_szamlak=None, hiba=None)
    k = _koord({"A": _sz("2026-12-10", 11000, "2027-01-14")})
    assert O.targyho(k, "s", a, MA) is None
    jan = O.targyho(k, "s", a, MA, "2027-01")
    assert [x["osszeg_ft"] for x in jan["szamlak"]] == [11000] and jan["szamlak"][0]["fizetve"] is False
    veg = O.targyho(_koord({"A": _sz("2026-12-05", -9000, "2026-12-12", "elszamolo")}, LEZARVA), "s", a, MA)["szamlak"][0]
    assert veg["osszeg_ft"] == -9000 and veg["nincs_fizetendo"] is False


def test_kifizetett_majd_sztornozott_szamla_valodi_kiadas():
    sz = _sz("2026-11-21", 80000, "2026-12-05", "elszamolo")
    fiz = fizetes.allapot("A", sz, {"fizetve": True, "datum": "2026-12-04"}, None, MA, sztornozva=True)
    assert P.besorolas(sz, fiz, MA) == ("2026-12", "kifizetve")
    assert P.honap({"A": sz}, {"A": fiz}, MA, kihagy={"A"})["osszesen"] == 80000
    nem = fizetes.allapot("A", sz, None, None, MA, sztornozva=True)
    assert P.besorolas(sz, nem, MA)[1] == "nincs_fizetendo"
    assert P.honap({"A": sz}, {"A": nem}, MA, kihagy={"A"})["osszesen"] == 0


def test_varhato_szamla_a_hatarido_honapjaban():
    from varhato_szamlak import fizetesi_ido, varhato_szamlak

    szl = {str(i): _sz(f"2026-{i:02d}-20", 9000, f"2026-{i + 1:02d}-06") for i in (8, 9, 10, 11)}
    assert fizetesi_ido(szl) == 16 and fizetesi_ido({}) == 0
    f = {"fix_dij": True, "esedekes": {"kovetkezo_datum": "2026-12-20", "kovetkezo_osszeg": 9000},
         "utem": {"szamlazas_honap": 1}, "szamlazasi": {}}
    v = varhato_szamlak(f, szl, MA)[0]
    assert (v["kelte"], v["hatarido"], v["honap"]) == ("2026-12-20", "2027-01-05", "2027-01")
    # állandó átutalás 28-án: még decemberi
    assert varhato_szamlak(f, szl, MA, utalas_nap=28)[0]["honap"] == "2026-12"
    a = SimpleNamespace(esedekes={"e_havi_varhato": 9000, "kovetkezo_datum": date(2026, 12, 20)}, uton_szamlak=None, hiba=None)
    assert O.targyho(_koord(szl), "s", a, MA)["varhato_ft"] == 0
    assert O.targyho(_koord(szl), "s", a, MA, "2027-01", lambda: f)["varhato_ft"] == 9000


def test_keso_varhato_szamla_a_mostani_honapban_marad():
    szl = {"A": _sz("2026-11-01", 9000, "2026-11-10")}
    a = SimpleNamespace(esedekes={"e_havi_varhato": 9000, "kovetkezo_datum": date(2026, 12, 1)}, uton_szamlak=None, hiba=None)
    assert O.targyho(_koord(szl), "s", a, MA)["varhato_ft"] == 9000


def test_lezart_idoszak_szamlaja_a_hatarido_szerint():
    szl = {"A": {**_sz("2026-11-10", 9000, "2026-11-26"), "idoszak": ["2026-10-06", "2026-11-05"]}}
    def a(ig):
        return SimpleNamespace(esedekes={}, uton_szamlak=[{"tol": "2026-11-06", "ig": ig, "osszeg": 500}], hiba=None)
    assert O.e_havi_nem_szamlazott(_koord(szl), "s", a("2026-12-05"), szl, MA) == {"varhato_ft": 0, "uton": ["2026-12-05"], "osszesen": 500}
    assert O.e_havi_nem_szamlazott(_koord(szl), "s", a("2026-12-14"), szl, MA)["osszesen"] == 0


def test_elofizetes_tetelek_az_utemezes_szerint():
    import elofizetes as E

    def t(kulcs, nev, nap, gyak="havi", honap=None):
        return {"kulcs": kulcs, "nev": nev, "osszeg": 1000, "gyakorisag": gyak, "nap": nap, "fizetesi_mod": "kartya",
                "tol": "2026-01-01", "szolgaltato": "", **({"honap": honap} if honap else {})}
    tet = [t("a", "Alma", 28), t("b", "Béka", 5, "eves", 11), t("c", "Cica", 3), t("d", "Dió", 6, "eves", 1), t("e", "Eper", 28)]
    assert [x["nev"] for x in E.tetel_lista(tet, {}, MA)] == ["Cica", "Alma", "Eper", "Dió", "Béka"]


def test_elofizetes_tetelek_masik_honapra():
    from datetime import date as D

    from tests.test_elofizetes_e3 import _koord as _ek

    from varhato_szamlak import varhato_szamlak

    k, sub, a = _ek()
    ma = D(2026, 12, 10)
    k.tarolo.fiok("F")["szamlak"]["T-s1-2026-11"] = {"kelte": "2026-11-05", "osszeg": "3990", "tipus": "egyeb", "forras": "tetel",
                                                     "hatarido": "2026-11-05", "auto_fizetes": True}
    for t in k.config_entry.subentries.values():
        if "tol" in t.data:
            t.data["tol"] = "2026-01-01"
    nov = {t["nev"]: t for t in k.tetelek_honapja("F", "2026-11", ma)}
    assert nov["Streaming"]["e_havi"] and nov["Streaming"]["osszeg_ft"] == 3990 and nov["Streaming"]["fizetve"]
    assert not nov["Mobil"]["e_havi"], "novemberben nem készült róla számla"
    assert nov["Mobil"]["kovetkezo_datum"] == "2026-12-28"
    jan = k.tetelek_honapja("F", "2027-01", ma)
    assert [(t["nev"], t["e_havi"], t["esedekes_datum"], t["fizetve"]) for t in jan] == [
        ("Streaming", True, "2027-01-05", False), ("Mobil", True, "2027-01-28", False), ("Lakásbiztosítás", False, None, False)]
    assert jan[2]["kovetkezo_datum"] == "2027-03-15"
    f = O._fiok("F", sub, a, None, None, jan)
    assert [t["esedekes_datum"] for t in f["tetelek"][:2]] == ["2027-01-05", "2027-01-28"] and f["havi_dij_ft"] == 4490 + 1500 + 4333
    # a januári várható összeg = a januári tételek összege
    v = varhato_szamlak({"teteles": True, "fix_dij": True, "esedekes": a.esedekes, "tetelek": a.tetelek}, {}, ma)
    assert [(x["nev"], x["kelte"], x["osszeg"]) for x in v if x["honap"] == "2027-01"] == [
        ("Streaming", "2027-01-05", 4490), ("Mobil", "2027-01-28", 1500)]
