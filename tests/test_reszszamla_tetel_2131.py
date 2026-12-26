"""2.13.1: a részszámla-űrlap nem kínálja a tételes (előfizetéses) fiókot. Kitalált adatokkal."""
import asyncio
from types import SimpleNamespace

from custom_components.hu_rezsi import config_flow as cf
from custom_components.hu_rezsi.const import FIOK


def _sub(tipus, cim, data):
    return SimpleNamespace(subentry_type=tipus, title=cim, data=data)


def _flow(subs, regi=None):
    f = cf.ReszszamlaFlow.__new__(cf.ReszszamlaFlow)
    entry = SimpleNamespace(subentries=subs)
    f._get_entry = lambda: entry
    f._get_reconfigure_subentry = lambda: regi
    f.async_show_form = lambda **kw: {"type": "form", **kw}
    f.async_abort = lambda reason: {"type": "abort", "reason": reason}
    return f


def _opciok(eredmeny):
    for k, v in eredmeny["data_schema"].schema.items():
        if str(k) == "fiok":
            return [o["value"] for o in v.config["options"]]
    raise AssertionError("nincs fiok mező")


TETELES = {"kozmu": "elofizetes"}
VILLANY = {"kozmu": "villany"}


def test_teteles_fiok_nem_szerepel():
    subs = {"V": _sub(FIOK, "Villany", VILLANY), "E": _sub(FIOK, "Előfizetések", TETELES)}
    assert cf.tetelekbol(TETELES) and not cf.tetelekbol(VILLANY)
    assert _opciok(asyncio.run(_flow(subs).async_step_user())) == ["V"]


def test_csak_teteles_fiok_eseten_megszakad():
    subs = {"E": _sub(FIOK, "Előfizetések", TETELES)}
    assert asyncio.run(_flow(subs).async_step_user()) == {"type": "abort", "reason": "nincs_mert_fiok"}


def test_regi_teteles_kotes_modositaskor_megmarad():
    subs = {"V": _sub(FIOK, "Villany", VILLANY), "E": _sub(FIOK, "Előfizetések", TETELES)}
    regi = SimpleNamespace(title="Régi", data={"fiok": "E", "forras": "sensor.x"})
    assert sorted(_opciok(asyncio.run(_flow(subs, regi).async_step_reconfigure()))) == ["E", "V"]
