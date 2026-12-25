"""Rezsikövető entitások: fiókonként költség, várható költség, keret, ár; háztartásonként összesítés."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .beallitas import fix_dijas, kategoria as fiok_kategoria, reszszamlas, tetelekbol
from .const import CONF_DIJSZABAS, CONF_FORRAS, CONF_KERET_AKTIV, CONF_KOZMU, CONF_NAPELEM, CONF_SZAMLA_MAPPA, DOMAIN, PENZNEM
from .koordinator import FiokAllapot, RezsiKoordinator
from .modell import szelet_dict
from . import reszszamla_ha, sziget_ha
from .eszkoznev import fiok_eszkoznev
from .osszesites import haztartas_reszek, honapok
from .motor.argorbe import NEGYED, legolcsobb

MAX_NAPLO = 24
EGYENLEG_KULCSOK = {"befizetve", "varhato_eves_koltseg", "varhato_egyenleg"}
NAPELEM_KULCSOK = {"betaplalas", "betaplalas_jovairas", "napelem_egyenleg", "onfogyasztas", "onellatas", "napelem_tobblet"}
# 2.4.1: az Utolsó számla szenzoron csak ezek – az ügyfél adatai (név, cím, azonosítók, mérő), a tételek, a fizetési mód
# és a fájlnév a felvevőbe és az előzményekbe kerülnének, minden felhasználónak láthatóan
UTOLSO_SZAMLA_ATTR = ("sorszam", "kelte", "osszeg", "tipus", "idoszak", "hatarido", "szamlak_szama")


def utolso_szamla_attr(szamla: dict | None) -> dict:
    """Az Utolsó számla szenzor attribútumai: szám, kelte, összeg, típus, időszak, határidő (személyes adat nélkül)."""
    return {k: szamla[k] for k in UTOLSO_SZAMLA_ATTR if szamla and k in szamla}


SZAMLA_KULCSOK = {"utolso_szamla", "eves_szamlaosszeg", "kovetkezo_szamla"}
# Fix díjas (mérő nélküli) fióknál csak ezek értelmesek:
FIX_KULCSOK = {
    "koltseg_eddig", "koltseg_varhato", "utolso_szamla", "eves_szamlaosszeg", "kovetkezo_szamla", "utolso_lezart",
    "szolgaltato", "szamlazasi_utem",
}
# 07b: tételes (előfizetéses) fióknál csak ezek – a tétel_* kulcsok csak itt
TETEL_SAJAT = {"tetel_havi", "tetel_eves", "tetel_e_havi"}
TETEL_KULCSOK = TETEL_SAJAT | {"utolso_szamla", "eves_szamlaosszeg", "kovetkezo_szamla", "szolgaltato"}
UTEM_NEV = {1: "havonta", 2: "kéthavonta", 3: "negyedévente", 4: "négyhavonta", 6: "félévente", 12: "évente"}


def _utem_nev(honap: int | None) -> str | None:
    return None if not honap else UTEM_NEV.get(int(honap), f"{honap} havonta")


def _utem_szoveg(utem: dict | None) -> str | None:
    """A számlázási ütem szövege: hónapos, napos (2.9.1), vagy – változó összegű fióknál egy számla után – még nem ismert (2.9.2)."""
    utem = utem or {}
    if utem.get("utem_ismeretlen"):
        return "még nem ismert"
    return _utem_nev(utem.get("szamlazas_honap")) or _utem_nap_nev(utem.get("szamlazas_nap"))


def _utem_nap_nev(nap: int | None) -> str | None:
    """2.9.1: napos számlázási ütem (üzemanyagkártya) – „hetente”, „kéthetente”, különben „kb. N naponta”."""
    if not nap:
        return None
    n = int(nap)
    return "hetente" if 6 <= n <= 8 else "kéthetente" if 13 <= n <= 16 else "havonta" if 28 <= n <= 32 else f"kb. {n} naponta"


def _napelem_attr(a: FiokAllapot) -> dict[str, Any]:
    n = a.napelem
    return {
        "mod": {"brutto": "bruttó (havi)", "szaldo": "szaldó (éves)"}[n.mod],
        "idoszak_kezdete": n.tol.isoformat(),
        "idoszak_vege": n.ig.isoformat(),
        "vetelezes_kwh": _f(n.vetelezes, 3),
        "betaplalas_kwh": _f(n.betaplalas, 3),
        "elszamolt_vetelezes_kwh": _f(n.elszamolt_vetelezes, 3),
        "betaplalasi_tobblet_kwh": _f(n.tobblet, 3),
        "energia_ft": float(n.energia_ft),
        "alapdij_ft": float(n.alapdij_ft),
        "jovairas_ft": float(n.jovairas_ft),
        "becsult": n.becsult,
        "kiserleti": True,
        "megjegyzes": "Kísérleti: a szabályokat még nem ellenőriztük valódi napelemes számlán (docs/terv/05_NAPELEM.md).",
    }
EGYSEG_MEGJELENES = {"m3": "m³"}


def _keret_egyseg(a: FiokAllapot) -> str | None:
    sz = a.nyitott.eddig.szeletek if a.nyitott else []
    return EGYSEG_MEGJELENES.get(sz[0].egyseg, sz[0].egyseg) if sz and sz[0].egyseg else a.egyseg


def _egyenleg_attr(a: FiokAllapot) -> dict[str, Any]:
    e = a.egyenleg
    return {
        "ev_kezdete": e.ev_tol.isoformat(),
        "ev_vege": e.ev_ig.isoformat(),
        "befizetve": int(e.befizetve),
        "befizetett_reszszamlak": e.befizetett_db,
        "hatralevo_reszszamlak": e.hatralevo_db,
        "hatralevo_reszszamla_ft": int(e.hatralevo_reszszamla),
        "teny_eddig": int(e.teny_eddig),
        "varhato_eves": int(e.varhato_eves),
        "varhato_fogyasztas": _f(e.varhato_fogyasztas, 1),
        "elozo_ev_fogyasztas": _f(e.elozo_ev_fogyasztas, 1),
        "modszer": e.modszer,
        "megbizhatosag": "rendben" if e.megbizhato else "alacsony – nincs előző évi fogyasztás vagy részszámla-összeg",
        "elozo_ev_visszameres": None
        if not e.elozo_ev
        else {
            "idoszak": f"{e.elozo_ev['tol'].isoformat()} – {e.elozo_ev['ig'].isoformat()}",
            "fizetve": int(e.elozo_ev["fizetve"]),
            "szamitott": int(e.elozo_ev["szamitott"]),
            "elteres_szazalek": round(float((e.elozo_ev["szamitott"] - e.elozo_ev["fizetve"]) / e.elozo_ev["fizetve"] * 100), 1)
            if e.elozo_ev["fizetve"]
            else None,
        },
        "jelentes": "pozitív: várható visszatérítés, negatív: várható ráfizetés",
        "tajekoztato": "Tájékoztató jellegű becslés, a hivatalos elszámolást nem helyettesíti.",
    }


def _f(x: Decimal | None, jegy: int = 2) -> float | None:
    return None if x is None else round(float(x), jegy)


@dataclass(frozen=True, kw_only=True)
class FiokLeiras(SensorEntityDescription):
    ertek: Callable[[FiokAllapot], Any]
    attr: Callable[[FiokAllapot], dict[str, Any]] = lambda a: {}
    egyseg: Callable[[FiokAllapot], str | None] = lambda a: None
    elerheto: Callable[[FiokAllapot], bool] = lambda a: a.nyitott is not None


def keret_mert(a: FiokAllapot) -> dict[str, Any]:
    """2.5.0: a hátralévő keret a mért egységben is, ha az elszámolási egység más (gáz: MJ → m³, az aktuális
    fűtőértékkel) – hogy az árral (Ft/m³) egy egységben legyen."""
    ny, r = a.nyitott, a.ar_reszletek or {}
    if ny is None or ny.hatralevo_keret is None or not r.get("szorzo"):
        return {}
    return {"hatralevo_keret_mert": _f(ny.hatralevo_keret / r["szorzo"], 1), "mert_egyseg": a.egyseg}


def ar_attr(a: FiokAllapot) -> dict[str, Any]:
    """2.5.0: az Aktuális egységár attribútumai – a kedvezményes és a keret feletti (piaci) ár a mért egységben, a
    hátralévő keret és a várható keretátlépés napja, hogy más integráció (pl. fűtésvezérlő) előre lássa a drágulást."""
    r = a.ar_reszletek
    if not r:
        return {}
    ny = a.nyitott
    ki: dict[str, Any] = {"keretes": r["keretes"], "kedvezmenyes_ar": _f(r["kedvezmenyes"], 3)}
    if r["keretes"]:
        ki["piaci_ar"] = _f(r["piaci"], 3)
        ki["keret_felett"] = r["ar"] == r["piaci"] and r["piaci"] != r["kedvezmenyes"]
        if ny is not None:
            ki["hatralevo_keret"] = _f(ny.hatralevo_keret, 1) if ny.hatralevo_keret is not None else None
            ki["keret_egyseg"] = _keret_egyseg(a)
            ki["varhato_keretatlepes"] = ny.varhato_keretatlepes.isoformat() if ny.varhato_keretatlepes else None
            ki |= keret_mert(a)
    if r.get("szorzo"):
        ki["atvaltas"] = _f(r["szorzo"], 4)  # elszámolási egység / mért egység (gáz: MJ/m³)
    return ki




def idenyszakok(e: Any) -> dict[str, Any] | None:
    """Idényszakonkénti / zónánkénti bontás (H-tarifa: téli 1.81 / nyári 1.82; A2: csúcs / völgy), ha van."""
    out: dict[str, dict[str, float]] = {}
    for s in e.szeletek:
        if s.volgy is not None:  # A2 egy csatornán: órák szerinti csúcs/völgy bontás
            for nev, q, ft in (("volgy", s.volgy, s.volgy_ft), ("csucs", s.mennyiseg - s.volgy, s.energia_ft - s.volgy_ft)):
                x = out.setdefault(nev, {"mennyiseg": 0.0, "energia_ft": 0.0})
                x["mennyiseg"] += float(q)
                x["energia_ft"] += float(ft)
            continue
        nev = s.idenyszak or ({"h_teli": "teli", "h_nyari": "nyari"}.get(s.csatorna))
        if not nev:
            continue
        x = out.setdefault(nev, {"mennyiseg": 0.0, "energia_ft": 0.0})
        x["mennyiseg"] += float(s.mennyiseg)
        x["energia_ft"] += float(s.energia_ft)
    return {k: {"mennyiseg": round(v["mennyiseg"], 2), "energia_ft": round(v["energia_ft"])} for k, v in out.items()} or None


def _eddig_attr(a: FiokAllapot) -> dict[str, Any]:
    e = a.nyitott.eddig
    return {
        **({"idenyszakok": idenyszakok(e)} if idenyszakok(e) else {}),
        **({"atalany_havi": a.atalany["havi"], "atalany_eddig": a.atalany["eddig"]} if a.atalany else {}),
        **({"havi_resz": int(round(e.osszesen_ft / honapok(a))), "idoszak_honap": honapok(a)} if honapok(a) > 1 else {}),
        "idoszak_kezdete": a.tol.isoformat(),
        "idoszak_vege": a.ig.isoformat(),
        "eltelt_nap": _f(a.nyitott.eltelt_nap),
        "mennyiseg": _f(e.mennyiseg, 3),
        "energia_ft": int(e.energia_ft),
        "alapdij_ft": int(e.alapdij_ft),
        "becsult": e.becsult,
        "szeletek": [szelet_dict(s) for s in e.szeletek],
        "tajekoztato": "Tájékoztató jellegű számítás, a hivatalos számlát nem helyettesíti.",
    }


def _varhato_attr(a: FiokAllapot) -> dict[str, Any]:
    v = a.nyitott.varhato
    return {
        **({"havi_resz": int(round(v.osszesen_ft / honapok(a)))} if honapok(a) > 1 else {}),
        "mennyiseg": _f(v.mennyiseg, 1),
        "energia_ft": int(v.energia_ft),
        "alapdij_ft": int(v.alapdij_ft),
        "hatralevo_nap": _f(a.nyitott.hatralevo_nap),
        "napi_atlag": _f(a.nyitott.napi_atlag[0], 3),
        "modszer": "az utolsó 7 nap napi átlaga",
    }



ARGORBE_KULCSOK = {"argorbe"}
ABLAK_ORAK = (1, 2, 4)
ABLAK_KULCSOK = {f"legolcsobb_ablak_{o}h" for o in ABLAK_ORAK}
ABLAK_DIJSZABASOK = ("villany/a2", "villany/d")  # időben változó áru tarifák: csak itt van értelme az ablaknak


def most_helyi() -> datetime:
    """Most, helyi naiv időben (az árgörbe pontjai is így állnak)."""
    return dt_util.now().replace(tzinfo=None)


def helyi_tz(t: datetime) -> datetime:
    return t.replace(tzinfo=dt_util.get_default_time_zone())


def argorbe_pontok(a: FiokAllapot, most: datetime | None = None) -> list[Any]:
    """Az árgörbe pontjai a mostani negyedórától."""
    most = most or most_helyi()
    return [p for p in a.argorbe or [] if p.tol + NEGYED > most]


def argorbe_most(a: FiokAllapot) -> float | None:
    p = next(iter(argorbe_pontok(a)), None)
    return _f(p.ar, 3) if p and p.ar is not None else None


def argorbe_attr(a: FiokAllapot) -> dict[str, Any]:
    """2.6.0: a görbe negyedóránként (`pontok`: [{t, ar, forras}], nem kerül a recorderbe) és a következő 24 óra
    legkisebb, legnagyobb és átlagos ára."""
    most = most_helyi()
    pontok = argorbe_pontok(a, most)
    nap = [p.ar for p in pontok if p.ar is not None and p.tol < most + timedelta(hours=24)]
    return {
        "forras": pontok[0].forras if pontok else None,
        "tol": helyi_tz(pontok[0].tol).isoformat() if pontok else None,
        "ig": helyi_tz(pontok[-1].tol + NEGYED).isoformat() if pontok else None,
        "min_24h": _f(min(nap), 3) if nap else None,
        "max_24h": _f(max(nap), 3) if nap else None,
        "atlag_24h": _f(sum(nap) / len(nap), 3) if nap else None,
        "pontok": [{"t": helyi_tz(p.tol).isoformat(), "ar": _f(p.ar, 3), "forras": p.forras} for p in pontok],
    }


def ablak(a: FiokAllapot, ora: int) -> Any:
    """A következő 24 óra legolcsóbb `ora` órás összefüggő ablaka."""
    most = most_helyi()
    return legolcsobb(a.argorbe or [], timedelta(hours=ora), tol=most, hatarido=most + timedelta(hours=24))


def ablak_attr(a: FiokAllapot, ora: int) -> dict[str, Any]:
    w = ablak(a, ora)
    if w is None:
        return {}
    return {"vege": helyi_tz(w.vege).isoformat(), "atlag_ar": _f(w.atlag_ar, 3), "most_atlag_ar": _f(w.most_atlag_ar, 3),
            "megtakaritas_ft_kwh": _f(w.megtakaritas, 3), "most_a_legolcsobb": w.megtakaritas is not None and w.megtakaritas <= 0}


OLCSO_HANYAD = Decimal("0.25")  # a „Most olcsó”: a következő 24 óra legolcsóbb negyedébe esik


def olcso_allapot(a: FiokAllapot, most: datetime | None = None) -> dict[str, Any] | None:
    """2.6.0: olcsó-e most az áram – a mostani negyedóra ára legfeljebb a következő 24 óra áreloszlásának alsó
    negyede (küszöb). Lapos árnál (nincs különbség) mindig hamis. Attribútumban a küszöb és a következő váltás ideje."""
    most = most or most_helyi()
    pontok = [p for p in argorbe_pontok(a, most) if p.tol < most + timedelta(hours=24)]
    ismert = sorted(p.ar for p in pontok if p.ar is not None)
    if not pontok or pontok[0].ar is None or not ismert:
        return None
    kuszob = ismert[max(0, int(len(ismert) * OLCSO_HANYAD) - 1)]
    lapos = ismert[0] == ismert[-1]
    olcso = (lambda p: p.ar is not None and not lapos and p.ar <= kuszob)
    most_olcso = olcso(pontok[0])
    valtas = next((p.tol for p in pontok[1:] if olcso(p) != most_olcso), None)
    return {"olcso": most_olcso, "kuszob": _f(kuszob, 3), "most_ar": _f(pontok[0].ar, 3),
            "kovetkezo_valtas": helyi_tz(valtas).isoformat() if valtas else None}


def _ablak_leiras(ora: int) -> FiokLeiras:
    return FiokLeiras(
        key=f"legolcsobb_ablak_{ora}h",
        translation_key=f"legolcsobb_ablak_{ora}h",
        device_class=SensorDeviceClass.TIMESTAMP,
        ertek=lambda a: (helyi_tz(w.kezdes) if (w := ablak(a, ora)) else None),
        attr=lambda a: ablak_attr(a, ora),
        elerheto=lambda a: bool(a.argorbe) and ablak(a, ora) is not None,
    )


def _tetel_rovid(t: dict[str, Any]) -> dict[str, Any]:
    ki = {"nev": t["nev"], "szolgaltato": t["szolgaltato"], "osszeg": t["osszeg_ft"], "gyakorisag": t["gyakorisag"],
          "fizetesi_mod": t["fizetesi_mod"], "kovetkezo": t["kovetkezo_datum"]}
    if t.get("penznem"):  # 2.13.0: devizás tétel – az összeg devizában és az árfolyam is
        ki.update(penznem=t["penznem"], osszeg_deviza=t["osszeg"], arfolyam=t.get("arfolyam"))
    return ki


def _tetel_e_havi_attr(a: FiokAllapot) -> dict[str, Any]:
    e = [t for t in a.tetelek if t["e_havi"]]
    return {
        "fizetve": sum(t["osszeg_ft"] or 0 for t in e if t["fizetve"]),
        "fizetendo": sum(t["osszeg_ft"] or 0 for t in e if not t["fizetve"]),
        "lejart": sum(t["osszeg_ft"] or 0 for t in e if t["lejart"]),
        "tetelek": [{"nev": t["nev"], "osszeg": t["osszeg_ft"], "esedekes": t["esedekes_datum"], "fizetve": t["fizetve"]} for t in e],
    }


FIOK_LEIRASOK: tuple[FiokLeiras, ...] = (
    # 07b: tételes fiók – a tételek havi átlaga, éves összege és az e havi esedékes tételek
    FiokLeiras(
        key="tetel_havi",
        translation_key="tetel_havi",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: sum(t["havi_ft"] or 0 for t in a.tetelek),
        attr=lambda a: {"tetelek_szama": len(a.tetelek), "tetelek": [_tetel_rovid(t) for t in a.tetelek]},
        elerheto=lambda a: a.tetelek is not None,
    ),
    FiokLeiras(
        key="tetel_eves",
        translation_key="tetel_eves",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: sum(t["eves_ft"] or 0 for t in a.tetelek),
        attr=lambda a: {"tetelek_szama": len(a.tetelek)},
        elerheto=lambda a: a.tetelek is not None,
    ),
    FiokLeiras(
        key="tetel_e_havi",
        translation_key="tetel_e_havi",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: sum(t["osszeg_ft"] or 0 for t in a.tetelek if t["e_havi"]),
        attr=_tetel_e_havi_attr,
        elerheto=lambda a: a.tetelek is not None,
    ),
    FiokLeiras(
        key="koltseg_eddig",
        translation_key="koltseg_eddig",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.nyitott.eddig.osszesen_ft),
        attr=_eddig_attr,
    ),
    FiokLeiras(
        key="koltseg_varhato",
        translation_key="koltseg_varhato",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.nyitott.varhato.osszesen_ft),
        attr=_varhato_attr,
    ),
    FiokLeiras(
        key="fogyasztas_idoszak",
        translation_key="fogyasztas_idoszak",
        suggested_display_precision=1,
        ertek=lambda a: _f(a.nyitott.eddig.mennyiseg, 3),
        egyseg=lambda a: a.egyseg,
    ),
    FiokLeiras(
        key="d_kulonbseg",
        translation_key="d_kulonbseg",
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: a.d_osszevetes["kulonbseg_12ho"],
        attr=lambda a: {
            "szamitas": "naptári hónap, MVM szerint (keret feletti × a hónap súlyozott D-ára)"
            if a.d_osszevetes.get("naptari_honapok") else "számlázási időszakok",
            "atlepes_szerint": a.d_osszevetes.get("kulonbseg_12ho_sajat"),
            "honapok": a.d_osszevetes.get("naptari_honapok"),
            "tol": a.d_osszevetes.get("naptari_tol"),
            "ig": a.d_osszevetes.get("naptari_ig"),
            "folyo_idoszak": a.d_osszevetes.get("folyo"),
            "lezart_idoszakok": a.d_osszevetes.get("kulonbseg_lezart"),
            "arlista_ig": a.d_osszevetes.get("arlista_ig"),
        },
        elerheto=lambda a: bool(a.d_osszevetes and "kulonbseg_12ho" in a.d_osszevetes),
    ),
    FiokLeiras(
        key="hatralevo_keret",
        translation_key="hatralevo_keret",
        suggested_display_precision=1,
        ertek=lambda a: _f(a.nyitott.hatralevo_keret, 3),
        egyseg=_keret_egyseg,
        attr=lambda a: {
            "varhato_keretatlepes": a.nyitott.varhato_keretatlepes.isoformat()
            if a.nyitott.varhato_keretatlepes
            else None
        } | keret_mert(a),
        elerheto=lambda a: a.nyitott is not None and a.nyitott.hatralevo_keret is not None,
    ),
    FiokLeiras(
        key="aktualis_ar",
        translation_key="aktualis_ar",
        suggested_display_precision=2,
        ertek=lambda a: _f(a.aktualis_ar, 3),
        egyseg=lambda a: f"{PENZNEM}/{a.egyseg}",
        attr=lambda a: ar_attr(a),
        elerheto=lambda a: a.aktualis_ar is not None,
    ),
    FiokLeiras(
        key="argorbe",
        translation_key="argorbe",
        native_unit_of_measurement=f"{PENZNEM}/kWh",
        suggested_display_precision=2,
        ertek=argorbe_most,
        attr=argorbe_attr,
        elerheto=lambda a: bool(a.argorbe) and argorbe_most(a) is not None,
    ),
    *(_ablak_leiras(o) for o in ABLAK_ORAK),
    FiokLeiras(
        key="eves_fogyasztas",
        translation_key="eves_fogyasztas",
        suggested_display_precision=1,
        ertek=lambda a: _f(a.eves_fogyasztas, 3),
        egyseg=lambda a: a.egyseg,
        attr=lambda a: {"ev_kezdete": a.eves_kezdet.isoformat() if a.eves_kezdet else None, "eves_bazis": a.eves_bazis.isoformat() if a.eves_bazis else None},
        elerheto=lambda a: a.eves_fogyasztas is not None,
    ),
    FiokLeiras(
        key="befizetve",
        translation_key="befizetve",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.egyenleg.befizetve),
        attr=_egyenleg_attr,
        elerheto=lambda a: a.egyenleg is not None,
    ),
    FiokLeiras(
        key="varhato_eves_koltseg",
        translation_key="varhato_eves_koltseg",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.egyenleg.varhato_eves),
        attr=_egyenleg_attr,
        elerheto=lambda a: a.egyenleg is not None,
    ),
    FiokLeiras(
        key="varhato_egyenleg",
        translation_key="varhato_egyenleg",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.egyenleg.varhato_egyenleg),
        attr=_egyenleg_attr,
        elerheto=lambda a: a.egyenleg is not None,
    ),
    FiokLeiras(
        key="betaplalas",
        translation_key="betaplalas",
        suggested_display_precision=1,
        ertek=lambda a: _f(a.napelem.betaplalas, 3),
        egyseg=lambda a: "kWh",
        attr=_napelem_attr,
        elerheto=lambda a: a.napelem is not None,
    ),
    FiokLeiras(
        key="betaplalas_jovairas",
        translation_key="betaplalas_jovairas",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(round(a.napelem.jovairas_ft)),
        attr=_napelem_attr,
        elerheto=lambda a: a.napelem is not None,
    ),
    FiokLeiras(  # 2.7.0: az elmúlt 12 hónap a legolcsóbb díjszabáson mennyivel lett volna kevesebb
        key="tarifa_ajanlo",
        translation_key="tarifa_ajanlo",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: a.tarifa_ajanlo["megtakaritas_ft"],
        attr=lambda a: {k: a.tarifa_ajanlo.get(k) for k in ("legolcsobb", "jelenlegi", "tarifak", "tol", "ig", "mennyiseg",
                                                            "lefedettseg", "hiba")},
        elerheto=lambda a: bool(a.tarifa_ajanlo) and a.tarifa_ajanlo.get("megtakaritas_ft") is not None,
    ),
    FiokLeiras(  # 2.7.0: termelés − betáplálás, az elszámolás időszakára
        key="onfogyasztas",
        translation_key="onfogyasztas",
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=1,
        ertek=lambda a: a.napelem_onfogy["onfogyasztas"],
        egyseg=lambda a: "kWh",
        attr=lambda a: {k: a.napelem_onfogy[k] for k in ("termeles", "onfogyasztas_ertek_ft", "vetel_ar")},
        elerheto=lambda a: bool(a.napelem_onfogy) and a.napelem_onfogy.get("onfogyasztas") is not None,
    ),
    FiokLeiras(
        key="onellatas",
        translation_key="onellatas",
        suggested_display_precision=1,
        ertek=lambda a: a.napelem_onfogy["onellatas"],
        egyseg=lambda a: "%",
        attr=lambda a: {k: a.napelem_onfogy[k] for k in ("termeles", "onfogyasztas")},
        elerheto=lambda a: bool(a.napelem_onfogy) and a.napelem_onfogy.get("onellatas") is not None,
    ),
    FiokLeiras(  # 2.7.0: a betáplálás átlaga az elmúlt órában – erre épít az ütemező és a HC
        key="napelem_tobblet",
        translation_key="napelem_tobblet",
        device_class=SensorDeviceClass.POWER,
        suggested_display_precision=2,
        ertek=lambda a: a.napelem_onfogy["tobblet_kw"],
        egyseg=lambda a: "kW",
        attr=lambda a: {k: a.napelem_onfogy[k] for k in ("betap_ar", "vetel_ar", "tobblet_haszon_ft_kwh")},
        elerheto=lambda a: bool(a.napelem_onfogy) and a.napelem_onfogy.get("tobblet_kw") is not None,
    ),
    FiokLeiras(
        key="napelem_egyenleg",
        translation_key="napelem_egyenleg",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.napelem.egyenleg_ft),
        attr=_napelem_attr,
        elerheto=lambda a: a.napelem is not None,
    ),
    FiokLeiras(
        key="varhato_elszamolas",
        translation_key="varhato_elszamolas",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(a.elszamolas.egyenleg),
        attr=lambda a: {
            "idoszak_kezdete": a.elszamolas.tol.isoformat(),
            "tenyleges_koltseg": int(a.elszamolas.tenyleges),
            "befizetve": int(a.elszamolas.befizetve),
            "szamlak_szama": a.elszamolas.szamlak_db,
            "fogyasztas": _f(a.elszamolas.mennyiseg, 1),
            "becsult": a.elszamolas.becsult,
            "jelentes": "pozitív: várható visszatérítés, negatív: várható ráfizetés – ha ma lenne az elszámolás",
            "tajekoztato": "Tájékoztató jellegű becslés, a hivatalos elszámolást nem helyettesíti.",
        },
        elerheto=lambda a: a.elszamolas is not None,
    ),
    FiokLeiras(
        key="atalany_havi",
        translation_key="atalany_havi",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: a.atalany["havi"],
        attr=lambda a: {**a.atalany, "jelentes": "átalányos fizetés: az átalány napra leosztva × a hónap napjai"},
        elerheto=lambda a: a.atalany is not None,
    ),
    FiokLeiras(
        key="utolso_szamla",
        translation_key="utolso_szamla",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: int(float(a.utolso_szamla["osszeg"])) if a.utolso_szamla.get("osszeg") is not None else None,
        attr=lambda a: utolso_szamla_attr(a.utolso_szamla),
        elerheto=lambda a: a.utolso_szamla is not None,
    ),
    FiokLeiras(
        key="eves_szamlaosszeg",
        translation_key="eves_szamlaosszeg",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        ertek=lambda a: a.szamla_stat["eves_osszeg"],
        attr=lambda a: {"szamlak_12_honap": a.szamla_stat["eves_db"], "idoszak": "az utolsó 365 nap számlái (kelte szerint)"},
        elerheto=lambda a: a.szamla_stat is not None,
    ),
    FiokLeiras(
        key="kovetkezo_szamla",
        translation_key="kovetkezo_szamla",
        device_class=SensorDeviceClass.DATE,
        ertek=lambda a: (a.esedekes or a.szamla_stat)["kovetkezo_datum"],
        attr=lambda a: {
            "varhato_osszeg": (a.esedekes or a.szamla_stat)["kovetkezo_osszeg"],
            "szamlazasi_utem_honap": (a.utem or {}).get("szamlazas_honap"),
            "e_havi_esedekes": (a.esedekes or {}).get("e_havi_osszesen"),
            "szokasos_idokoz_nap": a.szamla_stat["idokoz_nap"],
            "figyelmeztetes": a.szamla_stat["figyelmeztetes"],
        },
        elerheto=lambda a: a.szamla_stat is not None and a.szamla_stat["kovetkezo_datum"] is not None,
    ),
    FiokLeiras(
        key="utolso_lezart",
        translation_key="utolso_lezart",
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=PENZNEM,
        suggested_display_precision=0,
        # Az integráció saját havi (negyedéves) lezárása; amíg az első időszak nem zárult le, „ismeretlen”, nem elérhetetlen.
        ertek=lambda a: a.utolso_lezart["osszesen_ft"] if a.utolso_lezart else None,
        attr=lambda a: {k: v for k, v in a.utolso_lezart.items() if k != "szeletek"}
        if a.utolso_lezart
        else {
            "allapot": "még nincs lezárt időszak",
            "elso_lezaras": a.ig.isoformat(),
            "magyarazat": "Az integráció az elszámolási időszak (hónap, negyedév) végén maga zárja le az időszakot a mért fogyasztásból.",
        },
        elerheto=lambda a: True,
    ),
    FiokLeiras(
        key="szolgaltato",
        translation_key="szolgaltato",
        ertek=lambda a: a.utem.get("szolgaltato"),
        attr=lambda a: {"szamlazasi_utem": _utem_szoveg(a.utem)},
        elerheto=lambda a: a.utem is not None,
    ),
    FiokLeiras(
        key="szamlazasi_utem",
        translation_key="szamlazasi_utem",
        ertek=lambda a: _utem_szoveg(a.utem),
        attr=lambda a: {"honap": a.utem.get("szamlazas_honap"), **({"nap": a.utem["szamlazas_nap"]} if a.utem.get("szamlazas_nap") else {})},
        elerheto=lambda a: a.utem is not None and bool(a.utem.get("szamlazas_honap") or a.utem.get("szamlazas_nap") or a.utem.get("utem_ismeretlen")),
    ),
    FiokLeiras(
        key="elszamolasi_ciklus",
        translation_key="elszamolasi_ciklus",
        ertek=lambda a: _utem_nev(a.utem.get("elszamolas_honap")),
        attr=lambda a: {
            "honap": a.utem.get("elszamolas_honap"),
            "kovetkezo_elszamolas": a.utem["kovetkezo_elszamolas"].isoformat() if a.utem.get("kovetkezo_elszamolas") else None,
        },
        elerheto=lambda a: a.utem is not None,
    ),
    FiokLeiras(
        key="kovetkezo_elszamolas",
        translation_key="kovetkezo_elszamolas",
        device_class=SensorDeviceClass.DATE,
        ertek=lambda a: a.utem["kovetkezo_elszamolas"],
        attr=lambda a: {"elszamolasi_ciklus": _utem_nev(a.utem.get("elszamolas_honap")), "becsles": "az utolsó elszámoló leolvasás + a ciklus"},
        elerheto=lambda a: a.utem is not None and a.utem.get("kovetkezo_elszamolas") is not None,
    ),
)


def _van_keret(koord: RezsiKoordinator, data: dict[str, Any]) -> bool:
    """A fiók díjszabásában van-e (bekapcsolt) kedvezményes keret – víznél nincs."""
    if not data.get(CONF_KERET_AKTIV, True):
        return False
    return _dijszabas_keretes(koord, data.get(CONF_DIJSZABAS), set())


def _dijszabas_keretes(koord: RezsiKoordinator, azonosito: str | None, latott: set[str]) -> bool:
    """Van-e keret a díjszabás bármely verziójában – az idényszakoké is (H-tarifa: a nyári szak az A1 kerete)."""
    if not azonosito or azonosito in latott:
        return False
    latott.add(azonosito)
    try:
        dsz = koord.tar[azonosito]
    except (KeyError, TypeError):
        return True  # ismeretlen díjszabás: inkább legyen entitás
    for v in dsz.verziok:
        if ((v.szabalyok.get("keret") or {}).get("tipus") or "nincs") != "nincs":
            return True
        for sz in v.szabalyok.get("idenyszak") or []:
            if ((sz.get("keret") or {}).get("tipus") or "nincs") != "nincs":
                return True
            if sz.get("dijszabas") and _dijszabas_keretes(koord, sz["dijszabas"], latott):
                return True
    return False


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    koord: RezsiKoordinator = entry.runtime_data
    async_add_entities([HaztartasOsszesen(koord, entry, k) for k in ("eddig", "varhato", "esedekes")] + [HaztartasFizetendo(koord, entry)]
                       # 2.10.0: egyéb kiadások (hitel, lízing, üzemanyag) – a rezsiösszegekből kimaradnak
                       + [HaztartasOsszesen(koord, entry, k, "egyeb") for k in ("eddig", "varhato", "esedekes")])
    reg = er.async_get(hass)
    for sid, sub in koord.fiokok().items():
        keret = _van_keret(koord, dict(sub.data))
        if not keret and (eid := reg.async_get_entity_id("sensor", DOMAIN, f"{sid}_hatralevo_keret")):
            reg.async_remove(eid)  # korábbi változatból maradt, keret nélküli fiók: mindig elérhetetlen volt
        async_add_entities(
            [
                (ArgorbeSzenzor if leiras.key in ARGORBE_KULCSOK else FiokSzenzor)(
                    koord, entry, sid, fiok_eszkoznev(hass, entry, sub.title), leiras)
                for leiras in FIOK_LEIRASOK
                if ((leiras.key in TETEL_KULCSOK) if tetelekbol(sub.data) else (
                leiras.key not in TETEL_SAJAT
                and (leiras.key != "hatralevo_keret" or keret)
                and (leiras.key != "d_kulonbseg" or sub.data.get(CONF_DIJSZABAS) == "villany/a1")
                and (leiras.key != "tarifa_ajanlo" or (sub.data.get(CONF_DIJSZABAS) in ("villany/a1", "villany/a2")
                                                      and sub.data.get(CONF_FORRAS) and sub.data.get(CONF_NAPELEM, "nincs") == "nincs"))
                and (leiras.key not in ARGORBE_KULCSOK | ABLAK_KULCSOK or sub.data.get(CONF_KOZMU) == "villany")
                and (leiras.key not in ABLAK_KULCSOK or sub.data.get(CONF_DIJSZABAS) in ABLAK_DIJSZABASOK)
                and (leiras.key not in EGYENLEG_KULCSOK | {"atalany_havi"} or reszszamlas(sub.data))
                and (leiras.key not in NAPELEM_KULCSOK or sub.data.get(CONF_NAPELEM, "nincs") != "nincs")
                and (leiras.key not in SZAMLA_KULCSOK or sub.data.get(CONF_SZAMLA_MAPPA))
                and (not fix_dijas(sub.data) or leiras.key in FIX_KULCSOK)))
            ],
            config_subentry_id=sid,
        )
    # Szigetüzemi rendszerek (kísérleti): a folyó hónap kWh-ja szerepkörönként, önellátottság, adatminőség.
    for sid, sub in sziget_ha.szigetek(koord).items():
        szerepek = sziget_ha.szerepek(sub)
        async_add_entities(
            [SzigetSzenzor(koord, sid, fiok_eszkoznev(hass, entry, sub.title), k, nev, egys) for k, nev, egys in SZIGET_SZENZOROK
             if k.split(":")[0] != "szerep" or k.split(":")[1] in szerepek
             if k != "halozati_reszarany" or "halozat" in szerepek],
            config_subentry_id=sid,
        )
    # 2.7.0: fogyasztói részszámlák – a folyó időszak mennyisége, költsége és részaránya.
    for sid, sub in reszszamla_ha.reszszamlak(koord).items():
        async_add_entities([ReszszamlaSzenzor(koord, sid, fiok_eszkoznev(hass, entry, sub.title), k, nev)
                            for k, nev in RESZSZAMLA_SZENZOROK], config_subentry_id=sid)
    # Új fiók felvételekor az újratöltés versenyhelyzetbe kerülhet: ha egy fiók még nincs a számolt
    # adatok között, azonnal újraszámolunk (különben az entitásai a következő frissítésig elérhetetlenek).
    if set(koord.fiokok()) - set(koord.data or {}):
        await koord.async_request_refresh()


class FiokSzenzor(CoordinatorEntity[RezsiKoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: FiokLeiras

    def __init__(self, koord: RezsiKoordinator, entry: ConfigEntry, sid: str, nev: str, leiras: FiokLeiras) -> None:
        super().__init__(koord)
        self.entity_description = leiras
        self._sid = sid
        self._attr_unique_id = f"{sid}_{leiras.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sid)},
            name=nev,
            manufacturer="Rezsikövető",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _allapot(self) -> FiokAllapot | None:
        return (self.coordinator.data or {}).get(self._sid)

    @property
    def available(self) -> bool:
        a = self._allapot
        if a is None and super().available and not getattr(self.coordinator, "_ujraszamol_kert", False):
            self.coordinator._ujraszamol_kert = True  # egyszer kérünk újraszámolást a hiányzó fiókhoz
            self.hass.async_create_task(self.coordinator.async_request_refresh())
        return super().available and a is not None and a.hiba is None and self.entity_description.elerheto(a)

    @property
    def native_value(self) -> Any:
        return self.entity_description.ertek(self._allapot) if self.available else None

    @property
    def native_unit_of_measurement(self) -> str | None:
        if self.entity_description.native_unit_of_measurement:
            return self.entity_description.native_unit_of_measurement
        a = self._allapot
        return self.entity_description.egyseg(a) if a else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        a = self._allapot
        if a is None:
            return None
        if a.hiba:
            return {"hiba": a.hiba}
        if not self.entity_description.elerheto(a):
            return None
        return self.entity_description.attr(a)


class ArgorbeSzenzor(FiokSzenzor):
    """Az árgörbe: a negyedórás pontok nem kerülnek a recorderbe (nagy és percenként változó attribútum)."""

    _unrecorded_attributes = frozenset({"pontok", "tol", "ig"})


class HaztartasOsszesen(CoordinatorEntity[RezsiKoordinator], SensorEntity):
    """A háztartás összes fiókjának eddigi vagy várható költsége."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = PENZNEM
    _attr_suggested_display_precision = 0

    def __init__(self, koord: RezsiKoordinator, entry: ConfigEntry, fajta: str, kategoria: str = "rezsi") -> None:
        super().__init__(koord)
        self._fajta = fajta  # eddig | varhato | esedekes
        self._kategoria = kategoria  # 2.10.0: rezsi | egyeb
        if kategoria == "rezsi":
            self._attr_translation_key = f"osszesen_{fajta}"
            self._attr_unique_id = f"{entry.entry_id}_osszesen_{fajta}"
        else:
            self._attr_translation_key = f"egyeb_{fajta}"
            self._attr_unique_id = f"{entry.entry_id}_egyeb_{fajta}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Rezsikövető",
            entry_type=DeviceEntryType.SERVICE,
        )

    def _reszek(self) -> dict[str, int]:
        return haztartas_reszek(self.coordinator, self._fajta, self._kategoria)

    @property
    def native_value(self) -> int | None:
        r = self._reszek()
        if self._kategoria == "egyeb":  # nincs egyéb fiók: nincs érték; van, de ebben a hónapban nincs része: 0
            van = any(fiok_kategoria(s.data) == "egyeb" for s in self.coordinator.fiokok().values())
            return (sum(r.values()) if r else 0) if van else None
        return sum(r.values()) if r else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"fiokok": self._reszek()}


class HaztartasFizetendo(CoordinatorEntity[RezsiKoordinator], SensorEntity):
    """Az otthon kifizetetlen számláinak összege – ugyanaz, mint az indítókártya „Fizetendő” száma. Attribútumban a
    lejárt rész, a legközelebbi határidő, az esedékes, de még nem számlázott összeg és a fiókonkénti bontás."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = PENZNEM
    _attr_suggested_display_precision = 0
    _attr_translation_key = "fizetendo"

    def __init__(self, koord: RezsiKoordinator, entry: ConfigEntry) -> None:
        super().__init__(koord)
        self._attr_unique_id = f"{entry.entry_id}_fizetendo"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    def _fiokok(self) -> list[dict[str, Any]] | None:
        # Újraindítás után a Díjnet-fizetések beolvasásáig nem mutatunk értéket (a fizetett számla is tartozásnak látszana).
        if self.coordinator.data is None or not getattr(self.coordinator, "dijnet_kesz", True):
            return None
        from .panel import fiok_fizetendok  # körkörös import nélkül

        return fiok_fizetendok(self.coordinator, date.today())

    @property
    def native_value(self) -> int | None:
        f = self._fiokok()
        return None if f is None else sum(x["nyitott_ft"] for x in f)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        f = self._fiokok() or []
        nyitott = [x for x in f if x["nyitott_ft"] > 0 or x["varhato_ft"] > 0]
        return {
            "szamlak_db": sum(x["nyitott_db"] for x in f),
            "lejart": sum(x["lejart_ft"] for x in f),
            "lejart_db": sum(x["lejart_db"] for x in f),
            "kovetkezo_hatarido": min((x["hatarido"] for x in f if x["hatarido"]), default=None),
            "meg_nem_szamlazott": sum(x["varhato_ft"] for x in f),
            "fiokok": {x["nev"]: {"fizetendo": x["nyitott_ft"], "lejart": x["lejart_ft"], "meg_nem_szamlazott": x["varhato_ft"]}
                       for x in nyitott},
            # 2.10.0: a fizetendő minden fiókot tartalmaz; itt kategória szerinti bontásban
            "kategoriak": {k: {"fizetendo": sum(x["nyitott_ft"] for x in f if x.get("kategoria", "rezsi") == k),
                               "lejart": sum(x["lejart_ft"] for x in f if x.get("kategoria", "rezsi") == k)}
                           for k in ("rezsi", "egyeb")},
        }


RESZSZAMLA_SZENZOROK = [
    ("mennyiseg", "Fogyasztás (időszak)"),
    ("koltseg_ft", "Költség (időszak)"),
    ("reszarany", "Részarány (időszak)"),
]


class ReszszamlaSzenzor(CoordinatorEntity[RezsiKoordinator], SensorEntity):
    """2.7.0: fogyasztói részszámla – a reszszamla_ha eredményéből; a hónap és az árak attribútumban."""

    _attr_has_entity_name = True

    def __init__(self, koord: RezsiKoordinator, sid: str, nev: str, kulcs: str, felirat: str) -> None:
        super().__init__(koord)
        self._sid, self._kulcs = sid, kulcs
        self._attr_unique_id = f"{sid}_reszszamla_{kulcs}"
        self._attr_name = felirat
        if kulcs == "koltseg_ft":
            self._attr_native_unit_of_measurement = "Ft"
            self._attr_device_class = SensorDeviceClass.MONETARY
            self._attr_state_class = SensorStateClass.TOTAL
        elif kulcs == "reszarany":
            self._attr_native_unit_of_measurement = "%"
            self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sid)}, name=nev, manufacturer="Rezsikövető", model="Fogyasztói részszámla",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _e(self) -> dict[str, Any]:
        return self.coordinator.reszszamla_allapot.get(self._sid) or {}

    @property
    def available(self) -> bool:
        return super().available and bool(self._e) and not self._e.get("hiba") and self._e.get(self._kulcs) is not None

    @property
    def native_unit_of_measurement(self) -> str | None:
        if self._kulcs == "mennyiseg":
            return self._e.get("egyseg")
        return self._attr_native_unit_of_measurement

    @property
    def native_value(self) -> Any:
        return self._e.get(self._kulcs)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        e = self._e
        return {k: e.get(k) for k in ("fiok", "idoszak", "honap_mennyiseg", "honap_koltseg_ft", "atlagar", "aktualis_ar",
                                      "fiok_mennyiseg", "forras", "hiba") if k in e}


SZIGET_SZENZOROK = [
    ("szerep:fogyasztas", "Fogyasztás (hónap)", "kWh"),
    ("szerep:pv", "PV-termelés (hónap)", "kWh"),
    ("szerep:akku_toltes", "Akku töltés (hónap)", "kWh"),
    ("szerep:akku_kisutes", "Akku kisütés (hónap)", "kWh"),
    ("szerep:halozat", "Hálózati vételezés (hónap)", "kWh"),
    ("szerep:generator", "Generátor (hónap)", "kWh"),
    ("onellatottsag", "Önellátottság (hónap)", "%"),
    ("halozati_reszarany", "Hálózati részarány (hónap)", "%"),
    ("minoseg", "Adatminőség", None),
]


class SzigetSzenzor(CoordinatorEntity[RezsiKoordinator], SensorEntity):
    """Szigetüzem (kísérleti): a folyó hónap értéke a sziget_ha eredményéből."""

    _attr_has_entity_name = True

    def __init__(self, koord: RezsiKoordinator, sid: str, nev: str, kulcs: str, felirat: str, egyseg: str | None) -> None:
        super().__init__(koord)
        self._sid, self._kulcs = sid, kulcs
        self._attr_unique_id = f"{sid}_sziget_{kulcs.replace(':', '_')}"
        self._attr_name = felirat
        self._attr_native_unit_of_measurement = egyseg
        if egyseg == "kWh":
            self._attr_device_class = SensorDeviceClass.ENERGY
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sid)}, name=nev, manufacturer="Rezsikövető", model="Szigetüzem (kísérleti)",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _honap(self) -> dict[str, Any] | None:
        a = self.coordinator.sziget_allapot.get(self._sid) or {}
        return (a.get("idoszakok") or {}).get("honap")

    @property
    def available(self) -> bool:
        return super().available and self._honap is not None

    @property
    def native_value(self) -> Any:
        h = self._honap
        if h is None:
            return None
        if self._kulcs.startswith("szerep:"):
            return (h.get("ertekek") or {}).get(self._kulcs.split(":")[1])
        return h.get(self._kulcs)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        h = self._honap
        # A közös mérési ablak kezdete (ha az időszakon belül indul): minden érték attól számol.
        return {"idoszak": f"{(h.get('kezdet') or h['tol'])[:10]} – {h['ig'][:10]}", "adatminoseg": h["minoseg"]} if h else None
