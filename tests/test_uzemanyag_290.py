"""2.9.0 – üzemanyagkártya: új fióktípus (változó összegű havi gyűjtőszámla, mérő nélkül), a Factur-X / ZUGFeRD
szabványos e-számla olvasása (önálló XML és PDF-be ágyazva), zip-melléklet kibontása a levélolvasóban (korlátokkal),
DKV-besorolás a kiállító adószáma szerint, liter- és literár-statisztika.

Minden adat kitalált (a sorszámok, az összegek, a vevő és a kutak); a DKV adószáma a nyilvános cégadat."""

import zipfile
from datetime import date
from decimal import Decimal
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from tests.conftest import DIJSZABASOK
from tests.test_email_felderites import _auto, _pf
from tests.test_email_szamlak import GMAIL_LIST, OSSZES, HamisImap

import szamlak
from custom_components.hu_rezsi import const
from custom_components.hu_rezsi import email_szamlak as es
from motor.dijszabas import DijszabasTar
from motor.tipusok import Kozmu
from szamla_import import szamla_meta, szamla_statisztika, uzemanyag_statisztika

MA = date(2026, 12, 25)


def tetel(n, nap, liter, netto, termek="DIZEL", egyseg="LTR", afa="27.00"):
    return f"""
    <ram:IncludedSupplyChainTradeLineItem>
      <ram:AssociatedDocumentLineDocument><ram:LineID>{n}</ram:LineID></ram:AssociatedDocumentLineDocument>
      <ram:SpecifiedTradeProduct><ram:Name>{termek}</ram:Name></ram:SpecifiedTradeProduct>
      <ram:SpecifiedLineTradeDelivery><ram:BilledQuantity unitCode="{egyseg}">{liter}</ram:BilledQuantity></ram:SpecifiedLineTradeDelivery>
      <ram:SpecifiedLineTradeSettlement>
        <ram:ApplicableTradeTax><ram:TypeCode>VAT</ram:TypeCode><ram:RateApplicablePercent>{afa}</ram:RateApplicablePercent></ram:ApplicableTradeTax>
        <ram:BillingSpecifiedPeriod>
          <ram:StartDateTime><udt:DateTimeString format="102">{nap}</udt:DateTimeString></ram:StartDateTime>
          <ram:EndDateTime><udt:DateTimeString format="102">{nap}</udt:DateTimeString></ram:EndDateTime>
        </ram:BillingSpecifiedPeriod>
        <ram:SpecifiedTradeSettlementLineMonetarySummation><ram:LineTotalAmount>{netto}</ram:LineTotalAmount></ram:SpecifiedTradeSettlementLineMonetarySummation>
      </ram:SpecifiedLineTradeSettlement>
    </ram:IncludedSupplyChainTradeLineItem>"""


def cii(sorszam="26/000000001/001", kelte="20261218", tipus="380", fizetendo="40005.00", brutto="40005.00", netto="31500.00",
        adoszam="HU30048650", penznem="HUF", hatarido="20270114", tetelek=None) -> bytes:
    tetelek = tetelek if tetelek is not None else (tetel(1, "20261205", "20.00", "15750.00") + tetel(2, "20261211", "20.50", "15750.00"))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rsm:CrossIndustryInvoice xmlns:rsm="urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100"
  xmlns:ram="urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100"
  xmlns:udt="urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100">
  <rsm:ExchangedDocumentContext><ram:GuidelineSpecifiedDocumentContextParameter><ram:ID>urn:cen.eu:en16931:2017</ram:ID></ram:GuidelineSpecifiedDocumentContextParameter></rsm:ExchangedDocumentContext>
  <rsm:ExchangedDocument>
    <ram:ID>{sorszam}</ram:ID><ram:TypeCode>{tipus}</ram:TypeCode>
    <ram:IssueDateTime><udt:DateTimeString format="102">{kelte}</udt:DateTimeString></ram:IssueDateTime>
    <ram:IncludedNote><ram:Content>PAYMENTAMOUNT:400.05</ram:Content><ram:SubjectCode>PMD</ram:SubjectCode></ram:IncludedNote>
  </rsm:ExchangedDocument>
  <rsm:SupplyChainTradeTransaction>{tetelek}
    <ram:ApplicableHeaderTradeAgreement>
      <ram:SellerTradeParty><ram:ID>{adoszam}</ram:ID><ram:Name>Kiállító Kft.</ram:Name>
        <ram:SpecifiedTaxRegistration><ram:ID schemeID="VA">{adoszam}</ram:ID></ram:SpecifiedTaxRegistration></ram:SellerTradeParty>
      <ram:BuyerTradeParty><ram:ID>1234567890</ram:ID><ram:Name>Minta Vevő EV.</ram:Name></ram:BuyerTradeParty>
    </ram:ApplicableHeaderTradeAgreement>
    <ram:ApplicableHeaderTradeSettlement>
      <ram:InvoiceCurrencyCode>{penznem}</ram:InvoiceCurrencyCode>
      <ram:ApplicableTradeTax><ram:RateApplicablePercent>27.00</ram:RateApplicablePercent></ram:ApplicableTradeTax>
      <ram:SpecifiedTradePaymentTerms><ram:DueDateDateTime><udt:DateTimeString format="102">{hatarido}</udt:DateTimeString></ram:DueDateDateTime></ram:SpecifiedTradePaymentTerms>
      <ram:SpecifiedTradeSettlementHeaderMonetarySummation>
        <ram:TaxBasisTotalAmount>{netto}</ram:TaxBasisTotalAmount>
        <ram:GrandTotalAmount>{brutto}</ram:GrandTotalAmount>
        <ram:DuePayableAmount>{fizetendo}</ram:DuePayableAmount>
      </ram:SpecifiedTradeSettlementHeaderMonetarySummation>
    </ram:ApplicableHeaderTradeSettlement>
  </rsm:SupplyChainTradeTransaction>
</rsm:CrossIndustryInvoice>""".encode()


def pdf(xml: bytes | None = None, nev: str = "factur-x.xml") -> bytes:
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    if xml is not None:
        w.add_attachment(nev, xml)
    b = BytesIO()
    w.write(b)
    return b.getvalue()


def zipel(fajlok: list[tuple[str, bytes]], **kw) -> bytes:
    b = BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, **kw) as z:
        for n, a in fajlok:
            z.writestr(n, a)
    return b.getvalue()


def dkv_zip() -> bytes:
    return zipel([("1234567890_2026-12-15_E-SUMMARY_000.pdf", pdf()), ("1234567890_2026-12-15_HU_E-INVOICE_001.pdf", pdf(cii()))])


# --------------------------------------------------------------------------------------------- fióktípus


def test_tipus_es_dijszabas():
    assert Kozmu("uzemanyag") is Kozmu.UZEMANYAG
    assert "uzemanyag" in const.FIX_DIJAS and "uzemanyag" in const.VALTOZO_OSSZEGU and const.EGYSEG["uzemanyag"] == "db"
    tar = DijszabasTar.mappabol(DIJSZABASOK)
    assert tar.dijszabasok["uzemanyag/kartya"].kozmu == "uzemanyag"
    assert "uzemanyag" in tar.szolgaltatok["dkv"]["kozmu"] and "dkv-mobility.com" in tar.szolgaltatok["dkv"]["email_feladok"]
    assert "uzemanyag" in tar.szolgaltatok["egyedi"]["kozmu"] and "uzemanyag" in tar.szolgaltatok["kartyakibocsato"]["kozmu"]
    from custom_components.hu_rezsi import email_ha
    assert email_ha.EGY_GOMBOS["uzemanyag"] == "uzemanyag/kartya"
    assert es.FORRASOK["dkv"][0] == "uzemanyag"


@pytest.mark.parametrize("szo", ["üzemanyag", "benzin", "dízel", "tankolás"])
def test_hangvezerles_kulcsszo(szo):
    from custom_components.hu_rezsi import hang

    assert hang._sima(szo) in hang.KOZMU_SZAVAK["uzemanyag"]


# --------------------------------------------------------------------------------------------- Factur-X


def test_facturx_xml_dkv():
    sz = szamlak.facturx_xml(cii(), "a.xml")
    assert (sz.forras, sz.sorszam, sz.kelte, sz.osszeg, sz.szamlaertek, sz.hatarido, sz.tipus) == (
        "dkv", "26/000000001/001", date(2026, 12, 18), Decimal("40005.00"), Decimal("40005.00"), date(2027, 1, 14), "egyeb")
    assert sz.idoszak == (date(2026, 12, 5), date(2026, 12, 11))
    u = sz.uzemanyag
    assert u["liter"] == "40.50" and u["netto"] == "31500.00"
    assert u["tankolasok"] == [
        {"nap": "2026-12-05", "termek": "DIZEL", "liter": "20.00", "netto": "15750.00", "brutto": "20003"},
        {"nap": "2026-12-11", "termek": "DIZEL", "liter": "20.50", "netto": "15750.00", "brutto": "20003"},
    ]
    # a vevő neve, azonosítója nem kerül az adatok közé; a „PAYMENTAMOUNT” megjegyzést (a fizetendő százada) nem olvassa
    assert "Minta" not in str(u) and "1234567890" not in str(szamla_meta(sz)) and sz.osszeg != Decimal("400.05")


def test_facturx_xml_altalanos_es_hibak():
    # ismeretlen kiállító: általános Factur-X forrás (közmű nélkül), literes tétel nélkül nincs üzemanyag-adat
    sz = szamlak.facturx_xml(cii(adoszam="HU11111111", tetelek=tetel(1, "20261201", "1", "1000.00", termek="Szolgáltatás", egyseg="C62")))
    assert sz.forras == "facturx" and sz.uzemanyag is None and sz.idoszak == (date(2026, 12, 1), date(2026, 12, 1))
    # jóváíró számla: negatív összeg, de nem stornó (nem érvénytelenít megnevezett számlát)
    j = szamlak.facturx_xml(cii(tipus="381"))
    assert j.osszeg == Decimal("-40005.00") and j.tipus == "egyeb"
    # nem forintos, sorszám / kelte nélküli, nem CII: nem számla
    assert szamlak.facturx_xml(cii(penznem="EUR")) is None
    assert szamlak.facturx_xml(cii(sorszam="")) is None
    assert szamlak.facturx_xml(cii(kelte="2026-12-18")) is None
    assert szamlak.facturx_xml(b"<szamla><x/></szamla>") is None
    # fizetendő híján a bruttó végösszeg
    assert szamlak.facturx_xml(cii().replace(b"<ram:DuePayableAmount>40005.00</ram:DuePayableAmount>", b"")).osszeg == Decimal("40005.00")
    # túl nagy XML: nem olvassa
    assert szamlak.facturx_xml(b" " * (szamlak.FACTURX_MAX_BAJT + 1)) is None


def test_facturx_onallo_xml_fajl(tmp_path):
    f = tmp_path / "e-szamla.xml"
    f.write_bytes(cii())
    assert szamlak.beolvas_fajl(f).forras == "dkv"


def test_facturx_pdf_beagyazva(tmp_path):
    f = tmp_path / "HU_E-INVOICE.pdf"
    f.write_bytes(pdf(cii()))
    sz = szamlak.beolvas_fajl(f)
    assert (sz.forras, sz.osszeg, sz.uzemanyag["liter"]) == ("dkv", Decimal("40005.00"), "40.50")
    # ZUGFeRD-név is
    g = tmp_path / "zugferd.pdf"
    g.write_bytes(pdf(cii(), "zugferd-invoice.xml"))
    assert szamlak.beolvas_fajl(g).forras == "dkv"
    # beágyazott XML nélkül (a tankolási kimutatás): nem Factur-X
    h = tmp_path / "E-SUMMARY.pdf"
    h.write_bytes(pdf())
    assert szamlak.facturx_pdf(h) is None
    # más nevű csatolmány: nem számla
    i = tmp_path / "egyeb.pdf"
    i.write_bytes(pdf(cii(), "melleklet.xml"))
    assert szamlak.facturx_pdf(i) is None


def test_ujraolvasas_verzio():
    assert szamlak.PDF_OLVASO_VERZIO >= 7  # a korábban fel nem ismert (Factur-X) PDF-eket újrapróbálja


# --------------------------------------------------------------------------------------------- zip


def test_zip_csak_az_eszamla():
    ki = es.zip_tartalom(dkv_zip(), "a.zip")
    assert [n for n, _ in ki] == ["1234567890_2026-12-15_HU_E-INVOICE_001.pdf"]


def test_zip_e_szamla_nelkul_minden_pdf_xml():
    ki = es.zip_tartalom(zipel([("a.pdf", pdf()), ("b.xml", b"<x/>"), ("c.txt", b"x"), ("d.exe", b"MZ")]))
    assert sorted(n for n, _ in ki) == ["a.pdf", "b.xml"]


def test_zip_utvonal_rejtett_belso_zip_kimarad():
    ki = es.zip_tartalom(zipel([("../kivul.pdf", pdf()), ("mappa/belul.pdf", pdf()), (".rejtett.pdf", pdf()),
                                ("belso.zip", zipel([("x.pdf", pdf())])), ("jo.pdf", pdf())]))
    assert [n for n, _ in ki] == ["jo.pdf"]


def test_zip_korlatok():
    assert es.zip_tartalom(b"nem zip") == []
    assert es.zip_tartalom(zipel([(f"{i}.pdf", pdf()) for i in range(es.ZIP_MAX_FAJL + 1)])) == []
    # tömörítési bomba: gyanúsan nagy arány
    assert es.zip_tartalom(zipel([("bomba.pdf", b"\0" * (2 * 1024 * 1024))])) == []
    # túl nagy zip
    assert es.zip_tartalom(b"PK" + b"\0" * es.ZIP_MAX_BAJT) == []


def test_zip_titkositott_tag_kimarad():
    nyers = bytearray(zipel([("titkos.pdf", pdf())], ))
    # a helyi és a központi fejléc általános jelzőbitjei: titkosított (bit 0)
    for jel, eltolas in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = nyers.find(jel)
        nyers[i + eltolas] |= 0x01
    assert es.zip_tartalom(bytes(nyers)) == []


def zip_level(felado="DKV <dduvmail01@datev.dkv-mobility.com>", mid="<d1@x>") -> bytes:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = felado, "valaki@example.com", "e-számla kelte: 15.12.2026", mid
    m["Date"] = "Sat, 19 Dec 2026 14:52:00 +0100"
    m.set_content("Ebben az e-mailben küldjük Önnek aktuális számláját.")
    m.add_attachment(dkv_zip(), maintype="application", subtype="zip", filename="1234567890_15.12.2026.ZIP")
    return m.as_bytes()


def test_mellekletek_zipbol():
    import email
    import email.policy

    u = email.message_from_bytes(zip_level(), policy=email.policy.default)
    assert [n for n, _ in es.mellekletek(u)] == ["1234567890_2026-12-15_HU_E-INVOICE_001.pdf"]


def test_kereses_es_szerkezet_zip():
    assert "filename:zip" in es.kereses_tartalom(["dkv-mobility.com"], 45, MA, True)[1]
    assert es.MELLEKLET_SZERKEZET.search(b'("application" "zip" ("name" "a.ZIP") NIL NIL "base64" 1000)')
    assert es.MELLEKLET_SZERKEZET.search(b'("application" "x-zip-compressed" NIL NIL NIL "base64" 1000)')


def test_atnezes_dkv_zip_automatikus_besorolas(tmp_path):
    imap = HamisImap({OSSZES: {b"1": zip_level()}}, GMAIL_LIST)
    dkv = _auto("DKV", "uzemanyag", "dkv", mappa=tmp_path / "DKV", feladok=("dkv-mobility.com",))
    gaz = _auto("GAZ", "gaz", "mvm_next", mappa=tmp_path / "GAZ")
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=[gaz, dkv],
                  felado_terkep={"dkv-mobility.com": {"dkv"}})
    mentve = sorted(p.name for p in (tmp_path / "DKV").iterdir())
    assert mentve == ["1234567890_2026-12-15_HU_E-INVOICE_001.pdf"], er
    assert not (tmp_path / "GAZ").exists()
    assert szamlak.beolvas_fajl(tmp_path / "DKV" / mentve[0]).sorszam == "26/000000001/001"


def test_osztalyozas_ajanlat_uzemanyagfiokra():
    jel = es.szamla_jel(szamlak.facturx_xml(cii()))
    assert (jel.forras, jel.kozmu) == ("dkv", "uzemanyag")
    fe = es.osztalyoz([jel], [_auto("GAZ", "gaz", "mvm_next")])
    assert fe.ajanlatok and fe.ajanlatok[0]["kozmu"] == "uzemanyag"
    # általános Factur-X (közmű nélkül): nincs tartalom szerinti besorolás – a kézi szűrők döntenek
    assert es.szamla_jel(szamlak.facturx_xml(cii(adoszam="HU11111111"))) is None


# --------------------------------------------------------------------------------------------- statisztika


def _tarolt(*szamlak_):
    return {"szamlak": {sz.sorszam: szamla_meta(sz) for sz in szamlak_}}


def test_statisztika_valtozo_osszeg():
    a = szamlak.facturx_xml(cii(sorszam="A", kelte="20261018", fizetendo="30000.00", brutto="30000.00"))
    b = szamlak.facturx_xml(cii(sorszam="B", kelte="20261118", fizetendo="45000.00", brutto="45000.00"))
    c = szamlak.facturx_xml(cii(sorszam="C", kelte="20261218"))
    t = _tarolt(a, b, c)
    s = szamla_statisztika(t, date(2027, 3, 1), fix_dij=True, honap=1, valtozo=True)
    # változó összeg: nincs díjváltozás- és elmaradt-számla-jelzés, a várható összeg az utolsó három átlaga
    assert s["figyelmeztetes"] is None and s["dij_elteres"] is None
    assert s["kovetkezo_osszeg"] == int((30000 + 45000 + 40005) / 3)
    u = s["uzemanyag"]
    assert u["eves_liter"] == 121.5 and u["eves_osszeg"] == 115005 and u["atlag_ar"] == round(115005 / 121.5)
    assert [h["honap"] for h in u["havi"]] == ["2026-10", "2026-11", "2026-12"]
    assert u["utolso_tankolasok"][0] == {"nap": "2026-12-05", "termek": "DIZEL", "liter": 20.0, "brutto": 20003}
    # változó jelző nélkül (régi viselkedés) a díjváltozás jelzés megmarad – a többi fix díjas fióknál nem változik semmi
    assert "díjváltozás" in (szamla_statisztika(t, date(2026, 12, 25), fix_dij=True, honap=1)["figyelmeztetes"] or "")


def test_uzemanyag_statisztika_literes_szamla_nelkul():
    assert uzemanyag_statisztika({"szamlak": {"X": {"kelte": "2026-12-01", "osszeg": "1000", "tipus": "egyeb"}}}, MA) is None


def test_fix_dij_nem_tanul_uzemanyagnal(monkeypatch):
    from tests.test_fix_dij_tanulas import _koord

    m = lambda sz: szamla_meta(sz)  # noqa: E731
    a = m(szamlak.facturx_xml(cii(sorszam="A", kelte="20261118")))
    b = m(szamlak.facturx_xml(cii(sorszam="B", kelte="20261218")))
    for x in (a, b):  # két azonos összegű, teljes hónapos számla – hitelnél / hulladéknál ebből havidíj lenne
        x["idoszak"] = [x["kelte"][:8] + "01", x["kelte"][:8] + "28"]
    k, sub, tarolt, uzenet = _koord(monkeypatch, {"A": a, "B": b}, alapdij_ho=0)
    sub.data = {const.CONF_KOZMU: "uzemanyag", const.CONF_SZAMLAZAS_HONAP: "1"}
    assert k._fix_dij_tanul("S", sub, tarolt) is False and not uzenet
    assert k._sajat_dij_mezok(sub) == []


# --------------------------------------------------------------------------------------------- 2.9.1: kéthetes ütem


def ketheti_level(mid, kelte, sorszam, datum, dok) -> bytes:
    x = cii(sorszam=sorszam, kelte=kelte, tetelek=tetel(1, kelte, "20.00", "15750.00"))
    z = zipel([(f"1234567890_{datum}_E-SUMMARY_{dok}-000.pdf", pdf()), (f"1234567890_{datum}_HU_E-INVOICE_{dok}-001.pdf", pdf(x))])
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = "DKV <dduvmail01@datev.dkv-mobility.com>", "v@example.com", f"e-számla kelte: {datum}", mid
    m["Date"] = "Sat, 19 Dec 2026 14:52:00 +0100"
    m.set_content("x")
    m.add_attachment(z, maintype="application", subtype="zip", filename=f"1234567890_{datum}.ZIP")
    return m.as_bytes()


def test_ket_szamla_egy_honapban_mind_bekerul(tmp_path):
    """#9: a DKV kéthetente számláz – egy hónap mindkét számlája mentődik és rögzül."""
    from szamla_import import rogzit

    imap = HamisImap({OSSZES: {b"1": ketheti_level("<a@x>", "20261201", "26/000000001/996", "01.12.2026", "26-111"),
                               b"2": ketheti_level("<b@x>", "20261215", "26/000000002/996", "15.12.2026", "26-222")}}, GMAIL_LIST)
    dkv = _auto("DKV", "uzemanyag", "dkv", mappa=tmp_path / "DKV", feladok=("dkv-mobility.com",))
    es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=[dkv], felado_terkep={"dkv-mobility.com": {"dkv"}})
    fajlok = sorted((tmp_path / "DKV").iterdir())
    assert len(fajlok) == 2
    t: dict = {}
    assert rogzit(t, [szamlak.beolvas_fajl(f) for f in fajlok]).szamlak == ["26/000000001/996", "26/000000002/996"]


def _kelte_tarolt(*keltek, osszeg="40005"):
    return {"szamlak": {f"S{i}": {"kelte": k, "osszeg": osszeg, "szamlaertek": osszeg, "tipus": "egyeb"} for i, k in enumerate(keltek)}}


def test_valtozo_utem_napokban():
    from szamla_import import valtozo_utem

    t = _kelte_tarolt("2026-11-03", "2026-11-17", "2026-12-01", "2026-12-15")
    assert valtozo_utem(t) == (14, Decimal("40005"))
    assert valtozo_utem(_kelte_tarolt("2026-12-15")) == (None, Decimal("40005"))  # egy számlánál még nincs ütem
    assert valtozo_utem({"szamlak": {}}) == (None, None)
    assert valtozo_utem(_kelte_tarolt("2026-12-01", "2026-12-03"))[0] == 7  # alsó korlát
    assert valtozo_utem(_kelte_tarolt("2026-01-01", "2026-12-01"))[0] == 92  # felső korlát


def test_esedekes_ketheti_utem():
    from szamla_import import esedekes

    t = _kelte_tarolt("2026-12-01", "2026-12-15")
    e = esedekes(t, date(2026, 12, 20), None, Decimal("40005"), idokoz_nap=14)
    # a következő számla a legutóbbi + 14 nap, és a hónap mindkét számlája az e havi kiállítottak közt
    assert e["kovetkezo_datum"] == date(2026, 12, 29) and e["idokoz_nap"] == 14 and not e["elmaradt"]
    assert e["e_havi_kiallitott"] == 80010 and len(e["e_havi_szamlak"]) == 2 and e["e_havi_varhato"] == 40005
    # tankolás nélküli hetek: nem „késik”, a következő ütem napja jön
    e2 = esedekes(t, date(2027, 2, 10), None, Decimal("40005"), idokoz_nap=14)
    assert e2["kovetkezo_datum"] == date(2027, 2, 23) and not e2["elmaradt"]
    # havi ütemnél (régi viselkedés) változatlan
    assert esedekes(t, date(2026, 12, 20), 1, Decimal("40005"))["kovetkezo_datum"] == date(2027, 1, 15)


def test_utem_nev_napokban():
    from custom_components.hu_rezsi import sensor

    assert [sensor._utem_nap_nev(n) for n in (7, 14, 30, 21, None)] == ["hetente", "kéthetente", "havonta", "kb. 21 naponta", None]


def test_fejlec_kovetkezo_idoszak_napos_utemmel():
    from custom_components.hu_rezsi import fejlec

    f = {"fix_dij": True, "kozmu": "uzemanyag", "esedekes": {"kovetkezo_datum": "2026-12-29", "kovetkezo_osszeg": 40005},
         "utem": {"szamlazas_nap": 14}}
    sz = {"S1": {"kelte": "2026-12-15", "osszeg": "40005", "idoszak": ["2026-12-01", "2026-12-14"], "tipus": "egyeb"}}
    k = fejlec.kovetkezo_szamla(f, sz, date(2026, 12, 20))
    # a következő időszak két hét (nem egy hónap), és becslés (nem „pontos” fix díj)
    assert (k["tol"], k["ig"], k["fizetendo"], k["cimke"]) == ("2026-12-15", "2026-12-28", 40005, "becsult")
    f["utem"] = {"szamlazas_honap": 1}
    assert fejlec.kovetkezo_szamla(f, sz, date(2026, 12, 20))["ig"] == "2027-01-14"  # havi fix díjnál változatlan


def test_utem_szoveg_egy_szamlanal_nem_ismert():
    """2.9.2 (#9): egy számlánál nem „havonta” – még nem ismert."""
    from custom_components.hu_rezsi import sensor

    assert sensor._utem_szoveg({"szamlazas_honap": None, "utem_ismeretlen": True}) == "még nem ismert"
    assert sensor._utem_szoveg({"szamlazas_honap": None, "szamlazas_nap": 14}) == "kéthetente"
    assert sensor._utem_szoveg({"szamlazas_honap": 1}) == "havonta"  # a többi fióktípusnál változatlan
