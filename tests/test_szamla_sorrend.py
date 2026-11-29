"""A panel számlalistájának sorrendje (felhasználói jelzés): felül a legújabb; azonos keltén az elszámolt időszak
vége, végül a sorszám számként dönt – nem a tárolási (rögzítési / javítási) sorrend. Kitalált adatok."""
import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from modell import szamla_sorrend_kulcs


def _rend(lista):
    return [x["sorszam"] for x in sorted(lista, key=szamla_sorrend_kulcs, reverse=True)]


def test_azonos_kelte_idoszak_vege_dont():
    lista = [
        {"sorszam": "900000000017", "kelte": "2026-11-16", "idoszak": ["2026-09-14", "2026-10-22"]},  # előbb rögzítve
        {"sorszam": "900000000018", "kelte": "2026-11-16", "idoszak": ["2026-10-23", "2026-11-10"]},
        {"sorszam": "900000000009", "kelte": "2026-09-22", "idoszak": None},
    ]
    assert _rend(lista) == ["900000000018", "900000000017", "900000000009"]


def test_sorszam_szamkent_es_hianyzo_mezok():
    lista = [{"sorszam": "99", "kelte": "2026-11-01"}, {"sorszam": "100", "kelte": "2026-11-01"},
             {"sorszam": "A-9", "kelte": "2026-11-01"}, {"sorszam": "A-10", "kelte": "2026-11-01"},
             {"sorszam": None, "kelte": None}]
    assert _rend(lista) == ["A-10", "A-9", "100", "99", None]
