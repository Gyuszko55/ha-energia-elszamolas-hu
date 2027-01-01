"""07b E2: a tételes (előfizetéses) fiók bekötése – a koordinátor ága, a szenzorértékek, a háztartási összeg, az
újratöltési lenyomat, a határidő-értesítő és a fordítások. Kitalált adatokkal. (A varázslókat és a fiók törlésekor
a tételek törlését a próba-HA-n néztük végig – ehhez itt nincs HA-tesztkörnyezet.)"""
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace
import json

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import elofizetes as E
import fioktipusok
from custom_components.hu_rezsi import _lenyomat, _tetel_lenyomat, beallitas, hatarido_ertesites, osszesites, sensor
from custom_components.hu_rezsi.const import FIOK, POSTAFIOK, TETEL
from custom_components.hu_rezsi.koordinator import RezsiKoordinator

MA = datetime(2026, 12, 10, 12, 0)
FORDITAS = Path(fioktipusok.__file__).parent / "translations"


@pytest.fixture(autouse=True)
def _rogzitett_ma(monkeypatch):
    """A fizetési állapot (koordinátor _fizetes_nyers) a valódi mai napot nézi: a tesztben MA napja legyen a „ma”,
    különben a dec. 28-i átutalásos tétel dec. 28. után lejártnak látszik."""
    from custom_components.hu_rezsi import koordinator

    class _Nap(date):
        @classmethod
        def today(cls):
            return MA.date()

    monkeypatch.setattr(koordinator, "date", _Nap)
    monkeypatch.setattr(osszesites, "date", _Nap)  # a háztartási összeg is a „ma” hónapját nézi


def _sub(tipus, cim, data):
    return SimpleNamespace(subentry_type=tipus, title=cim, data=data)


def _tetel(fiok, kulcs, osszeg, gyak, nap, mod, honap=None, szolg=""):
    d = {"fiok": fiok, "kulcs": kulcs, "osszeg": osszeg, "gyakorisag": gyak, "nap": nap, "fizetesi_mod": mod,
         "tol": "2026-12-01", "szolgaltato": szolg}
    return d | ({"honap": honap} if honap else {})


def _koord():
    subs = {
        "F": _sub(FIOK, "Előfizetések", {"kozmu": "elofizetes", "szolgaltato": "egyedi", "dijszabas": "elofizetes/tetelek"}),
        "V": _sub(FIOK, "Villany", {"kozmu": "villany"}),
        "T1": _sub(TETEL, "Streaming", _tetel("F", "s1", 4490, "havi", 5, "kartya", szolg="Példa Média Kft.")),
        "T2": _sub(TETEL, "Mobil", _tetel("F", "m1", 1500, "havi", 28, "atutalas")),
        "T3": _sub(TETEL, "Lakásbiztosítás", _tetel("F", "l1", 52000, "eves", 15, "atutalas", honap=3, szolg="Minta Biztosító Zrt.")),
        "T9": _sub(TETEL, "Másik fiók tétele", _tetel("X", "x1", 100, "havi", 1, "kartya")),
    }
    tarolok = {"F": {}, "V": {}}
    k = RezsiKoordinator.__new__(RezsiKoordinator)
    k.config_entry = SimpleNamespace(entry_id="E1", subentries=subs)
    k.tarolo = SimpleNamespace(fiok=lambda sid: tarolok[sid])
    k.dijnet_fizetett = {}
    k.javitott_szamlak = lambda sid: tarolok[sid].get("szamlak") or {}
    return k, tarolok


def test_tetelekbol_csak_az_elofizetes():
    assert [k for k in fioktipusok.KOZMUVEK if beallitas.tetelekbol({"kozmu": k})] == ["elofizetes"]
    assert beallitas.kategoria({"kozmu": "elofizetes"}) == "egyeb" and beallitas.fix_dijas({"kozmu": "elofizetes"})


def test_tetel_bejegyzesek_fiokonkent():
    k, _ = _koord()
    assert set(k.tetel_bejegyzesek("F")) == {"T1", "T2", "T3"} and set(k.tetel_bejegyzesek()) == {"T1", "T2", "T3", "T9"}
    assert {t["nev"] for t in k.tetel_adatok("F")} == {"Streaming", "Mobil", "Lakásbiztosítás"}
    assert set(k.fiokok()) == {"F", "V"}, "a tétel nem fiók"


def test_tetel_fiok_allapota():
    k, tarolok = _koord()
    a, valtozott = k._tetel_fiok("F", k.fiokok()["F"], tarolok["F"], MA)
    assert valtozott and sorted(tarolok["F"]["szamlak"]) == ["T-m1-2026-12", "T-s1-2026-12"]
    assert a.hiba is None and a.nyitott is None and a.egyseg == "db"
    assert a.esedekes["e_havi_osszesen"] == 5990 and a.esedekes["kovetkezo_datum"] == date(2026, 12, 28)
    assert a.szamla_stat["eves_osszeg"] == 4490 and a.szamla_stat["eves_db"] == 1, "a még el nem esett (dec. 28.) nem számít"
    assert a.utolso_szamla["sorszam"] == "T-s1-2026-12"
    assert a.utem["szolgaltato"] == "Minta Biztosító Zrt., Példa Média Kft."
    assert [t["nev"] for t in a.tetelek] == ["Streaming", "Mobil", "Lakásbiztosítás"]
    assert not k._tetel_fiok("F", k.fiokok()["F"], tarolok["F"], MA)[1], "második kör: nincs változás"


def test_szenzorertekek():
    k, tarolok = _koord()
    a, _ = k._tetel_fiok("F", k.fiokok()["F"], tarolok["F"], MA)
    L = {x.key: x for x in sensor.FIOK_LEIRASOK}
    assert L["tetel_havi"].ertek(a) == 4490 + 1500 + 4333 and L["tetel_havi"].attr(a)["tetelek_szama"] == 3
    assert L["tetel_eves"].ertek(a) == 4490 * 12 + 1500 * 12 + 52000
    assert L["tetel_e_havi"].ertek(a) == 5990
    assert L["tetel_e_havi"].attr(a) | {"tetelek": None} == {"fizetve": 4490, "fizetendo": 1500, "lejart": 0, "tetelek": None}
    assert L["kovetkezo_szamla"].ertek(a) == date(2026, 12, 28) and L["kovetkezo_szamla"].elerheto(a)
    assert all(L[x].elerheto(a) for x in sensor.TETEL_KULCSOK)
    assert sensor.TETEL_KULCSOK <= set(L) and sensor.TETEL_SAJAT <= sensor.TETEL_KULCSOK


def test_haztartas_reszek_e_havi_osszeggel():
    k, tarolok = _koord()
    a, _ = k._tetel_fiok("F", k.fiokok()["F"], tarolok["F"], MA)
    k.data = {"F": a}
    for fajta in ("eddig", "varhato", "esedekes"):
        assert osszesites.haztartas_reszek(k, fajta, "egyeb") == {"Előfizetések": 5990}, fajta
    assert osszesites.haztartas_reszek(k, "eddig", "rezsi") == {}


def test_lenyomat_tetel_nelkul():
    subs = {"F": _sub(FIOK, "Előfizetések", {"kozmu": "elofizetes"}), "P": _sub(POSTAFIOK, "posta", {"oauth_refresh_token": "x"}),
            "T1": _sub(TETEL, "Streaming", {"osszeg": 4490})}
    entry = SimpleNamespace(title="Otthon", data={}, subentries=subs)
    l1, t1 = _lenyomat(entry), _tetel_lenyomat(entry)
    subs["T1"] = _sub(TETEL, "Streaming", {"osszeg": 4990})
    subs["T2"] = _sub(TETEL, "Mobil", {"osszeg": 1500})
    assert _lenyomat(entry) == l1, "tétel változása nem tölti újra az otthont"
    assert _tetel_lenyomat(entry) != t1 and set(_tetel_lenyomat(entry)) == {"T1", "T2"}
    subs["F"] = _sub(FIOK, "Előfizetések 2", {"kozmu": "elofizetes"})
    assert _lenyomat(entry) != l1


def test_hatarido_ertesites_kihagyja_az_automatikusat():
    tarolt = {}
    tet = [{**_tetel("F", "s1", 4490, "havi", 12, "kartya"), "nev": "Streaming"},
           {**_tetel("F", "m1", 1500, "havi", 12, "atutalas"), "nev": "Mobil"}]
    E.szinkron(tarolt, tet, MA.date())
    from custom_components.hu_rezsi import fizetes
    allap = {s: fizetes.allapot(s, x, None, None, MA.date()) for s, x in tarolt["szamlak"].items()}
    t = hatarido_ertesites.tetelek([("Otthon", "F", "Előfizetések", tarolt["szamlak"], allap)], MA.date())
    assert [x["sorszam"] for x in t] == ["T-m1-2026-12"]


@pytest.mark.parametrize("nyelv", ["hu", "en"])
def test_forditasok(nyelv):
    t = json.loads((FORDITAS / f"{nyelv}.json").read_text(encoding="utf-8"))
    assert set(t["selector"]["kozmu"]["options"]) == set(fioktipusok.KOZMUVEK)
    assert set(t["selector"]["tetel_gyakorisag"]["options"]) == set(E.GYAKORISAG)
    assert set(t["selector"]["tetel_fizetesi_mod"]["options"]) == set(E.FIZETESI_MOD)
    assert set(t["selector"]["honap"]["options"]) == {str(i) for i in range(1, 13)}
    tt = t["config_subentries"]["tetel"]
    _, hibak = E.ervenyesit({"osszeg": 0, "gyakorisag": "x", "nap": 0, "fizetesi_mod": "y", "tol": "rossz"}, MA.date())
    _, hibak2 = E.ervenyesit({"osszeg": 1, "gyakorisag": "eves", "nap": 1, "fizetesi_mod": "kartya"}, MA.date())
    assert set(hibak.values()) | set(hibak2.values()) | {"nev_kell"} <= set(tt["error"])
    assert {"user", "reconfigure"} <= set(tt["step"]) and "nincs_tetel_fiok" in tt["abort"]
    assert set(tt["step"]["user"]["data"]) == {"nev", "fiok", "szolgaltato", "osszeg", "gyakorisag", "nap", "honap", "fizetesi_mod", "penznem"}  # 2.13.0: + penznem
    assert "tetelfiok" in t["config_subentries"]["fiok"]["step"]
    assert {"tetel_havi", "tetel_eves", "tetel_e_havi"} <= set(t["entity"]["sensor"])


def test_dijszabas_sablon_betoltheto():
    from motor.dijszabas import DijszabasTar
    from tests.conftest import DIJSZABASOK
    tar = DijszabasTar.mappabol(DIJSZABASOK)
    assert tar.dijszabasok["elofizetes/tetelek"].kozmu == "elofizetes"
    assert "elofizetes" in tar.szolgaltatok["egyedi"]["kozmu"]
