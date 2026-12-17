"""2.7.0: fogyasztói részszámla – egy fiókhoz rendelt almérő (fűtés, autótöltő, hőszivattyú, bojler) része a számlából.

Egy `reszszamla` típusú alárendelt bejegyzés: a szülő fiók és egy folyamatosan növekvő számláló-szenzor (pl. a HC
„Fűtés fogyasztása”, egy töltő kWh-mérője) ugyanabban a mértékegységben, mint a fiók mérője. Kiszámolja a folyó
számlázási időszakra és a folyó hónapra a mennyiséget, a fiók átlagárán (az eddigi időszak összege ÷ mennyisége,
alapdíjjal) a rá eső költséget, a fiók mennyiségéből vett részarányt, és a következő egység árát (aktuális ár).
A számláló visszaesése (csere, nullázás) nem fogyasztás: utána az új érték számít.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigSubentry

from .const import RESZSZAMLA

if TYPE_CHECKING:
    from .koordinator import FiokAllapot, RezsiKoordinator

_LOGGER = logging.getLogger(__name__)

CONF_FIOK = "fiok"
CONF_FORRAS = "forras"
_KWH = {"wh": Decimal("0.001"), "kwh": Decimal(1), "mwh": Decimal(1000)}
_M3 = {"m³": Decimal(1), "m3": Decimal(1), "l": Decimal("0.001"), "ft³": Decimal("0.0283168")}


def reszszamlak(koord: RezsiKoordinator) -> dict[str, ConfigSubentry]:
    subs = getattr(getattr(koord, "config_entry", None), "subentries", None) or {}
    return {sid: s for sid, s in subs.items() if s.subentry_type == RESZSZAMLA}


def szorzo(forras_egyseg: str | None, fiok_egyseg: str | None) -> Decimal | None:
    """a forrás egységéből a fiók egységébe; None, ha nem váltható (pl. kWh-mérő gázfiókhoz)."""
    f, c = str(forras_egyseg or "").strip().lower(), str(fiok_egyseg or "").strip().lower()
    for csoport in (_KWH, _M3):
        if f in csoport and c in csoport:
            return csoport[f] / csoport[c]
    return None


def novekmeny(sor: list[tuple[datetime, Decimal]], tol: datetime) -> Decimal:
    """a számláló növekménye tol óta; visszaesésnél (csere, nullázás) az új állás az addigi növekmény."""
    elotte = [v for t, v in sor if t <= tol]
    utana = [v for t, v in sor if t > tol]
    if not utana:
        return Decimal(0)
    elozo = elotte[-1] if elotte else utana[0]
    ossz = Decimal(0)
    for v in utana:
        ossz += v - elozo if v >= elozo else v
        elozo = v
    return ossz


def _f(x: Decimal | float | None, n: int = 3) -> float | None:
    return None if x is None else round(float(x), n)


def eredmeny(sub: ConfigSubentry, a: FiokAllapot | None, idoszak_m: Decimal | None, honap_m: Decimal | None,
             szorzo_: Decimal | None, fiok_nev: str | None) -> dict[str, Any]:
    alap: dict[str, Any] = {"nev": sub.title, "fiok": fiok_nev, "forras": sub.data.get(CONF_FORRAS)}
    if a is None or a.hiba:
        return alap | {"hiba": "a fióknak még nincs számolt adata" if a is None else a.hiba}
    if szorzo_ is None:
        return alap | {"hiba": f"a forrás mértékegysége nem egyezik a fiókéval ({a.egyseg})"}
    if idoszak_m is None:
        return alap | {"hiba": "a forrásnak még nincs adata"}
    ny = a.nyitott
    atlag = None
    if ny is not None and ny.eddig.mennyiseg and ny.eddig.mennyiseg > 0:
        atlag = Decimal(ny.eddig.osszesen_ft) / Decimal(ny.eddig.mennyiseg)
    fiok_m = Decimal(ny.eddig.mennyiseg) if ny is not None and ny.eddig.mennyiseg else None
    idoszak_m, honap_m = idoszak_m * szorzo_, (honap_m or Decimal(0)) * szorzo_
    return alap | {
        "hiba": None, "egyseg": a.egyseg,
        "idoszak": [a.tol.isoformat(), a.ig.isoformat()] if a.tol and a.ig else None,
        "mennyiseg": _f(idoszak_m), "honap_mennyiseg": _f(honap_m),
        "atlagar": _f(atlag), "aktualis_ar": _f(a.aktualis_ar),
        "koltseg_ft": None if atlag is None else int(round(idoszak_m * atlag)),
        "honap_koltseg_ft": None if atlag is None else int(round(honap_m * atlag)),
        "reszarany": _f(min(idoszak_m / fiok_m * 100, Decimal(100)), 1) if fiok_m and fiok_m > 0 else None,
        "fiok_mennyiseg": _f(fiok_m),
    }


async def szamol(koord: RezsiKoordinator, sub: ConfigSubentry, kimenet: dict[str, Any], most: datetime) -> dict[str, Any]:
    fsid, eid = sub.data.get(CONF_FIOK), sub.data.get(CONF_FORRAS)
    fiok_sub = koord.fiokok().get(fsid)
    a = kimenet.get(fsid)
    allapot = koord.hass.states.get(eid) if eid else None
    sz = szorzo(allapot.attributes.get("unit_of_measurement") if allapot else None, a.egyseg if a else None)
    idoszak_m = honap_m = None
    if a is not None and not a.hiba and sz is not None and a.tol:
        tol = datetime.combine(a.tol, datetime.min.time()) if isinstance(a.tol, date) else a.tol
        honap = datetime.combine(most.date().replace(day=1), datetime.min.time())
        sor = await koord._sorozat(eid, min(tol, honap), most)  # noqa: SLF001
        if sor:
            idoszak_m, honap_m = novekmeny(sor, tol), novekmeny(sor, honap)
    return eredmeny(sub, a, idoszak_m, honap_m, sz, fiok_sub.title if fiok_sub else None)


async def szamol_mind(koord: RezsiKoordinator, kimenet: dict[str, Any], most: datetime) -> dict[str, dict[str, Any]]:
    ki: dict[str, dict[str, Any]] = {}
    for sid, sub in reszszamlak(koord).items():
        try:
            ki[sid] = await szamol(koord, sub, kimenet, most)
        except Exception as err:  # noqa: BLE001 – egy részszámla hibája ne állítsa meg a fiókokat
            _LOGGER.exception("%s: részszámla nem számolható", sub.title)
            ki[sid] = {"nev": sub.title, "hiba": str(err)}
    return ki
