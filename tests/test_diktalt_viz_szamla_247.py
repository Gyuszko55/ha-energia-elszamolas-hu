"""2.4.7: átalányos vízfiók (DAKÖV, kéthavi) diktálás utáni számlája: a fogyasztás a legutóbbi (átalány)számla szerinti
állástól a diktált állásig tart – nem a saját mérésből. Kitalált mérőszámok, a valós szerkezettel."""
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path
from types import SimpleNamespace

import custom_components.hu_rezsi.koordinator as K
from custom_components.hu_rezsi.motor.dijszabas import DijszabasTar
from custom_components.hu_rezsi.motor.szamlalo import Pont, Szamlalo
from custom_components.hu_rezsi.motor.tipusok import Csatorna, DijszabasHozzarendeles, Fiok, Kozmu
import tests.conftest  # noqa: F401

TAR = DijszabasTar.mappabol(Path(K.__file__).parent / "dijszabasok")
MOST = datetime(2026, 12, 1, 9, 0)
FIOK = Fiok(Kozmu.VIZ, "dakov", [DijszabasHozzarendeles("viz/dakov", date(2024, 1, 1))],
            [Csatorna(szerep="fo"), Csatorna(szerep="almero", csatornadij_aktiv=False, levonas_fobol=True)])


def _tarolt(diktalt=True, almero_aznap=True):
    """Mérőcsere 07-15-én (új óra 0-ról), átalányszámla 08-01–09-30: 28 m³ ivóvíz / 22 m³ csatorna; saját leolvasás 10-01
    (21 m³), diktálás 11-30 (36 m³, almérő 124)."""
    return {
        "merok": [
            {"gyari_szam": "11110000", "beepitve": "2022-11-25", "kiszerelve": "2026-07-15", "kezdo_allas": "376",
             "leolvasasok": [{"datum": "2026-07-15", "allas": "812", "tipus": "szolgaltatoi", "elszamolasi": True}]},
            {"gyari_szam": "22220000", "beepitve": "2026-07-15", "kezdo_allas": "0", "leolvasasok": [
                {"datum": "2026-10-01", "allas": "21", "tipus": "kezi"},
                {"datum": "2026-11-30", "allas": "36", "tipus": "kezi", **({"diktalt": True} if diktalt else {})}]},
        ],
        "almero_merok": [{"gyari_szam": "33330000", "beepitve": "2021-01-01", "kezdo_allas": "0", "leolvasasok": [
            {"datum": "2026-07-15", "allas": "117", "tipus": "szolgaltatoi", "elszamolasi": True},
            {"datum": "2026-10-01", "allas": "122", "tipus": "kezi"},
            *([{"datum": "2026-11-30", "allas": "124", "tipus": "kezi", "diktalt": True}] if almero_aznap else [])]}],
        "szamlak": {"R1": {"tipus": "resz", "kelte": "2026-10-01", "osszeg": "20929", "idoszak": ["2026-08-01", "2026-09-30"],
                           "elszamolt_viz": {"ivoviz": "28", "csatorna": "22", "atalany": True}}},
    }


def _koord():
    k = object.__new__(K.RezsiKoordinator)
    k.tar = TAR
    return k


# A saját mérés (10-01 → 11-30): 15 m³ a főmérőn, 2 m³ az almérőn – ezt a szolgáltató nem látja.
SAJAT = [Szamlalo([Pont(datetime(2026, 7, 15), D(0), True), Pont(datetime(2026, 10, 1), D(21), True),
                   Pont(datetime(2026, 11, 30), D(36), True), Pont(MOST, D(36), True)]),
         Szamlalo([Pont(datetime(2026, 7, 15), D(117), True), Pont(datetime(2026, 10, 1), D(122), True),
                   Pont(datetime(2026, 11, 30), D(124), True), Pont(MOST, D(124), True)])]


def _osszeg(fo, al):
    """A díjszabás szerinti díj fo m³ ivóvízre és (fo − al) m³ csatornára, 10-01–11-30 között (alapdíjjal)."""
    t0, t1 = datetime(2026, 10, 1), datetime(2026, 11, 30)
    sz = [Szamlalo([Pont(t0, D(0), True), Pont(t1, D(fo), True)]), Szamlalo([Pont(t0, D(0), True), Pont(t1, D(al), True)])]
    return int(K.szamol(FIOK, TAR, date(2026, 10, 1), date(2026, 11, 30), sz).osszesen_ft)


def test_diktalt_a_szamla_szerinti_allastol():
    """36 − 28 = 8 m³ ivóvíz; almérő 117 + (28 − 22) = 123 → 124: 1 m³, csatorna 7 m³ – nem a saját 15 / 13 m³."""
    e = _koord()._diktalt_szamla(FIOK, _tarolt(), SAJAT, MOST)
    assert e["tol"] == "2026-10-01" and e["datum"] == "2026-11-30"
    assert e["szamla_szerinti_allas"] == 28.0
    assert e["mennyiseg"] == 8.0
    assert e["osszeg"] == _osszeg(8, 1)
    assert e["osszeg"] < _osszeg(15, 2)


def test_almero_diktalas_nelkul_a_sajat_meres():
    """Ha a diktálás napján nincs almérő-állás, az almérő a saját mérésből (10-01 → 11-30: 2 m³)."""
    e = _koord()._diktalt_szamla(FIOK, _tarolt(almero_aznap=False), SAJAT, MOST)
    assert e["mennyiseg"] == 8.0 and e["osszeg"] == _osszeg(8, 2)


def test_diktalas_nelkul_nincs_diktalt_szamla():
    """Nincs diktálás: nincs diktált számla – a várható az átalány marad (a hívó)."""
    assert _koord()._diktalt_szamla(FIOK, _tarolt(diktalt=False), SAJAT, MOST) is None


def test_elszamolo_utan_a_sajat_meres():
    """Ha a legutóbbi számla nem átalányos (nincs számla szerinti feltételezett állás), a saját mérés marad."""
    t = _tarolt()
    t["szamlak"]["R1"]["tipus"] = "elszamolo"
    t["szamlak"]["R1"]["elszamolt_viz"]["atalany"] = False
    e = _koord()._diktalt_szamla(FIOK, t, SAJAT, MOST)
    assert e is not None and "szamla_szerinti_allas" not in e and e["mennyiseg"] == 15.0


def test_viznel_nincs_becsult_diktalt_szamla():
    """Víznél diktálás nélkül az átalány a várható: a koordinátor a becsült diktálásos számlát nem kéri."""
    forras = Path(K.__file__).read_text(encoding="utf-8")
    assert 'if atalany_e and not diktalt_e and sub.data[CONF_KOZMU] != "viz":' in forras
