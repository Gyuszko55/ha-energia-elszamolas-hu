"""2.17.2: a lezárt időszak számlája után megmaradó túlfizetés a következő havi várhatóból jön le. Kitalált adatokkal."""
from datetime import date

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

from custom_components.hu_rezsi import osszesites as O
from varhato_szamlak import havi_varhato

MA = date(2027, 1, 2)


def _f(marad, kozos=False, lezart=0):
    return {"uton_szamlak": [{"tol": "2026-12-01", "ig": "2026-12-31", "osszeg": lezart, "osszeg_brutto": 4000, "levonva": 4000 - lezart}],
            "idoszak": {"tol": "2027-01-01", "ig": "2027-02-01"}, "varhato": {"osszeg": 5000}, "szamlazasi": {},
            "esedekes": {"kovetkezo_datum": "2027-01-15", "kovetkezo_osszeg": lezart, "kovetkezo_osszeg_brutto": 4000, "uton": True},
            "beszamitas": {"marad": marad, "levonva": 4000 - lezart, "kozos": kozos}}


@pytest.mark.parametrize("marad,fizetendo", [(200, 4800), (5000, 0), (9000, 0)])
def test_a_maradek_a_kovetkezo_honapbol_jon_le(marad, fizetendo):
    lezart, kov = havi_varhato(_f(marad), {}, {}, MA)
    assert lezart["osszeg"] == 0 and "osszeg_brutto" not in lezart
    assert (kov["honap"], kov["osszeg"], kov["osszeg_brutto"]) == ("2027-02", fizetendo, 5000)
    assert O._jovo_varhato(_f(marad), {}, MA, "2027-02")[0] == fizetendo


def test_maradek_nelkul_es_kozos_folyoszamlanal_valtozatlan():
    for f in (_f(0), _f(0, lezart=1500), _f(200, kozos=True), _f(200) | {"beszamitas": None}):
        kov = havi_varhato(f, {}, {}, MA)[1]
        assert kov["osszeg"] == 5000 and "osszeg_brutto" not in kov
