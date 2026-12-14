"""2.4.13 (#6): mérőcsere utáni számlák egy fiókban, és a villanyszámla nem kerül a gázfiók mappájába.

- A felderítés a csere előtti, a csere hónapjának (régi + új mérő) és a csere utáni számláit egy csoportba (egy
  fiókba) vonja össze; más szolgáltató azonos számú mérőjét nem.
- A beolvasóval felismert, más közművű számla nem kerül a fiók mappájába (e-mail: a kézi feladó-szűrő ágán sem;
  mappa: a fiók nem rögzíti).
- Mérőcsere után a korábban ki nem választott fájlokat újraolvassa; a kötőjellel beírt gyári szám is egyezik.

Minden adat kitalált."""
from datetime import date
from pathlib import Path
from decimal import Decimal

import tests.conftest  # noqa: F401
from tests.test_email_felderites import HAMIS_SZAMLAK, MA, TERKEP, _auto, _pf, _postafiok, hamis_beolvaso, szamla  # noqa: F401

from custom_components.hu_rezsi import email_szamlak as es
from custom_components.hu_rezsi import szamlak
from custom_components.hu_rezsi.koordinator import szamla_szuro
from custom_components.hu_rezsi.szamla_import import FORRAS_KOZMU, hozzatartozik, mas_kozmu, merocsere_ujraolvasas

REGI, UJ = "M99990000001234", "M22200000000001"


def _jel(sorszam, merok, kelte):
    return es.szamla_jel(szamla("mvm_gaz", sorszam, set(merok), kelte=kelte))


def _csere_jelek():
    return [_jel("900000000001", {REGI}, date(2026, 3, 5)), _jel("900000000002", {REGI}, date(2026, 4, 5)),
            _jel("900000000003", {REGI, UJ}, date(2026, 5, 5)), _jel("900000000004", {UJ}, date(2026, 6, 5))]


def test_merocsere_csoportjai_egy_ajanlatta_egyesulnek():
    fe = es.osztalyoz(_csere_jelek(), [])
    assert len(fe.ajanlatok) == 1 and fe.ajanlatok[0]["db"] == 4
    assert fe.ajanlatok[0]["sorszam"] == "900000000004"  # a minta a legújabb számla


def test_merocsere_regi_merovel_felvett_fiok_mind_a_negyet_kapja():
    gaz = _auto("GAZ", "gaz", "mvm_next", {REGI})
    fe = es.osztalyoz(_csere_jelek(), [gaz])
    assert fe.osszekot["GAZ"]["szamlak"] == 4 and fe.kerdesek == [] and fe.ajanlatok == []


def test_mas_szolgaltato_azonos_merojevel_nem_egyesul():
    jelek = [_jel("900000000001", {REGI}, date(2026, 3, 5)), es.szamla_jel(szamla("mvm_aram", "800000000001", {REGI}))]
    assert len(es.csoportositas(jelek)) == 2


def test_villanyszamla_nem_kerul_a_gazfiok_mappajaba_kezi_szurovel(tmp_path, hamis_beolvaso):
    """A gázfiók feladó-szűrője (mvmee.hu) a villanyszámlát is kiadja – a felismert villanyszámla nem az övé."""
    gaz = _auto("GAZ", "gaz", "mvm_next", {"G-33333"}, mappa=tmp_path / "GAZ")
    kezi = es.FiokSzuro(sid="GAZ", nev="GAZ", mappa=tmp_path / "GAZ", feladok=["mvmee.hu", "example.com"], kozmu="gaz")
    er = es.atnez(_pf(), [kezi], set(), {}, MA, gyar=lambda pf: _postafiok(), auto=[gaz], felado_terkep=TERKEP)
    assert {m["fajl"] for m in er.mentett} == {"Gaz_9000000003.pdf"}
    assert sorted(p.name for p in (tmp_path / "GAZ").iterdir()) == ["Gaz_9000000003.pdf"]


def test_kezi_szuro_kozmu_nelkul_regi_viselkedes(tmp_path, hamis_beolvaso):
    """Közmű nélküli (régi) szűrő: változatlan – a felismert villanyszámla is mehet (a mappa dönt róla)."""
    kezi = es.FiokSzuro(sid="X", nev="X", mappa=tmp_path / "X", feladok=["mvmee.hu"])
    er = es.atnez(_pf(), [kezi], set(), {}, MA, gyar=lambda pf: _postafiok())
    assert {m["fajl"] for m in er.mentett} >= {"Villany_9000000001.pdf", "Gaz_9000000003.pdf"}


def test_fiokszuro_kozmu_a_beallitasbol(tmp_path):
    f = es.FiokSzuro.adatbol("G", "Gáz", {"kozmu": "gaz", "email_feladok": "mvmee.hu", "szamla_mappa": "Szamlak/Gaz"}, tmp_path)
    assert f.kozmu == "gaz"


def test_mas_kozmu_mappa_oldalon():
    villany = szamla("mvm_aram", "1", {"11111111"})
    assert mas_kozmu(villany, "gaz") and not mas_kozmu(villany, "villany")
    assert not mas_kozmu(villany, "kozos") and not mas_kozmu(villany, None)
    assert not mas_kozmu(szamla("sablon:valami", "2"), "gaz")
    assert {f: k for f, (k, _, _) in es.FORRASOK.items()} == FORRAS_KOZMU


def test_kotojeles_gyari_szam_is_egyezik():
    tarolt = {"merok": [{"gyari_szam": "M9999000000-1234"}, {"gyari_szam": "M2220000000-0001"}]}
    szuro = {szamlak.mero_azonosito(x) for x in szamla_szuro({"szamla_merok": "M9999000000-1234"}, tarolt)}
    uj = szamlak.Szamla(forras="mvm_gaz", sorszam="3", kelte=date(2026, 6, 5), osszeg=Decimal(1), tipus="resz", kapcsolt_merok={UJ})
    assert hozzatartozik(uj, szuro)
    a = es.AutoFiok.adatbol("G", "Gáz", {"kozmu": "gaz", "szolgaltato": "mvm_next", "szamla_merok": "M9999000000-1234"}, tarolt, Path("."))
    assert {REGI, UJ} <= a.merok
    assert szamlak.azonos_mero("00M9999000000-1234", REGI) and not szamlak.azonos_mero("", "")


def test_merocsere_utan_kihagyott_fajlok_ujraolvasasa():
    tarolt = {"merok": [{"gyari_szam": REGI}], "szamlak": {"1": {"fajl": "regi.pdf"}},
              "feldolgozott_fajlok": ["regi.pdf", "uj1.pdf", "uj2.pdf"], "fuggo": []}
    assert merocsere_ujraolvasas(tarolt) == (True, 0)  # első futás: csak megjegyzi
    assert merocsere_ujraolvasas(tarolt) == (False, 0)
    tarolt["merok"].append({"gyari_szam": UJ})  # mérőcsere a panelen
    assert merocsere_ujraolvasas(tarolt) == (True, 2)
    assert tarolt["feldolgozott_fajlok"] == ["regi.pdf"]  # a rögzített számla fájlja marad
    assert merocsere_ujraolvasas(tarolt) == (False, 0)


# Tartalék-olvasás: utólag szerkesztett PDF-ben a sima szövegből eltűnnek a táblázat széles közei.
_SIMA_TABLA = """Mérő gyártási
száma
M9999000000123
4 2025.07.01.-2026.05.18. 13 154 14 341 Leol 1 187 1,0177 1 208,02 35,50 42 885
M2220000000000
1 2026.05.19.-2026.07.02. 0 26 Leol 26 1,0196 26,51 35,76 948
Fogyasztás
"""
_LAYOUT_TABLA = """ Mérő gyártási
 M9999000000123         2025.07.01.-2026.05.18.          13 154           14 341     Leol          1 187         1,0177
 4
 M2220000000000         2026.05.19.-2026.07.02.                0              26     Leol              26         1,0196
 1
 Fogyasztás összesen:
"""


def test_gaz_elszamolo_merotabla_tartalek_layoutbol():
    allasok, kapcsolt = szamlak.mvm_gaz_merok(_SIMA_TABLA)
    assert allasok == [] and kapcsolt  # a sima szövegből csak a mérők jönnek ki, az állások nem
    sz = szamla("mvm_gaz", "900000000010", set(kapcsolt), kelte=date(2026, 7, 8))
    sz.tipus = "elszamolo"
    sz = szamlak.gaz_merok_tartalek(sz, _LAYOUT_TABLA)
    assert {(m.mero, m.datum, m.allas, m.lm) for m in sz.meroallasok} == {
        ("M99990000001234", date(2025, 7, 1), Decimal(13154), "Leol"), ("M99990000001234", date(2026, 5, 18), Decimal(14341), "Leol"),
        ("M22200000000001", date(2026, 5, 19), Decimal(0), "Leol"), ("M22200000000001", date(2026, 7, 2), Decimal(26), "Leol")}
    assert sz.merok == {"M99990000001234", "M22200000000001"}


def test_gaz_tartalek_nem_nyul_a_reszszamlahoz_es_a_meglevo_allasokhoz():
    resz = szamla("mvm_gaz", "900000000011", {"M22200000000001"})
    resz.tipus = "resz"
    assert szamlak.gaz_merok_tartalek(resz, _LAYOUT_TABLA).meroallasok == []
    assert szamlak.gaz_merok_tartalek(None, _LAYOUT_TABLA) is None
