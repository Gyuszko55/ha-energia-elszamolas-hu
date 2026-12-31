"""07b E3 (2.11.1): az összesítésben az előfizetéses fiók tételei, havi és éves díja, és a tárgyhónap tétel-forrású
számláin a tétel neve és kulcsa. Kitalált adatokkal, futó HA nélkül."""
from datetime import datetime
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import osszesites as O
from custom_components.hu_rezsi.const import FIOK, TETEL
from custom_components.hu_rezsi.koordinator import RezsiKoordinator

MA = datetime(2026, 12, 10, 12, 0)


def _sub(tipus, cim, data):
    return SimpleNamespace(subentry_type=tipus, title=cim, data=data)


def _tetel(kulcs, osszeg, gyak, nap, mod, honap=None):
    d = {"fiok": "F", "kulcs": kulcs, "osszeg": osszeg, "gyakorisag": gyak, "nap": nap, "fizetesi_mod": mod, "tol": "2026-12-01"}
    return d | ({"honap": honap} if honap else {})


def _koord():
    subs = {"F": _sub(FIOK, "Előfizetések", {"kozmu": "elofizetes"}),
            "T1": _sub(TETEL, "Streaming", _tetel("s1", 4490, "havi", 5, "kartya")),
            "T2": _sub(TETEL, "Mobil", _tetel("m1", 1500, "havi", 28, "atutalas")),
            "T3": _sub(TETEL, "Lakásbiztosítás", _tetel("l1", 52000, "eves", 15, "atutalas", honap=3))}
    tarolt = {}
    k = RezsiKoordinator.__new__(RezsiKoordinator)
    k.config_entry = SimpleNamespace(entry_id="E1", subentries=subs)
    k.tarolo = SimpleNamespace(fiok=lambda sid: tarolt)
    k.dijnet_fizetett = {}
    k.javitott_szamlak = lambda sid: tarolt.get("szamlak") or {}
    k.fizetes_allapotok = k._fizetes_nyers
    a, _ = k._tetel_fiok("F", subs["F"], tarolt, MA)
    return k, subs["F"], a


def test_targyho_tetel_nevvel_es_kulccsal():
    k, _, a = _koord()
    t = O.targyho(k, "F", a, MA.date())
    assert [(x["nev"], x["tetel"], x["osszeg_ft"], x["fizetve"]) for x in t["szamlak"]] == [
        ("Streaming", "s1", 4490, True), ("Mobil", "m1", 1500, False)]
    assert t["varhato_ft"] == 0 and t["szamlak"][0]["fizetve_forras"] == "kartya"


def test_fiok_tetelek_havi_es_eves_dij():
    k, sub, a = _koord()
    f = O._fiok("F", sub, a, None, O.targyho(k, "F", a, MA.date()))
    assert f["kategoria"] == "egyeb" and "eddig_ft" not in f
    assert [t["nev"] for t in f["tetelek"]] == ["Streaming", "Mobil", "Lakásbiztosítás"]
    assert all("sid" not in t for t in f["tetelek"])
    lb = f["tetelek"][-1]
    assert lb["kulcs"] == "l1" and lb["e_havi"] is False and lb["kovetkezo_datum"] == "2027-03-15" and lb["havi_ft"] == 4333
    assert f["havi_dij_ft"] == 4490 + 1500 + 4333 and f["eves_dij_ft"] == 12 * 5990 + 52000
    assert f["kovetkezo_szamla"] == {"datum": "2026-12-28", "osszeg_ft": 1500}


def test_nem_teteles_fioknal_nincs_tetelek_mezo():
    sub = _sub(FIOK, "Szemét", {"kozmu": "hulladek"})
    a = SimpleNamespace(hiba=None, egyseg="db", megszunt=None, nyitott=None, aktualis_ar=None, argorbe=None,
                        esedekes=None, egyenleg=None)
    f = O._fiok("H", sub, a, None)
    assert "tetelek" not in f and "havi_dij_ft" not in f
