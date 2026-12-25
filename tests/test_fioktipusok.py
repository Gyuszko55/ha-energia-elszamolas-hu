"""07a M1 – a fióktípusok leírója: a 2.9.2 viselkedésének pontos leképezése, és a felirat-táblák teljessége."""

from pathlib import Path

import pytest
import yaml

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from tests.conftest import DIJSZABASOK

import fioktipusok
from motor.tipusok import Kozmu

from custom_components.hu_rezsi import ai_beolvaso, ai_tajekoztato, const, hang, sablon


def test_halmazok():
    assert fioktipusok.MERO_NELKULI == {"hulladek", "kozos", "tavkozles", "hitel", "uzemanyag", "elofizetes"}
    assert fioktipusok.VALTOZO == {"uzemanyag"}


def test_sorrend_es_kozmuvek():
    assert fioktipusok.KOZMUVEK == ["villany", "gaz", "viz", "tavho", "hulladek", "kozos", "tavkozles", "hitel", "uzemanyag",
                                    "elofizetes"]
    assert [fioktipusok.TIPUSOK[k].sorrend for k in fioktipusok.KOZMUVEK] == list(range(10))


def test_ismeretlen_kulcs_keyerror():
    with pytest.raises(KeyError):
        fioktipusok.tipus("biztositas")


def test_const_ugyanaz_mint_regen():
    """A const.py állandói a táblából – a tartalmuk a korábbi felsorolással azonos."""
    assert const.EGYSEG == {"villany": "kWh", "gaz": "m³", "viz": "m³", "hulladek": "db", "tavho": "m³", "kozos": "db",
                            "tavkozles": "db", "hitel": "db", "uzemanyag": "db", "elofizetes": "db"}
    assert const.FIX_DIJAS == {"hulladek", "kozos", "tavkozles", "hitel", "uzemanyag", "elofizetes"}
    assert const.VALTOZO_OSSZEGU == {"uzemanyag"}


def test_alap_dijszabas_letezo_fajl():
    for k, t in fioktipusok.TIPUSOK.items():
        assert (DIJSZABASOK / f"{t.alap_dijszabas}.yaml").exists(), k
        assert t.alap_dijszabas.split("/")[0] == k


def test_kozmu_enum_egyezik():
    assert {k.value for k in Kozmu} == set(fioktipusok.KOZMUVEK)


def test_ai_beolvaso_halmaza_egyezik():
    # a sorrend szándékosan a régi (AI-séma); a halmaz azonos – a tételes típus (07b) kivételével: annak nincs
    # beolvasandó számlája
    tetelesek = {k for k, t in fioktipusok.TIPUSOK.items() if t.bizonylat == "tetel"}
    assert tetelesek == {"elofizetes"}
    assert set(ai_beolvaso.KOZMUVEK) == set(fioktipusok.KOZMUVEK) - tetelesek and len(ai_beolvaso.KOZMUVEK) == 9


@pytest.mark.parametrize("tabla", [hang.KOZMU_SZAVAK, hang.KOZMU_NEV, ai_tajekoztato.KOZMU_NEV, sablon.KOZMU_SZAVAK],
                         ids=["hang.KOZMU_SZAVAK", "hang.KOZMU_NEV", "ai_tajekoztato.KOZMU_NEV", "sablon.KOZMU_SZAVAK"])
def test_felirat_tablak_teljesek(tabla):
    assert set(fioktipusok.KOZMUVEK) <= set(tabla)


def test_egyedi_szolgaltato_minden_tipusra():
    szolg = yaml.safe_load((DIJSZABASOK / "szolgaltatok.yaml").read_text(encoding="utf-8"))
    assert set(szolg["egyedi"]["kozmu"]) == set(fioktipusok.KOZMUVEK)


def test_mod_feliratok_a_panel_szerint():
    """A panel mód-címkéje mérő nélküli típusoknál – betűre a 2.9.2 JS-ével. (M3 óta a JS a leíróból veszi – a
    `f.tipus?.mod_felirat` –, így a szövegek már csak itt vannak; a mérő nélküli gázátalány tartaléka a JS-ben.)"""
    t = fioktipusok.TIPUSOK
    assert {k: t[k].mod_felirat for k in fioktipusok.MERO_NELKULI} == {
        "hulladek": "fix díj", "kozos": "előírás", "tavkozles": "fix díj", "hitel": "törlesztő", "uzemanyag": "tankolás szerint",
        "elofizetes": "tételes"}
    fix = "Az összeg időszakonként azonos (a díjszabás vagy az előírás szerint)."
    assert {k: t[k].mod_magyarazat for k in fioktipusok.MERO_NELKULI} == {
        "hulladek": fix, "kozos": fix, "tavkozles": fix, "hitel": fix,
        "uzemanyag": "A havi gyűjtőszámla összege a tankolt mennyiségtől függ: nincs havidíj.",
        "elofizetes": "Fix díjú előfizetések és biztosítások: minden sor egy tétel saját összeggel, gyakorisággal és esedékességgel."}
    js = (Path(fioktipusok.__file__).parent / "frontend" / "rezsi-panel-fo.js").read_text(encoding="utf-8")
    assert 'f.tipus?.mod_felirat || "fix díj"' in js and fix in js
    assert all(t[k].mod_felirat is None for k in fioktipusok.KOZMUVEK if t[k].mert)
