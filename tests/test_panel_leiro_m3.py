"""07a M3 – a panel a fióktípus leírójából dönt: a websocket-adat és a JS."""

import re
from pathlib import Path

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import email_ha, fioktipusok
from custom_components.hu_rezsi.panel import TIPUS_MEZOK, _tipus_adat

JS = (Path(fioktipusok.__file__).parent / "frontend" / "rezsi-panel-fo.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("kozmu", fioktipusok.KOZMUVEK)
def test_tipus_adat_a_leirobol(kozmu):
    t = fioktipusok.TIPUSOK[kozmu]
    assert _tipus_adat({"kozmu": kozmu}) == {k: getattr(t, k) for k in TIPUS_MEZOK}


def test_tipus_adat_ismeretlen_kozmunal_semleges():
    d = _tipus_adat({})
    assert d["mert"] is True and d["bizonylat"] == "szamla" and d["mod_felirat"] is None


def test_eloiras_es_havidij_a_regi_halmazokkal_egyezik():
    """A JS korábbi feltételei: ELOIRAS = {kozos, hitel}; Saját díjak gomb: fix díjas, nem üzemanyag."""
    assert {k for k, t in fioktipusok.TIPUSOK.items() if t.bizonylat == "eloiras"} == {"kozos", "hitel"}
    assert {k for k, t in fioktipusok.TIPUSOK.items() if not t.mert and t.havidij} == {"hulladek", "kozos", "tavkozles", "hitel"}
    assert set(email_ha.EGY_GOMBOS) == {"tavkozles", "hitel", "uzemanyag"}


def test_js_nem_agazik_tipusnevre():
    # mérő nélküli típusnév csak felirat-táblában (objektumkulcs), idézőjeles összehasonlításban nem
    assert not re.search(r'"(hitel|uzemanyag)"', JS)
    assert "ELOIRAS" not in JS
    assert "f.tipus?.mod_felirat" in JS and 'f?.tipus?.bizonylat === "eloiras"' in JS and "a.egy_gombos" in JS
