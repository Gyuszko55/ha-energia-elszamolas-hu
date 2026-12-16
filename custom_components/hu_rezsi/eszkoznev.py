"""A fiókok eszközneve: több háztartásnál a háztartás neve is elé kerül („Otthon – Gáz”).

Így az azonos nevű fiókok (pl. két háztartás „Gáz” fiókja) a műveletek fiókválasztójában, az eszközlistában
és az entitások nevében is megkülönböztethetők. Egy háztartásnál a név a fiók neve marad. A felhasználó által
a HA-ban adott eszköznév (name_by_user) elsőbbséget élvez, azt nem bántjuk.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import DOMAIN

ELVALASZTO = " – "


def eszkoznev(haztartas: str, fiok: str, tobb_haztartas: bool) -> str:
    """A fiók eszközének neve; több háztartásnál a háztartás neve előtaggal."""
    if not tobb_haztartas or not (haztartas or "").strip():
        return fiok
    return f"{haztartas.strip()}{ELVALASZTO}{fiok}"


def _haztartasok(hass: HomeAssistant, kiveve: str | None = None) -> list[Any]:
    return [e for e in hass.config_entries.async_entries(DOMAIN, include_ignore=False) if e.entry_id != kiveve]


def tobb_haztartas(hass: HomeAssistant, kiveve: str | None = None) -> bool:
    return len(_haztartasok(hass, kiveve)) > 1


def fiok_eszkoznev(hass: HomeAssistant, entry: Any, fiok: str) -> str:
    return eszkoznev(entry.title, fiok, tobb_haztartas(hass))


def nevek_frissitese(hass: HomeAssistant, kiveve: str | None = None) -> int:
    """Minden háztartás fiók-eszközének nevét a mostani háztartás-számhoz igazítja (pl. egy második háztartás
    felvétele vagy törlése, illetve átnevezése után). Visszaadja, hány eszköz neve változott."""
    reg = dr.async_get(hass)
    haztartasok = _haztartasok(hass, kiveve)
    tobb = len(haztartasok) > 1
    valtozott = 0
    for entry in haztartasok:
        fiokok = {sid: sub.title for sid, sub in entry.subentries.items()}
        for eszkoz in dr.async_entries_for_config_entry(reg, entry.entry_id):
            sid = next((i[1] for i in eszkoz.identifiers if i[0] == DOMAIN and i[1] in fiokok), None)
            if sid is None:
                continue  # a háztartás saját eszköze (összesítők): neve a háztartás neve marad
            uj = eszkoznev(entry.title, fiokok[sid], tobb)
            if eszkoz.name != uj:
                reg.async_update_device(eszkoz.id, name=uj)
                valtozott += 1
    return valtozott
