"""2.14.0: biztosítói díjértesítő e-mailből az „Előfizetések és biztosítások” fiók tételéhez. Kitalált adatokkal.

A levél (PDF nélkül): kötvényszám, „Számla sorszáma”, „Fizetési határidő”, „Fizetendő összeg”, alul a kedvezményezett
bankszámlája. Az értesítő nem külön számla: a tétel adott esedékességének előállított számláját írja felül (összeg,
határidő, a valódi sorszám), így a díj nem számolódik kétszer.
"""
from datetime import date

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import elofizetes as E
from custom_components.hu_rezsi import email_szamlak as es

LEVEL = """Tisztelt Ügyfelünk !
A 90000000000000002 kötvényszámú, PÉLDA biztosítási szerződéséhez kapcsolódóan új elektronikus számlája érkezett.
A számla főbb adatai:
Számla sorszáma: 202600000777
Fizetési határidő: 2027.01.01
Fizetendő összeg: 31 200 Ft
Kedvezményezett neve: Minta Biztosító Zrt.
Számlaszám: 11111111-22222222-33333333
Közlemény: 202600000777"""


def _tetel(kulcs, nev, osszeg, gyak="negyedeves", nap=1, honap=1, szolg="Minta Biztosító Zrt.", mod="atutalas"):
    return {"kulcs": kulcs, "nev": nev, "osszeg": osszeg, "gyakorisag": gyak, "nap": nap, "honap": honap,
            "fizetesi_mod": mod, "tol": "2026-01-01", "szolgaltato": szolg}


def test_ertesito_olvasas():
    a = es.ertesito_szamla(LEVEL, "2026-12-11")
    assert a["kozmu"] == "elofizetes" and a["sorszam"] == "202600000777" and a["osszeg"] == 31200
    assert a["hatarido"] == "2027-01-01" and a["kelte"] == "2026-12-11"
    assert a["kotveny"] == "90000000000000002" and a["biztosito"] == "Minta"
    assert "11111111" not in str(a), "a bankszámlaszám nem kerül az adatok közé"


def test_kotveny_nelkul_nem_biztositoi():
    t = LEVEL.replace("kötvényszámú", "szerződésszámú")
    a = es.ertesito_szamla(t, "2026-12-11")
    assert a is None or a.get("kozmu") != "elofizetes"


def test_tetel_valasztas_nev_szerint_es_esedekesseg():
    tet = [_tetel("lak", "Lakásbiztosítás", 30000), _tetel("kgfb", "KGFB", 9000, szolg="Más Biztosító Zrt.")]
    t, e = E.ertesito_tetel(tet, es.ertesito_szamla(LEVEL, "2026-12-11"))
    assert t["kulcs"] == "lak" and e == date(2027, 1, 1)


def test_tetel_valasztas_kotvenyszammal():
    tet = [_tetel("a", "Lakás 90000000000000002", 30000), _tetel("b", "Baleset", 31200)]
    t, _ = E.ertesito_tetel(tet, es.ertesito_szamla(LEVEL, "2026-12-11"))
    assert t["kulcs"] == "a", "a kötvényszám erősebb az egyező összegnél és a névnél"


def test_ket_azonos_biztositos_tetelnel_az_osszeg_dont():
    tet = [_tetel("a", "Lakás", 30000), _tetel("b", "Casco", 31200)]
    t, _ = E.ertesito_tetel(tet, es.ertesito_szamla(LEVEL, "2026-12-11"))
    assert t["kulcs"] == "b"


def test_nem_egyertelmu_vagy_ismeretlen_biztosito():
    adat = es.ertesito_szamla(LEVEL, "2026-12-11")
    assert E.ertesito_tetel([_tetel("x", "Netflix", 4490, gyak="havi", szolg="Példa Média Kft.")], adat) is None
    tet = [_tetel("a", "Lakás", 30000), _tetel("b", "Casco", 30000)]
    assert E.ertesito_tetel(tet, adat) is None, "azonos összeg, azonos esedékesség: nem találgatunk"


def test_rogzites_es_szinkron_felulirja_az_eloallitott_szamlat():
    tet = [_tetel("lak", "Lakásbiztosítás", 30000)]
    tarolt: dict = {}
    s = E.ertesito_rogzites(tarolt, tet, es.ertesito_szamla(LEVEL, "2026-12-11"))
    assert s == "T-lak-2027-01"
    # decemberben a januári díj még nincs előállítva; januárban az értesítő adataival készül
    E.szinkron(tarolt, tet, date(2026, 12, 20))
    assert "T-lak-2027-01" not in tarolt["szamlak"]
    E.szinkron(tarolt, tet, date(2027, 1, 5))
    x = tarolt["szamlak"]["T-lak-2027-01"]
    assert x["osszeg"] == "31200" and x["hatarido"] == "2027-01-01" and x["ertesito_sorszam"] == "202600000777"
    assert sum(1 for k in tarolt["szamlak"] if k.startswith("T-lak-2027-01")) == 1, "nem lesz külön számla"


def test_befagyott_szamlara_utolag_is_rakerul():
    tet = [_tetel("lak", "Lakásbiztosítás", 30000, nap=1, honap=1)]
    tarolt: dict = {}
    E.szinkron(tarolt, tet, date(2027, 1, 10))
    assert tarolt["szamlak"]["T-lak-2027-01"]["osszeg"] == "30000"
    E.ertesito_rogzites(tarolt, tet, es.ertesito_szamla(LEVEL, "2026-12-11"))
    assert E.szinkron(tarolt, tet, date(2027, 1, 10))
    assert tarolt["szamlak"]["T-lak-2027-01"]["osszeg"] == "31200"
    assert not E.szinkron(tarolt, tet, date(2027, 1, 10)), "második kör: nincs változás"


def _atnez(tmp_path, *levelek, tetelesek=1):
    from tests.test_email_szamlak import GMAIL_LIST, OSSZES, HamisImap
    from tests.test_email_felderites import _pf

    fiokok = [es.AutoFiok.adatbol(f"F{i}", f"Előfizetések {i}", {"kozmu": "elofizetes", "szolgaltato": "egyedi"}, {}, tmp_path,
                                  feladok=list(es.BIZTOSITO_FELADOK)) for i in range(tetelesek)]
    imap = HamisImap({OSSZES: {str(i + 1).encode(): l for i, l in enumerate(levelek)}}, GMAIL_LIST)
    return es.atnez(_pf(), [], set(), {}, date(2026, 12, 12), gyar=lambda pf: imap, auto=fiokok, felado_terkep={})


def test_level_besorolas_a_teteles_fiokhoz(tmp_path):
    """A biztosítótól jövő, melléklet nélküli levél a háztartás egyetlen tételes fiókjához megy."""
    from tests.test_email_szamlak import level

    er = _atnez(tmp_path, level("Minta <ugyfel@allianz.hu>", "Számlája érkezett", "<g1@x>", szoveg=LEVEL,
                                datum="Fri, 11 Dec 2026 02:04:00 +0100"))
    assert [(x["fiok"], x["adat"]["sorszam"], x["adat"]["osszeg"]) for x in er.ertesitok] == [("F0", "202600000777", 31200)]


def test_ismeretlen_feladotol_nem_es_ket_teteles_fioknal_nem_dont(tmp_path):
    from tests.test_email_szamlak import level

    er = _atnez(tmp_path, level("Valaki <x@pelda.hu>", "Számlája érkezett", "<g2@x>", szoveg=LEVEL))
    assert er.ertesitok == []
    er = _atnez(tmp_path, level("Minta <ugyfel@allianz.hu>", "Számlája érkezett", "<g3@x>", szoveg=LEVEL), tetelesek=2)
    assert er.ertesitok == [] and er.nem_besorolhato and er.nem_besorolhato[0]["ok"] == "több fiókhoz is illik"


def _figyelo(monkeypatch, tarolt, tetelek):
    import asyncio
    from types import SimpleNamespace
    from custom_components.hu_rezsi import email_ha

    hivasok = []

    async def ment():
        return None

    async def frissit():
        hivasok.append("refresh")

    async def tetel_frissites(sid=None):
        hivasok.append("tetel")

    monkeypatch.setattr(email_ha.persistent_notification, "async_create", lambda *a, **k: None)
    koord = SimpleNamespace(
        fiokok=lambda: {"F": SimpleNamespace(title="Előfizetések", data={"kozmu": "elofizetes", "dijszabas": "elofizetes/tetelek"})},
        tarolo=SimpleNamespace(fiok=lambda sid: tarolt, ment=ment, adat={"fiokok": {"F": tarolt}}),
        async_request_refresh=frissit, tetel_frissites=tetel_frissites, tetel_adatok=lambda sid: tetelek, _zar=asyncio.Lock())
    fig = object.__new__(email_ha.EmailFigyelo)
    fig.koord, fig.hass, fig.entry = koord, None, SimpleNamespace(title="Otthon", entry_id="E")
    return fig, hivasok, email_ha


def test_ha_oldal_a_tetelre_rogzit_nem_kulon_szamlakent(monkeypatch):
    import asyncio
    from types import SimpleNamespace

    tarolt = {"szamlak": {}}
    fig, hivasok, email_ha = _figyelo(monkeypatch, tarolt, [_tetel("lak", "Lakásbiztosítás", 30000)])
    adat = es.ertesito_szamla(LEVEL, "2026-12-11")
    er = SimpleNamespace(ertesitok=[{"fiok": "F", "fiok_nev": "Előfizetések", "adat": adat, "kulcs": "k"}], latott={"k": "x"})
    kesz = asyncio.run(fig._ertesitok(er))
    assert len(kesz) == 1 and kesz[0]["tetel_szamla"] == "T-lak-2027-01"
    assert tarolt["szamlak"] == {}, "nem külön számla"
    assert tarolt[E.ERTESITO]["T-lak-2027-01"]["osszeg"] == 31200 and hivasok == ["tetel", "refresh"]
    assert "202600000777" in email_ha.ismert_sorszamok({"fiokok": {"F": tarolt}}), "újraolvasáskor kimarad"


def test_ha_oldal_tetel_nelkul_kulon_szamla(monkeypatch):
    import asyncio
    from types import SimpleNamespace

    tarolt = {"szamlak": {}}
    fig, _, _ = _figyelo(monkeypatch, tarolt, [_tetel("x", "Netflix", 4490, gyak="havi", szolg="Példa Média Kft.")])
    adat = es.ertesito_szamla(LEVEL, "2026-12-11")
    er = SimpleNamespace(ertesitok=[{"fiok": "F", "fiok_nev": "Előfizetések", "adat": adat, "kulcs": "k"}], latott={})
    asyncio.run(fig._ertesitok(er))
    assert "202600000777" in tarolt["szamlak"] and not tarolt.get(E.ERTESITO)


def test_teteles_fiok_kotott_es_felzarkozik(monkeypatch):
    """2.14.1: a tételes fiók a postafiók kötött fiókjai közt van (mod auto), és – mivel még nem zárkózott fel – a
    felzárkózó átnézés egyszer a korábban „nem számlának” látott díjértesítőket is beolvassa."""
    from types import SimpleNamespace
    from custom_components.hu_rezsi import email_ha

    subs = {"F": SimpleNamespace(title="Előfizetések", data={"kozmu": "elofizetes", "dijszabas": "elofizetes/tetelek"}),
            "V": SimpleNamespace(title="Villany", data={"kozmu": "villany", "email_postafiokok": ["P"], "email_auto": True})}
    tarolo_adat = {"fiokok": {"F": {"szamlak": {"T-lak-2026-12": {}}}, "V": {"szamlak": {"1": {}}}}, "postafiokok": {"P": {}}}
    koord = SimpleNamespace(fiokok=lambda: subs, tetel_adatok=lambda sid: [_tetel("lak", "Lakás", 30000)] if sid == "F" else [],
                            tarolo=SimpleNamespace(adat=tarolo_adat))
    fig = object.__new__(email_ha.EmailFigyelo)
    fig.koord = koord
    assert {(b["sid"], b["mod"]) for b in fig.bekotott("P")} == {("V", "auto"), ("F", "auto")}
    # régi tár (még nincs „felzarkozott”): a számlás villanyfiók felzárkózottnak számít, a tételes (előállított díjak) nem
    assert fig.uj_kotesek("P") == {"F"}
    # tételek nélkül nincs kötés
    koord.tetel_adatok = lambda sid: []
    assert {b["sid"] for b in fig.bekotott("P")} == {"V"}
