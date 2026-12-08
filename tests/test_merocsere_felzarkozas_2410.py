"""2.4.10: az áttekintőről (varázslóval) felvett fiók is begyűjti a postafiókban már meglévő számlákat (#4);
MVM gáz-PDF mérőszám (két sorba törve) és mérőállások, mérőcsere utáni szűrő (#6)."""
import asyncio
from datetime import date
from decimal import Decimal

import tests.conftest  # noqa: F401
from tests.test_email_felderites import _otthon, _postafiok, _sub, hamis_beolvaso  # noqa: F401 – fixture

from custom_components.hu_rezsi import email_szamlak as es
from custom_components.hu_rezsi import szamlak
from custom_components.hu_rezsi.koordinator import szamla_szuro
from custom_components.hu_rezsi.szamla_import import hozzatartozik

# ------------------------------------------------------------------ #4 felzárkózás új kötésnél


def _fiokok(auto_gaz=True):
    return [
        _sub("A1", "fiok", "Villany A1", {"kozmu": "villany", "szolgaltato": "mvm_demasz", "dijszabas": "villany/a1",
                                          "email_postafiokok": ["PF1"], "email_auto": True}),
        _sub("GAZ", "fiok", "Gáz", {"kozmu": "gaz", "szolgaltato": "mvm_next", "szamla_mappa": "Szamlak/Gaz",
                                    **({"email_postafiokok": ["PF1"], "email_auto": True} if auto_gaz else {})}),
    ]


def test_regi_tar_szamlas_fiok_felzarkozott_ures_nem(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch, fiokok=_fiokok())
    o.koord.tarolo.adat["fiokok"] = {"A1": {"szamlak": {"1": {}}}, "GAZ": {"szamlak": {}}}
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-12-01T08:00:00"}
    assert o.figyelo.uj_kotesek("PF1") == {"GAZ"}  # a varázslóval felvett, üres fiók
    assert o.figyelo.allapot("PF1")["felzarkozott"] == ["A1"]


def test_uj_kotes_felzarkozas_utan_nyugton_marad(tmp_path, monkeypatch, hamis_beolvaso):
    o = _otthon(tmp_path, monkeypatch, fiokok=_fiokok())
    o.figyelo.allapot("PF1").update(felzarkozott=["A1"], felzarkozas_kell=True)
    monkeypatch.setattr(es, "kapcsolodik", lambda pf, gyar=None: _postafiok())
    asyncio.run(o.figyelo.felzarkozas("PF1"))
    a = o.figyelo.allapot("PF1")
    assert a["felzarkozott"] == ["A1", "GAZ"] and "felzarkozas_kell" not in a
    assert o.figyelo.uj_kotesek("PF1") == set()


def test_hibas_atnezes_utan_ujra_probalja(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch, fiokok=_fiokok())
    o.figyelo.allapot("PF1").update(felzarkozott=["A1"])

    def hiba(pf, gyar=None):
        raise es.KapcsolatiHiba("nem elérhető")

    monkeypatch.setattr(es, "kapcsolodik", hiba)
    asyncio.run(o.figyelo.felzarkozas("PF1"))
    assert o.figyelo.uj_kotesek("PF1") == {"GAZ"}


def test_teljesitett_ajanlat_lekerul(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch, fiokok=_fiokok())
    o.koord.tarolo.adat["email_felderites"] = {"ajanlatok": [{"id": "dmrv|1", "pf": "PF1"}, {"id": "dmrv|2", "pf": "PF1"}],
                                               "kerdesek": [], "mellozott": [], "uzenetek": []}
    o.hass.data["hu_rezsi"] = {"kesz_ajanlatok": {"E1": ["dmrv|1"]}}
    o.entry.async_on_unload = lambda x: None
    monkeypatch.setattr("custom_components.hu_rezsi.email_ha.async_call_later", lambda *a: None)
    monkeypatch.setattr("custom_components.hu_rezsi.email_ha.async_at_started", lambda *a: None)
    monkeypatch.setattr("custom_components.hu_rezsi.email_ha.async_track_time_interval", lambda *a: None)
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-12-01T08:00:00", "felismero": es.FELISMERO_VERZIO}
    o.figyelo.indit()
    assert [a["id"] for a in o.koord.tarolo.adat["email_felderites"]["ajanlatok"]] == ["dmrv|2"]
    assert o.figyelo.allapot("PF1")["felzarkozas_kell"] is True  # a GAZ és az A1 is új kötés (nincs számlájuk)


# ------------------------------------------------------------------ #6 MVM gáz-PDF mérők

ELSZAMOLO = """MVM Next Energiakereskedelmi Zrt.
Földgáz elszámoló számla
Számla sorszáma: 900000000001
Számla kelte: 2022.07.26.
     Mérő                  Elszámolási                Induló            Záró         LM       Fogyasztás      Korrekciós
   gyártási                  időszak                mérőállás        mérőállás                   (m3)           tényező
    száma
M9999000000-        2021.07.14.-2021.12.31.                 2 570            3 164     Becs             594          1,0197
1234
M9999000000-        2022.01.01.-2022.07.13.                 3 164            3 929     Leol             765          1,0197
1234
Fogyasztás                                                                                            1 359
összesen:
Fizetendő összeg: 12 345 Ft
"""

RESZ = """MVM Next Energiakereskedelmi Zrt.
Földgáz 3. részszámla
Számla sorszáma: 900000000002
Számla kelte: 2026.11.23.
                  Mérő gyártási                             Elszámolási       Fogyasztás
                                               száma      időszak
(m3)
       M9999000000123
       4                                     2026.10.14.-2026.11.13.          103       1,0000       103,00      34,61     3 565
       Utolsó elszámolt mérőállás
Mérési pont azonosító: 39N000000000000A
Fizetendő összeg: 9 000 Ft
"""

# A 2026-os elszámoló: a gyári szám kötőjel nélkül törik, az adatok a második sorban.
ELSZAMOLO_2026 = """MVM Next Energiakereskedelmi Zrt.
Földgáz elszámoló számla
Számla sorszáma: 900000000003
Számla kelte: 2026.07.27.
                      Mérő gyártási
                                                          száma
         M9999000000123
         4              2025.07.12.-2025.07.31.        7 410        7 410     Becs        0
         M9999000000123
         4              2025.08.01.-2025.12.31.        7 410        7 944     Becs      534
         Fogyasztás
Fizetendő összeg: 1 000 Ft
"""


def test_elszamolo_kotojeles_gyari_szam_es_allasok():
    sz = szamlak.mvm_gaz_szoveg(ELSZAMOLO, "e.pdf")
    assert sz.merok == {"M99990000001234"}
    assert sorted((m.datum, m.allas, m.lm) for m in sz.meroallasok) == [
        (date(2021, 7, 14), Decimal(2570), "Becs"), (date(2021, 12, 31), Decimal(3164), "Becs"),
        (date(2022, 1, 1), Decimal(3164), "Leol"), (date(2022, 7, 13), Decimal(3929), "Leol")]


def test_reszszamla_gyari_szam_allas_nelkul():
    sz = szamlak.mvm_gaz_szoveg(RESZ, "r.pdf")
    assert sz.meroallasok == [] and sz.kapcsolt_merok == {"M99990000001234"}
    assert sz.merok == {"M99990000001234"} and sz.meresi_pont == "39N000000000000A"


def test_elszamolo_2026_adat_a_masodik_sorban():
    sz = szamlak.mvm_gaz_szoveg(ELSZAMOLO_2026, "e26.pdf")
    assert sz.merok == {"M99990000001234"}
    assert sorted((m.datum, m.allas) for m in sz.meroallasok)[-1] == (date(2025, 12, 31), Decimal(7944))


def test_szuro_a_fiok_osszes_merojevel():
    regi, uj = "M99990000001234", "M22200000000001"
    tarolt = {"merok": [{"gyari_szam": regi}, {"gyari_szam": uj}]}
    szuro = szamla_szuro({"szamla_merok": regi}, tarolt)
    assert szuro == {regi, uj}
    sz_uj = szamlak.mvm_gaz_szoveg(RESZ.replace("M9999000000123", "M2220000000000").replace("\n       4 ", "\n       1 "), "u.pdf")
    assert sz_uj.merok == {uj} and hozzatartozik(sz_uj, {szamlak.mero_azonosito(x) for x in szuro})
    assert szamla_szuro({}, tarolt) == set()  # szűrő nélkül marad a „minden számla”
