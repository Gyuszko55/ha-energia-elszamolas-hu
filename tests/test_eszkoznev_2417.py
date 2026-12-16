"""2.4.17: több háztartásnál a fiók eszközneve elé a háztartás neve kerül (azonos nevű fiókok megkülönböztetése
a műveletek fiókválasztójában). Futó HA nélkül, kitalált adatokkal."""
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from custom_components.hu_rezsi import eszkoznev as m

DOMAIN = "hu_rezsi"


def test_nev_egy_es_tobb_haztartasnal():
    assert m.eszkoznev("Otthon", "Gáz", False) == "Gáz"
    assert m.eszkoznev("Otthon", "Gáz", True) == "Otthon – Gáz"
    assert m.eszkoznev("  Nyaraló ", "Gáz", True) == "Nyaraló – Gáz"
    assert m.eszkoznev("", "Gáz", True) == "Gáz"


class _Reg:
    def __init__(self, eszkozok):
        self.eszkozok = eszkozok
        self.frissitve = []

    def async_update_device(self, did, name):
        self.frissitve.append((did, name))
        for e in self.eszkozok:
            if e.id == did:
                e.name = name


def _hass(entries):
    def async_entries(domain, include_ignore=True):
        assert domain == DOMAIN and include_ignore is False
        return list(entries)

    return SimpleNamespace(config_entries=SimpleNamespace(async_entries=async_entries))


def _entry(eid, title, fiokok):
    return SimpleNamespace(entry_id=eid, title=title,
                           subentries={sid: SimpleNamespace(title=t) for sid, t in fiokok.items()})


def _eszk(did, entry_id, ident, name, name_by_user=None):
    return SimpleNamespace(id=did, config_entry_id=entry_id, identifiers={(DOMAIN, ident)}, name=name,
                           name_by_user=name_by_user)


@pytest.fixture
def kornyezet(monkeypatch):
    a = _entry("A", "Otthon", {"a1": "Gáz", "a2": "Áram"})
    b = _entry("B", "Nyaraló", {"b1": "Gáz"})
    eszkozok = [_eszk("dA", "A", "A", "Otthon"), _eszk("da1", "A", "a1", "Gáz"), _eszk("da2", "A", "a2", "Áram"),
                _eszk("dB", "B", "B", "Nyaraló"), _eszk("db1", "B", "b1", "Gáz", name_by_user="Hétvégi gáz")]
    reg = _Reg(eszkozok)
    monkeypatch.setattr(m.dr, "async_get", lambda hass: reg)
    monkeypatch.setattr(m.dr, "async_entries_for_config_entry",
                        lambda r, eid: [e for e in r.eszkozok if e.config_entry_id == eid])
    return a, b, reg


def test_ket_haztartas_elotagot_kap_a_haztartas_eszkoze_nem(kornyezet):
    a, b, reg = kornyezet
    hass = _hass([a, b])
    assert m.tobb_haztartas(hass)
    assert m.fiok_eszkoznev(hass, a, "Gáz") == "Otthon – Gáz"
    assert m.nevek_frissitese(hass) == 3
    nevek = {e.id: e.name for e in reg.eszkozok}
    assert nevek == {"dA": "Otthon", "da1": "Otthon – Gáz", "da2": "Otthon – Áram", "dB": "Nyaraló", "db1": "Nyaraló – Gáz"}
    # a felhasználó saját neve (name_by_user) érintetlen: a HA azt mutatja
    assert next(e for e in reg.eszkozok if e.id == "db1").name_by_user == "Hétvégi gáz"
    assert m.nevek_frissitese(hass) == 0  # másodszorra nincs teendő


def test_torles_utan_egy_haztartas_elotag_nelkul(kornyezet):
    a, b, reg = kornyezet
    hass = _hass([a, b])
    m.nevek_frissitese(hass)
    assert m.nevek_frissitese(hass, kiveve="B") == 2  # B törlése: A fiókjai visszakapják a puszta nevet
    assert {e.id: e.name for e in reg.eszkozok if e.config_entry_id == "A"} == {"dA": "Otthon", "da1": "Gáz", "da2": "Áram"}


def test_egy_haztartasnal_nincs_valtozas(kornyezet):
    a, _b, reg = kornyezet
    hass = _hass([a])
    assert not m.tobb_haztartas(hass)
    assert m.fiok_eszkoznev(hass, a, "Gáz") == "Gáz"
    assert m.nevek_frissitese(hass) == 0 and reg.frissitve == []
