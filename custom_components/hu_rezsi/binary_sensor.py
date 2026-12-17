"""2.6.0: „Most olcsó” – időben változó áru villanyfióknál (A2, D) igaz, ha a mostani negyedóra ára a következő
24 óra legolcsóbb negyedébe esik (sensor.olcso_allapot). Automatizálásnak: mosógép, bojler, töltő indítása."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DIJSZABAS, CONF_KOZMU, DOMAIN
from .eszkoznev import fiok_eszkoznev
from .koordinator import RezsiKoordinator
from .sensor import ABLAK_DIJSZABASOK, olcso_allapot


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    koord: RezsiKoordinator = entry.runtime_data
    for sid, sub in koord.fiokok().items():
        if sub.data.get(CONF_KOZMU) == "villany" and sub.data.get(CONF_DIJSZABAS) in ABLAK_DIJSZABASOK:
            async_add_entities([MostOlcso(koord, sid, fiok_eszkoznev(hass, entry, sub.title))], config_subentry_id=sid)


class MostOlcso(CoordinatorEntity[RezsiKoordinator], BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "most_olcso"

    def __init__(self, koord: RezsiKoordinator, sid: str, nev: str) -> None:
        super().__init__(koord)
        self._sid = sid
        self._attr_unique_id = f"{sid}_most_olcso"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, sid)}, name=nev, manufacturer="Rezsikövető",
                                            entry_type=DeviceEntryType.SERVICE)

    def _allapot(self) -> dict[str, Any] | None:
        a = (self.coordinator.data or {}).get(self._sid)
        return olcso_allapot(a) if a is not None and a.argorbe else None

    @property
    def available(self) -> bool:
        return super().available and self._allapot() is not None

    @property
    def is_on(self) -> bool | None:
        x = self._allapot()
        return None if x is None else x["olcso"]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        x = self._allapot()
        return None if x is None else {k: v for k, v in x.items() if k != "olcso"}
