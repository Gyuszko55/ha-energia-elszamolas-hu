"""2.13.3: melléklet nélküli számlaértesítő – a „Számlaszám” mint bankszámlaszám nem lehet a számla sorszáma.

Biztosítói értesítő (kitalált adatokkal): „Számla sorszáma”, „Fizetendő összeg”, „Fizetési határidő”, alul az átutalási
adatoknál „Számlaszám: 11111111-22222222-33333333” – ez a kedvezményezett bankszámlája, nem a számla sorszáma.
"""

from custom_components.hu_rezsi import email_szamlak as es

BIZTOSITO = """Tisztelt Ügyfelünk!
A 90000000000000001 kötvényszámú biztosítási szerződéséhez kapcsolódóan új elektronikus számlája érkezett.
A számla főbb adatai:
Számla sorszáma: 202600000123
Fizetési határidő: 2027.01.01
Fizetendő összeg: 18 400 Ft
Ha átutalással szeretne fizetni, kérjük, az alábbi adatokkal adja meg bankjánál átutalási megbízását.
Kedvezményezett neve: Példa Biztosító Zrt.
Számlaszám: 11111111-22222222-33333333
Közlemény: 202600000123"""


def test_biztositoi_ertesito_sorszama_nem_a_bankszamla():
    adat = es.ertesito_szamla(BIZTOSITO, "2026-12-11")
    assert adat is not None
    assert adat["sorszam"] == "202600000123"
    assert adat["osszeg"] == 18400
    assert adat["hatarido"] == "2027-01-01"
    assert adat["kelte"] == "2026-12-11"  # kelte nincs a levélben: a levél napja


def test_csak_bankszamlaszam_nem_sorszam():
    t = "Számlaszám: 11111111-22222222-33333333\nFizetési határidő: 2027.01.01\nÖsszeg: 5 000 Ft"
    assert es.ertesito_szamla(t, "2026-12-11") is None


def test_hosszabb_bankszamla_tag_sem_vagodik_le():
    # 9+ jegyű első tagnál sem szabad visszalépve 8 jegyet sorszámnak venni
    t = "Számlaszám: 123456789 - 22222222\nFizetési határidő: 2027.01.01\nÖsszeg: 5 000 Ft"
    assert es.ertesito_szamla(t, "2026-12-11") is None


def test_vizmuvek_szamlaszam_tovabbra_is_mukodik():
    t = "Számlaszám : 01234567891234\nFizetési határidő : 2026.12.20\nÖsszeg : 10 000 Ft"
    adat = es.ertesito_szamla(t, "2026-12-05")
    assert adat is not None and adat["sorszam"] == "01234567891234" and adat["osszeg"] == 10000
