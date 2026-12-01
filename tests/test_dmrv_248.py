"""2.4.8: DMRV Zrt. (Duna Menti Regionális Vízmű) vízszámla – beolvasó, díjszabás, e-mailes felismerés (#4).
A számla szerkezete egy valódi DMRV-számláé, minden azonosító (név, cím, sorszám, mérő, folyószámla) kitalált."""
from datetime import date, datetime
from decimal import Decimal as D

import tests.conftest  # noqa: F401
from tests.conftest import DIJSZABASOK
from email_szamlak import FORRAS_TARGY, FORRASOK, szamla_jel
from motor.dijszabas import DijszabasTar
from motor.elszamolas import szamol
from motor.szamlalo import Pont, Szamlalo
from motor.tipusok import Csatorna, DijszabasHozzarendeles, Fiok, Kozmu
from szamla_import import hozzatartozik
from szamlak import dakov_szoveg, dmrv_szoveg

TAR = DijszabasTar.mappabol(DIJSZABASOK)

DMRV = """\
                                                                                 Víziközmű-szolgáltatás elszámoló számla
                                                                                 Elektronikus számla
                                                                                 Számla sorszáma: 9900112233
           DMRV Zrt.
           2600 Vác, Kodály Zoltán út 3.
        Elszámolási időszak:                                       Felhasználó neve:       MINTA ELEK
                    2026.02.07-2026.03.06
        Fizetendő összeg:         7 485 Ft                         Felhasználó címe:       1111 MINTAVÁROS
        Fizetési határidő:        2026.03.31
Számla sorszáma: 9900112233                                                                 Számla kelte:               2026.03.16
Elszámolt mennyiség   ivóvíz:                    11 m3
                                szennyvíz:              11 m3
Árszabás: Lakossági víz-és csatornaszolgáltatás, részszámla, diktálásos
     Ivóvíz szolgáltatás alapdíj* vagy      2026.02.07 -                                     1 hó       252,00 Ft/hó              252     27               320
                átalánydíj                     2026.03.06
    44556677 számú vízmérőn mért ivóvíz       2026.02.07 -     381 -                     11,000 m3       216,90 Ft/m3             2 386     27             3 030
         fogyasztással arányos díj             2026.03.06               392
  Szennyvízelvezetés és tisztítás alapdíj*  2026.02.07 -                                     1 hó       297,00 Ft/hó              297     27               377
              vagy átalánydíj                  2026.03.06
   44556677 számú mérőn mért elvezetett       2026.02.07 -     381 -                     11,000 m3       261,00 Ft/m3             2 871     27             3 646
    mennyiséggel arányos szennyvízdíj          2026.03.06               392
         Áthárított vízterhelési díj        2026.02.07 -                               11,000 m3          8,10 Ft/m3               89     27               113
             Kerekítés(ÁFA)                                                                                                        -1                       -1
     Bruttó számlaérték összesen**                                                                                                                       7 485
             Fizetendő összeg                                                                                                                            7 485
A nyilvántartás szerinti folyószámla-egyenlege a számla kibocsátásakor: 7.485 Ft
Következő leolvasás várható időpontja: 2026.05.05  és  2026.05.15  között.
Leolvasás módja: Dikt - fogyasztó által diktált
Következő  diktálás várható időpontja:  2026.04.05  és  2026.04.15  között
A következő leolvasásig kibocsátandó részszámláknál a 44556677 gyáriszámú készülékre               13 m3/hó mennyiség kerül
"""


def test_dmrv_beolvasas():
    sz = dmrv_szoveg(DMRV, "x.pdf")
    assert sz is not None and sz.forras == "dmrv" and sz.sorszam == "9900112233"
    assert sz.kelte == date(2026, 3, 16) and sz.tipus == "elszamolo"
    assert sz.osszeg == D(7485) and sz.szamlaertek == D(7485) and sz.folyoszamla == D(7485)
    assert sz.idoszak == (date(2026, 2, 7), date(2026, 3, 6)) and sz.hatarido == date(2026, 3, 31)
    assert [(m.mero, m.datum, m.allas, m.lm) for m in sz.meroallasok] == [
        ("44556677", date(2026, 2, 7), D(381), "Dikt"), ("44556677", date(2026, 3, 6), D(392), "Dikt")]
    assert sz.kovetkezo_leolvasas == (date(2026, 5, 5), date(2026, 5, 15))
    assert sz.kovetkezo_diktalas == (date(2026, 4, 5), date(2026, 4, 15))
    assert sz.atalany_mennyiseg == D(13)
    assert sz.elszamolt_viz == {"ivoviz": D(11), "csatorna": D(11), "atalany": False, "idoszak": ["2026-02-07", "2026-03-06"]}


def test_dmrv_reszszamla_atalany():
    """Részszámla nem diktált / nem leolvasott (becsült) mennyiséggel: átalány."""
    t = (DMRV.replace("Víziközmű-szolgáltatás elszámoló számla", "Víziközmű-szolgáltatás részszámla")
         .replace("Leolvasás módja: Dikt - fogyasztó által diktált", "Leolvasás módja: Átl - átlagfogyasztás"))
    sz = dmrv_szoveg(t, "x.pdf")
    assert sz.tipus == "resz" and sz.elszamolt_viz["atalany"] is True and sz.meroallasok[0].lm == "Becs"


def test_dmrv_nem_dakov_es_forditva():
    assert dakov_szoveg(DMRV, "x.pdf") is None
    assert dmrv_szoveg(DMRV.replace("DMRV Zrt.", "DAKÖV"), "x.pdf") is None


def test_dmrv_dijszabas_a_szamla_szerint():
    """11 m³ ivóvíz + 11 m³ szennyvíz (vízterhelési díjjal) + 1 havi alapdíj: a számlán 7 485 Ft – a számla végösszege
    5 Ft-ra kerekül („Kerekítés”), a számolt összeg legfeljebb 2 Ft-tal tér el."""
    f = Fiok(Kozmu.VIZ, "dmrv", [DijszabasHozzarendeles("viz/dmrv", date(2026, 1, 1))], [Csatorna()])
    sz = Szamlalo([Pont(datetime(2026, 2, 7), D(381), True), Pont(datetime(2026, 3, 7), D(392), True)])
    e = szamol(f, TAR, date(2026, 2, 7), date(2026, 3, 7), [sz])
    assert e.mennyiseg == D(11)
    assert abs(e.osszesen_ft - D(7485)) <= 2


def test_dmrv_email_forras_es_fiok():
    """Az e-mailes besorolás „DMRV vízszámlákat” mond, és a számla a mérő szerint a DMRV-fiókhoz tartozik."""
    assert FORRASOK["dmrv"][0] == "viz" and "dmrv" in FORRASOK["dmrv"][1]
    assert FORRAS_TARGY["dmrv"] == "DMRV vízszámlákat"
    assert "dmrv" in TAR.szolgaltatok and "viz/dmrv" in TAR.dijszabasok
    sz = dmrv_szoveg(DMRV, "x.pdf")
    jel = szamla_jel(sz)
    assert jel is not None and jel.forras == "dmrv" and "dmrv" in jel.szolgaltatok
    assert hozzatartozik(sz, {"44556677"}) and not hozzatartozik(sz, {"11110000"})


def test_besorolas_naplo_mero_nelkul(caplog):
    """#5: a besorolás debug-naplója csoportonként írja a döntést, a mérőszámot csak az utolsó 3 jeggyel."""
    import logging

    from email_szamlak import osztalyoz, rejtett_kulcs

    assert rejtett_kulcs("dmrv|44556677") == "dmrv|…677" and rejtett_kulcs("telekom|-") == "telekom|-"
    assert rejtett_kulcs("mvm_aram|11112222,33334444") == "mvm_aram|…222,…444" and rejtett_kulcs("") == ""
    jel = szamla_jel(dmrv_szoveg(DMRV, "x.pdf"))
    with caplog.at_level(logging.DEBUG, logger="email_szamlak"):
        f = osztalyoz([jel], [])
    assert len(f.ajanlatok) == 1 and f.ajanlatok[0]["id"] == "dmrv|44556677"
    naplo = caplog.text
    assert "dmrv|…677" in naplo and "ajánlat (nincs fiók)" in naplo and "44556677" not in naplo
