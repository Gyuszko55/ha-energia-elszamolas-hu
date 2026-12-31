"""2.10.0: rezsi és egyéb kiadás – hitel, lízing, üzemanyagkártya alapból nem rezsi, fiókonként átkapcsolható.
Futó HA nélkül, kitalált adatokkal."""
import asyncio
import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import beallitas, fioktipusok
from custom_components.hu_rezsi import osszesites as O
from custom_components.hu_rezsi import sensor as S
import custom_components.hu_rezsi as I
import custom_components.hu_rezsi.hang as G
from tests.test_ar_osszesites_250 import _fiok_allapot, _hass
from tests.test_hang import _a, _f, _ny

MAPPA = Path(fioktipusok.__file__).parent


# ------------------------------------------------------------------------------------------- beállítás


@pytest.mark.parametrize("kozmu", fioktipusok.KOZMUVEK)
def test_alapertelmezes_tipusonkent(kozmu):
    vart = "egyeb" if kozmu in ("hitel", "uzemanyag", "elofizetes") else "rezsi"
    assert beallitas.kategoria({"kozmu": kozmu}) == vart


def test_feluliras_mindket_iranyba_es_hibas_ertek():
    assert beallitas.kategoria({"kozmu": "hitel", "kategoria": "rezsi"}) == "rezsi"
    assert beallitas.kategoria({"kozmu": "villany", "kategoria": "egyeb"}) == "egyeb"
    assert beallitas.kategoria({"kozmu": "hitel", "kategoria": "valami"}) == "egyeb"
    assert beallitas.kategoria({}) == "rezsi"


# ------------------------------------------------------------------------------------------- háztartás


def _haz(fiokok, eid="A", title="Otthon"):
    """fiokok: {sid: (név, data)}; a mért fiók 1735 / 3074 Ft, a mérő nélküliek esedékes havi összege a data-ból."""
    subs = {sid: SimpleNamespace(title=t, data={k: v for k, v in d.items() if k != "_havi"}) for sid, (t, d) in fiokok.items()}
    data = {}
    for sid, (_t, d) in fiokok.items():
        a = _fiok_allapot(1735, 3074)
        # 2.14.0: a havi „esedekes” pénztárkönyv szerint – számla nélkül a még nem érkezett (várható) rész számít
        a.esedekes = dict(a.esedekes, e_havi_osszesen=d.get("_havi", 0), e_havi_varhato=d.get("_havi", 0),
                          kovetkezo_datum=date.today())  # 2.17.0: az e havi várható számla napja
        data[sid] = a
    koord = SimpleNamespace(data=data, fiokok=lambda: subs, dijnet_kesz=True)
    return SimpleNamespace(entry_id=eid, title=title, state=None, runtime_data=koord)


def _entry(fiokok):
    from homeassistant.config_entries import ConfigEntryState
    e = _haz(fiokok)
    e.state = ConfigEntryState.LOADED
    return e


VILLANY_HITEL_UZEMANYAG = {
    "v": ("Villany", {"kozmu": "villany"}),
    "h": ("Autólízing", {"kozmu": "hitel", "_havi": 98000}),
    "u": ("Tankolás", {"kozmu": "uzemanyag", "_havi": 30000}),
}


def test_haztartas_reszek_kategoriankent():
    k = _entry(VILLANY_HITEL_UZEMANYAG).runtime_data
    assert O.haztartas_reszek(k, "varhato") == {"Villany": 3074}
    assert O.haztartas_reszek(k, "varhato", "egyeb") == {"Autólízing": 98000, "Tankolás": 30000}
    assert O.haztartas_reszek(k, "varhato", None) == {"Villany": 3074, "Autólízing": 98000, "Tankolás": 30000}


def test_osszesites_rezsi_egyeb_es_fizetendo(monkeypatch):
    hass = _hass(monkeypatch, [_entry(VILLANY_HITEL_UZEMANYAG)])
    h = O.osszesites(hass, ma=date(2026, 12, 17))["haztartasok"][0]
    # a „rezsi” csak a villanyé, az „egyéb” a másik kettőé, a „Fizetendő” mindháromé
    assert (h["eddig_ft"], h["varhato_ft"]) == (1735, 3074)
    assert (h["egyeb_eddig_ft"], h["egyeb_varhato_ft"], h["egyeb_esedekes_ft"]) == (128000, 128000, 128000)
    assert h["fizetendo_ft"] == 3000
    assert {f["nev"]: f["kategoria"] for f in h["fiokok"]} == {"Villany": "rezsi", "Autólízing": "egyeb", "Tankolás": "egyeb"}


def test_osszesites_atkapcsolt_hitel_rezsi(monkeypatch):
    fiokok = dict(VILLANY_HITEL_UZEMANYAG, h=("Autólízing", {"kozmu": "hitel", "kategoria": "rezsi", "_havi": 98000}))
    h = O.osszesites(_hass(monkeypatch, [_entry(fiokok)]), ma=date(2026, 12, 17))["haztartasok"][0]
    assert h["varhato_ft"] == 3074 + 98000 and h["egyeb_varhato_ft"] == 30000


def test_regi_fiokadat_valtozatlan(monkeypatch):
    """Kategória nélküli, csak rezsi fiókok: az összegek a régiek, az egyéb mezők None."""
    h = O.osszesites(_hass(monkeypatch, [_entry({"g": ("Gáz", {"kozmu": "gaz"}), "s": ("Szemét", {"kozmu": "hulladek", "_havi": 9000})})]),
                     ma=date(2026, 12, 17))["haztartasok"][0]
    assert (h["eddig_ft"], h["varhato_ft"]) == (1735 + 9000, 3074 + 9000)
    assert h["egyeb_eddig_ft"] is h["egyeb_varhato_ft"] is h["egyeb_esedekes_ft"] is None


# ------------------------------------------------------------------------------------------- szenzorok


def _szenzor(entry, fajta, kat):
    s = object.__new__(S.HaztartasOsszesen)
    s.coordinator, s._fajta, s._kategoria = entry.runtime_data, fajta, kat
    return s


def test_egyeb_szenzorok():
    e = _entry(VILLANY_HITEL_UZEMANYAG)
    assert _szenzor(e, "varhato", "rezsi").native_value == 3074
    assert _szenzor(e, "varhato", "egyeb").native_value == 128000
    csak_rezsi = _entry({"v": ("Villany", {"kozmu": "villany"})})
    assert _szenzor(csak_rezsi, "varhato", "egyeb").native_value is None
    # van egyéb fiók, de ebben a hónapban nincs része: 0
    nulla = _entry({"v": ("Villany", {"kozmu": "villany"}), "h": ("Hitel", {"kozmu": "hitel", "_havi": 0})})
    assert _szenzor(nulla, "esedekes", "egyeb").native_value == 0


def test_egyeb_szenzor_azonosito_es_forditas(monkeypatch):
    monkeypatch.setattr(S.CoordinatorEntity, "__init__", lambda self, koord: setattr(self, "coordinator", koord))
    entry = SimpleNamespace(entry_id="E1", title="Otthon")
    s = S.HaztartasOsszesen(SimpleNamespace(), entry, "eddig", "egyeb")
    assert s.unique_id == "E1_egyeb_eddig" and s.translation_key == "egyeb_eddig"
    r = S.HaztartasOsszesen(SimpleNamespace(), entry, "eddig")
    assert r.unique_id == "E1_osszesen_eddig" and r.translation_key == "osszesen_eddig"
    for nyelv in ("hu", "en"):
        d = json.loads((MAPPA / "translations" / f"{nyelv}.json").read_text(encoding="utf-8"))
        assert all(f"egyeb_{k}" in d["entity"]["sensor"] for k in ("eddig", "varhato", "esedekes"))
        assert "kategoria" in d["config_subentries"]["fiok"]["step"]["elszamolas"]["data"]
        assert set(d["selector"]["kategoria"]["options"]) == {"rezsi", "egyeb"}


# ------------------------------------------------------------------------------------------- hang


def test_hang_rezsi_es_egyeb_kulon():
    ff = [_f("Áram", "villany", _a(nyitott=_ny(8000, 14500))), _f("Gáz", "gaz", _a(nyitott=_ny(3000, 9000))),
          {**_f("Lízing", "hitel", _a(nyitott=_ny(0, 98000))), "kategoria": "egyeb"}]
    v = G.koltseg_valasz(ff, None)
    assert v.startswith("A folyó elszámolási időszakokban eddig összesen 11 000 forint, az időszakok végére várhatóan 23 500 forint")
    assert v.endswith("Egyéb kiadások, nem rezsi: Lízing eddig 0 forint, várhatóan 98 000 forint.")
    # közmű szerinti kérdésnél nincs szétválasztás
    assert G.koltseg_valasz(ff[2:], "hitel") == "A folyó elszámolási időszakban: Lízing eddig 0 forint, várhatóan 98 000 forint."


# ------------------------------------------------------------------------------------------- értesítés


def test_egyszeri_ertesites(monkeypatch):
    hivas = []
    monkeypatch.setattr(I.persistent_notification, "async_create", lambda hass, uz, title, notification_id: hivas.append((uz, notification_id)))

    async def ment():
        mentve.append(True)

    mentve = []
    subs = {"v": SimpleNamespace(title="Villany", data={"kozmu": "villany"}),
            "h": SimpleNamespace(title="Autólízing", data={"kozmu": "hitel"}),
            "k": SimpleNamespace(title="Céges autó", data={"kozmu": "hitel", "kategoria": "egyeb"})}
    koord = SimpleNamespace(fiokok=lambda: subs, tarolo=SimpleNamespace(adat={"fiokok": {}}, ment=ment))
    entry = SimpleNamespace(entry_id="E1", title="Otthon")
    assert asyncio.run(I.kategoria_ertesites(None, entry, koord)) is True
    assert len(hivas) == 1 and "Autólízing" in hivas[0][0] and "Céges autó" not in hivas[0][0] and mentve
    assert koord.tarolo.adat["kategoria_ertesitve"] is True
    assert asyncio.run(I.kategoria_ertesites(None, entry, koord)) is False and len(hivas) == 1  # egyszer
    # csak rezsi vagy kifejezetten beállított fiókok: nincs értesítés
    koord2 = SimpleNamespace(fiokok=lambda: {"k": subs["k"], "v": subs["v"]}, tarolo=SimpleNamespace(adat={}, ment=ment))
    assert asyncio.run(I.kategoria_ertesites(None, entry, koord2)) is False and len(hivas) == 1
