"""2.4.16 (#6): két gázfiók ugyanabból a postafiókból – egy mérős és egy mérő nélküli (átalányos). A mérő nélküli
fiók nem gyűjti be a mérős fiók számláit; a mérési pont (felhasználási hely, „39N…”) is a fiók azonosítója."""
import asyncio
import types
from types import SimpleNamespace

import tests.conftest  # noqa: F401

from custom_components.hu_rezsi import email_szamlak as es
from custom_components.hu_rezsi import szamlak
from custom_components.hu_rezsi.koordinator import RezsiKoordinator
from custom_components.hu_rezsi.szamla_import import fiok_azonositok, mas_fioke

POD_A, POD_B = "39N000000000000A", "39N000000000000B"

RESZ_A = f"""MVM Next Energiakereskedelmi Zrt.
Földgáz 3. részszámla
Számla sorszáma: 900000000002
Számla kelte: 2026.11.23.
                  Mérő gyártási                             Elszámolási       Fogyasztás
                                               száma      időszak
(m3)
       M9999000000123
       4                                     2026.10.14.-2026.11.13.          103       1,0000       103,00      34,61     3 565
       Utolsó elszámolt mérőállás
Mérési pont azonosító: {POD_A}
Fizetendő összeg: 11 118 Ft
"""

# A mérőcsere előtti (régi mérős) elszámoló – a régi mérő a fióknál már nem szerepel.
ELSZ_A_REGI = f"""MVM Next Energiakereskedelmi Zrt.
Földgáz elszámoló számla
Számla sorszáma: 900000000001
Számla kelte: 2026.07.08.
     Mérő                  Elszámolási                Induló            Záró         LM       Fogyasztás      Korrekciós
   gyártási                  időszak                mérőállás        mérőállás                   (m3)           tényező
    száma
M8888000000-        2025.07.01.-2026.07.02.                 2 570            3 804     Leol            1234          1,0197
5678
Fogyasztás                                                                                            1 234
összesen:
Mérési pont azonosító: {POD_A}
Fizetendő összeg: 7 621 Ft
"""

ATALANY_B = f"""MVM Next Energiakereskedelmi Zrt.
Földgáz elszámoló számla
Számla sorszáma: 101300000009
Elszámolási időszak: 2026.08.01.-2026.10.31.
Fizetendő összeg: 5 635 Ft
Számla kelte: 2026.09.08.
Elszámolt mennyiség: 1 800 MJ (51,90 m3)
Árszabás: Mérő nélküli
Mérési pont azonosító: {POD_B}
Számla összesen: 4 437 1 198 5 635
"""

A_DATA = {"kozmu": "gaz", "szolgaltato": "mvm_next", "dijszabas": "gaz/alap", "gyari_szam": "M99990000001234"}
B_DATA = {"kozmu": "gaz", "szolgaltato": "mvm_next", "dijszabas": "gaz/mero_nelkuli"}


def _sz(t, nev="x.pdf"):
    return szamlak.mvm_gaz_szoveg(t, nev)


def test_beolvasas_merok_es_meresi_pont():
    a, regi, b = _sz(RESZ_A), _sz(ELSZ_A_REGI), _sz(ATALANY_B)
    assert a.merok == {"M99990000001234"} and a.meresi_pont == POD_A
    assert regi.merok == {"M88880000005678"} and regi.meresi_pont == POD_A
    assert b.merok == set() and b.meresi_pont == POD_B


def test_mero_nelkuli_fiok_nem_fogad_meros_szamlat():
    sajat = fiok_azonositok(B_DATA, {})
    masok = fiok_azonositok(A_DATA, {}) - sajat
    assert mas_fioke(_sz(RESZ_A), True, sajat, masok)
    assert mas_fioke(_sz(ELSZ_A_REGI), True, sajat, masok)  # a régi mérőt senki sem ismeri: a mérő akkor is kizárja
    assert not mas_fioke(_sz(ATALANY_B), True, sajat, masok)


def test_meros_fiok_a_masik_fiok_meresi_pontjat_nem_veszi_at():
    tarolt_b = {"szamlak": {"101300000009": {"ugyfel": {"meresi_pont": POD_B}}}}
    sajat = fiok_azonositok(A_DATA, {})
    masok = fiok_azonositok(B_DATA, tarolt_b) - sajat
    assert POD_B in masok
    assert mas_fioke(_sz(ATALANY_B), False, sajat, masok)
    assert not mas_fioke(_sz(RESZ_A), False, sajat, masok)
    # a sajátjával azonos azonosító mindig a fióké marad
    assert not mas_fioke(_sz(RESZ_A), False, sajat | {POD_A}, masok | {POD_A})


def test_arszabas_szerint_szetvalasztott_fiokoknal_nem_dont():
    """A1 és H ugyanazon a mérőn: az árszabás választja szét, nem a mérő."""
    sz = szamlak.Szamla(forras="mvm_aram", sorszam="1", kelte=None, osszeg=None, tipus="elszamolo", idoszak=None, fajl="x")
    sz.kapcsolt_merok = {"11111111"}
    sz.arszabas = "H"
    assert not mas_fioke(sz, False, set(), {"11111111"}, "H")
    assert mas_fioke(sz, False, set(), {"11111111"}, None)


def test_meresi_pont_mero_nelkul_is_tanulhato():
    terkep = {}
    szamlak.meresi_pontok_kapcsolasa([_sz(ATALANY_B), _sz(RESZ_A)], terkep)
    assert terkep == {POD_A: ["M99990000001234"], POD_B: []}


def _auto(sid, data, tarolt=None):
    return es.AutoFiok.adatbol(sid, sid, data, tarolt, __import__("pathlib").Path("/tmp"))


def test_email_tartalom_szerint():
    a, b = _auto("A", A_DATA), _auto("B", B_DATA)
    assert b.mero_nelkuli and not a.mero_nelkuli
    # mérős részszámla → A (mérő egyezik)
    j, ok = es.tartalom_valasztas(es.szamla_jel(_sz(RESZ_A)), [a, b])
    assert [f.sid for f in j] == ["A"] and ok == "mero"
    # régi mérős elszámoló: nem a mérő nélküli fiók „szabad” jelöltje, hanem kérdés az A-ról (mérőcsere?)
    j, ok = es.tartalom_valasztas(es.szamla_jel(_sz(ELSZ_A_REGI)), [a, b])
    assert [f.sid for f in j] == ["A"] and ok == "mas_mero"
    # átalány-számla → B
    j, ok = es.tartalom_valasztas(es.szamla_jel(_sz(ATALANY_B)), [a, b])
    assert [f.sid for f in j] == ["B"] and es.egyertelmu(j, ok)
    # ha a B már ismeri a mérési pontját, közvetlenül egyezik
    b2 = _auto("B", B_DATA, {"meresi_pontok": {POD_B: []}})
    j, ok = es.tartalom_valasztas(es.szamla_jel(_sz(ATALANY_B)), [a, b2])
    assert [f.sid for f in j] == ["B"] and ok == "mero"


def test_kerdes_mintaja_meresi_pontot_ir():
    p = es._pelda([es.szamla_jel(_sz(ATALANY_B))])
    assert p["mero"] is None and p["pont"] == POD_B
    p = es._pelda([es.szamla_jel(_sz(RESZ_A))])
    assert p["mero"] == "M99990000001234" and p["pont"] is None


def test_kezi_szuros_ut_egy_maradhat():
    a = es.FiokSzuro("A", "Gáz", None, ["mvmee.hu"], merok=["M77770000000000"], kozmu="gaz")
    b = es.FiokSzuro("B", "Gáz", None, ["mvmee.hu"], kozmu="gaz", mero_nelkuli=True)
    assert es.fiok_valasztas([a, b], "nincs benne mérő") == [b]  # régi viselkedés: a megkülönböztető nélküli
    assert es.fiok_valasztas([a], "nincs benne mérő") == []
    assert es.fiok_valasztas([a], "nincs benne mérő", egy_maradhat=True) == [a]


def _koord(tmp_path, tarolok, beolvas):
    subs = {"A": SimpleNamespace(subentry_id="A", title="Gáz", data={**A_DATA, "szamla_mappa": "Szamlak/Gaz"}),
            "B": SimpleNamespace(subentry_id="B", title="Gáz", data={**B_DATA, "szamla_mappa": "Szamlak/Gaz2"})}

    async def executor(fn, *args):
        return fn(*args)

    k = SimpleNamespace(fiokok=lambda: subs, tarolo=SimpleNamespace(fiok=lambda s: tarolok.setdefault(s, {})),
                        hass=SimpleNamespace(async_add_executor_job=executor), _beolvas=beolvas)
    for n in ("_mas_fioke_szuro", "_fiok_azonositok", "_fuggo_mas_fioke"):
        setattr(k, n, types.MethodType(getattr(RezsiKoordinator, n), k))
    return k, subs


def test_fuggo_szamlak_tisztitasa_egyszer(tmp_path):
    mappa = tmp_path / "Szamlak" / "Gaz2"
    mappa.mkdir(parents=True)
    szovegek = {"resz.pdf": RESZ_A, "regi.pdf": ELSZ_A_REGI, "atalany.pdf": ATALANY_B}
    for n in szovegek:
        (mappa / n).write_text("x")
    tarolok = {"A": {}, "B": {
        "fuggo": [{"fajl": n, "sorszam": _sz(t).sorszam} for n, t in szovegek.items()],
        "feldolgozott_fajlok": [],
        # a 2.4.16 előtt a mérős fiók számlája a térképbe is bekerült
        "meresi_pontok": {POD_A: ["M99990000001234"], POD_B: []},
    }}
    k, subs = _koord(tmp_path, tarolok, lambda f: _sz(szovegek[f.name], f.name))
    b = tarolok["B"]
    assert asyncio.run(k._fuggo_mas_fioke("B", subs["B"], b, mappa)) is True
    assert [e["fajl"] for e in b["fuggo"]] == ["atalany.pdf"]
    assert b["feldolgozott_fajlok"] == ["regi.pdf", "resz.pdf"]
    assert b["meresi_pontok"] == {POD_B: []}
    assert b["fuggo_szures"] == 1
    # másodszor már nem fut
    assert asyncio.run(k._fuggo_mas_fioke("B", subs["B"], b, mappa)) is False
