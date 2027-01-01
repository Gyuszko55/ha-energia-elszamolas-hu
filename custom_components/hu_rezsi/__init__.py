"""Rezsikövető – magyar lakossági rezsi-elszámolás Home Assistanthoz (tájékoztató jellegű)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from datetime import timedelta
from pathlib import Path

from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType

from homeassistant.components import persistent_notification

from .beallitas import kategoria as fiok_kategoria
from .const import CONF_KATEGORIA, DOMAIN, PLATFORMS, TETEL
from .d_arak import HUPX_UJRA_PERC, DArak
from .koordinator import RezsiKoordinator
from . import eszkoznev, hatarido_ertesites, mentes_ha, panel_beallitas
from .email_ha import EmailFigyelo, issue_id
from .panel import regisztral_panel
from .szolgaltatasok import regisztral
from .tar import dijszabas_tar
from .tarolo import Tarolo

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type RezsiConfigEntry = ConfigEntry[RezsiKoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    regisztral(hass)
    await panel_beallitas.betolt(hass)  # a panel integráció szintű beállításai (pl. automatikus bezárás)
    from . import sablon, szamlak  # noqa: PLC0415

    # Számlasablonok (2.3.0b2): a beépített beolvasók után ezek olvassák az ismeretlen szolgáltatók számláit.
    szamlak.SABLONOK[:] = await hass.async_add_executor_job(sablon.osszes_betolt, hass.config.config_dir)
    # D árszabás: az MVM negyedórás rugalmas árlistája (közös minden otthonnak) és a még közzé nem tett napok
    # HUPX-ból számolt ára. Indulás után, majd 3 óránként ellenőrzi (az MVM-lista letöltése naponta legfeljebb egyszer,
    # a másnapi HUPX-ár délután jelenik meg); új árnál minden otthon újraszámol.
    d_arak = DArak(hass)
    await d_arak.betolt()
    hass.data.setdefault(DOMAIN, {})["d_arak"] = d_arak
    # 2.13.0: MNB-devizaárfolyam a devizás előfizetési tételekhez (közös minden otthonnak; lekérés csak ha kell)
    from .arfolyam import Arfolyamok  # noqa: PLC0415

    arfolyamok = Arfolyamok(hass)
    await arfolyamok.betolt()
    hass.data[DOMAIN]["arfolyam"] = arfolyamok

    d_ujra: list[CALLBACK_TYPE] = []  # a függő újrapróbálás lemondója (legfeljebb egy)

    async def _d_frissit(_most: object = None, proba: int = 0) -> None:
        while d_ujra:
            d_ujra.pop()()
        uj = await d_arak.frissit()
        uj_hupx = await d_arak.hupx_frissit()
        if d_arak.hupx_hibas and proba < len(HUPX_UJRA_PERC):  # 2.17.3: átmeneti hiba után hamarabb, mint 3 óra
            async def _megint(most: object) -> None:
                d_ujra.clear()
                await _d_frissit(most, proba + 1)

            d_ujra.append(async_call_later(hass, HUPX_UJRA_PERC[proba] * 60, _megint))
        if uj_hupx or uj:
            for entry in hass.config_entries.async_entries(DOMAIN):
                if koord := getattr(entry, "runtime_data", None):
                    await koord.async_request_refresh()

    async def _indulaskor(_hass: HomeAssistant) -> None:
        hass.async_create_background_task(_d_frissit(), "hu_rezsi D-árlista")

    async_at_started(hass, _indulaskor)
    await hatarido_ertesites.indit(hass)  # mobil-értesítés a fizetési határidő előtt + „van befizetendő számlám?”
    mentes_ha.utemezo_indit(hass)  # a Rezsikövető ütemezett mentése (beállítás: panel → Mentés és visszaállítás)
    async_track_time_interval(hass, _d_frissit, timedelta(hours=3))
    return True


async def kategoria_ertesites(hass: HomeAssistant, entry: ConfigEntry, koord: RezsiKoordinator) -> bool:
    """2.10.0: egyszeri értesítés, ha a háztartásban van olyan fiók, amely a típusa miatt mostantól nem rezsi (hitel,
    lízing, üzemanyag) és nincs kifejezetten beállítva. Tárolt jelzővel egyszer; True, ha most értesített."""
    if koord.tarolo.adat.get("kategoria_ertesitve"):
        return False
    nevek = [sub.title for sub in koord.fiokok().values()
             if CONF_KATEGORIA not in sub.data and fiok_kategoria(sub.data) == "egyeb"]
    if not nevek:
        return False
    persistent_notification.async_create(
        hass,
        f"A Rezsikövető 2.10.0-tól a hitel, a lízing és az üzemanyagkártya nem számít rezsinek. Ezért {', '.join(nevek)} "
        "összege a rezsiösszegek (eddig, várható, esedékes) helyett külön, „Egyéb kiadások” néven látszik. A Fizetendő "
        "továbbra is minden számlát tartalmaz. Ha valamelyiket mégis a rezsihez számolnád, a fiók beállításában (Elszámolás "
        "lépés, „Beleszámít a rezsibe”) visszakapcsolhatod.",
        title=f"Rezsikövető – {entry.title}: egyéb kiadások külön",
        notification_id=f"{DOMAIN}_kategoria_{entry.entry_id}",
    )
    koord.tarolo.adat["kategoria_ertesitve"] = True
    await koord.tarolo.ment()
    return True


async def async_setup_entry(hass: HomeAssistant, entry: RezsiConfigEntry) -> bool:
    # Visszaállított otthon első indulása: a mentés adatai a koordinátor előtt kerülnek a tárolóba.
    await mentes_ha.befejezes(hass, entry)
    tar = await dijszabas_tar(hass)
    tarolo = Tarolo(hass, entry.entry_id)
    await tarolo.betolt()
    koord = RezsiKoordinator(hass, entry, tar, tarolo)
    if hass.state is CoreState.running:
        await koord.async_config_entry_first_refresh()
    else:
        # Induláskor az első számolás a háttérben fut: a recorder ilyenkor még terhelt, és a statisztika-lekérdezések
        # percekig feltartanák a HA indulását. Addig az entitások elérhetetlenek, a panel „még nincs adat”.
        entry.async_create_background_task(hass, koord.async_refresh(), "hu_rezsi első számolás")
    # A számlamappák feldolgozása a HA elindulása után (futó HA-n azonnal) – ez nem tartja fel az indulást.
    async def _mappak(_hass: HomeAssistant) -> None:
        await koord.async_request_refresh()

    entry.async_on_unload(async_at_started(hass, _mappak))
    entry.runtime_data = koord
    await kategoria_ertesites(hass, entry, koord)
    # Számlák e-mailből: óránként és az indulás után (a háttérben) a háztartás e-mail fiókjai.
    koord.email = EmailFigyelo(hass, entry, koord)
    koord.email.indit()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await regisztral_panel(hass)  # „Rezsikövető” oldalsáv-menüpont (egyszer)
    lenyomat = _lenyomat(entry)
    koord.tetel_lenyomat = _tetel_lenyomat(entry)

    async def _ujratolt(hass: HomeAssistant, entry: RezsiConfigEntry) -> None:
        # Csak az otthon beállításai (options: fűtés, hőmérséklet az indítókártyához) változtak: nem kell újraszámolni,
        # a kártya a következő lekéréskor már az újat kapja. Több, egyszerre történt változásra (pl. az e-mailes
        # felderítés több fiókot köt be) egy újratöltés elég: a figyelők egy része már a régi koordinátort látja.
        if _lenyomat(entry) != lenyomat and not getattr(koord, "ujratoltes", False):
            koord.ujratoltes = True
            await hass.config_entries.async_reload(entry.entry_id)
        elif (tl := _tetel_lenyomat(entry)) != koord.tetel_lenyomat:
            # 07b: egy előfizetéses tétel változása nem tölti újra az otthont, csak újraszámol (a tételeknek nincs entitása).
            koord.tetel_lenyomat = tl
            await koord.async_request_refresh()

    entry.async_on_unload(entry.add_update_listener(_ujratolt))
    # Több háztartásnál a fiókok eszközneve elé a háztartás neve kerül; egy új (vagy átnevezett) háztartás
    # a többiek fiókneveit is érinti.
    eszkoznev.nevek_frissitese(hass)
    return True


def _lenyomat(entry: RezsiConfigEntry) -> tuple:
    """Ami a számolást érinti: név, adatok, alárendelt bejegyzések (fiókok, szigetüzem) – az options nem."""
    return (entry.title, dict(entry.data),
            {sid: (s.subentry_type, s.title, {k: v for k, v in s.data.items() if k != "oauth_refresh_token"}) for sid, s in entry.subentries.items()
             if s.subentry_type != TETEL})


def _tetel_lenyomat(entry: RezsiConfigEntry) -> dict:
    """07b: az előfizetéses tételek – ezek változása elég egy újraszámoláshoz (nem kell újratöltés)."""
    return {sid: (s.title, dict(s.data)) for sid, s in entry.subentries.items() if s.subentry_type == TETEL}


async def async_unload_entry(hass: HomeAssistant, entry: RezsiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: RezsiConfigEntry) -> None:
    for sid in entry.subentries:
        ir.async_delete_issue(hass, DOMAIN, issue_id(sid))
    await Tarolo(hass, entry.entry_id).torol()
    eszkoznev.nevek_frissitese(hass, kiveve=entry.entry_id)  # egy háztartás maradt: előtag nélküli nevek
