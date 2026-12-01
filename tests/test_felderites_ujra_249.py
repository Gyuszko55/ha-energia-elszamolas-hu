"""2.4.9: a régebbi felismerővel készült felderítés (fiók nélküli ajánlat / nyitott kérdés) frissítés után újrafut (#4)."""
import asyncio

import tests.conftest  # noqa: F401
from tests.test_email_felderites import _otthon, _postafiok, hamis_beolvaso  # noqa: F401 – fixture

from custom_components.hu_rezsi import email_szamlak as es


def _h(o, ajanlatok=(), kerdesek=()):
    o.koord.tarolo.adat["email_felderites"] = {"ajanlatok": list(ajanlatok), "kerdesek": list(kerdesek), "mellozott": [], "uzenetek": []}


def test_regi_felderites_ajanlattal_ujrafut(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch)
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-11-29T08:00:00", "talalt": 3, "ajanlatok": 1}
    _h(o, ajanlatok=[{"id": "dakov|-", "pf": "PF1", "forras": "dakov"}])
    assert o.figyelo._elavult_felderites("PF1")


def test_regi_felderites_ajanlat_nelkul_nem_fut_ujra(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch)
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-11-29T08:00:00", "talalt": 3}
    _h(o, ajanlatok=[{"id": "dakov|-", "pf": "MASIK"}])
    assert not o.figyelo._elavult_felderites("PF1")


def test_friss_vagy_hibas_felderites_nem_fut_ujra(tmp_path, monkeypatch):
    o = _otthon(tmp_path, monkeypatch)
    _h(o, kerdesek=[{"id": "x", "pf": "PF1"}])
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-12-01T08:00:00", "felismero": es.FELISMERO_VERZIO}
    assert not o.figyelo._elavult_felderites("PF1")
    o.figyelo.allapot("PF1")["felderites"] = {"ido": "2026-12-01T08:00:00", "hiba": "Hibás jelszó"}
    assert not o.figyelo._elavult_felderites("PF1")


def test_felderites_elmenti_a_felismero_verziot(tmp_path, monkeypatch, hamis_beolvaso):
    o = _otthon(tmp_path, monkeypatch)
    monkeypatch.setattr(es, "kapcsolodik", lambda pf, gyar=None: _postafiok())
    asyncio.run(o.figyelo.felderit("PF1"))
    assert o.figyelo.allapot("PF1")["felderites"]["felismero"] == es.FELISMERO_VERZIO
