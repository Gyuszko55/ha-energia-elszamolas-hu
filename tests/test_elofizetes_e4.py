"""07b E4 (2.12.0): a panel – a tételes fiók panel-adata és a tétel mentése / törlése websocketen (a HA-űrlappal
közös ellenőrzéssel). Kitalált adatokkal, futó HA nélkül (a websocket-kezelők a dekorátorok alól kibontva)."""
import asyncio
import inspect
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from homeassistant.config_entries import ConfigEntryState

from custom_components.hu_rezsi import panel
from custom_components.hu_rezsi.const import DOMAIN, FIOK, TETEL
from custom_components.hu_rezsi.koordinator import RezsiKoordinator

MA = datetime(2026, 12, 10, 12, 0)


def _sub(tipus, cim, data):
    return SimpleNamespace(subentry_type=tipus, title=cim, data=data)


def _tetel(kulcs, osszeg, gyak, nap, mod, honap=None):
    d = {"fiok": "F", "kulcs": kulcs, "osszeg": osszeg, "gyakorisag": gyak, "nap": nap, "fizetesi_mod": mod, "tol": "2026-12-01"}
    return d | ({"honap": honap} if honap else {})


def _koord():
    subs = {"F": _sub(FIOK, "Előfizetések", {"kozmu": "elofizetes", "dijszabas": "elofizetes/tetelek"}),
            "V": _sub(FIOK, "Villany", {"kozmu": "villany"}),
            "T1": _sub(TETEL, "Streaming", _tetel("s1", 4490, "havi", 5, "kartya")),
            "T2": _sub(TETEL, "Mobil", _tetel("m1", 1500, "havi", 28, "atutalas"))}
    tarolt = {}
    k = RezsiKoordinator.__new__(RezsiKoordinator)
    k.config_entry = SimpleNamespace(entry_id="E1", subentries=subs)
    k.tarolo = SimpleNamespace(fiok=lambda sid: tarolt)
    k.dijnet_fizetett = {}
    k.javitott_szamlak = lambda sid: tarolt.get("szamlak") or {}
    k.fizetes_allapotok = k._fizetes_nyers
    a, _ = k._tetel_fiok("F", subs["F"], tarolt, MA)
    k.data = {"F": a}
    return k, subs, tarolt


def test_tetel_fiok_panel_adata():
    k, subs, tarolt = _koord()
    d = panel._tetel_fiok_adat(k, "F", subs["F"], k.data["F"], tarolt, "DEV1")
    assert d["teteles"] and d["fix_dij"] and d["hiba"] is None and d["device_id"] == "DEV1"
    assert d["tipus"]["osszeg"] == "tetelek" and d["kategoria"] == "egyeb"
    assert [t["nev"] for t in d["tetelek"]] == ["Mobil", "Streaming"] and all(t["sid"] for t in d["tetelek"])
    assert d["havi_dij"] == 5990 and d["eves_dij"] == 12 * 5990
    assert d["esedekes"]["e_havi_osszesen"] == 5990 and d["esedekes"]["kovetkezo_datum"] == "2026-12-28"
    assert [x["sorszam"] for x in d["szamlak"]] == ["T-m1-2026-12", "T-s1-2026-12"]
    assert d["szamlak"][0]["nev"] == "Mobil" and d["szamlak"][0]["tetel"] == "m1"
    assert "eddig" not in d and d["leolvasasok"] == [] and d["regiszterek"] == []
    assert panel._tetel_fiok_adat(k, "F", subs["F"], None, tarolt, None)["hiba"] == "még nincs adat"


class _Kapcsolat:
    def __init__(self):
        self.eredmeny = self.hiba = None
        self.user = SimpleNamespace(is_admin=True)

    def send_result(self, _id, r):
        self.eredmeny = r

    def send_error(self, _id, kod, uzenet):
        self.hiba = (kod, uzenet)


def _hass(subs):
    frissit = []
    entry = SimpleNamespace(entry_id="E1", domain=DOMAIN, state=ConfigEntryState.LOADED, subentries=subs,
                            runtime_data=SimpleNamespace(tetel_frissites=lambda sid: asyncio.sleep(0, frissit.append(sid))))
    naplo = []

    def add(e, sub):
        naplo.append(("uj", sub.title, dict(sub.data)))
        subs[f"N{len(subs)}"] = _sub(sub.subentry_type, sub.title, dict(sub.data))

    ce = SimpleNamespace(
        async_get_entry=lambda eid: entry if eid == "E1" else None,
        async_add_subentry=add,
        async_update_subentry=lambda e, s, title, data: naplo.append(("mod", title, data)),
        async_remove_subentry=lambda e, sid: naplo.append(("torol", sid)),
    )
    return SimpleNamespace(config_entries=ce), naplo, frissit


def _hiv(fv, hass, msg):
    k = _Kapcsolat()
    asyncio.run(inspect.unwrap(fv)(hass, k, {"id": 1, **msg}))
    return k


def test_tetel_ment_uj_es_modositas():
    _, subs, _ = _koord()
    hass, naplo, frissit = _hass(subs)
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "hu_rezsi/tetel_ment", "entry_id": "E1", "nev": " Lakásbiztosítás ",
             "adat": {"fiok": "F", "osszeg": 52000, "gyakorisag": "eves", "nap": 15, "honap": 3, "fizetesi_mod": "atutalas", "szolgaltato": ""}})
    assert k.eredmeny == {"ok": True} and frissit == ["F"]
    fajta, nev, adat = naplo[0]
    assert fajta == "uj" and nev == "Lakásbiztosítás" and adat["honap"] == 3 and adat["fiok"] == "F" and len(adat["kulcs"]) == 10
    assert "szolgaltato" not in adat or not adat["szolgaltato"]
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "hu_rezsi/tetel_ment", "entry_id": "E1", "tetel_sid": "T2", "nev": "Mobil",
             "adat": {"fiok": "F", "osszeg": 1990, "gyakorisag": "havi", "nap": 28, "fizetesi_mod": "atutalas"}})
    assert k.eredmeny == {"ok": True}
    assert naplo[1][0] == "mod" and naplo[1][2]["kulcs"] == "m1" and naplo[1][2]["tol"] == "2026-12-01" and naplo[1][2]["osszeg"] == 1990


def test_tetel_ment_hibak():
    _, subs, _ = _koord()
    hass, naplo, _ = _hass(subs)
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "x", "entry_id": "E1", "nev": "", "adat": {"fiok": "F", "osszeg": 0, "gyakorisag": "eves",
             "nap": 40, "fizetesi_mod": "kartya"}})
    assert k.eredmeny["ok"] is False and k.eredmeny["hibak"] == {"osszeg": "osszeg_rossz", "nap": "nap_rossz", "honap": "honap_kell", "nev": "nev_kell"}
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "x", "entry_id": "E1", "nev": "X", "adat": {"fiok": "V", "osszeg": 1, "gyakorisag": "havi",
             "nap": 1, "fizetesi_mod": "kartya"}})
    assert k.eredmeny == {"ok": False, "hibak": {"fiok": "fiok_rossz"}}
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "x", "entry_id": "E1", "tetel_sid": "V", "nev": "X", "adat": {"fiok": "F"}})
    assert k.hiba[0] == "nincs_tetel"
    assert _hiv(panel.ws_tetel_ment, hass, {"type": "x", "entry_id": "NINCS", "nev": "X", "adat": {}}).hiba[0] == "nincs_otthon"
    assert naplo == []


def test_tetel_torles():
    _, subs, _ = _koord()
    hass, naplo, frissit = _hass(subs)
    assert _hiv(panel.ws_tetel_torles, hass, {"type": "x", "entry_id": "E1", "tetel_sid": "T1"}).eredmeny == {"ok": True}
    assert naplo == [("torol", "T1")] and frissit == ["F"]
    assert _hiv(panel.ws_tetel_torles, hass, {"type": "x", "entry_id": "E1", "tetel_sid": "F"}).hiba[0] == "nincs_tetel"


def test_panel_js_tetel_kartya():
    js = (Path(panel.__file__).parent / "frontend" / "rezsi-panel-fo.js").read_text(encoding="utf-8")
    assert "if (f.teteles) return this._elofKartya(f);" in js
    assert 'type: "hu_rezsi/tetel_ment"' in js and 'type: "hu_rezsi/tetel_torles"' in js
    assert "!f.teteles" in js  # a mátrixból, a mérő-, fogyasztás- és egyenleg-témából kimarad
    # a hibakódok magyar szövege a panelen is megvan
    import elofizetes as E
    _, h1 = E.ervenyesit({"osszeg": 0, "gyakorisag": "x", "nap": 0, "fizetesi_mod": "y", "tol": "rossz"}, MA.date())
    _, h2 = E.ervenyesit({"osszeg": 1, "gyakorisag": "eves", "nap": 1, "fizetesi_mod": "kartya"}, MA.date())
    for kod in set(h1.values()) | set(h2.values()) | {"nev_kell", "fiok_rossz"}:
        assert f"{kod}:" in js, kod


def test_tetel_frissites_csak_a_teteles_fiok():
    k, subs, tarolt = _koord()
    regi_villany = object()
    k.data = {"V": regi_villany}
    mentve, adat = [], []
    k.tarolo = SimpleNamespace(fiok=lambda sid: tarolt, ment=lambda: asyncio.sleep(0, mentve.append(1)))
    k.async_set_updated_data = adat.append
    subs["T3"] = _sub(TETEL, "Új tétel", _tetel("u1", 1000, "havi", 2, "kartya"))
    asyncio.run(k.tetel_frissites("F"))
    assert adat[0]["V"] is regi_villany, "a mérős fiókhoz nem nyúl"
    assert "Új tétel" in [t["nev"] for t in adat[0]["F"].tetelek] and "T-u1-2026-12" in tarolt["szamlak"]
    assert mentve == [1]


def test_tetel_ment_devizas():
    """2.13.0: a pénznem a panelről is átmegy (a websocket mezőlistáján), az összeg két tizedesig."""
    _, subs, _ = _koord()
    hass, naplo, _ = _hass(subs)
    k = _hiv(panel.ws_tetel_ment, hass, {"type": "x", "entry_id": "E1", "tetel_sid": "T1", "nev": "Streaming",
             "adat": {"fiok": "F", "penznem": "EUR", "osszeg": "11,49", "gyakorisag": "havi", "nap": 5, "fizetesi_mod": "kartya"}})
    assert k.eredmeny == {"ok": True}
    assert naplo[0][2]["penznem"] == "EUR" and naplo[0][2]["osszeg"] == "11.49"
