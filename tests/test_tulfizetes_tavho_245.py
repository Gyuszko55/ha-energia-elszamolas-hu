"""2.4.5 – távhő túlfizetés lekövetése (kitalált sorszámok, a valós szerkezettel): az elszámoló jóváírás után a 0 Ft
fizetendőjű részszámlák is megérkezett számlák (nincs hamis „elmaradt”), a havi hődíj-átalány a legutóbbi részszámláról
jön, és a megmaradó túlfizetés a további számlákra előre van vetítve, amíg el nem fogy."""
from datetime import date
from decimal import Decimal as D

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
import modell
from szamla_import import esedekes


def _szamlak():
    return {
        "T1": {"kelte": "2026-09-08", "osszeg": "-22137", "tipus": "elszamolo", "elszamolt_tavho": {"gj": "0"}},
        "T2": {"kelte": "2026-10-13", "osszeg": "0", "tipus": "resz", "elszamolt_tavho": {"gj": "0"}},
        "T3": {"kelte": "2026-11-12", "osszeg": "0", "tipus": "resz", "elszamolt_tavho": {"gj": "0.4022"}},
        "T0": {"kelte": "2026-08-11", "osszeg": "494", "tipus": "resz", "elszamolt_tavho": {"gj": "0"}},
        "R1": {"kelte": "2025-11-13", "osszeg": "10720", "tipus": "resz", "elszamolt_tavho": {"gj": "2.0939"}},
    }


def test_nulla_fizetendos_szamla_is_az_utem_resze():
    e = esedekes({"szamlak": _szamlak()}, date(2026, 11, 29), 1, D(5280))
    assert e["kovetkezo_datum"] == date(2026, 12, 12) and not e["elmaradt"]
    assert e["kovetkezo_osszeg"] == 5280
    # várható összeg nélkül az utolsó nem nulla számla összege (nem a 0 Ft)
    assert esedekes({"szamlak": _szamlak()}, date(2026, 11, 29), 1, None)["kovetkezo_osszeg"] == -22137


def test_hodij_atalany_a_legutobbi_reszszamlarol():
    assert modell.tavho_gj_szamlarol({"szamlak": _szamlak()}) == D("0.4022")
    sz = modell.szorzok({"kozmu": "tavho", "legterfogat": "118.3", "futes_gj_ho": "2.0939"}, {"szamlak": _szamlak()})
    assert sz == {"legterfogat": D("118.3"), "futes_gj_ho": D("0.4022")}
    # számla híján a beállítás
    assert modell.szorzok({"kozmu": "tavho", "futes_gj_ho": "2.0939"}, {})["futes_gj_ho"] == D("2.0939")


def test_tulfizetes_elorevetitese_amig_el_nem_fogy():
    from custom_components.hu_rezsi.koordinator import RezsiKoordinator as K

    es = {"kovetkezo_datum": date(2026, 12, 12), "kovetkezo_osszeg": 0, "kovetkezo_osszeg_brutto": 5280, "periodus_honap": 1}
    lista = K._beszamitas_elorevetites(D(8012), es)  # 13 292 − a decemberi (novemberi időszakú) 5 280
    assert [(x["datum"], x["fizetendo"], x["marad"]) for x in lista] == [("2027-01-12", 0, 2732), ("2027-02-12", 2548, 0)]
    assert K._beszamitas_elorevetites(D(0), es) == []
    assert K._beszamitas_elorevetites(D(100), None) == []
