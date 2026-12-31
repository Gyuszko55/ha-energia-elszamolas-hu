"""2.14.0: pénztárkönyv-szemlélet – a számla a kifizetés hónapjába tartozik, nem a kelte és nem a határidő hónapjába.
Kitalált adatokkal."""
from datetime import date

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import fizetes
import penztar as P

MA = date(2026, 12, 30)


def _sz(kelte, osszeg, hatarido=None, **x):
    return {"kelte": kelte, "osszeg": str(osszeg), "tipus": "resz", **({"hatarido": hatarido} if hatarido else {}), **x}


def _al(sorszam, sz, kezi=None, ma=MA, utalas_nap=None):
    return fizetes.allapot(sorszam, sz, kezi, None, ma, utalas_nap)


def test_30_an_fizetett_2_i_hataridos_a_kifizetes_honapjaba():
    sz = _sz("2026-12-08", 52000, "2027-01-02")
    a = _al("A", sz, {"fizetve": True, "datum": "2026-12-30"})
    assert P.besorolas(sz, a, MA) == ("2026-12", "kifizetve")
    # januárban nézve is decemberi kiadás
    assert P.besorolas(sz, a, date(2027, 1, 15)) == ("2026-12", "kifizetve")


def test_novemberi_szamla_decemberben_fizetve_decemberi():
    sz = _sz("2026-11-20", 10000, "2026-12-05")
    a = _al("A", sz, {"fizetve": True, "datum": "2026-12-04"})
    assert P.besorolas(sz, a, MA)[0] == "2026-12"


def test_kifizetetlen_a_hatarido_honapjaban_lejartan_a_mostaniban():
    sz = _sz("2026-12-08", 5000, "2027-01-08")
    assert P.besorolas(sz, _al("A", sz), MA) == ("2027-01", "nyitott")
    e_havi = _sz("2026-12-08", 5000, "2026-12-31")
    assert P.besorolas(e_havi, _al("E", e_havi), MA) == ("2026-12", "nyitott")
    lejart = _sz("2026-11-02", 7000, "2026-11-20")
    a = _al("B", lejart)
    assert a["lejart"] and P.besorolas(lejart, a, MA) == ("2026-12", "nyitott")
    assert P.besorolas(sz, _al("A", sz, ma=date(2027, 1, 3)), date(2027, 1, 3)) == ("2027-01", "nyitott")


def test_regi_szamla_fizetesi_adat_nelkul_a_hatarido_honapjaban():
    sz = _sz("2026-03-05", 9000, "2026-03-20")
    assert P.besorolas(sz, _al("A", sz), MA) == ("2026-03", "feltetelezett")
    hatarido_nelkul = _sz("2026-04-10", 9000)
    assert P.besorolas(hatarido_nelkul, _al("B", hatarido_nelkul), MA) == ("2026-04", "feltetelezett")


def test_beszedes_a_hatarido_napjan_kifizetett():
    sz = _sz("2026-11-25", 8000, "2026-12-10", fizetesi_mod="csoportos beszedés")
    a = _al("A", sz)
    assert a["fizetve"] and P.besorolas(sz, a, MA) == ("2026-12", "kifizetve")


def test_nincs_fizetendo_a_havi_osszegben_nem_szerepel():
    sz = _sz("2026-12-03", 0, "2026-12-20")
    assert P.besorolas(sz, _al("A", sz), MA) == ("2026-12", "nincs_fizetendo")
    storno = _sz("2026-12-04", 5000, tipus="storno")
    assert P.besorolas(storno, _al("S", storno), MA)[1] == "nincs_fizetendo"


def test_jovo_honapra_eloallitott_tetel_dij_nem_a_mostani_honapban():
    sz = {"kelte": "2027-01-05", "osszeg": "4490", "tipus": "egyeb", "hatarido": "2027-01-05", "forras": "tetel"}
    assert P.besorolas(sz, _al("T", sz), MA) == ("2027-01", "nyitott")


def test_honap_osszesites():
    szamlak = {
        "fiz_dec": _sz("2026-12-08", 61200, "2027-01-02"),       # decemberben kifizetve
        "fiz_nov": _sz("2026-11-08", 80000, "2026-12-02"),       # novemberi számla, decemberben kifizetve
        "regi_nov": _sz("2026-11-02", 70000, "2026-11-20"),      # novemberben kifizetve – nem decemberi
        "nyitott": _sz("2026-12-14", 9800, "2026-12-31"),       # kifizetetlen, e havi határidő
        "jovo": _sz("2026-12-28", 11000, "2027-01-14"),          # kifizetetlen, januári határidő – nem decemberi
        "storno": _sz("2026-12-15", 1000, tipus="storno"),
    }
    kezi = {"fiz_dec": {"fizetve": True, "datum": "2026-12-30"}, "fiz_nov": {"fizetve": True, "datum": "2026-12-01"},
            "regi_nov": {"fizetve": True, "datum": "2026-11-15"}}
    al = {k: _al(k, x, kezi.get(k)) for k, x in szamlak.items()}
    h = P.honap(szamlak, al, MA, kihagy={"storno"}, nem_szamlazott=6000)
    assert h["ho"] == "2026-12"
    assert [x["sorszam"] for x in h["kifizetett"]] == ["fiz_nov", "fiz_dec"] and h["kifizetett_ft"] == 141200
    assert [x["sorszam"] for x in h["nyitott"]] == ["nyitott"] and h["nyitott_ft"] == 9800
    assert h["osszesen"] == 141200 + 9800 + 6000


def test_mvm_kozos_folyoszamla_a_tenyleges_fizetendo():
    sz = _sz("2026-12-05", 991, "2026-12-20", szamlaertek="991", egyeb_tetelek=[["Túlfizetés", "-48129"]])
    a = _al("A", sz)
    assert a["nincs_fizetendo"]
    assert P.honap({"A": sz}, {"A": a}, MA)["osszesen"] == 0


def test_haztartas_reszek_penztar_szerint():
    from types import SimpleNamespace
    from custom_components.hu_rezsi import osszesites

    szamlak = {"A": _sz("2026-12-08", 5000, "2026-12-31"), "B": _sz("2026-11-08", 3000, "2026-12-02")}
    tarolt = {"szamlak": szamlak, "fizetesek": {"B": {"fizetve": True, "datum": "2026-12-01"}}}
    a = SimpleNamespace(esedekes={"e_havi_osszesen": 5000, "e_havi_varhato": 0}, uton_szamlak=None, nyitott=None)
    koord = SimpleNamespace(
        data={"S": a}, fiokok=lambda: {"S": SimpleNamespace(title="Villany", data={"kozmu": "villany"})},
        tarolo=SimpleNamespace(fiok=lambda sid: tarolt),
        fizetes_allapotok=lambda sid: {k: _al(k, x, tarolt["fizetesek"].get(k)) for k, x in szamlak.items()},
    )
    import custom_components.hu_rezsi.osszesites as O

    class _Nap(date):
        @classmethod
        def today(cls):
            return MA

    orig = O.date
    O.date = _Nap
    try:
        assert osszesites.haztartas_reszek(koord, "esedekes") == {"Villany": 8000}, "a novemberi, decemberben fizetett is"
    finally:
        O.date = orig


def test_panel_minden_fiokhoz_ad_penztar_adatot():
    """A mérés nélküli fiók (távközlés, hitel) a _fiok_adat korai visszatérése előtt kapja meg a pénztári adatot –
    különben a havi összegből kimaradna."""
    import inspect
    from custom_components.hu_rezsi import panel

    forras = inspect.getsource(panel._fiok_adat)
    assert forras.index('adat["penztar"]') < forras.index("if a is None or a.nyitott is None:\n        return adat")
    assert '"penztar": penztar_fiok(' in inspect.getsource(panel._tetel_fiok_adat)
    assert '"esedekes": sum((f.get("penztar") or {}).get("osszesen", 0)' in inspect.getsource(panel.ws_adatok)


def test_teteles_fiok_panel_penztar(monkeypatch):
    from tests.test_elofizetes_e4 import _koord
    from custom_components.hu_rezsi import koordinator, panel

    class _Nap(date):
        @classmethod
        def today(cls):
            return date(2026, 12, 10)

    monkeypatch.setattr(koordinator, "date", _Nap)
    monkeypatch.setattr(panel, "date", _Nap)
    k, subs, tarolt = _koord()
    d = panel._tetel_fiok_adat(k, "F", subs["F"], k.data["F"], tarolt, None)
    p = d["penztar"]
    # a teszt napja (dec. 10.) előtti kártyás díj (dec. 5.) kifizetve, a dec. 28-i átutalásos kifizetetlen
    assert [x["sorszam"] for x in p["kifizetett"]] == ["T-s1-2026-12"] and [x["sorszam"] for x in p["nyitott"]] == ["T-m1-2026-12"]
    assert p["osszesen"] == 5990
