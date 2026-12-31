"""2.16.0: a Mátrixban a tételes fiók (előfizetések, biztosítások) is megjelenik; nyomtatható nézet (nyomtató ikon).
Kitalált adatokkal."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).parent.parent / "custom_components" / "hu_rezsi" / "frontend" / "rezsi-panel-fo.js"


def _cellak(fiok: dict) -> dict:
    if not shutil.which("node"):
        pytest.skip("nincs node")
    s = JS.read_text(encoding="utf-8")
    a = s.index("  _mxTetelesCellak(f) {")
    b = s.index("\n  _mxCellak(", a)
    js = ('const TOBBHAVI = { 2: "Kéthavi", 3: "Negyedéves", 6: "Félévi", 12: "Éves" };'
          'const ft = (x) => (x == null ? "–" : `${x} Ft`); const fejNap = (x) => x;'
          f"const o = {{ {s[a:b]} }};"
          f"console.log(JSON.stringify(o._mxTetelesCellak({json.dumps(fiok)})))")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


FIOK = {
    "teteles": True, "tipus": {"mod_felirat": "tételes"},
    "tetelek": [
        {"nev": "Zene", "osszeg_ft": 2000, "gyakorisag_honap": 1, "havi_ft": 2000, "eves_ft": 24000, "kovetkezo_datum": "2027-01-05"},
        {"nev": "Lakásbiztosítás", "osszeg_ft": 9000, "gyakorisag_honap": 3, "havi_ft": 3000, "eves_ft": 36000, "kovetkezo_datum": "2027-02-10"},
    ],
    "esedekes": {"kovetkezo_datum": "2027-01-05", "kovetkezo_osszeg": 2000, "e_havi_kiallitott": 11000},
    "fizetes": {"nyitott_db": 0, "lejart_db": 0},
}


def test_teteles_fiok_cellai():
    c = _cellak(FIOK)
    assert set(c) == {"meres", "mod", "utem", "folyo", "varhato", "kov", "dikt", "eves", "foly"}
    assert c["mod"]["t"] == "tételes" and c["meres"]["s"] == "na" and c["dikt"]["s"] == "na"
    assert c["utem"]["sub"] == "2 tétel · havi, negyedéves"
    assert c["varhato"]["t"] == "havi 5000 Ft" and c["varhato"]["sub"] == "évente 60000 Ft"
    assert c["kov"]["t"] == "2027-01-05" and "Zene" in c["kov"]["sub"] and "Lakásbiztosítás" not in c["kov"]["sub"]
    assert c["foly"]["t"] == "rendezett"


def test_lejart_tetel_teendo():
    c = _cellak({**FIOK, "fizetes": {"lejart_db": 1, "lejart_ft": 9000, "nyitott_db": 1, "nyitott_ft": 9000}})
    assert c["foly"]["s"] == "tenni" and c["foly"]["t"] == "lejárt 9000 Ft"


def test_matrix_nem_szuri_ki_a_teteles_fiokot_es_van_nyomtatas():
    s = JS.read_text(encoding="utf-8")
    assert "h.fiokok.filter((f) => !f.hiba && !f.megszunt))" in s
    assert 'data-mxnyomtat="' in s and "_mxNyomtat(entry)" in s and "size: A4 landscape" in s
