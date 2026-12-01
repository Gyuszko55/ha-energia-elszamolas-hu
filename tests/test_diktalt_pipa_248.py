"""2.4.8: a „Diktáltam” pipa átalányos részszámlás fióknál üres elszámolási móddal is megjelenik (víz)."""
from pathlib import Path

JS = Path(__file__).parent.parent / "custom_components" / "hu_rezsi" / "frontend" / "rezsi-panel-fo.js"


def test_diktalt_pipa_reszszamlas_fioknal():
    s = JS.read_text(encoding="utf-8")
    assert '["diktalas", "atalany"].includes(f.elszamolas_mod) || (f.reszszamlas && !f.fix_dij) ? "" : "none"' in s


def test_emailvalasz_azonosito_pipaval():
    """#5: a csoportkulcs („forrás|mérő”) „|”-t tartalmaz – a panel nem csonkolja (node-dal futtatva)."""
    import json
    import shutil
    import subprocess

    import pytest

    if not shutil.which("node"):
        pytest.skip("nincs node")
    s = JS.read_text(encoding="utf-8")
    a = s.index("const reszek = el.dataset.emailvalasz.split")
    b = s.index("const azon = reszek.slice", a)
    kod = s[a:s.index("\n", b)]
    for adat, vart in [
        ("E1|ajanlat|dakov_viz|123,456|letrehoz", ["E1", "ajanlat", "dakov_viz|123,456", "letrehoz"]),
        ("E1|kerdes|mvm_aram|-|01ABC", ["E1", "kerdes", "mvm_aram|-", "01ABC"]),
        ("E1|uzenet||", ["E1", "uzenet", "", ""]),
        ("E1|auto|PF1|", ["E1", "auto", "PF1", ""]),
    ]:
        js = f"const el={{dataset:{{emailvalasz:{json.dumps(adat)}}}}};{kod};console.log(JSON.stringify([entry_id,tipus,azon,ertek]))"
        assert json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == vart
