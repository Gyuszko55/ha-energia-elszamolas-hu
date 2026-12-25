"""07a M2 – a névre ágazó feltételek helyett a leíró képességei: a viselkedés változatlan."""

from datetime import date

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import beallitas, email_ha, fioktipusok
from custom_components.hu_rezsi.szamla_import import szamla_statisztika


@pytest.mark.parametrize("data", [{}, {"kozmu": None}, {"kozmu": "biztositas"}])
def test_ismeretlen_kozmu_semleges(data):
    """Hiányzó / ismeretlen közmű: mint korábban a „nincs a FIX_DIJAS / VALTOZO_OSSZEGU halmazban”."""
    t = beallitas.tipus(data)
    assert t.mert and t.utem == "beallitott" and t.elmaradt_jelzes and t.osszeg == "mert"
    assert not (t.mappa_nelkul_tanul or t.egy_gombos) and t.tanulas_uzenet == "szamla" and t.azonosito == "mero"
    assert beallitas.fix_dijas(data) is False


def test_fix_dijas_valtozatlan():
    for k in fioktipusok.KOZMUVEK:
        assert beallitas.fix_dijas({"kozmu": k}) == (k in {"hulladek", "kozos", "tavkozles", "hitel", "uzemanyag", "elofizetes"}), k
    assert beallitas.fix_dijas({"kozmu": "gaz", "dijszabas": "gaz/mero_nelkuli"}) is True


def test_egy_gombos_valtozatlan():
    assert email_ha.EGY_GOMBOS == {"tavkozles": "tavkozles/elofizetes", "hitel": "hitel/torleszto", "uzemanyag": "uzemanyag/kartya"}


def _tarolt():
    return {"szamlak": {f"S{i}": {"kelte": k, "osszeg": o, "szamlaertek": o, "tipus": "egyeb"}
                        for i, (k, o) in enumerate([("2026-10-01", "100"), ("2026-11-01", "130"), ("2026-12-01", "160")])}}


@pytest.mark.parametrize("valtozo", [False, True])
def test_statisztika_ket_kapcsolo_egyenerteku(valtozo):
    """A `valtozo` két kapcsolója (elmaradt_jelzes, atlag_osszeg) a régi hívással azonos eredményt ad."""
    regi = szamla_statisztika(_tarolt(), date(2027, 3, 1), fix_dij=True, honap=1, valtozo=valtozo)
    uj = szamla_statisztika(_tarolt(), date(2027, 3, 1), fix_dij=True, honap=1, elmaradt_jelzes=not valtozo, atlag_osszeg=valtozo)
    assert regi == uj
    assert uj["kovetkezo_osszeg"] == (130 if valtozo else 160)
    assert ("elmaradt számla" in (uj["figyelmeztetes"] or "")) is (not valtozo)
