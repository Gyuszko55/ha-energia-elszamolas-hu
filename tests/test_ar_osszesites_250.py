"""2.5.0: az Aktuális egységár kedvezményes / keret feletti ára és a keret a mért egységben (más integráció, pl. egy
fűtésvezérlő előre lássa a drágulást), valamint a `hu_rezsi.osszesites` szolgáltatás válasza. Futó HA nélkül,
kitalált adatokkal."""
from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import ServiceValidationError

from custom_components.hu_rezsi import koordinator as K
from custom_components.hu_rezsi import osszesites as O
from custom_components.hu_rezsi import sensor as S
from custom_components.hu_rezsi.motor.tipusok import SzeletEredmeny

D = Decimal


def _szelet(keret, mennyiseg, elszamolt=None, egyseg="MJ", kedv="3", piaci="22", csatorna="vetelezes"):
    return SzeletEredmeny(tol=date(2026, 12, 1), ig=date(2027, 1, 1), napok=D(31), dijszabas_verzio="v", idenyszak=None,
                          mennyiseg=D(mennyiseg), kedvezmenyes=D(0), piaci=D(0), keret=None if keret is None else D(keret),
                          energia_ft=D(0), alapdij_ft=D(0), egysegar_kedvezmenyes=D(kedv), egysegar_piaci=D(piaci),
                          becsult=False, csatorna=csatorna, elszamolt=None if elszamolt is None else D(elszamolt),
                          egyseg=egyseg)


def _koord(monkeypatch, atvaltas=True):
    k = object.__new__(K.RezsiKoordinator)
    szab = {"atvaltas": {"korrekcios_tenyezo_alap": 1}} if atvaltas else {}
    k.tar = SimpleNamespace(felold=lambda *a: SimpleNamespace(szabalyok=szab, dijak={}))
    monkeypatch.setattr(K, "_hozzarendeles", lambda fiok, nap: "gaz/x")
    monkeypatch.setattr(K, "futoertek", lambda nap, atv, fiok: (D("34"), "x"))
    return k


FIOK = SimpleNamespace(szolgaltato="x", feluliras=None, csatornak=[SimpleNamespace(csatornadij_aktiv=False)])
MOST = datetime(2026, 12, 17, 12)


def _ny(*szeletek, hatra=None, atlepes=None):
    return SimpleNamespace(eddig=SimpleNamespace(szeletek=list(szeletek)), hatralevo_keret=None if hatra is None else D(hatra),
                           varhato_keretatlepes=atlepes)


def test_gaz_keret_alatt_mert_egysegben(monkeypatch):
    k = _koord(monkeypatch)
    r = k._ar_reszletek(FIOK, _ny(_szelet(1000, 10, elszamolt=340)), MOST)
    assert r == {"ar": D(102), "kedvezmenyes": D(102), "piaci": D(748), "keretes": True, "szorzo": D(34)}
    assert k._aktualis_ar(FIOK, _ny(_szelet(1000, 10, elszamolt=340)), MOST) == D(102)  # a régi belépési pont is


def test_gaz_keret_felett_piaci(monkeypatch):
    k = _koord(monkeypatch)
    r = k._ar_reszletek(FIOK, _ny(_szelet(1000, 40, elszamolt=1360)), MOST)
    assert r["ar"] == D(748) and r["kedvezmenyes"] == D(102)


def test_keret_nelkul_es_atvaltas_nelkul(monkeypatch):
    k = _koord(monkeypatch, atvaltas=False)
    r = k._ar_reszletek(FIOK, _ny(_szelet(None, 10, egyseg="m³", kedv="800", piaci="800")), MOST)
    assert r == {"ar": D(800), "kedvezmenyes": D(800), "piaci": D(800), "keretes": False, "szorzo": None}


def test_nincs_mai_szelet(monkeypatch):
    k = _koord(monkeypatch)
    assert k._ar_reszletek(FIOK, _ny(), MOST) is None


def _allapot(r, hatra="52604", atlepes=date(2027, 2, 10), egyseg="m³"):
    sz = _szelet(1000, 10)
    return K.FiokAllapot(egyseg=egyseg, nyitott=_ny(sz, hatra=hatra, atlepes=atlepes), aktualis_ar=r and r["ar"],
                         ar_reszletek=r)


def test_ar_attributumok_gaz():
    a = _allapot({"ar": D("99.162"), "kedvezmenyes": D("99.162"), "piaci": D("747"), "keretes": True, "szorzo": D("34.2")})
    attr = S.ar_attr(a)
    assert attr == {"keretes": True, "kedvezmenyes_ar": 99.162, "piaci_ar": 747.0, "keret_felett": False,
                    "hatralevo_keret": 52604.0, "keret_egyseg": "MJ", "varhato_keretatlepes": "2027-02-10",
                    "hatralevo_keret_mert": 1538.1, "mert_egyseg": "m³", "atvaltas": 34.2}


def test_ar_attributumok_keret_felett_es_keret_nelkul():
    a = _allapot({"ar": D("747"), "kedvezmenyes": D("99"), "piaci": D("747"), "keretes": True, "szorzo": None},
                 hatra="0", atlepes=None)
    attr = S.ar_attr(a)
    assert attr["keret_felett"] is True and "atvaltas" not in attr and "hatralevo_keret_mert" not in attr
    b = _allapot({"ar": D("800"), "kedvezmenyes": D("800"), "piaci": D("800"), "keretes": False, "szorzo": None})
    assert S.ar_attr(b) == {"keretes": False, "kedvezmenyes_ar": 800.0}
    assert S.ar_attr(K.FiokAllapot(egyseg="kWh")) == {}


def test_keret_szenzor_mert_egyseg():
    a = _allapot({"ar": D("99"), "kedvezmenyes": D("99"), "piaci": D("747"), "keretes": True, "szorzo": D("34")}, hatra="340")
    assert S.keret_mert(a) == {"hatralevo_keret_mert": 10.0, "mert_egyseg": "m³"}
    villany = _allapot({"ar": D("36"), "kedvezmenyes": D("36"), "piaci": D("70"), "keretes": True, "szorzo": None},
                       egyseg="kWh")
    assert S.keret_mert(villany) == {}


# --- osszesites -----------------------------------------------------------------------------------------------------

def _ido(ft, q):
    return SimpleNamespace(osszesen_ft=D(ft), mennyiseg=D(q))


def _fiok_allapot(eddig, varhato):
    a = _allapot({"ar": D("99.162"), "kedvezmenyes": D("99.162"), "piaci": D("747"), "keretes": True, "szorzo": D("34")},
                 hatra="3400")
    a.tol, a.ig = date(2026, 12, 1), date(2027, 1, 1)
    a.nyitott.eddig = SimpleNamespace(szeletek=a.nyitott.eddig.szeletek, osszesen_ft=D(eddig), mennyiseg=D("17.5"))
    a.nyitott.varhato = _ido(varhato, "31")
    a.esedekes = {"e_havi_osszesen": 0, "kovetkezo_datum": date(2027, 1, 5), "kovetkezo_osszeg": 21339}
    return a


def _hass(monkeypatch, entries):
    monkeypatch.setattr("custom_components.hu_rezsi.panel.fiok_fizetendok", lambda koord, ma: [
        {"sid": sid, "nyitott_ft": 1000, "lejart_ft": 0, "hatarido": "2026-12-23", "varhato_ft": 0}
        for sid in koord.fiokok()])
    return SimpleNamespace(config_entries=SimpleNamespace(async_entries=lambda domain: list(entries)))


def _entry(eid, title, fiokok, state=ConfigEntryState.LOADED):
    subs = {sid: SimpleNamespace(title=t, data={"kozmu": "gaz"}) for sid, t in fiokok.items()}
    koord = SimpleNamespace(data={sid: _fiok_allapot(1735, 3074) for sid in fiokok}, fiokok=lambda: subs, dijnet_kesz=True)
    return SimpleNamespace(entry_id=eid, title=title, state=state, runtime_data=koord)


def test_osszesites_minden_haztartas(monkeypatch):
    hass = _hass(monkeypatch, [_entry("A", "Otthon", {"a1": "Gáz"}), _entry("B", "Nyaraló", {"b1": "Gáz", "b2": "Gáz 2"})])
    v = O.osszesites(hass, ma=date(2026, 12, 17))
    assert v["kesz"] is True and v["ma"] == "2026-12-17" and [h["nev"] for h in v["haztartasok"]] == ["Otthon", "Nyaraló"]
    h = v["haztartasok"][1]
    assert h["eddig_ft"] == 2 * 1735 and h["varhato_ft"] == 2 * 3074 and h["fizetendo_ft"] == 2000
    assert h["kovetkezo_hatarido"] == "2026-12-23"
    f = h["fiokok"][0]
    assert f["nev"] == "Gáz" and f["kozmu"] == "gaz" and f["egyseg"] == "m³"
    assert f["idoszak"] == ["2026-12-01", "2027-01-01"] and f["eddig_ft"] == 1735 and f["varhato_mennyiseg"] == 31.0
    assert f["aktualis_ar"] == 99.162 and f["kedvezmenyes_ar"] == 99.162 and f["piaci_ar"] == 747.0
    assert f["hatralevo_keret"] == 3400.0 and f["keret_egyseg"] == "MJ" and f["hatralevo_keret_mert"] == 100.0
    assert f["kovetkezo_szamla"] == {"datum": "2027-01-05", "osszeg_ft": 21339}


def test_osszesites_szures_es_hibak(monkeypatch):
    nem_toltott = _entry("C", "Tanya", {"c1": "Víz"}, state=ConfigEntryState.SETUP_IN_PROGRESS)
    hass = _hass(monkeypatch, [_entry("A", "Otthon", {"a1": "Gáz"}), nem_toltott])
    v = O.osszesites(hass, "otthon")
    assert [h["nev"] for h in v["haztartasok"]] == ["Otthon"] and v["kesz"] is True
    c = O.osszesites(hass, "C")
    assert c["kesz"] is False and c["haztartasok"] == [{"entry_id": "C", "nev": "Tanya", "hiba": "a háztartás nincs betöltve",
                                                         "fiokok": []}]
    with pytest.raises(ServiceValidationError):
        O.osszesites(hass, "Sehol")
    hibas = _entry("D", "Hibás", {"d1": "Gáz"})
    hibas.runtime_data.data["d1"] = K.FiokAllapot(egyseg="m³", hiba="nincs díjszabás")
    f = O.osszesites(_hass(monkeypatch, [hibas]))["haztartasok"][0]["fiokok"][0]
    assert f["hiba"] == "nincs díjszabás" and f["fizetendo_ft"] == 1000
