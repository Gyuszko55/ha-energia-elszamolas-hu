"""2.16.2: a Mátrix telefonon kész, fekvő A4-es PDF-ként töltődik le; hiba esetén a nyomtatási lap a tartalék."""
import re
from pathlib import Path

JS = Path(__file__).parent.parent / "custom_components" / "hu_rezsi" / "frontend" / "rezsi-panel-fo.js"


def _metodus(nev):
    s = JS.read_text(encoding="utf-8")
    m = re.search(rf"\n  (?:async )?{nev}\([^)]*\) \{{\n.*?\n  \}}\n", s, re.S)
    assert m, nev
    return m.group(0)


def test_mobilon_pdf_hibanal_nyomtatasi_lap():
    s = _metodus("_mxNyomtat")
    assert "size: A4 landscape" in s
    ag = s[s.index("if (this._mobil())"):]
    assert "this._mxPdf(html, nev).catch(" in ag
    assert ag.count("this._nyomtatoKeretbe(html)") == 2  # tartalék és az asztali út


def test_pdf_fekvo_a4():
    s = _metodus("_mxPdf")
    assert "842, 595)" in s and "LW = 1123, LH = 794" in s
    assert "keret.remove()" in s
