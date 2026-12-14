"""2.4.14 (#6): mérőcsere után a mérőállás-táblázat „számla alapján” (átalány szerinti), „számlából számolva” és
„kezdő óraállás” sorában az adott napon működő mérő gyári száma áll, nem mindig a fiók első (régi) mérőjéé.

Minden adat kitalált."""
from datetime import datetime

import tests.conftest  # noqa: F401

from custom_components.hu_rezsi.koordinator import RezsiKoordinator
from custom_components.hu_rezsi.panel import _mero_napon

REGI, UJ = "M9999000000123", "M2220000000001"

MEROK = [
    {"gyari_szam": REGI, "beepitve": "2020-01-01", "kezdo_allas": 1000, "kiszerelve": "2026-03-10",
     "leolvasasok": [{"datum": "2026-03-10", "allas": 5000, "csatorna": "vetelezes"}]},
    {"gyari_szam": UJ, "beepitve": "2026-03-10", "kezdo_allas": 0,
     "leolvasasok": [{"datum": "2026-04-01", "allas": 20, "csatorna": "vetelezes"}]},
]


def _resz(tol: str, ig: str, m3: float) -> dict:
    return {"tipus": "resz", "idoszak": [tol, ig], "elszamolt_gaz": {"m3": m3}}


def test_szamla_alapu_allasok_a_lanc_merojevel():
    tarolt = {"merok": MEROK, "szamlak": {
        "R1": _resz("2026-02-01", "2026-02-28", 100),   # csere előtt: régi mérő
        "R2": _resz("2026-04-26", "2026-05-25", 100),   # csere után: új mérő
        "R3": _resz("2026-05-26", "2026-06-25", 100),
    }}
    out = RezsiKoordinator._szamla_alapu_allasok(tarolt, datetime(2026, 7, 1))
    assert [(x["datum"], x["allas"], x["mero"]) for x in out] == [
        ("2026-02-28", 1100.0, REGI),
        ("2026-05-25", 120.0, UJ),
        ("2026-06-25", 220.0, UJ),
    ]


def test_mero_napon():
    assert _mero_napon(MEROK, "2026-02-28") == REGI
    assert _mero_napon(MEROK, "2026-03-10") == UJ      # a csere napján már az új mérő
    assert _mero_napon(MEROK, "2026-11-25") == UJ
    assert _mero_napon(MEROK, "2019-06-01") == REGI    # az első beépítés előtt: az első mérő
    assert _mero_napon(MEROK[:1], "2026-11-25") == REGI  # csak kiszerelt mérő: az marad
    assert _mero_napon([], "2026-01-01") == ""
