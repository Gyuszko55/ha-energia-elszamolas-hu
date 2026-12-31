"""2.15.1: a „várható ráfizetés az elszámoláskor” figyelmeztetés csak átalányos vagy lezárt fióknál.

Óra szerint (diktálás, távleolvasás) számlázott fióknál nincs elszámolás: a „ha ma lenne” összeg ott az utolsó
számla óta eltelt fogyasztás díja (a következő számla), a panel mégis ráfizetésként jelezte.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).parent.parent / "custom_components" / "hu_rezsi" / "frontend" / "rezsi-panel-fo.js"


def _feltetel() -> str:
    s = JS.read_text(encoding="utf-8")
    sor = next(x for x in s.splitlines() if "várható ráfizetés az elszámoláskor" in x)
    elotte = s.splitlines()[s.splitlines().index(sor) - 1].strip()
    assert elotte.startswith("if (") and elotte.endswith(")")
    return elotte[4:-1]


def test_a_feltetel_a_reszletek_soraval_egyezik():
    s = JS.read_text(encoding="utf-8")
    assert "(f.reszszamlas || f.megszunt)" in _feltetel()
    assert "f.elszamolas && (f.reszszamlas || f.megszunt) ? f.elszamolas.egyenleg : null" in s


@pytest.mark.skipif(shutil.which("node") is None, reason="node nincs")
@pytest.mark.parametrize(
    ("fiok", "jelez"),
    [
        ({"elszamolas": {"egyenleg": -50000}}, False),  # óra szerinti villany
        ({"elszamolas": {"egyenleg": -50000}, "elszamolas_mod": "diktalas"}, False),
        ({"elszamolas": {"egyenleg": -50000}, "reszszamlas": True}, True),  # átalányos
        ({"elszamolas": {"egyenleg": -50000}, "megszunt": True}, True),  # lezárt fiók végelszámolása
        ({"elszamolas": {"egyenleg": -5000}, "reszszamlas": True}, False),  # 10 000 Ft alatt nem jelez
        ({"elszamolas": {"egyenleg": -50000}, "reszszamlas": True, "egyenleg": {"egyenleg": 1}}, False),  # éves előrejelzés a mérvadó
    ],
)
def test_ki_kap_figyelmeztetest(fiok, jelez):
    kod = f"const f = {json.dumps(fiok)}; console.log(JSON.stringify(Boolean({_feltetel()})));"
    ki = subprocess.run(["node", "-e", kod], capture_output=True, text=True, check=True).stdout.strip()
    assert json.loads(ki) is jelez


@pytest.mark.parametrize(("extra", "van"), [({}, False), ({"reszszamlas": True}, True), ({"megszunt": True}, True)])
def test_az_ai_tajekoztato_is_csak_elszamolasos_fioknal_kapja(extra, van):
    from datetime import date

    from custom_components.hu_rezsi.ai_tajekoztato import _fiok

    f = {"nev": "Áram", "kozmu": "villany", "elszamolas": {"tol": "2026-11-13", "tenyleges": 50000, "befizetve": 0, "egyenleg": -50000}, **extra}
    assert (_fiok(f, date(2026, 12, 31)).get("elszamolas_ota") is not None) is van
