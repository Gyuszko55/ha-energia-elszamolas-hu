"""2.17.3: a HUPX-ár / MNB-árfolyam sikertelen lekérése – valódi ok a naplóban, ritka figyelmeztetés, újrapróbálás."""
import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi

import custom_components.hu_rezsi as R
from custom_components.hu_rezsi import d_arak as D

MOST = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
JO = json.dumps({"unix_seconds": [1798801200], "price": [100.0]})
MNB = "<x/>"


class _Valasz:
    def __init__(self, status, szoveg):
        self.status, self._sz = status, szoveg

    async def __aenter__(self):
        if isinstance(self._sz, Exception):
            raise self._sz
        return self

    async def __aexit__(self, *_):
        return False

    async def json(self, content_type=None):
        return json.loads(self._sz)

    async def text(self):
        return self._sz


@pytest.fixture
def ora(monkeypatch):
    o = SimpleNamespace(most=MOST, hupx=(200, JO), mnb=(200, MNB))
    monkeypatch.setattr(D.dt_util, "utcnow", lambda: o.most)
    monkeypatch.setattr(D.dt_util, "now", lambda *_: o.most)
    monkeypatch.setattr(D, "mnb_arfolyamok", lambda _: {"2026-12-31": 400.0})
    monkeypatch.setattr(D, "async_get_clientsession",
                        lambda _: SimpleNamespace(get=lambda *a, **k: _Valasz(*o.hupx), post=lambda *a, **k: _Valasz(*o.mnb)))
    return o


def _arak(siker=None):
    d = D.DArak.__new__(D.DArak)
    d.hass, d.adat = None, {"orak": {}, **({"hupx_ellenorizve": siker.isoformat()} if siker else {})}
    d.hupx_hibas, d._hiba_ota, d._figyelmeztetve = False, None, False

    async def ment(_):
        return None

    d._store = SimpleNamespace(async_save=ment)
    return d


@pytest.mark.parametrize("hupx,mnb,resz", [
    ((504, "<html>"), (200, MNB), ("HUPX", "504")),
    ((429, "<html>"), (200, MNB), ("HUPX", "túl sok kérés")),
    ((200, TimeoutError()), (200, MNB), ("HUPX", "nem válaszolt időben")),
    ((200, "<html>"), (200, MNB), ("HUPX", "nem tartalmaz árakat")),
    ((200, "{}"), (200, MNB), ("HUPX", "nem tartalmaz árakat")),
    ((200, JO), (200, TimeoutError()), ("MNB", "nem válaszolt időben")),
])
def test_valodi_ok_info_szinten(ora, caplog, hupx, mnb, resz):
    caplog.set_level(logging.INFO)
    ora.hupx, ora.mnb = hupx, mnb
    siker = MOST - timedelta(hours=4)
    d = _arak(siker)
    assert asyncio.run(d.hupx_frissit()) is False and d.hupx_hibas
    assert d.adat["hupx_ellenorizve"] == siker.isoformat(), "a sikertelen lekérés nem számít ellenőrzésnek"
    assert [r.levelno for r in caplog.records] == [logging.INFO] and all(x in caplog.text for x in resz)


def test_figyelmeztetes_egy_nap_utan_egyszer_es_a_helyreallas(ora, caplog):
    caplog.set_level(logging.WARNING)
    d = _arak()  # még sosem sikerült: az első hibától számít
    ora.hupx = (504, "")
    for h in (0, 23, 24, 30):
        ora.most = MOST + timedelta(hours=h)
        asyncio.run(d.hupx_frissit())
        assert len(caplog.records) == (0 if h < 24 else 1), h
    ora.hupx = (200, JO)
    assert asyncio.run(d.hupx_frissit()) and not d.hupx_hibas and d.adat["szamitott"]
    assert len(caplog.records) == 2 and "újra sikerült" in caplog.records[-1].message


def _indit(monkeypatch, hibak):
    """Az async_setup ütemezése csonkolt HA-val; hibak: az egymás utáni lekérések sikertelenek-e."""
    hivas = SimpleNamespace(kesobb=[], tick=None, indul=None, lemondva=0, db=0)

    class _D:
        hupx_hibas = False

        def __init__(self, _):
            pass

        async def betolt(self):
            pass

        async def frissit(self):
            return False

        async def hupx_frissit(self):
            self.hupx_hibas = hibak[hivas.db]
            hivas.db += 1
            return False

    def kesobb(_h, mp, f):
        hivas.kesobb.append((mp, f))

        def le():
            hivas.lemondva += 1
        return le

    async def semmi(*_a, **_k):
        return None

    import custom_components.hu_rezsi.arfolyam as AR
    from custom_components.hu_rezsi import sablon
    monkeypatch.setattr(R, "DArak", _D)
    monkeypatch.setattr(R, "async_call_later", kesobb)
    monkeypatch.setattr(R, "async_track_time_interval", lambda _h, f, _i: setattr(hivas, "tick", f))
    monkeypatch.setattr(R, "async_at_started", lambda _h, f: setattr(hivas, "indul", f))
    monkeypatch.setattr(R, "regisztral", lambda _h: None)
    monkeypatch.setattr(R.panel_beallitas, "betolt", semmi)
    monkeypatch.setattr(R.hatarido_ertesites, "indit", semmi)
    monkeypatch.setattr(R.mentes_ha, "utemezo_indit", lambda _h: None)
    monkeypatch.setattr(sablon, "osszes_betolt", lambda _d: [])
    monkeypatch.setattr(AR, "Arfolyamok", lambda _h: SimpleNamespace(betolt=semmi))

    async def job(f, *a):
        return f(*a)

    h = SimpleNamespace(data={}, config=SimpleNamespace(config_dir="."), async_add_executor_job=job,
                        config_entries=SimpleNamespace(async_entries=lambda _d: []))
    assert asyncio.run(R.async_setup(h, {}))
    return hivas


def test_ujraprobalas_egyre_ritkabban_majd_a_rendes_utem(monkeypatch):
    h = _indit(monkeypatch, [True] * 5)
    asyncio.run(h.tick(None))
    for i in range(3):
        asyncio.run(h.kesobb[i][1](None))
    assert [mp for mp, _ in h.kesobb] == [300, 900, 2700] and h.db == 4
    asyncio.run(h.tick(None))  # a következő 3 óránkénti ellenőrzés új sorozatot kezd
    assert h.kesobb[-1][0] == 300 and h.lemondva == 0


def test_siker_utan_nincs_ujraprobalas_es_egyszerre_csak_egy_fugg(monkeypatch):
    h = _indit(monkeypatch, [True, True, False])
    asyncio.run(h.tick(None))
    asyncio.run(h.tick(None))
    assert h.lemondva == 1 and len(h.kesobb) == 2, "az új ellenőrzés lemondja a függőt"
    asyncio.run(h.kesobb[1][1](None))
    assert len(h.kesobb) == 2 and h.lemondva == 1


def test_a_3_oras_ellenorzes_siker_utan_sem_marad_ki(ora):
    d = _arak(MOST - timedelta(hours=3) + timedelta(seconds=5))  # az előző lekérés pár másodperccel az ütem után végzett
    asyncio.run(d.hupx_frissit())
    assert d.adat["hupx_ellenorizve"] == MOST.isoformat()
    ora.most = MOST + timedelta(hours=1)  # egy órán belül (pl. újraindítás) nem kéri le újra
    asyncio.run(d.hupx_frissit())
    assert d.adat["hupx_ellenorizve"] == MOST.isoformat()
