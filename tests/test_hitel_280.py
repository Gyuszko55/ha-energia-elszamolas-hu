"""2.8.0 – hitel, lízing: új fióktípus (havi törlesztő, mérő nélkül), a törlesztő-értesítő e-mail felismerése
(Euroleasing-minta és általános banki minta), besorolás a feladó szerint, egy gombnyomásos fiók az ajánlatból.

Minden adat kitalált (a szerződésszám, az összegek és a nevek)."""

import asyncio
from datetime import date

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from tests.conftest import DIJSZABASOK
from tests.test_email_felderites import TELEKOM_SZOVEG, _auto, _otthon, _pf
from tests.test_email_szamlak import GMAIL_LIST, OSSZES, HamisImap, _szuro, level

from custom_components.hu_rezsi import const
from custom_components.hu_rezsi import email_szamlak as es
from motor.dijszabas import DijszabasTar
from motor.tipusok import Kozmu

MA = date(2026, 12, 21)
EUROLEASING = """Tisztelt Ügyfelünk!

Ezúton értesítjük, hogy az FV/2025/0001 számú szerződés időszakos lízingdíja a mai napon előírásra került.

Esedékesség: 2027.01.08.
Fizetendő: 177.424 Ft

Ha fizetési kötelezettségét átutalással teljesíti, kérjük, hogy az 11111111-22222222-33333333 számlaszámra tegye a
befizető azonosító (1234567890) feltüntetésével.

Üdvözlettel:
Ügyfélszolgálat
"""
BANK = """Kedves Ügyfelünk! Tájékoztatjuk, hogy lakáshitelének következő törlesztőrészlete esedékes.
Hitelszám: LH-2020-778899
Esedékes törlesztőrészlet: 123 456,00 Ft
Terhelés napja: 2027-01-15
"""


def test_tipus_es_dijszabas():
    assert Kozmu("hitel") is Kozmu.HITEL
    assert "hitel" in const.FIX_DIJAS and const.EGYSEG["hitel"] == "db"
    tar = DijszabasTar.mappabol(DIJSZABASOK)
    d = tar.dijszabasok["hitel/torleszto"]
    assert d.kozmu == "hitel"
    assert "hitel" in tar.szolgaltatok["euroleasing"]["kozmu"] and "euroleasing.hu" in tar.szolgaltatok["euroleasing"]["email_feladok"]
    assert "hitel" in tar.szolgaltatok["egyedi"]["kozmu"] and "hitel" in tar.szolgaltatok["hitelezo"]["kozmu"]


def test_euroleasing_ertesito():
    a = es.ertesito_szamla(EUROLEASING, "2026-12-20")
    assert a == {"sorszam": "FV/2025/0001/2027-01-08", "osszeg": 177424, "kelte": "2026-12-20", "idoszak_tol": "2027-01-01",
                 "idoszak_ig": "2027-01-31", "hatarido": "2027-01-08", "kozmu": "hitel", "szerzodes": "FV/2025/0001",
                 "megjegyzes": "Törlesztő-értesítő e-mailből"}
    # a bankszámlaszám és a befizetői azonosító nem kerül az adatok közé
    assert "11111111" not in str(a) and "1234567890" not in str(a)
    # a levél napja nélkül a kelte az esedékesség
    assert es.hitel_ertesito(EUROLEASING)["kelte"] == "2027-01-08"


def test_banki_ertesito_tizedessel_es_kotojeles_datummal():
    a = es.hitel_ertesito(BANK, "2026-12-28")
    assert (a["sorszam"], a["osszeg"], a["hatarido"]) == ("LH-2020-778899/2027-01-15", 123456, "2027-01-15")
    assert (es.hitel_ertesito(BANK.replace("2027-01-15", "2028-02-15"))["idoszak_ig"]) == "2028-02-29"  # szökőév


def test_nem_hitel_ertesito():
    # hitel-/lízingszó nélkül nem az (pl. egy webáruház „Fizetendő” sora)
    assert es.hitel_ertesito("Rendelés visszaigazolás. Fizetendő: 12 990 Ft Esedékesség: 2027.01.08.") is None
    # összeg vagy esedékesség nélkül sem
    assert es.hitel_ertesito("A lízingszerződése rendben. Fizetendő: 1 000 Ft") is None
    assert es.hitel_ertesito("Lízingdíj esedékesség: 2027.01.08.") is None
    # a Telekom-értesítő marad Telekom-számla (nem hitel)
    assert es.ertesito_szamla(TELEKOM_SZOVEG).get("kozmu") is None
    # szerződésszám nélkül is van egyedi sorszám (az esedékesség napja)
    assert es.hitel_ertesito("Lízingdíj előírás. Fizetendő: 5 000 Ft Esedékesség: 2027.02.08.")["sorszam"] == "torleszto/2027-02-08"


def test_ertesito_jel_a_kozmu_szerint():
    adat = es.ertesito_szamla(EUROLEASING, "2026-12-20")
    jel = es.ertesito_jel(adat, {"euroleasing"})
    assert (jel.forras, jel.kozmu, jel.osszeg, jel.tipus) == ("euroleasing", "hitel", 177424, "ertesito")
    # Telekom-értesítő Euroleasing-feladótól / lízing-értesítő Telekom-feladótól: nem párosul
    assert es.ertesito_jel(es.ertesito_szamla(TELEKOM_SZOVEG), {"euroleasing"}) is None
    assert es.ertesito_jel(adat, {"telekom"}) is None
    assert es.ertesito_jel(es.ertesito_szamla(TELEKOM_SZOVEG), {"telekom"}).forras == "telekom"


def test_osztalyozas_ajanlat_hitelfiokra():
    jel = es.ertesito_jel(es.ertesito_szamla(EUROLEASING, "2026-12-20"), {"euroleasing"})
    fe = es.osztalyoz([jel], [_auto("GAZ", "gaz", "mvm_next")])
    assert [a["id"] for a in fe.ajanlatok] == ["euroleasing|-"] and fe.ajanlatok[0]["kozmu"] == "hitel"
    fe = es.osztalyoz([jel], [_auto("L", "hitel", "euroleasing", feladok=("euroleasing.hu",))])
    assert set(fe.osszekot) == {"L"}


def test_atnezes_automatikus_besorolas(tmp_path):
    l1 = level("Euroleasing <ugyfelszolgalat@euroleasing.hu>", "Fizetési értesítő", "<e1@x>", szoveg=EUROLEASING,
               datum="Sun, 20 Dec 2026 08:00:00 +0100")
    imap = HamisImap({OSSZES: {b"1": l1}}, GMAIL_LIST)
    lizing = _auto("L", "hitel", "euroleasing", mappa=tmp_path / "L", feladok=("euroleasing.hu",))
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=[lizing],
                  felado_terkep={"euroleasing.hu": {"euroleasing"}})
    assert [(x["fiok"], x["adat"]["sorszam"], x["adat"]["osszeg"], x["adat"]["kelte"], x["adat"]["hatarido"]) for x in er.ertesitok] == [
        ("L", "FV/2025/0001/2027-01-08", 177424, "2026-12-20", "2027-01-08")]
    # másodszor (ismert sorszám): semmi új
    er2 = es.atnez(_pf(), [], {"FV/2025/0001/2027-01-08"}, {}, MA, gyar=lambda pf: HamisImap({OSSZES: {b"1": l1}}, GMAIL_LIST),
                   auto=[lizing], felado_terkep={"euroleasing.hu": {"euroleasing"}})
    assert er2.ertesitok == []


def test_atnezes_banki_ertesito_kezi_szurovel(tmp_path):
    # bármely bank: „Egyéb bank, hitelező” fiók feladó-szűrővel
    l1 = level("Bank <ertesito@bank.example>", "Törlesztés", "<b1@x>", szoveg=BANK, datum="Mon, 28 Dec 2026 08:00:00 +0100")
    imap = HamisImap({OSSZES: {b"1": l1}}, GMAIL_LIST)
    hitel = _szuro("HITEL", tmp_path / "Szamlak" / "HITEL", feladok="bank.example")
    er = es.atnez(_pf(), [hitel], set(), {}, MA, gyar=lambda pf: imap)
    assert [(x["fiok"], x["adat"]["osszeg"], x["adat"]["hatarido"]) for x in er.ertesitok] == [("HITEL", 123456, "2027-01-15")]


def test_ajanlatbol_egy_gombnyomasos_hitelfiok(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch)
    o.koord.tar.szolgaltatok["euroleasing"] = {"nev": "Euroleasing", "email_feladok": ["euroleasing.hu"]}
    o.koord.tarolo.adat["email_felderites"] = {"kerdesek": [], "mellozott": [], "uzenetek": [], "ajanlatok": [
        {"id": "euroleasing|-", "pf": "PF1", "kozmu": "hitel", "forras": "euroleasing", "szolgaltatok": ["euroleasing"], "nev": "Euroleasing"}]}
    r = asyncio.run(o.figyelo.valasz("ajanlat", "euroleasing|-", "letrehoz"))
    uj = o.hass.config_entries.hozzaadott[-1]
    assert r["letrehozva"] == uj.subentry_id and uj.title == "Euroleasing"
    assert dict(uj.data) == {"kozmu": "hitel", "szolgaltato": "euroleasing", "dijszabas": "hitel/torleszto",
                             "dijszabas_tol": "2000-01-01", "szamlazas_honap": "1", "szamla_mappa": "Szamlak/Euroleasing",
                             "email_postafiokok": ["PF1"], "email_auto": True}
    assert o.koord.tarolo.adat["email_felderites"]["ajanlatok"] == []


@pytest.mark.parametrize("szo", ["lízing", "hitel", "törlesztő", "kölcsön"])
def test_hangvezerles_kulcsszo(szo):
    from custom_components.hu_rezsi import hang

    assert hang.KOZMU_NEV["hitel"] == "hitel, lízing"
    assert hang._sima(szo) in hang.KOZMU_SZAVAK["hitel"]


def test_ket_azonos_torleszto_utan_havi_torleszto(monkeypatch):
    """Két azonos összegű értesítő (az esedékesség hónapja a teljes időszak) → havi törlesztő, hitel-szövegű értesítéssel."""
    from tests.test_fix_dij_tanulas import _koord

    def ert(nap, osszeg):
        a = es.hitel_ertesito(f"Lízingdíj előírás. Fizetendő: {osszeg} Ft Esedékesség: {nap}")
        return {"kelte": a["kelte"], "idoszak": [a["idoszak_tol"], a["idoszak_ig"]], "osszeg": a["osszeg"], "szamlaertek": a["osszeg"]}

    k, sub, tarolt, uzenet = _koord(monkeypatch, {"1": ert("2026.11.08.", "177.424"), "2": ert("2026.12.08.", "177.424")}, alapdij_ho=0)
    sub.data = {const.CONF_KOZMU: "hitel", const.CONF_SZAMLAZAS_HONAP: "1"}
    sub.title = "Euroleasing"
    assert k._fix_dij_tanul("S", sub, tarolt) is True
    f = tarolt["feluliras"][-1]
    assert f["kulcs"] == "dijak.alapdij_ho" and float(f["ertek"]) == 177424.0 and f["ervenyes_tol"] == "2026-11-01"
    assert "havi törlesztőjét az értesítőkből" in uzenet[0] and "edény" not in uzenet[0]


def test_ket_azonos_napon_kelt_kezi_eloiras(monkeypatch):
    """2.8.1 (#9): két kézi előírás ugyanazon a napon, eltérő összeggel (két autó egy hitelfiókban) – a várható díj
    számítása eddig TypeError-t dobott (a rendezés a számla-szótárakat hasonlította össze)."""
    from tests.test_fix_dij_tanulas import _koord
    from custom_components.hu_rezsi.szolgaltatasok import kezi_szamla_rogzitese

    k, sub, tarolt, _ = _koord(monkeypatch, {}, alapdij_ho=0)
    sub.data = {const.CONF_KOZMU: "hitel", const.CONF_SZAMLAZAS_HONAP: "1"}
    for osszeg in (177424, 98500):
        kezi_szamla_rogzitese(tarolt, {"kelte": date(2026, 12, 22), "osszeg": osszeg, "tipus": "egyeb"})
    assert len(tarolt["szamlak"]) == 2
    k._fix_szamla_dij(k.motor_fiok("S"), sub, tarolt)  # nem dob hibát
    assert k._fix_dij_tanul("S", sub, tarolt) is False  # eltérő összeg: nincs egyértelmű havi törlesztő


# --------------------------------------------------------------------------------------------- 2.9.1: két lízingfiók


def _lizing_level(szerz, osszeg, mid, datum="Sun, 20 Dec 2026 08:00:00 +0100"):
    return level("Euroleasing <ugyfelszolgalat@euroleasing.hu>", "Fizetési értesítő", mid,
                 szoveg=EUROLEASING.replace("FV/2025/0001", szerz).replace("177.424", osszeg), datum=datum)


def _ket_lizing(tmp_path, a_data=None, b_data=None, a_tarolt=None, b_tarolt=None):
    a = es.AutoFiok.adatbol("A", "Lízing autó 1", {"kozmu": "hitel", "szolgaltato": "euroleasing", "szamla_mappa": "A", **(a_data or {})},
                            a_tarolt, tmp_path, feladok=["euroleasing.hu"])
    b = es.AutoFiok.adatbol("B", "Lízing autó 2", {"kozmu": "hitel", "szolgaltato": "euroleasing", "szamla_mappa": "B", **(b_data or {})},
                            b_tarolt, tmp_path, feladok=["euroleasing.hu"])
    return [a, b]


def _atnez(tmp_path, fiokok, *levelek):
    imap = HamisImap({OSSZES: {str(i + 1).encode(): l for i, l in enumerate(levelek)}}, GMAIL_LIST)
    return es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=fiokok, felado_terkep={"euroleasing.hu": {"euroleasing"}})


def test_ket_lizingfiok_beirt_szerzodesszam_szerint(tmp_path):
    """#9: két autó, két lízingfiók ugyanattól a lízingcégtől – a fiók e-mailes beállításában megadott szerződésszám dönt."""
    fiokok = _ket_lizing(tmp_path, {"email_mero": "FV/2025/0001"}, {"email_mero": "fv/2026/0002"})
    er = _atnez(tmp_path, fiokok, _lizing_level("FV/2025/0001", "177.424", "<a@x>"), _lizing_level("FV/2026/0002", "60.480", "<b@x>"))
    assert sorted((x["fiok"], x["adat"]["osszeg"]) for x in er.ertesitok) == [("A", 177424), ("B", 60480)]
    assert er.nem_besorolhato == []


def test_ket_lizingfiok_tanult_szerzodesszam_szerint(tmp_path):
    """Beírt szám nélkül: a már rögzített értesítők szerződésszáma; az új szerződés a még üres fiókba."""
    fiokok = _ket_lizing(tmp_path, a_tarolt={"szamlak": {"FV/2025/0001/2026-12-08": {}}})
    er = _atnez(tmp_path, fiokok, _lizing_level("FV/2025/0001", "177.424", "<a@x>"), _lizing_level("FV/2026/0002", "60.480", "<b@x>"))
    assert sorted((x["fiok"], x["adat"]["osszeg"]) for x in er.ertesitok) == [("A", 177424), ("B", 60480)]


def test_beirt_szam_erosebb_a_rossz_tanultnal(tmp_path):
    """Korábban rossz fiókba került értesítő (a 2. autóé az 1. autó fiókjában): a beírt szerződésszám felülírja."""
    fiokok = _ket_lizing(tmp_path, {"email_mero": "FV/2025/0001"}, {"email_mero": "FV/2026/0002"},
                         a_tarolt={"szamlak": {"FV/2025/0001/2026-12-08": {}, "FV/2026/0002/2026-12-10": {}}})
    er = _atnez(tmp_path, fiokok, _lizing_level("FV/2026/0002", "60.480", "<b@x>"))
    assert [(x["fiok"], x["adat"]["osszeg"]) for x in er.ertesitok] == [("B", 60480)]


def test_ket_lizingfiok_szam_nelkul_nem_besorolhato_targgyal(tmp_path):
    """Semmi megkülönböztető: nem dönt helyettünk, a levél a panelen a tárgyával listázva (újrapróba a beállítás után)."""
    er = _atnez(tmp_path, _ket_lizing(tmp_path), _lizing_level("FV/2025/0001", "177.424", "<a@x>"))
    assert er.ertesitok == []
    assert [(x["ok"], x["targy"]) for x in er.nem_besorolhato] == [("több fiókhoz is illik", "Fizetési értesítő")]


def test_szerzodes_sorszambol():
    assert es.hitel_szerzodes_sorszambol("FV/2025/0001/2027-01-08") == "FV/2025/0001"
    assert es.hitel_szerzodes_sorszambol("torleszto/2027-01-08") == ""
    assert es.hitel_szerzodes_sorszambol("700000000123") == ""


# --------------------------------------------------------------------------------------------- 2.10.1: saját azonosító


def test_ket_lizingfiok_uj_azonosito_mezovel(tmp_path):
    """Az új `azonosito` mező (Szerződésszám) ugyanúgy szétválasztja a két lízingfiókot, mint a régi `email_mero`."""
    fiokok = _ket_lizing(tmp_path, {"azonosito": "FV/2025/0001"}, {"azonosito": "fv/2026/0002"})
    er = _atnez(tmp_path, fiokok, _lizing_level("FV/2025/0001", "177.424", "<a@x>"), _lizing_level("FV/2026/0002", "60.480", "<b@x>"))
    assert sorted((x["fiok"], x["adat"]["osszeg"]) for x in er.ertesitok) == [("A", 177424), ("B", 60480)]
    assert er.nem_besorolhato == []


def test_ket_lizingfiok_vegyes_regi_es_uj_mezo(tmp_path):
    """Az egyik fiók még a régi beállítással (email_mero), a másik már az új mezővel; az új mező az erősebb."""
    fiokok = _ket_lizing(tmp_path, {"email_mero": "FV/2025/0001"}, {"azonosito": "FV/2026/0002", "email_mero": "FV/2025/0001"})
    er = _atnez(tmp_path, fiokok, _lizing_level("FV/2025/0001", "177.424", "<a@x>"), _lizing_level("FV/2026/0002", "60.480", "<b@x>"))
    assert sorted((x["fiok"], x["adat"]["osszeg"]) for x in er.ertesitok) == [("A", 177424), ("B", 60480)]


def test_tanulas_a_tetel_szerzodes_mezojebol(tmp_path):
    """A rögzített tétel saját `szerzodes` mezője a tanulás forrása (a sorszám más is lehet); régi tételnél a sorszám."""
    a = es.AutoFiok.adatbol("A", "L1", {"kozmu": "hitel"}, {"szamlak": {"KEZI-1": {"szerzodes": "fv/2025/0001"}}}, tmp_path)
    assert a.szerzodesek == {"FV/2025/0001"} and a.szerzodes_beirt is False
    b = es.AutoFiok.adatbol("B", "L2", {"kozmu": "hitel"}, {"szamlak": {"FV/2026/0002/2026-12-10": {}}}, tmp_path)
    assert b.szerzodesek == {"FV/2026/0002"}
    assert es.sajat_azonosito({"azonosito": "X", "email_mero": "Y"}) == "X"
    assert es.sajat_azonosito({"email_mero": "Y"}) == "Y" and es.sajat_azonosito({}) == ""


def test_ertesito_rogzitesekor_a_szerzodes_a_tetelen(monkeypatch):
    """Az e-mailes értesítő rögzítésekor a szerződésszám a tételen külön mezőbe kerül."""
    import asyncio
    from types import SimpleNamespace
    from custom_components.hu_rezsi import email_ha

    tarolt = {"szamlak": {}}

    async def ment():
        return None

    async def frissit():
        return None

    monkeypatch.setattr(email_ha.persistent_notification, "async_create", lambda *a, **k: None)
    koord = SimpleNamespace(fiokok=lambda: {"A": SimpleNamespace(title="Lízing")}, tarolo=SimpleNamespace(fiok=lambda sid: tarolt, ment=ment),
                            async_request_refresh=frissit, _zar=asyncio.Lock())
    fig = object.__new__(email_ha.EmailFigyelo)
    fig.koord, fig.hass, fig.entry = koord, None, SimpleNamespace(title="Otthon", entry_id="E")
    adat = {"sorszam": "FV/2025/0001/2027-01-08", "osszeg": 177424, "kelte": "2026-12-20", "idoszak_tol": "2027-01-01",
            "idoszak_ig": "2027-01-31", "hatarido": "2027-01-08", "kozmu": "hitel", "szerzodes": "FV/2025/0001"}
    er = SimpleNamespace(ertesitok=[{"fiok": "A", "fiok_nev": "Lízing", "adat": adat, "kulcs": "k"}], latott={})
    kesz = asyncio.run(fig._ertesitok(er))
    assert len(kesz) == 1 and tarolt["szamlak"]["FV/2025/0001/2027-01-08"]["szerzodes"] == "FV/2025/0001"
