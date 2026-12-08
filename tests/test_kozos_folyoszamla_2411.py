"""2.4.11: közös (több tarifás MVM) folyószámla – túlfizetés mellett nincs fizetendő, a stornó egyéb sorai nem mozgások,
a túlfizetés a várható számlák időrendjében fogy, az egyenleg csak a fő (A1) fióknál látszik. Kitalált sorszámok, összegek."""

from datetime import date
from types import SimpleNamespace

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from folyoszamla import kivonat

MA = date(2026, 12, 8)
U = {"azonosito": "999"}


def _haz():
    """A1 + H egy MVM-ügyfélen. A1: régi számla (E1, kötbér −5 000), befizetett havi (M1), majd panasz után mindkettő
    sztornózva (S1, S2 – a stornó a kötbért előjelfordítva hozza), új elszámoló (E2, −16 153 fizetendő) és havi (M2,
    1 767 fizetendő). H: nyitott 3 133 Ft-os számla. A valós egyenleg: túlfizetés."""
    a1 = {
        "E1": {"kelte": "2026-09-21", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "23125", "szamlaertek": "23125",
               "ugyfel": U, "hatarido": "2026-10-05", "egyeb_tetelek": [["Késedelmi kamat", "15"], ["Kötbér garantált szolgáltatás elmaradása miatt", "-5000"]]},
        "M1": {"kelte": "2026-11-16", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "17885", "szamlaertek": "17885",
               "ugyfel": U, "hatarido": "2026-11-28"},
        "S1": {"kelte": "2026-11-30", "tipus": "storno", "forras": "mvm_aram", "osszeg": "0", "szamlaertek": "-23125", "sztornozott": "E1",
               "ugyfel": U, "egyeb_tetelek": [["Késedelmi kamat", "-15"], ["Kötbér garantált szolgáltatás elmaradása miatt", "5000"]]},
        "S2": {"kelte": "2026-11-30", "tipus": "storno", "forras": "mvm_aram", "osszeg": "0", "szamlaertek": "-17885", "sztornozott": "M1", "ugyfel": U},
        "E2": {"kelte": "2026-11-30", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "-16153", "szamlaertek": "6972",
               "ugyfel": U, "hatarido": "2026-12-14"},
        "M2": {"kelte": "2026-11-30", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "1767", "szamlaertek": "17920",
               "ugyfel": U, "hatarido": "2026-12-07"},
    }
    h = {"H1": {"kelte": "2026-11-24", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "3133", "szamlaertek": "3133",
                "ugyfel": U, "hatarido": "2026-12-07"}}
    fiz = {"E1": {"fizetve": True, "datum": "2026-10-01", "forras": "kezi"}, "M1": {"fizetve": True, "datum": "2026-11-27", "forras": "kezi"}}
    return {"a1": ("Villany A1", a1), "h": ("Villany H", h)}, fiz


def test_storno_egyeb_sorai_nem_mozgasok():
    """A stornó a kötbért (és a kamatot) előjelfordítva hozza, de a szolgáltató a folyószámla-tételt nem veszi vissza."""
    hz, fiz = _haz()
    k = kivonat("a1", hz, fiz, None, MA, egyutt=True)
    egyeb = [t for t in k["tetelek"] if t["fajta"] == "egyeb"]
    assert all(t["sorszam"] != "S1" for t in egyeb)
    assert sum(t["tartozik"] - t["kovetel"] for t in egyeb) == 5000 - 15  # csak az eredeti számla kötbére és kamata


def test_kozos_tulfizetes_mellett_nincs_fizetendo():
    hz, fiz = _haz()
    k = kivonat("a1", hz, fiz, None, MA, egyutt=True)
    assert k["zaro"] < 0
    t = k["teljesites"]
    sor = {s["sorszam"]: s for s in t["sorok"]}
    assert sor["H1"]["allapot"] == "fedezve" and sor["H1"]["allapot_nev"] == "túlfizetésből rendezve"
    assert sor["M2"]["allapot"] == "fedezve"
    assert t["osszesen"]["nyitott"] == 0 and t["osszesen"]["lejart"] == 0
    assert t["osszesen"]["tulfizetes"] == -k["zaro"]
    assert {"H1", "M2"} <= set(k["fedezve"])


def test_tarifankent_is_a_kozos_egyenleg_dont():
    """Tarifánkénti nézetben a H saját kivonata nem tud a közös túlfizetésről – a fedezés mégis a közösből jön."""
    hz, fiz = _haz()
    kh = kivonat("h", hz, fiz, None, MA, egyutt=False)
    sor = {s["sorszam"]: s for s in kh["teljesites"]["sorok"]}
    assert sor["H1"]["allapot"] == "fedezve"
    assert kh["teljesites"]["osszesen"]["nyitott"] == 0
    ka = kivonat("a1", hz, fiz, None, MA, egyutt=False)
    kk = kivonat("a1", hz, fiz, None, MA, egyutt=True)
    assert round(ka["zaro"] + kh["zaro"]) == round(kk["zaro"])


def test_tartozasnal_nyitott_marad():
    """Ha a közös egyenleg tartozás, a legújabb számla nyitott marad (a fedezés csak a jóváírásig tart)."""
    hz, fiz = _haz()
    hz["h"][1]["H2"] = {"kelte": "2026-12-01", "tipus": "elszamolo", "forras": "mvm_aram", "osszeg": "40000", "szamlaertek": "40000",
                        "ugyfel": U, "hatarido": "2026-12-20"}
    k = kivonat("a1", hz, fiz, None, MA, egyutt=True)
    assert k["zaro"] > 0
    sor = {s["sorszam"]: s for s in k["teljesites"]["sorok"]}
    assert sor["H2"]["allapot"] == "nyitott"
    assert k["teljesites"]["osszesen"]["tulfizetes"] == 0


def test_egy_fiok_valtozatlan():
    """Nem közös folyószámlán nincs fedezés-jelölés (a régi viselkedés marad)."""
    sz = {"X": {"kelte": "2026-11-01", "tipus": "resz", "osszeg": "5000", "hatarido": "2026-11-20"}}
    k = kivonat("v", {"v": ("Víz", sz)}, {}, None, MA)
    assert k["fedezve"] == {} and k["teljesites"]["sorok"][0]["allapot"] == "lejart"


def test_beszamitas_idorendben():
    """A kör végén a túlfizetés a várható számlák időrendjében fogy: a H (12-24) előbb, mint az A1 (12-30)."""
    from custom_components.hu_rezsi import koordinator as K

    sorrend = []
    k = object.__new__(K.RezsiKoordinator)
    k._beszamitas_varo = [("a1", None, {"kovetkezo_datum": "2026-12-30"}, None), ("h", None, {"kovetkezo_datum": "2026-12-24"}, None),
                          ("u", [{"osszeg": 100}], {"kovetkezo_datum": "2027-01-15"}, None),
                          ("ua1", [{"osszeg": 100}], {"kovetkezo_datum": "2026-12-30"}, None), ("uh", [{"osszeg": 100}], {"kovetkezo_datum": "2026-12-24"}, None)]
    k._turfizetes_beszamitas = lambda sid, *_a: sorrend.append(sid) or {"levonva": 0}
    kimenet = {s: SimpleNamespace(hiba=None, beszamitas=None, szamla_stat=None) for s in ("a1", "h", "u", "ua1", "uh")}
    K.RezsiKoordinator._beszamitasok(k, kimenet)
    # az úton lévő (lezárt) számlák a legelsők, egymás közt is a várható kelte szerint
    assert sorrend == ["uh", "ua1", "u", "h", "a1"]
    assert kimenet["h"].beszamitas == {"levonva": 0} and k._beszamitas_varo == []


def test_egyenleg_csak_a_fo_fioknal():
    from custom_components.hu_rezsi.panel import fo_fiok

    koord = SimpleNamespace(fiokok=lambda: {"h": SimpleNamespace(data={"dijszabas": "villany/h"}),
                                            "a1": SimpleNamespace(data={"dijszabas": "villany/a1"})})
    assert fo_fiok(koord, ["h", "a1"]) == "a1"
    koord2 = SimpleNamespace(fiokok=lambda: {"x": SimpleNamespace(data={}), "y": SimpleNamespace(data={})})
    assert fo_fiok(koord2, ["x", "y"]) == "x"
