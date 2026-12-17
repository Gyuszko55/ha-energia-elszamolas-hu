"""2.6.0: árgörbe (A1, A2, D, keretátlépés) és legolcsóbb időablak; a szenzorok és a szolgáltatás. Futó HA nélkül,
kitalált árakkal."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from homeassistant.exceptions import ServiceValidationError

from custom_components.hu_rezsi import koordinator as K
from custom_components.hu_rezsi import sensor as S
from custom_components.hu_rezsi import szolgaltatasok as SZ
from custom_components.hu_rezsi.motor import argorbe as G

D = Decimal
T0 = datetime(2026, 12, 17, 21, 7)  # csütörtök (munkanap), téli idő: völgy 22–06


def test_negyed_kezdete():
    assert G.negyed_kezdete(T0) == datetime(2026, 12, 17, 21, 0)
    assert G.negyed_kezdete(datetime(2026, 12, 17, 21, 59, 59)) == datetime(2026, 12, 17, 21, 45)


def test_a1_keret_alatt_majd_felett():
    p = G.gorbe(T0, datetime(2026, 12, 19), kedvezmenyes=D("36.2"), piaci=D("70.1"), keretes=True,
                keretatlepes=date(2026, 12, 18))
    assert p[0].tol == datetime(2026, 12, 17, 21, 0) and p[0].ar == D("36.2") and p[0].forras == "kedvezmenyes"
    hol = next(x for x in p if x.tol == datetime(2026, 12, 18))
    assert hol.ar == D("70.1") and hol.forras == "piaci"
    assert len(p) == (27 * 4)  # 21:00-tól két nappal később éjfélig: 3 + 24 óra
    assert G.gorbe(T0, datetime(2026, 12, 18), kedvezmenyes=D(1), piaci=D(2), keretes=True, keret_felett=True)[0].ar == D(2)
    fix = G.gorbe(T0, datetime(2026, 12, 18), kedvezmenyes=D("23.4"), piaci=D("23.4"), keretes=False)
    assert {x.forras for x in fix} == {"fix"} and {x.ar for x in fix} == {D("23.4")}


def test_a2_zonak():
    p = G.gorbe(T0, datetime(2026, 12, 18, 8), kedvezmenyes=D(41), piaci=D(70), keretes=True, zonak=(D(41), D(31)))
    ar = {x.tol: (x.ar, x.forras) for x in p}
    assert ar[datetime(2026, 12, 17, 21, 45)] == (D(41), "csucs")
    assert ar[datetime(2026, 12, 17, 22, 0)] == (D(31), "volgy")
    assert ar[datetime(2026, 12, 18, 5, 45)] == (D(31), "volgy")
    assert ar[datetime(2026, 12, 18, 6, 0)] == (D(41), "csucs")


def test_d_rugalmas_ar_es_tartalek():
    arak = {"2026-12-17T21:00": 20.0, "2026-12-17T21:15": 5.0}
    rug = lambda k: (arak.get(k), "hupx" if k in arak else None)  # noqa: E731
    p = G.gorbe(T0, datetime(2026, 12, 17, 21, 45), kedvezmenyes=D("36"), piaci=D("70.1"), keretes=True,
                keret_felett=True, rugalmas=rug, rugalmas_potlek=D("23.4"), szorzo=D("1.27"))
    assert [(x.ar, x.forras) for x in p] == [(D("43.4") * D("1.27"), "hupx"), (D("28.4") * D("1.27"), "hupx"),
                                              (D("70.1"), "tartalek")]
    # a kereten belül a rugalmas ár nem számít
    assert G.gorbe(T0, datetime(2026, 12, 17, 21, 15), kedvezmenyes=D(36), piaci=D(70), keretes=True, rugalmas=rug)[0].ar == D(36)


def _pontok(arak, kezd=datetime(2026, 12, 17, 21, 0)):
    return [G.Pont(kezd + i * G.NEGYED, None if a is None else D(str(a)), "x") for i, a in enumerate(arak)]


def test_legolcsobb_osszefuggo():
    p = _pontok([50, 40, 10, 12, 30, 5, 60, 60])
    w = G.legolcsobb(p, timedelta(minutes=30))
    assert w.kezdes == datetime(2026, 12, 17, 21, 30) and w.vege == datetime(2026, 12, 17, 22, 0)
    assert w.atlag_ar == D(11) and w.most_atlag_ar == D(45) and w.megtakaritas == D(34)
    # határidő: legkésőbb 22:00-ra végezzen → 21:30–22:00 is még belefér; 21:45-re már nem
    assert G.legolcsobb(p, timedelta(minutes=30), hatarido=datetime(2026, 12, 17, 21, 45)).kezdes == datetime(2026, 12, 17, 21, 15)
    # tol: a már elkezdett negyedórától
    assert G.legolcsobb(p, timedelta(minutes=15), tol=datetime(2026, 12, 17, 22, 5)).kezdes == datetime(2026, 12, 17, 22, 15)
    # felfelé kerekít negyedórára; túl hosszú → None
    assert G.legolcsobb(p, timedelta(minutes=20)).vege - G.legolcsobb(p, timedelta(minutes=20)).kezdes == timedelta(minutes=30)
    assert G.legolcsobb(p, timedelta(hours=3)) is None


def test_legolcsobb_egyenlo_ar_es_lyuk():
    w = G.legolcsobb(_pontok([20, 20, 20, 20]), timedelta(minutes=30))
    assert w.kezdes == datetime(2026, 12, 17, 21, 0) and w.megtakaritas == 0  # egyenlőnél a legkorábbi
    lyukas = _pontok([1, None, 1, 1, 50])
    w = G.legolcsobb(lyukas, timedelta(minutes=30))
    assert w.kezdes == datetime(2026, 12, 17, 21, 30)  # az ismeretlen árú negyedórát nem hidalja át


def test_legolcsobb_darabolhato():
    p = _pontok([50, 10, 40, 11, 12, 60])
    w = G.legolcsobb(p, timedelta(minutes=45), darabolhato=True)
    assert w.szakaszok == [(datetime(2026, 12, 17, 21, 15), datetime(2026, 12, 17, 21, 30)),
                           (datetime(2026, 12, 17, 21, 45), datetime(2026, 12, 17, 22, 15))]
    assert w.atlag_ar == D(11) and w.kezdes == datetime(2026, 12, 17, 21, 15) and w.vege == datetime(2026, 12, 17, 22, 15)


# --- koordinátor: a tarifából vett zónaárak és rugalmas ár ---------------------------------------------------------

def _koord(monkeypatch, szabalyok, dijak, d_arak=None):
    k = object.__new__(K.RezsiKoordinator)
    k.tar = SimpleNamespace(felold=lambda *a: SimpleNamespace(szabalyok=szabalyok, dijak=dijak))
    k.hass = SimpleNamespace(data={"hu_rezsi": {"d_arak": d_arak}} if d_arak else {})
    monkeypatch.setattr(K, "_hozzarendeles", lambda fiok, nap: "villany/x")
    return k


FIOK = SimpleNamespace(szolgaltato="x", feluliras=None)
VILLANY = SimpleNamespace(data={"kozmu": "villany"})
NY = SimpleNamespace(varhato_keretatlepes=None)
ARR = {"ar": D("41"), "kedvezmenyes": D("41"), "piaci": D("70"), "keretes": True, "szorzo": None}


def test_koord_a2_zonaar_a_tarifabol(monkeypatch):
    k = _koord(monkeypatch, {"zonak": [{"nev": "csucs", "ar": "energia_csucs"}, {"nev": "volgy", "ar": "energia_volgy"}]},
               {"afa": 27, "rendszerhasznalati": D("23.4"), "energia_csucs": D("8.95"), "energia_volgy": D("1.05")})
    p = k._argorbe(FIOK, VILLANY, NY, T0, ARR)
    assert p[0].ar == (D("8.95") + D("23.4")) * D("1.27") and p[4].ar == (D("1.05") + D("23.4")) * D("1.27")
    assert p[-1].tol == datetime(2026, 12, 18, 23, 45)
    assert k._argorbe(FIOK, SimpleNamespace(data={"kozmu": "gaz"}), NY, T0, ARR) is None
    assert k._argorbe(FIOK, VILLANY, NY, T0, None) is None


def test_koord_d_rugalmas(monkeypatch):
    da = SimpleNamespace(negyed_ar=lambda kulcs: (10.0, "mvm"))
    k = _koord(monkeypatch, {"rugalmas": True}, {"afa": 27, "rendszerhasznalati": D("23.4")}, d_arak=da)
    arr = {"ar": D("70"), "kedvezmenyes": D("36"), "piaci": D("70"), "keretes": True, "szorzo": None}
    p = k._argorbe(FIOK, VILLANY, NY, T0, arr)  # a keret már elfogyott (az ár = piaci)
    assert p[0].forras == "mvm" and p[0].ar == D("33.4") * D("1.27")


# --- szenzorok és szolgáltatás -------------------------------------------------------------------------------------

def _allapot(arak):
    a = K.FiokAllapot(egyseg="kWh")
    a.argorbe = _pontok(arak)
    return a


@pytest.fixture
def most(monkeypatch):
    monkeypatch.setattr(S, "most_helyi", lambda: datetime(2026, 12, 17, 21, 10))
    monkeypatch.setattr(S, "helyi_tz", lambda t: t)


def test_argorbe_szenzor(most):
    a = _allapot([50, 40, 10, 12])
    assert S.argorbe_most(a) == 50.0
    attr = S.argorbe_attr(a)
    assert attr["min_24h"] == 10.0 and attr["max_24h"] == 50.0 and attr["atlag_24h"] == 28.0
    assert len(attr["pontok"]) == 4 and attr["pontok"][2] == {"t": "2026-12-17T21:30:00", "ar": 10.0, "forras": "x"}
    assert attr["ig"] == "2026-12-17T22:00:00"
    assert S.ArgorbeSzenzor._unrecorded_attributes >= {"pontok"}


def test_ablak_szenzor(most):
    a = _allapot([50, 40, 10, 12, 30, 5, 60, 60] + [60] * 4)
    leiras = next(x for x in S.FIOK_LEIRASOK if x.key == "legolcsobb_ablak_1h")
    assert leiras.ertek(a) == datetime(2026, 12, 17, 21, 30)
    assert leiras.attr(a) == {"vege": "2026-12-17T22:30:00", "atlag_ar": 14.25, "most_atlag_ar": 28.0,
                              "megtakaritas_ft_kwh": 13.75, "most_a_legolcsobb": False}
    assert not next(x for x in S.FIOK_LEIRASOK if x.key == "legolcsobb_ablak_4h").elerheto(a)


def test_szolgaltatas(monkeypatch, most):
    import asyncio

    futtat = asyncio.run
    a = _allapot([50, 40, 10, 12, 30, 5, 60, 60])
    monkeypatch.setattr(SZ, "_celpont", lambda hass, did: (SimpleNamespace(data={"v": a}), "v"))
    hivas = lambda **d: SimpleNamespace(data={"device_id": "x", **d})  # noqa: E731
    v = futtat(SZ.legolcsobb_ablak(None, hivas(hossz=0.5, kwh=10)))
    assert v["kezdes"] == "2026-12-17T21:30:00" and v["atlag_ar"] == 11.0 and v["koltseg_ft"] == 110
    assert v["most_atlag_ar"] == 45.0 and v["megtakaritas_ft"] == 340 and v["gorbe_ig"] == "2026-12-17T23:00:00"
    v = futtat(SZ.legolcsobb_ablak(None, hivas(hossz=0.5, darabolhato=True)))
    assert v["szakaszok"] == [["2026-12-17T21:30:00", "2026-12-17T21:45:00"], ["2026-12-17T22:15:00", "2026-12-17T22:30:00"]]
    with pytest.raises(ServiceValidationError):
        futtat(SZ.legolcsobb_ablak(None, hivas(hossz=5)))
    with pytest.raises(ServiceValidationError):
        futtat(SZ.legolcsobb_ablak(None, hivas(hossz=1, hatarido=datetime(2026, 12, 17, 20, 0))))


# --- Most olcsó ----------------------------------------------------------------------------------------------------

def test_most_olcso(most):
    # 8 negyedóra: alsó negyed = a 2 legolcsóbb (10, 12) → küszöb 12
    a = _allapot([10, 40, 12, 50, 30, 60, 60, 60])
    x = S.olcso_allapot(a)
    assert x == {"olcso": True, "kuszob": 12.0, "most_ar": 10.0, "kovetkezo_valtas": "2026-12-17T21:15:00"}
    b = _allapot([40, 10, 12, 50, 30, 60, 60, 60])
    assert S.olcso_allapot(b)["olcso"] is False and S.olcso_allapot(b)["kovetkezo_valtas"] == "2026-12-17T21:15:00"


def test_most_olcso_lapos_es_ures(most):
    assert S.olcso_allapot(_allapot([36, 36, 36, 36]))["olcso"] is False
    assert S.olcso_allapot(_allapot([36, 36, 36, 36]))["kovetkezo_valtas"] is None
    assert S.olcso_allapot(_allapot([])) is None
    assert S.olcso_allapot(_allapot([None, 10, 20])) is None


def test_most_olcso_a2_volgyben(most):
    p = G.gorbe(datetime(2026, 12, 17, 21, 10), datetime(2026, 12, 18, 21, 10), kedvezmenyes=D(41), piaci=D(70),
                keretes=True, zonak=(D(41), D(31)))
    a = K.FiokAllapot(egyseg="kWh")
    a.argorbe = p
    x = S.olcso_allapot(a)  # 21:00 csúcs, 22:00-tól völgy
    assert x["olcso"] is False and x["kuszob"] == 31.0 and x["kovetkezo_valtas"] == "2026-12-17T22:00:00"
