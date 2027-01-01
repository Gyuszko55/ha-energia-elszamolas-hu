"""2.5.0: géppel olvasható összesítés – a `hu_rezsi.osszesites` szolgáltatás válasza.

Egy hívásra háztartásonként és fiókonként az eddigi és várható költség, az egységár (kedvezményes / keret feletti), a
hátralévő keret, a következő számla és a kifizetetlen összeg. Belépési pont más integrációknak, irányítópultnak,
scripteknek és hangvezérlésnek: nem kell húsz szenzort egyenként lekérdezni. Csak olvas, semmit nem módosít.

A háztartás-összegek ugyanabból a függvényből jönnek, mint a háztartás „Rezsi eddig / várható / esedékes” szenzorai.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from .beallitas import fix_dijas, kategoria as fiok_kategoria, tetelekbol
from .const import CONF_KOZMU, CONF_UTALAS_NAP, DOMAIN, RESZSZAMLA


def honapok(a: Any) -> int:
    """Hány hónapos az elszámolási időszak (negyedévnél 3)."""
    return max(1, (a.ig.year - a.tol.year) * 12 + a.ig.month - a.tol.month)


def nem_szamlazott(a: Any) -> int:
    """Esedékes, de még nem számlázott összeg: e havi várható számla + úton lévő számlák (a panel „még nem érkezett” sora)."""
    if not a:
        return 0
    return int((a.esedekes or {}).get("e_havi_varhato") or 0) + sum(int(x.get("osszeg") or 0) for x in (a.uton_szamlak or []))


def _megszunt(koord: Any, sid: str) -> dict[str, Any] | None:
    """A fiók lezárása ({datum, allas}), ha megszüntették."""
    tarolo = getattr(koord, "tarolo", None)
    return tarolo.fiok(sid).get("megszunt") if tarolo else None


def _utalas_nap(koord: Any, sid: str) -> int | None:
    sub = koord.fiokok().get(sid) if hasattr(koord, "fiokok") else None
    return (sub.data.get(CONF_UTALAS_NAP) if sub else None) or None


def e_havi_nem_szamlazott(koord: Any, sid: str, a: Any, szl: dict[str, Any], ma: date,
                          allapotok: dict[str, Any] | None = None) -> dict[str, Any]:
    """2.17.0: a még nem érkezett számlák közül az e hónapra esők (varhato_szamlak.varhato_honap): {varhato_ft: az
    esedékes következő számla, uton: a lezárt, még nem számlázott időszakok zárónapjai, osszesen}. A többi a következő
    hónapé (_jovo_varhato). Ismeretlen kelténél a mostani hónap."""
    from .varhato_szamlak import szamla_keses, szamlas_honapok, varhato_hatarido, varhato_honap  # körkörös import nélkül

    if not a:
        return {"varhato_ft": 0, "uton": [], "osszesen": 0}
    nap = _utalas_nap(koord, sid)
    foglalt = szamlas_honapok(szl, allapotok or {}, ma, _megszunt(koord, sid))

    def e_havi(kelte: Any) -> bool:
        k = date.fromisoformat(str(kelte)[:10]) if kelte else ma
        return varhato_honap(k, varhato_hatarido(k, szl, ma, nap), ma, foglalt) == ma.strftime("%Y-%m")

    es = a.esedekes or {}
    varhato = int(es.get("e_havi_varhato") or 0)
    if varhato and not e_havi(es.get("kovetkezo_datum")):
        varhato = 0
    keses = timedelta(days=szamla_keses(szl))
    uton = [x for x in (a.uton_szamlak or [])
            if e_havi(date.fromisoformat(str(x["ig"])[:10]) + keses if x.get("ig") else None)]
    return {"varhato_ft": varhato, "uton": [str(x["ig"])[:10] for x in uton if x.get("ig")],
            "osszesen": varhato + sum(int(x.get("osszeg") or 0) for x in uton)}


def penztar_fiok(koord: Any, sid: str, a: Any, ma: date, gyorsitotar: bool = False) -> dict[str, Any]:
    """2.14.0: a fiók mostani hónapja pénztárkönyv szerint (penztar.honap): az e hónapban kifizetett, a még
    kifizetetlen és a még nem érkezett számlák. gyorsitotar: számolásonként (koord.data) egyszer – a szenzoroknak (a
    panel mindig frissen kéri: a kézi „Fizetve” jelölés a háttérszámolás előtt is látszódjon)."""
    from . import penztar, szamlak as szamlak_mod  # körkörös import nélkül

    data = getattr(koord, "data", None)
    tar = getattr(koord, "_penztar_tar", None) if gyorsitotar else None
    if tar is None or tar[0] is not data or tar[1] != ma:
        tar = (data, ma, {})  # a számolás eredményének objektuma (nem az id-je: az újra kiosztható)
        if gyorsitotar:
            try:
                koord._penztar_tar = tar
            except AttributeError:
                pass
    if sid in tar[2]:
        return tar[2][sid]
    tarolo = getattr(koord, "tarolo", None)
    szl = koord.javitott_szamlak(sid) if hasattr(koord, "javitott_szamlak") else ((tarolo.fiok(sid).get("szamlak") or {}) if tarolo else {})
    try:
        allapotok = koord.fizetes_allapotok(sid) if hasattr(koord, "fizetes_allapotok") else {}
    except Exception:  # noqa: BLE001 – a fizetési állapot hibája ne vigye el az összesítést
        allapotok = {}
    nsz = e_havi_nem_szamlazott(koord, sid, a, szl, ma, allapotok)
    ki = penztar.honap(szl, allapotok, ma, szamlak_mod.ervenytelenek(szl), nsz["osszesen"], _megszunt(koord, sid))
    ki |= {"varhato_ft": nsz["varhato_ft"], "uton": nsz["uton"]}
    tar[2][sid] = ki
    return ki


def haztartas_reszek(koord: Any, fajta: str, kategoria: str | None = "rezsi") -> dict[str, int]:
    """A háztartás fiókjainak havi része (eddig | varhato | esedekes), fióknév szerint – a háztartás-szenzorok forrása.
    2.10.0: csak az adott kategória (rezsi | egyeb) fiókjai; None: mind. 2.14.0: az „esedekes” pénztárkönyv szerint
    (penztar_fiok): az e hónapban kifizetett + a kifizetetlen + a még nem érkezett számlák."""
    out: dict[str, int] = {}
    for sid, a in (koord.data or {}).items():
        sub = koord.fiokok().get(sid)
        if kategoria is not None and (fiok_kategoria(sub.data) if sub else "rezsi") != kategoria:
            continue
        if fajta == "esedekes":
            p = penztar_fiok(koord, sid, a, date.today(), gyorsitotar=True)
            if p["osszesen"] or p["kifizetett"] or p["nyitott"]:
                out[sub.title if sub else sid] = p["osszesen"]
            continue
        if sub and tetelekbol(sub.data):  # 07b: tételes fiók – nincs nyitott időszak, az e havi esedékes tételek
            out[sub.title] = (a.esedekes or {}).get("e_havi_osszesen", 0)
            continue
        if a.nyitott is None:
            continue
        e = a.nyitott.eddig if fajta == "eddig" else a.nyitott.varhato
        # Havi összesítő: átalánynál a fizetendő (napra leosztva), egyébként a költség; a több hónapos
        # (pl. negyedéves) időszakból a havi rész.
        if sub and fix_dijas(sub.data):
            # Fix díjas (pl. negyedéves szemétszállítás): csak az esedékesség hónapjában, a teljes összeggel.
            out[sub.title] = (a.esedekes or {}).get("e_havi_osszesen", 0)
        elif a.atalany:
            out[sub.title if sub else sid] = a.atalany["eddig" if fajta == "eddig" else "havi"]
        else:
            out[sub.title if sub else sid] = int(round(e.osszesen_ft / honapok(a)))
    return out


def _f(x: Decimal | float | None, jegy: int = 2) -> float | None:
    return None if x is None else round(float(x), jegy)


def _ho_plusz(ho: str, n: int) -> str:
    """ÉÉÉÉ-HH n hónappal később (n < 0: korábban)."""
    e, h = int(ho[:4]), int(ho[5:7]) - 1 + n
    return f"{e + h // 12:04d}-{h % 12 + 1:02d}"


def _honap_param(honap: str | None, ma: date) -> str:
    """A kért hónap (ÉÉÉÉ-HH); üresen a mostani. Legfeljebb a következő hónap (a későbbiről még nincs mit mondani)."""
    most = ma.strftime("%Y-%m")
    if not honap:
        return most
    h = str(honap).strip()[:7]
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", h):
        raise ServiceValidationError(f"A hónap ÉÉÉÉ-HH alakú legyen (pl. {most}): {honap}")
    if h > _ho_plusz(most, 1):
        raise ServiceValidationError(f"Legfeljebb a következő hónap kérhető ({_ho_plusz(most, 1)}).")
    return h


def _szamlak_allapotok(koord: Any, sid: str) -> tuple[dict[str, Any], dict[str, Any]]:
    tarolo = getattr(koord, "tarolo", None)
    szl = koord.javitott_szamlak(sid) if hasattr(koord, "javitott_szamlak") else ((tarolo.fiok(sid).get("szamlak") or {}) if tarolo else {})
    try:
        allapotok = koord.fizetes_allapotok(sid) if hasattr(koord, "fizetes_allapotok") else {}
    except Exception:  # noqa: BLE001 – a fizetési állapot hibája ne vigye el az összesítést
        allapotok = {}
    return szl, allapotok


def legelso_honap(koord: Any, sid: str, ma: date) -> str | None:
    """2.15.0: a fiók legkorábbi pénztári hónapja (a kártya eddig lapozhat vissza)."""
    from . import penztar, szamlak as szamlak_mod  # körkörös import nélkül

    szl, allapotok = _szamlak_allapotok(koord, sid)
    kihagy, veg = szamlak_mod.ervenytelenek(szl), _megszunt(koord, sid)
    hok = [h for k, x in szl.items() if (k not in kihagy or penztar.fizetett_sztorno(x, allapotok.get(k))) and x.get("kelte")
           for h in [penztar.besorolas(x, allapotok.get(k), ma, veg)[0]] if h]
    return min(hok) if hok else None


def _jovo_varhato(f: dict[str, Any], szl: dict[str, Any], ma: date, ho: str, utalas_nap: int | None = None,
                  allapotok: dict[str, Any] | None = None, megszunt: dict[str, Any] | None = None) -> tuple[int, str | None]:
    """A következő hónap még nem érkezett számlái (a számlakimutatás várható számláiból, havi_varhato: az
    ütem szerinti hónap, a túlfizetés levonásával). Havi ütemű fióknál, ha a mostani hónap számlája is még csak várható, a következő hónapé ugyanannyi."""
    from .varhato_szamlak import havi_varhato  # körkörös import nélkül

    lista = [x for x in havi_varhato(f, szl, allapotok or {}, ma, utalas_nap, megszunt) if x["forras"] != "elszamolas"]
    benne = [x for x in lista if x["honap"] == ho]
    if benne:
        return sum(int(x["osszeg"]) for x in benne), min(x["kelte"] for x in benne)
    ut = f.get("utem") or {}
    havi = int(ut.get("szamlazas_honap") or 0) == 1 and not ut.get("szamlazas_nap")
    most = [x for x in lista if x["honap"] == _ho_plusz(ho, -1)]
    if havi and most and not f.get("megszunt"):
        x = most[0]
        nap = min(int(x["kelte"][8:10]), 28)
        dij = x.get("osszeg_brutto") or (f.get("esedekes") or {}).get("kovetkezo_osszeg_brutto") or x["osszeg"]  # a túlfizetés egyszer számít
        return int(dij), f"{_ho_plusz(x['kelte'][:7], 1)}-{nap:02d}"
    return 0, None


def targyho(koord: Any, sid: str, a: Any, ma: date, ho: str | None = None, fiok_adat: Any = None) -> dict[str, Any] | None:
    """A hónap (alapból a mai nap hónapja) számlái a fiókban, pénztárkönyv szerint (2.15.0 – a 2.14.0 óta ez a havi
    kiadás szemlélete, a kártya is így mutassa): a hónapban kifizetett, a kifizetetlen (a határidő hónapjában; lejártan a mostaniban) és a
    hónapban várható, még nem érkezett összeg. Múlt hónapnál nincs várható (ami nem érkezett meg, az nem kiadás);
    a következő hónapnál a már kiállított (pl. előre elkészült tételdíj) és a várható számlák. Stornó és (ki nem
    fizetett) sztornózott számla nem számít. fiok_adat: a panel fiókadata (a következő hónap várható számláihoz) – hívható, lustán."""
    from . import penztar, szamlak as szamlak_mod  # körkörös import nélkül

    most = ma.strftime("%Y-%m")
    ho = ho or most
    es = (a.esedekes if a is not None else None) or {}
    szl, allapotok = _szamlak_allapotok(koord, sid)
    kihagy, veg = szamlak_mod.ervenytelenek(szl), _megszunt(koord, sid)
    szamlak = []
    for k, x in szl.items():
        al = allapotok.get(k) or {}
        if (k in kihagy and not penztar.fizetett_sztorno(x, al)) or not x.get("kelte"):
            continue
        h, jelleg = penztar.besorolas(x, al, ma, veg)
        if h != ho:
            continue
        fizetve = jelleg in ("kifizetve", "feltetelezett")
        sor = {"kelte": str(x["kelte"])[:10], "osszeg_ft": penztar._osszeg(x, al), "hatarido": al.get("hatarido") or x.get("hatarido"),
               "fizetve": fizetve, "fizetve_datum": al.get("datum") if jelleg == "kifizetve" else None,
               "fizetve_forras": al.get("forras"), "nincs_fizetendo": jelleg == "nincs_fizetendo",
               "lejart": bool(al.get("lejart")) and not fizetve}
        if jelleg == "feltetelezett":
            sor["feltetelezett"] = True  # régi, jelöletlen számla: kifizetettnek vesszük (lásd penztar.NAPOK)
        if x.get("forras") == "tetel":  # 2.11.1: előfizetéses tétel – a tétel neve és kulcsa (a kártya tételsoraihoz)
            sor |= {"nev": x.get("nev"), "tetel": x.get("tetel")}
        szamlak.append(sor)
    szamlak.sort(key=lambda s: (s["kelte"], s["osszeg_ft"]))
    varhato, vdatum, elmaradt = 0, None, False
    if ho == most:
        varhato = e_havi_nem_szamlazott(koord, sid, a, szl, ma, allapotok)["osszesen"]
        kd = es.get("kovetkezo_datum")
        vdatum = (kd.isoformat() if hasattr(kd, "isoformat") else kd) if varhato else None
        elmaradt = bool(es.get("elmaradt")) and varhato > 0
    elif ho > most and a is not None and not getattr(a, "hiba", None):
        f = fiok_adat() if callable(fiok_adat) else fiok_adat
        if f:
            try:
                varhato, vdatum = _jovo_varhato(f, szl, ma, ho, _utalas_nap(koord, sid), allapotok, veg)
            except Exception:  # noqa: BLE001 – a becslés hiánya ne vigye el az összesítést
                varhato, vdatum = 0, None
    if not szamlak and not varhato and not es:
        return None
    return {"ho": ho, "szamlak": szamlak, "varhato_ft": varhato, "varhato_datum": vdatum, "elmaradt": elmaradt}


def _fiok(sid: str, sub: Any, a: Any, fiz: dict[str, Any] | None, th: dict[str, Any] | None = None,
          tetelek: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """tetelek: a tételes fiók tételei a kért (nem a mostani) hónapra; None: a mostani."""
    from .sensor import _keret_egyseg, argorbe_attr, keret_mert  # körkörös import nélkül

    ki: dict[str, Any] = {"sid": sid, "nev": sub.title, "kozmu": sub.data.get(CONF_KOZMU), "kategoria": fiok_kategoria(sub.data)}
    if fiz:
        ki |= {"fizetendo_ft": fiz["nyitott_ft"], "lejart_ft": fiz["lejart_ft"], "hatarido": fiz["hatarido"],
               "meg_nem_szamlazott_ft": fiz["varhato_ft"]}
    if a is None:
        return ki | {"hiba": "még nincs számolt adat"}
    if a.hiba:
        return ki | {"hiba": a.hiba}
    ki |= {"egyseg": a.egyseg, "megszunt": bool(a.megszunt)}
    ny = a.nyitott
    if ny is not None:
        ki |= {
            "idoszak": [a.tol.isoformat(), a.ig.isoformat()] if a.tol and a.ig else None,
            "eddig_ft": int(ny.eddig.osszesen_ft), "varhato_ft": int(ny.varhato.osszesen_ft),
            "eddig_mennyiseg": _f(ny.eddig.mennyiseg, 3), "varhato_mennyiseg": _f(ny.varhato.mennyiseg, 3),
        }
    if a.aktualis_ar is not None:
        ki["aktualis_ar"] = _f(a.aktualis_ar, 3)
        r = a.ar_reszletek or {}
        if r:
            ki["kedvezmenyes_ar"] = _f(r["kedvezmenyes"], 3)
            if r["keretes"]:
                ki["piaci_ar"] = _f(r["piaci"], 3)
    if ny is not None and ny.hatralevo_keret is not None:
        ki |= {"hatralevo_keret": _f(ny.hatralevo_keret, 1), "keret_egyseg": _keret_egyseg(a),
               "varhato_keretatlepes": ny.varhato_keretatlepes.isoformat() if ny.varhato_keretatlepes else None}
        ki |= keret_mert(a)
    if a.argorbe:  # 2.6.0: villanyfióknál a mostani negyedóra ára és a következő 24 óra tartománya (a görbe: a szenzoron)
        g = argorbe_attr(a)
        if g["pontok"]:
            ki["argorbe"] = {"most": g["pontok"][0]["ar"], "forras": g["forras"], "min_24h": g["min_24h"],
                             "max_24h": g["max_24h"], "atlag_24h": g["atlag_24h"], "ig": g["ig"]}
    es = a.esedekes or {}
    if es.get("kovetkezo_datum") or es.get("kovetkezo_osszeg"):
        kd = es.get("kovetkezo_datum")
        ki["kovetkezo_szamla"] = {"datum": kd.isoformat() if hasattr(kd, "isoformat") else kd,
                                  "osszeg_ft": es.get("kovetkezo_osszeg")}
    if a.egyenleg is not None:
        ki["varhato_eves_egyenleg_ft"] = int(a.egyenleg.varhato_egyenleg)
    if th is not None:
        ki["targyho"] = th
    if getattr(a, "tetelek", None) is not None:  # 2.11.1: tételes (előfizetéses) fiók – a tételek, a havi és az éves díj
        ki["tetelek"] = [{k: v for k, v in t.items() if k != "sid"} for t in (a.tetelek if tetelek is None else tetelek)]
        ki["havi_dij_ft"] = sum(t["havi_ft"] or 0 for t in a.tetelek)
        ki["eves_dij_ft"] = sum(t["eves_ft"] or 0 for t in a.tetelek)
    return ki


def osszesites(hass: HomeAssistant, otthon: str | None = None, ma: date | None = None, honap: str | None = None) -> dict[str, Any]:
    """A szolgáltatás válasza. `otthon`: a háztartás neve vagy entry_id-ja (kis- és nagybetű mindegy); üresen mind.
    `honap` (2.15.0, ÉÉÉÉ-HH): a fiókok „targyho” része erre a hónapra (múlt hónap, vagy legfeljebb a következő);
    2.17.0-tól az előfizetéses fiók tételei is; a többi mező mindig a mai állapot."""
    from .panel import fiok_fizetendok  # körkörös import nélkül

    ma = ma or date.today()
    ho = _honap_param(honap, ma)
    hazak, kesz = [], True
    for entry in hass.config_entries.async_entries(DOMAIN):
        if otthon and otthon.strip().casefold() not in (entry.title.casefold(), entry.entry_id.casefold()):
            continue
        if entry.state is not ConfigEntryState.LOADED:
            kesz = False
            hazak.append({"entry_id": entry.entry_id, "nev": entry.title, "hiba": "a háztartás nincs betöltve", "fiokok": []})
            continue
        koord = entry.runtime_data
        kesz = kesz and koord.data is not None and getattr(koord, "dijnet_kesz", True)
        fiz = {x["sid"]: x for x in fiok_fizetendok(koord, ma)} if koord.data is not None else {}
        def adat(sid: str, sub: Any) -> Any:
            from .panel import _fiok_adat  # körkörös import nélkül

            return lambda: _fiok_adat(hass, koord, sid, sub)

        def honap_tetelei(sid: str) -> Any:
            a = (koord.data or {}).get(sid)
            if ho == ma.strftime("%Y-%m") or a is None or getattr(a, "tetelek", None) is None:
                return None
            return koord.tetelek_honapja(sid, ho, ma)

        fiokok = [_fiok(sid, sub, (koord.data or {}).get(sid), fiz.get(sid),
                        targyho(koord, sid, (koord.data or {}).get(sid), ma, ho, adat(sid, sub)), honap_tetelei(sid))
                  for sid, sub in koord.fiokok().items()]
        elso = [h for sid in koord.fiokok() if (h := legelso_honap(koord, sid, ma))]
        # 2.7.0: a fiókok részszámlái (fűtés, töltő…) a fiók alatt
        for sub_sid, rsub in (getattr(getattr(koord, "config_entry", None), "subentries", None) or {}).items():
            if rsub.subentry_type == RESZSZAMLA:
                r = (getattr(koord, "reszszamla_allapot", {}) or {}).get(sub_sid)
                for f in fiokok:
                    if f["sid"] == rsub.data.get("fiok") and r:
                        f.setdefault("reszszamlak", []).append({"sid": sub_sid, **r})
        # 2.10.0: az eddig / várható / esedékes csak a rezsi; az egyéb kiadás (hitel, lízing, üzemanyag) külön. A fizetendő,
        # a lejárt és a határidő minden fiókra szól (a befizetendő számla kategóriától függetlenül befizetendő).
        eddig, varhato, esedekes = (haztartas_reszek(koord, f) for f in ("eddig", "varhato", "esedekes"))
        van_egyeb = any(fiok_kategoria(sub.data) == "egyeb" for sub in koord.fiokok().values())
        egyeb = {f: haztartas_reszek(koord, f, "egyeb") for f in ("eddig", "varhato", "esedekes")} if van_egyeb else {}
        hazak.append({
            "entry_id": entry.entry_id, "nev": entry.title,
            "eddig_ft": sum(eddig.values()) if eddig else None,
            "varhato_ft": sum(varhato.values()) if varhato else None,
            "esedekes_ft": sum(esedekes.values()) if esedekes else None,
            **{f"egyeb_{f}_ft": (sum(egyeb[f].values()) if egyeb.get(f) else (0 if van_egyeb else None))
               for f in ("eddig", "varhato", "esedekes")},
            "fizetendo_ft": sum(x.get("fizetendo_ft", 0) for x in fiokok),
            "lejart_ft": sum(x.get("lejart_ft", 0) for x in fiokok),
            "kovetkezo_hatarido": min((x["hatarido"] for x in fiokok if x.get("hatarido")), default=None),
            # 2.15.0: a hónapok, amelyek közt a kártya lapozhat (a legelső pénztári hónaptól a következőig)
            "honapok": {"tol": min(elso, default=ma.strftime("%Y-%m")), "ig": _ho_plusz(ma.strftime("%Y-%m"), 1)},
            "fiokok": fiokok,
        })
    if otthon and not hazak:
        raise ServiceValidationError(f"Nincs ilyen nevű háztartás: {otthon}")
    return {"ma": ma.isoformat(), "honap": ho, "kesz": kesz, "haztartasok": hazak}
