"""2.15.2: felismert számla, amely egyik kötött fiókhoz sem illik – a háztartás még nem kötött fiókja.

Eddig az óránkénti átnézés az ilyen levelet „nem számlának” vette és véglegesen „látottnak” jelölte: pl. a Díjnetről
e-mailre váltó szolgáltató első számlája nyom nélkül kimaradt. Mostantól egyértelmű esetben a fiók bekötést kap (mint a
felderítésnél), a levél nem „látott”, a felzárkózó átnézés begyűjti; kétesnél „nem besorolható”. Minden adat kitalált."""

import asyncio

import tests.conftest  # noqa: F401
from tests.test_email_felderites import (MA, OSSZES, TERKEP, _auto, _otthon, _pf, _postafiok, _sub,
                                         hamis_beolvaso)  # noqa: F401 – fixture

from custom_components.hu_rezsi import email_szamlak as es


def _kotott(tmp_path):
    a1 = _auto("A1", "villany", "mvm_demasz", {"11111111"}, "villany/a1", mappa=tmp_path / "A1")
    h = _auto("H", "villany", "mvm_demasz", {"22222222"}, "villany/h", mappa=tmp_path / "H")
    return [a1, h]


def _gaz_kulcs(imap) -> str:
    return es.level_kulcs(es.email.message_from_bytes(imap.mappak[OSSZES][b"2"], policy=es.email.policy.default))


def test_egyertelmu_kotetlen_fiok_bekotest_ker_es_a_level_nem_latott(tmp_path, hamis_beolvaso):
    imap = _postafiok()
    gaz = _auto("GAZ", "gaz", "mvm_next", mappa=None)
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=_kotott(tmp_path), felado_terkep=TERKEP, kotetlen=[gaz])
    assert er.kotendo == {"GAZ": {"nev": "GAZ", "forrasok": ["mvm_gaz"], "szamlak": 1}}
    assert {m["fajl"] for m in er.mentett} == {"Villany_9000000001.pdf", "Villany_9000000002.pdf"}  # a gáz nem mentődik
    assert _gaz_kulcs(imap) not in er.latott  # a bekötés után újra sorra kerül
    assert er.nem_besorolhato == []


def test_kotetlen_nelkul_a_regi_viselkedes(tmp_path, hamis_beolvaso):
    imap = _postafiok()
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=_kotott(tmp_path), felado_terkep=TERKEP)
    assert er.kotendo == {} and _gaz_kulcs(imap) in er.latott


def test_tobb_illo_kotetlen_fiok_nem_besorolhato_es_nem_latott(tmp_path, hamis_beolvaso):
    imap = _postafiok()
    g1, g2 = _auto("G1", "gaz", "mvm_next"), _auto("G2", "gaz", "mvm_next")
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=_kotott(tmp_path), felado_terkep=TERKEP, kotetlen=[g1, g2])
    assert er.kotendo == {}
    assert [x["fiokok"] for x in er.nem_besorolhato] == [["G1", "G2"]]
    assert _gaz_kulcs(imap) not in er.latott


def test_mellozott_csoport_nem_kot_be(tmp_path, hamis_beolvaso):
    imap = _postafiok()
    gaz = _auto("GAZ", "gaz", "mvm_next")
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=_kotott(tmp_path), felado_terkep=TERKEP, kotetlen=[gaz],
                  mellozott={"mvm_gaz|G-33333"})
    assert er.kotendo == {} and _gaz_kulcs(imap) in er.latott


def test_ha_oldal_bekoti_a_fiokot_es_felzarkozast_ker(tmp_path, monkeypatch, hamis_beolvaso):
    kotott = {"email_postafiokok": ["PF1"], "email_auto": True}
    o = _otthon(tmp_path, monkeypatch, fiokok=[
        _sub("A1", "fiok", "Villany A1", {"kozmu": "villany", "szolgaltato": "mvm_demasz", "dijszabas": "villany/a1",
                                          "gyari_szam": "11111111", **kotott}),
        _sub("H", "fiok", "H tarifa", {"kozmu": "villany", "szolgaltato": "mvm_demasz", "dijszabas": "villany/h",
                                       "gyari_szam": "22222222", **kotott}),
        _sub("GAZ", "fiok", "Gáz", {"kozmu": "gaz", "szolgaltato": "mvm_next"}),  # eddig a Díjnetről jött
        _sub("MAS", "fiok", "Másik gáz", {"kozmu": "gaz", "szolgaltato": "mvm_next", "email_postafiokok": ["PF2"], "email_auto": True}),
    ])
    monkeypatch.setattr(es, "kapcsolodik", lambda pf, gyar=None: _postafiok())

    async def postafiok(hass, entry, sid, sub):
        return _pf()

    monkeypatch.setattr("custom_components.hu_rezsi.email_ha.aktualis_postafiok", postafiok)
    asyncio.run(o.figyelo.atnez_mind())
    fr = dict(o.hass.config_entries.frissitett)
    assert set(fr) == {"GAZ"}  # a másik postafiókhoz kötött gázfiók kimarad
    assert fr["GAZ"]["email_auto"] is True and fr["GAZ"]["email_postafiokok"] == ["PF1"] and fr["GAZ"]["szamla_mappa"]
    assert o.koord.tarolo.adat["postafiokok"]["PF1"]["felzarkozas_kell"] is True
    assert any("Az MVM gázszámlái mostantól e-mailből jönnek a „Gáz” fiókhoz." in x for x in o.ertesitesek)
