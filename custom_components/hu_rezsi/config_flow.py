"""Beállítás felületről: háztartás (bejegyzés) → fiókok (alárendelt bejegyzések)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryData,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import callback
from homeassistant.util import dt as dt_util
from homeassistant.data_entry_flow import section
from homeassistant.helpers.selector import (
    BooleanSelector,
    DateSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from pathlib import Path

import re

from . import dijnet, elofizetes, email_szamlak, szamlak, outlook_oauth as oauth
from .beallitas import ELSZAMOLAS_MODOK, fix_dijas, kategoria as fiok_kategoria, tetelekbol, tipus as fiok_tipus
from .gaz_atalany import SZOBASZAMOK, TUZHELYEK
from .const import (
    CONF_BELSO_HOMERSEKLET,
    CONF_KATEGORIA,
    KATEGORIAK,
    CONF_FUTES,
    CONF_KULSO_HOMERSEKLET,
    OTTHON_BEALLITASOK,
    CONF_ELSZAMOLAS_MOD,
    CONF_BEEPITVE,
    CONF_ALMERO,
    CONF_ALMERO_BEEPITVE,
    CONF_ALMERO_FORRAS,
    CONF_ALMERO_KEZDO,
    CONF_BETAPLALAS,
    CONF_TERMELES,
    CONF_CSATORNADIJ,
    CONF_NAPELEM,
    CONF_DIJNET,
    CONF_FIZETESI_MOD,
    CONF_ATALANY_MENNYISEG,
    CONF_ELSZAMOLAS_HONAP,
    CONF_KOV_EVES,
    CONF_SZUNETEL_IG,
    CONF_SZUNETEL_TOL,
    CONF_UTALAS_NAP,
    CONF_DIKT_ABLAK,
    CONF_SZAMLAZAS_HONAP,
    CONF_ELOZO_EV,
    CONF_HASZNALAT,
    CONF_RESZSZAMLA_DB,
    CONF_RESZSZAMLA_OSSZEG,
    CONF_SZAMLA_MAPPA,
    CONF_SZAMLA_MEROK,
    DIJNET_MINTA,
    CONF_DIJSZABAS,
    CONF_DIJSZABAS_TOL,
    CONF_FORRAS,
    CONF_FORRAS_TIPUS,
    CONF_H_NYARI,
    CONF_H_TELI,
    CONF_A2_CSUCS,
    CONF_A2_VOLGY,
    CONF_FORRAS_KORREKCIO,
    CONF_FORRAS_TOL,
    CONF_PROFIL_FORRAS,
    CONF_FUTES_GJ_HO,
    CONF_GAZMERO_TELJESITMENY,
    CONF_LEGTERFOGAT,
    CONF_KOZOSSEG_TIPUS,
    CONF_LAKASSZAM,
    CONF_GYARI_SZAM,
    CONF_SZOBASZAM,
    CONF_TUZHELY,
    CONF_IDOSZAK_MOD,
    CONF_IDOSZAK_NAP,
    CONF_KERET_AKTIV,
    CONF_KEZDO_ALLAS,
    CONF_KOZMU,
    CONF_SZOLGALTATO,
    CONF_SZORZO,
    DOMAIN,
    FIOK,
    SZIGET,
    RESZSZAMLA,
    POSTAFIOK,
    TETEL,
    CONF_EMAIL_AUTO,
    CONF_EMAIL_CIM,
    CONF_EMAIL_FELADOK,
    CONF_EMAIL_IRSZ,
    CONF_EMAIL_KUKA,
    CONF_EMAIL_MERO,
    CONF_AZONOSITO,
    CONF_EMAIL_NAPOK,
    CONF_EMAIL_POSTAFIOKOK,
    CONF_EMAIL_TARGY,
    CONF_IMAP_PORT,
    CONF_IMAP_SSL,
    CONF_IMAP_SZERVER,
    CONF_JELSZO,
)
from . import fioktipusok
from .tar import dijszabas_tar

KOZMUVEK = list(fioktipusok.KOZMUVEK)
# Területhez kötött díjszabások (MVM árlap): csak ezeknél a szolgáltatóknál (elosztói területen) érhetők el.
ALAP_DIJSZABAS = {k: t.alap_dijszabas for k, t in fioktipusok.TIPUSOK.items()}
TERULETI = {"villany/b_komfort": {"mvm_demasz"}, "villany/b_geo": {"elmu", "elmu_emasz"}}
# A varázsló összes, díjszabástól/közműtől függő mezője: amit az utolsó bejárás nem kérdezett, az a mentéskor törlődik
# (pl. A1 → H váltáskor a napelem-beállítás). A Díjnet-mező kivétel: csak akkor látszik, ha van Díjnet-mappa.
FELTETELES = {
    CONF_ELSZAMOLAS_MOD, CONF_FIZETESI_MOD, CONF_IDOSZAK_MOD, CONF_IDOSZAK_NAP, CONF_KERET_AKTIV, CONF_SZOBASZAM,
    CONF_TUZHELY, CONF_GYARI_SZAM, CONF_BEEPITVE, CONF_KEZDO_ALLAS, CONF_FORRAS, CONF_FORRAS_TIPUS, CONF_SZORZO,
    CONF_FORRAS_KORREKCIO, CONF_FORRAS_TOL, CONF_PROFIL_FORRAS, CONF_H_TELI, CONF_H_NYARI, CONF_A2_CSUCS, CONF_A2_VOLGY,
    CONF_NAPELEM, CONF_BETAPLALAS, CONF_TERMELES, CONF_CSATORNADIJ, CONF_ALMERO, CONF_ALMERO_FORRAS, CONF_ALMERO_BEEPITVE,
    CONF_ALMERO_KEZDO, CONF_GAZMERO_TELJESITMENY, CONF_LEGTERFOGAT, CONF_FUTES_GJ_HO, CONF_KOZOSSEG_TIPUS, CONF_LAKASSZAM, CONF_SZAMLA_MAPPA,
    CONF_SZAMLA_MEROK, CONF_SZAMLAZAS_HONAP, CONF_ELSZAMOLAS_HONAP, CONF_KOV_EVES, CONF_ATALANY_MENNYISEG, CONF_RESZSZAMLA_OSSZEG,
    CONF_RESZSZAMLA_DB, CONF_ELOZO_EV,
}


def _van_keret(tar: Any, azonosito: str, latott: set[str]) -> bool:
    """Van-e kedvezményes keret a díjszabás bármely verziójában (az idényszakok hivatkozott díjszabásaival együtt)."""
    if azonosito in latott or azonosito not in tar.dijszabasok:
        return False
    latott.add(azonosito)
    for v in tar[azonosito].verziok:
        if ((v.szabalyok.get("keret") or {}).get("tipus") or "nincs") != "nincs":
            return True
        for sz in v.szabalyok.get("idenyszak") or []:
            if ((sz.get("keret") or {}).get("tipus") or "nincs") != "nincs":
                return True
            if sz.get("dijszabas") and _van_keret(tar, sz["dijszabas"], latott):
                return True
    return False


class RezsiConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=user_input["nev"], data={})
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("nev", default="Otthon"): TextSelector()})
        )

    async def async_step_import(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Visszaállítás mentésből (mentes_ha.visszaallit): új otthon a mentés alárendelt bejegyzéseivel; a régi
        azonosító az adatokban marad, amíg az első indulás (mentes_ha.befejezes) át nem kulcsolja a tárolt adatokat."""
        from .mentes import REGI_ID  # noqa: PLC0415

        return self.async_create_entry(
            title=data["nev"],
            data={"visszaallitas": data["visszaallitas"]},
            options=data.get("beallitas") or {},
            subentries=[
                ConfigSubentryData(data={**a["data"], REGI_ID: a["subentry_id"]}, subentry_type=a["subentry_type"],
                                   title=a["title"], unique_id=None)
                for a in data["alarendeltek"]
            ],
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return OtthonBeallitasFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {FIOK: FiokFlow, SZIGET: SzigetFlow, POSTAFIOK: PostafiokFlow, RESZSZAMLA: ReszszamlaFlow, TETEL: TetelFlow}


class OtthonBeallitasFlow(OptionsFlow):
    """Az otthon beállításai (Konfigurálás): fűtés-termosztát, benti és kinti hőmérséklet – az indítókártyához.
    Üresen hagyva az otthon kártyáján nincs hőmérséklet és füst."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            egyeb = {k: v for k, v in self.config_entry.options.items() if k not in OTTHON_BEALLITASOK}
            return self.async_create_entry(data=egyeb | {k: v for k, v in user_input.items() if k in OTTHON_BEALLITASOK and v})
        sema = vol.Schema({
            vol.Optional(CONF_FUTES): EntitySelector(EntitySelectorConfig(domain=["climate", "switch", "binary_sensor", "input_boolean"])),
            vol.Optional(CONF_BELSO_HOMERSEKLET): EntitySelector(EntitySelectorConfig(domain="sensor", device_class="temperature")),
            vol.Optional(CONF_KULSO_HOMERSEKLET): EntitySelector(EntitySelectorConfig(domain=["sensor", "weather"])),
        })
        return self.async_show_form(step_id="init", data_schema=self.add_suggested_values_to_schema(sema, dict(self.config_entry.options)))


class FiokFlow(ConfigSubentryFlow):
    """Szolgáltatói fiók felvétele és szerkesztése, lépésenként – mindig csak az adott fióknál érvényes mezőkkel.

    1. név és közmű → 2. szolgáltatás (szolgáltató, díjszabás) → 3. elszámolás (csak a díjszabáshoz tartozó kérdések:
    villanynál az elszámolás módja, gáznál/víznél a fizetés módja és az időszak, keret csak kerettel rendelkező
    díjszabásnál; gázmérő nélküli átalánynál csak a szobaszám és a tűzhely – utána kész) → 4. mérő (gyári szám,
    kezdőnap, kezdőállás, szenzor; H-regiszter csak H-nál, A2-regiszter csak A2-nél, napelem csak A1-nél, almérő csak
    víznél, mérő-teljesítmény csak gáz B1-nél) → 5. számlák és fizetés (átalány-mezők csak átalányos fióknál).
    Fix díjas fióknál (hulladék) a mérő lépés kimarad.
    """

    def __init__(self) -> None:
        super().__init__()
        self._adat: dict[str, Any] = {}
        self._szerkesztes = False
        self._mutatott: set[str] = set()
        self._elotoltes: dict[str, Any] = {}

    # ------------------------------------------------------------------ belépési pontok

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        # A panel „Fiók létrehozása” gombja (e-mailben talált, fiók nélküli szolgáltató) előtöltést hagy: közmű,
        # szolgáltató, és a végén az e-mailes számlák (tartalom szerinti besorolással) ebből a postafiókból.
        elo = (self.hass.data.get(DOMAIN, {}).get("elotoltes") or {}).get(self._get_entry().entry_id) or {}
        if user_input is not None:
            self._adat = dict(user_input)
            if elo and elo.get(CONF_KOZMU) == self._adat.get(CONF_KOZMU):
                self._elotoltes = elo
                if elo.get(CONF_SZOLGALTATO):
                    self._adat[CONF_SZOLGALTATO] = elo[CONF_SZOLGALTATO]
            if tetelekbol(self._adat):
                return await self.async_step_tetelfiok()
            return await self.async_step_szolgaltatas()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("nev", **({"default": elo["nev"]} if elo.get("nev") else {})): TextSelector(),
                    vol.Required(CONF_KOZMU, default=elo.get(CONF_KOZMU) or "villany"): SelectSelector(
                        SelectSelectorConfig(options=KOZMUVEK, translation_key="kozmu", mode=SelectSelectorMode.LIST)
                    ),
                }
            ),
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sub = self._get_reconfigure_subentry()
        self._adat = {**sub.data, "nev": sub.title}
        self._szerkesztes = True
        if tetelekbol(self._adat):
            return await self.async_step_tetelfiok()
        return await self.async_step_szolgaltatas()

    # ------------------------------------------------------------------ lépések

    async def async_step_tetelfiok(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """07b: tételes fiók (előfizetések, biztosítások) – szolgáltató, díjszabás, mérő és számlák nélkül; a fiók
        csak a tételek gyűjtője. Itt csak a név (szerkesztéskor) és a kategória; a tételek külön („Tétel hozzáadása”)."""
        t = fiok_tipus(self._adat)
        mezok: dict[Any, Any] = {}
        if self._szerkesztes:
            mezok[vol.Required("nev", default=self._alap("nev", ""))] = TextSelector()
        sema = vol.Schema(mezok | self._kategoria_mezo())
        if user_input is not None:
            self._atvesz(sema, user_input)
            self._adat |= {CONF_SZOLGALTATO: "egyedi", CONF_DIJSZABAS: t.alap_dijszabas,
                           CONF_DIJSZABAS_TOL: self._adat.get(CONF_DIJSZABAS_TOL) or "2000-01-01"}
            return self._kesz()
        return self.async_show_form(step_id="tetelfiok", data_schema=sema, description_placeholders={"nev": self._adat.get("nev", "")})

    def _atvesz(self, sema: vol.Schema, user_input: dict[str, Any]) -> None:
        """A lépés mezőit a beírtakkal cseréli (a kiürített opcionális mező így törlődik)."""
        kulcsok = {str(k) for k in sema.schema}
        self._mutatott |= kulcsok
        self._adat = {k: v for k, v in self._adat.items() if k not in kulcsok} | user_input

    async def async_step_szolgaltatas(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sema = await self._szolgaltatas_sema()
        hibak: dict[str, str] = {}
        if user_input is not None:
            teruleti = TERULETI.get(user_input.get(CONF_DIJSZABAS))
            if teruleti and user_input.get(CONF_SZOLGALTATO) not in teruleti:
                hibak[CONF_DIJSZABAS] = "teruleti_dijszabas"
            else:
                self._atvesz(sema, user_input)
                return await self.async_step_elszamolas()
        return self.async_show_form(
            step_id="szolgaltatas", data_schema=self.add_suggested_values_to_schema(sema, user_input) if user_input else sema,
            errors=hibak, description_placeholders={"nev": self._adat.get("nev", "")},
        )

    async def async_step_elszamolas(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sema = await self._elszamolas_sema()
        if user_input is not None or not sema.schema:
            self._atvesz(sema, user_input or {})
            if fix_dijas(self._adat):  # fix díj (hulladék, gázmérő nélküli átalány): nincs mérő, csak a számlák
                return await self.async_step_szamlak()
            return await self.async_step_mero()
        return self.async_show_form(step_id="elszamolas", data_schema=sema, description_placeholders={"nev": self._adat.get("nev", "")})

    async def async_step_mero(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sema = await self._mero_sema()
        if user_input is not None:
            self._atvesz(sema, user_input)
            return await self.async_step_szamlak()
        return self.async_show_form(step_id="mero", data_schema=sema, description_placeholders={"nev": self._adat.get("nev", "")})

    async def async_step_szamlak(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sema = await self._szamlak_sema()
        if user_input is not None:
            self._atvesz(sema, user_input)
            if self._postafiokok():  # e-mailes számlák: csak ha a háztartásnak van e-mail fiókja
                return await self.async_step_email()
            return self._kesz()
        return self.async_show_form(step_id="szamlak", data_schema=sema, description_placeholders={"nev": self._adat.get("nev", "")})

    async def async_step_email(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """E-mailes számlák: mely e-mail fiók(ok)ban keressen. Alapból a számla tartalma dönt (a melléklet
        beolvasása: mérő gyári száma, szolgáltató); a Haladó részben a régi kézi szűrők (feladó, tárgy, mérő,
        irányítószám) – tartalom szerinti besorolás nélkül ezek kellenek, mellette tartaléknak maradnak."""
        pfk = self._postafiokok()
        sema = await self._email_sema(pfk)
        hibak: dict[str, str] = {}
        if user_input is not None:
            lapos = {k: v for k, v in user_input.items() if k != "halado"} | dict(user_input.get("halado") or {})
            if lapos.get(CONF_EMAIL_POSTAFIOKOK) and not lapos.get(CONF_EMAIL_AUTO) and not email_szamlak.lista(lapos.get(CONF_EMAIL_FELADOK)):
                hibak["base"] = "felado_kell"
            else:
                kulcsok = {CONF_EMAIL_POSTAFIOKOK, CONF_EMAIL_AUTO, CONF_EMAIL_FELADOK, CONF_EMAIL_TARGY, CONF_EMAIL_MERO, CONF_EMAIL_IRSZ}
                if self._azonosito_mezo():
                    kulcsok.add(CONF_AZONOSITO)  # a régi email_mero ilyenkor az azonosito-ba költözik (előtöltve)
                self._mutatott |= kulcsok
                self._adat = {k: v for k, v in self._adat.items() if k not in kulcsok} | {k: v for k, v in lapos.items() if v not in (None, "")}
                if lapos.get(CONF_EMAIL_POSTAFIOKOK) and not self._adat.get(CONF_SZAMLA_MAPPA):
                    # Számlamappa nélkül a mellékleteknek saját mappa (a mappa-feldolgozás innen olvassa be).
                    self._adat[CONF_SZAMLA_MAPPA] = self._alap_mappa()
                    self._mutatott.add(CONF_SZAMLA_MAPPA)
                return self._kesz()
        return self.async_show_form(
            step_id="email", data_schema=self.add_suggested_values_to_schema(sema, user_input) if user_input else sema,
            errors=hibak, description_placeholders={"nev": self._adat.get("nev", ""), "mappa": self._adat.get(CONF_SZAMLA_MAPPA) or self._alap_mappa()},
        )

    def _postafiokok(self) -> dict[str, str]:
        """A háztartás e-mail fiókjai (azonosító → név)."""
        return {sid: s.title for sid, s in self._get_entry().subentries.items() if s.subentry_type == POSTAFIOK}

    def _alap_mappa(self) -> str:
        """Alapértelmezett számlamappa az e-mailes számláknak: Szamlak/<fióknév>, ha más fiók még nem használja."""
        from .email_ha import alap_mappa  # noqa: PLC0415

        sajat = self._get_reconfigure_subentry().subentry_id if self._szerkesztes else None
        return alap_mappa(self.hass, self._adat.get("nev") or "fiok", sajat)

    async def _email_sema(self, pfk: dict[str, str]) -> vol.Schema:
        tar = await dijszabas_tar(self.hass)
        javasolt = ", ".join((tar.szolgaltatok.get(self._adat.get(CONF_SZOLGALTATO)) or {}).get("email_feladok") or [])
        regi = [x for x in self._adat.get(CONF_EMAIL_POSTAFIOKOK) or [] if x in pfk]
        # Új fióknál (és a szűrő nélkülinél) a tartalom szerinti besorolás az alap; a kézi szűrős régi fiók marad kézi.
        kezi = bool(email_szamlak.lista(self._adat.get(CONF_EMAIL_FELADOK)))
        auto = self._adat.get(CONF_EMAIL_AUTO, not kezi)
        halado = vol.Schema({
            vol.Optional(CONF_EMAIL_FELADOK, **self._javasolt(CONF_EMAIL_FELADOK, javasolt)): TextSelector(),
            vol.Optional(CONF_EMAIL_TARGY, **self._javasolt(CONF_EMAIL_TARGY)): TextSelector(),
            **({vol.Optional(CONF_AZONOSITO, **self._javasolt(CONF_AZONOSITO, self._adat.get(CONF_EMAIL_MERO))): TextSelector()}
               if self._azonosito_mezo() else {vol.Optional(CONF_EMAIL_MERO, **self._javasolt(CONF_EMAIL_MERO)): TextSelector()}),
            vol.Optional(CONF_EMAIL_IRSZ, **self._javasolt(CONF_EMAIL_IRSZ)): TextSelector(),
        })
        return vol.Schema({
            vol.Optional(CONF_EMAIL_POSTAFIOKOK, default=regi): SelectSelector(SelectSelectorConfig(
                options=[SelectOptionDict(value=k, label=v) for k, v in pfk.items()], multiple=True, mode=SelectSelectorMode.LIST)),
            vol.Required(CONF_EMAIL_AUTO, default=bool(auto)): BooleanSelector(),
            vol.Required("halado"): section(halado, {"collapsed": not (kezi and not auto)}),
        })

    def _azonosito_mezo(self) -> bool:
        """2.10.1: mérő helyett saját azonosító (hitel: szerződésszám, üzemanyagkártya: kártya- vagy ügyfélszám)."""
        return fiok_tipus(self._adat).azonosito in ("szerzodes", "kartya")

    def _kesz(self) -> SubentryFlowResult:
        # A most nem kérdezett, díjszabástól függő mezők régi értéke ne maradjon meg (pl. díjszabás-váltás után).
        adat = {k: v for k, v in self._adat.items() if k != "nev" and (k not in FELTETELES or k in self._mutatott)}
        if self._szerkesztes:
            return self.async_update_and_abort(
                self._get_entry(), self._get_reconfigure_subentry(), title=self._adat["nev"], data=adat
            )
        if self._elotoltes and self._elotoltes.get("pf") in self._postafiokok():
            # A panelről indított fiók: az e-mailes számlák ebből a postafiókból, tartalom szerint.
            adat[CONF_EMAIL_POSTAFIOKOK] = sorted(set(adat.get(CONF_EMAIL_POSTAFIOKOK) or []) | {self._elotoltes["pf"]})
            adat.setdefault(CONF_EMAIL_AUTO, True)
            adat.setdefault(CONF_SZAMLA_MAPPA, self._alap_mappa())
            (self.hass.data.get(DOMAIN, {}).get("elotoltes") or {}).pop(self._get_entry().entry_id, None)
            if self._elotoltes.get("id"):  # 2.4.10: a teljesített ajánlat lekerül a panelről (az otthon újratöltésekor)
                self.hass.data.setdefault(DOMAIN, {}).setdefault("kesz_ajanlatok", {}).setdefault(
                    self._get_entry().entry_id, []).append(self._elotoltes["id"])
        return self.async_create_entry(title=self._adat["nev"], data=adat)

    # ------------------------------------------------------------------ sémák

    def _alap(self, kulcs: str, x: Any = None) -> Any:
        return self._adat.get(kulcs, x)

    def _javasolt(self, kulcs: str, ertek: Any = None) -> dict[str, Any]:
        """Opcionális mező előtöltése (a kiüríthetőség megmarad)."""
        v = self._adat.get(kulcs, ertek)
        return {"description": {"suggested_value": v}} if v not in (None, "") else {}

    def _reszszamlas(self) -> bool:
        if self._adat.get(CONF_KOZMU) == "villany":
            return self._adat.get(CONF_ELSZAMOLAS_MOD) == "atalany"
        return self._adat.get(CONF_FIZETESI_MOD) == "reszszamla"

    async def _szolgaltatas_sema(self) -> vol.Schema:
        kozmu = self._adat[CONF_KOZMU]
        tar = await dijszabas_tar(self.hass)
        szolg = [SelectOptionDict(value=k, label=v["nev"]) for k, v in tar.szolgaltatok.items() if kozmu in v.get("kozmu", [])]
        dijsz = [SelectOptionDict(value=k, label=d.nev) for k, d in sorted(tar.dijszabasok.items()) if d.kozmu == kozmu and k != "villany/hmke"]
        # A szolgáltató saját díjszabása (pl. „viz/dmrv”), ha van és a szolgáltató már ismert (e-mailes előtöltés).
        sajat_ds = f"{kozmu}/{self._adat.get(CONF_SZOLGALTATO)}"
        alap_ds = sajat_ds if sajat_ds in tar.dijszabasok else ALAP_DIJSZABAS.get(kozmu, dijsz[0]["value"])
        mezok: dict[Any, Any] = {}
        if self._szerkesztes:
            mezok[vol.Required("nev", default=self._alap("nev", ""))] = TextSelector()
        mezok |= {
            vol.Required(CONF_SZOLGALTATO, default=self._alap(CONF_SZOLGALTATO, szolg[0]["value"])): SelectSelector(SelectSelectorConfig(options=szolg)),
            vol.Required(CONF_DIJSZABAS, default=self._alap(CONF_DIJSZABAS, alap_ds)): SelectSelector(SelectSelectorConfig(options=dijsz)),
        }
        mezok[vol.Required(CONF_DIJSZABAS_TOL, default=self._alap(CONF_DIJSZABAS_TOL, "2024-01-01"))] = DateSelector()
        return vol.Schema(mezok)

    async def _elszamolas_sema(self) -> vol.Schema:
        """Csak az adott díjszabáshoz tartozó elszámolási kérdések."""
        kozmu = self._adat[CONF_KOZMU]
        ds = self._adat.get(CONF_DIJSZABAS)
        tar = await dijszabas_tar(self.hass)
        mezok: dict[Any, Any] = {}
        if ds == "gaz/mero_nelkuli":
            mezok[vol.Required(CONF_SZOBASZAM, default=str(self._alap(CONF_SZOBASZAM, "2")))] = SelectSelector(
                SelectSelectorConfig(options=[SelectOptionDict(value=v, label=v.replace(".", ",")) for v in SZOBASZAMOK], mode=SelectSelectorMode.DROPDOWN)
            )
            mezok[vol.Required(CONF_TUZHELY, default=self._alap(CONF_TUZHELY, "3_4_langu"))] = SelectSelector(
                SelectSelectorConfig(options=list(TUZHELYEK), translation_key="tuzhely", mode=SelectSelectorMode.LIST)
            )
            return vol.Schema(mezok | self._kategoria_mezo())
        if kozmu == "villany" and ds != "villany/d":  # D: mindig távleolvasás (havi idősoros)
            regi = "atalany" if self._adat.get(CONF_FIZETESI_MOD) == "reszszamla" else "diktalas"
            mezok[vol.Required(CONF_ELSZAMOLAS_MOD, default=self._alap(CONF_ELSZAMOLAS_MOD, regi))] = SelectSelector(
                SelectSelectorConfig(options=list(ELSZAMOLAS_MODOK), translation_key="elszamolas_mod", mode=SelectSelectorMode.LIST)
            )
        elif fiok_tipus(self._adat).mert:
            mezok[vol.Required(CONF_FIZETESI_MOD, default=self._alap(CONF_FIZETESI_MOD, "fogyasztas_szerint"))] = SelectSelector(
                SelectSelectorConfig(options=["fogyasztas_szerint", "reszszamla"], translation_key="fizetesi_mod", mode=SelectSelectorMode.LIST)
            )
            mezok[vol.Required(CONF_IDOSZAK_MOD, default=self._alap(CONF_IDOSZAK_MOD, "naptari_honap"))] = SelectSelector(
                SelectSelectorConfig(options=["naptari_honap", "egyedi_nap"], translation_key="idoszak_mod")
            )
            mezok[vol.Required(CONF_IDOSZAK_NAP, default=self._alap(CONF_IDOSZAK_NAP, 1))] = NumberSelector(
                NumberSelectorConfig(min=1, max=28, step=1, mode=NumberSelectorMode.BOX)
            )
        if kozmu == "tavho":  # a fűtés a lakásban nem mért: légköbméter-arányos alapdíj és havi hődíj-átalány
            mezok[vol.Required(CONF_LEGTERFOGAT, default=self._alap(CONF_LEGTERFOGAT, 100))] = NumberSelector(
                NumberSelectorConfig(min=1, max=10000, step="any", mode=NumberSelectorMode.BOX, unit_of_measurement="lm³")
            )
            mezok[vol.Optional(CONF_FUTES_GJ_HO, **self._javasolt(CONF_FUTES_GJ_HO))] = NumberSelector(
                NumberSelectorConfig(min=0, max=100, step="any", mode=NumberSelectorMode.BOX, unit_of_measurement="GJ/hó")
            )
        if ds and ds in tar.dijszabasok and _van_keret(tar, ds, set()):
            mezok[vol.Required(CONF_KERET_AKTIV, default=self._alap(CONF_KERET_AKTIV, True))] = BooleanSelector()
        return vol.Schema(mezok | self._kategoria_mezo())

    def _kategoria_mezo(self) -> dict[Any, Any]:
        """2.10.0: beleszámít-e a rezsibe – alapból a fióktípus szerint (hitel, lízing, üzemanyag: nem)."""
        return {vol.Required(CONF_KATEGORIA, default=fiok_kategoria(self._adat)): SelectSelector(
            SelectSelectorConfig(options=list(KATEGORIAK), translation_key="kategoria", mode=SelectSelectorMode.LIST))}

    async def _mero_sema(self) -> vol.Schema:
        kozmu = self._adat[CONF_KOZMU]
        h_tarifa = self._adat.get(CONF_DIJSZABAS) == "villany/h"
        mezok: dict[Any, Any] = {
            vol.Optional(CONF_GYARI_SZAM, **self._javasolt(CONF_GYARI_SZAM)): TextSelector(),
            # Üresen hagyva automatikus: a szenzor HA-statisztikájából, ill. mostani értékéből (lásd modell.kezdopont).
            vol.Optional(CONF_BEEPITVE, **self._javasolt(CONF_BEEPITVE)): DateSelector(),
            vol.Optional(CONF_KEZDO_ALLAS, **self._javasolt(CONF_KEZDO_ALLAS)): NumberSelector(
                NumberSelectorConfig(min=0, max=99999999, step="any", mode=NumberSelectorMode.BOX)
            ),
            vol.Optional(CONF_FORRAS, **self._javasolt(CONF_FORRAS)): EntitySelector(EntitySelectorConfig(domain="sensor")),
            vol.Required(CONF_FORRAS_TIPUS, default=self._alap(CONF_FORRAS_TIPUS, "meroallas")): SelectSelector(
                SelectSelectorConfig(options=["meroallas", "szamlalo"], translation_key="forras_tipus")
            ),
            vol.Required(CONF_SZORZO, default=self._alap(CONF_SZORZO, 1)): NumberSelector(
                NumberSelectorConfig(min=0.5, max=2, step="any", mode=NumberSelectorMode.BOX)
            ),
            vol.Required(CONF_FORRAS_KORREKCIO, default=self._alap(CONF_FORRAS_KORREKCIO, True)): BooleanSelector(),
            vol.Optional(CONF_FORRAS_TOL, **self._javasolt(CONF_FORRAS_TOL)): DateSelector(),
        }
        if kozmu in ("gaz", "viz"):  # ritka (pl. éves) leolvasásnál a havi elosztás alakja
            mezok[vol.Optional(CONF_PROFIL_FORRAS, **self._javasolt(CONF_PROFIL_FORRAS))] = EntitySelector(EntitySelectorConfig(domain="sensor"))
        if kozmu == "villany" and h_tarifa:
            for kulcs in (CONF_H_TELI, CONF_H_NYARI):
                mezok[vol.Optional(kulcs, **self._javasolt(kulcs))] = EntitySelector(EntitySelectorConfig(domain="sensor"))
        if kozmu == "villany" and self._adat.get(CONF_DIJSZABAS) == "villany/a2":
            for kulcs in (CONF_A2_CSUCS, CONF_A2_VOLGY):
                mezok[vol.Optional(kulcs, **self._javasolt(kulcs))] = EntitySelector(EntitySelectorConfig(domain="sensor"))
        if kozmu == "villany" and self._adat.get(CONF_DIJSZABAS) == "villany/a1":  # napelem: csak A1 mellett
            ajanlott = self._adat.get(CONF_BETAPLALAS) or await self._energia_betaplalas()
            mezok[vol.Required(CONF_NAPELEM, default=self._alap(CONF_NAPELEM, "nincs"))] = SelectSelector(
                SelectSelectorConfig(options=["nincs", "brutto", "szaldo"], translation_key="napelem_mod")
            )
            mezok[vol.Optional(CONF_BETAPLALAS, **({"description": {"suggested_value": ajanlott}} if ajanlott else {}))] = EntitySelector(
                EntitySelectorConfig(domain="sensor")
            )
            mezok[vol.Optional(CONF_TERMELES, **self._javasolt(CONF_TERMELES))] = EntitySelector(  # 2.7.0
                EntitySelectorConfig(domain="sensor", device_class="energy")
            )
        if self._adat.get(CONF_DIJSZABAS) == "gaz/lakossagi_b1":
            mezok[vol.Required(CONF_GAZMERO_TELJESITMENY, default=self._alap(CONF_GAZMERO_TELJESITMENY, 25))] = NumberSelector(
                NumberSelectorConfig(min=20, max=10000, step="any", mode=NumberSelectorMode.BOX, unit_of_measurement="m³/h")
            )
        if self._adat.get(CONF_DIJSZABAS) == "gaz/fogyasztoi_kozosseg":
            mezok[vol.Required(CONF_KOZOSSEG_TIPUS, default=self._alap(CONF_KOZOSSEG_TIPUS, "tarsashaz"))] = SelectSelector(
                SelectSelectorConfig(options=["tarsashaz", "csaladi"], translation_key="kozosseg_tipus", mode=SelectSelectorMode.LIST)
            )
            mezok[vol.Required(CONF_LAKASSZAM, default=self._alap(CONF_LAKASSZAM, 2))] = NumberSelector(
                NumberSelectorConfig(min=1, max=1000, step=1, mode=NumberSelectorMode.BOX)
            )
        if kozmu == "viz":
            mezok[vol.Required(CONF_CSATORNADIJ, default=self._alap(CONF_CSATORNADIJ, True))] = BooleanSelector()
            mezok[vol.Required(CONF_ALMERO, default=self._alap(CONF_ALMERO, False))] = BooleanSelector()
            mezok[vol.Optional(CONF_ALMERO_FORRAS, **self._javasolt(CONF_ALMERO_FORRAS))] = EntitySelector(EntitySelectorConfig(domain="sensor"))
            mezok[vol.Optional(CONF_ALMERO_BEEPITVE, **self._javasolt(CONF_ALMERO_BEEPITVE))] = DateSelector()
            mezok[vol.Optional(CONF_ALMERO_KEZDO, **self._javasolt(CONF_ALMERO_KEZDO, 0))] = NumberSelector(
                NumberSelectorConfig(min=0, max=99999999, step="any", mode=NumberSelectorMode.BOX)
            )
        return vol.Schema(mezok)

    async def _szamlak_sema(self) -> vol.Schema:
        mappak = await self.hass.async_add_executor_job(szamlak.jelolt_mappak, Path(self.hass.config.config_dir))
        mezok: dict[Any, Any] = {
            vol.Optional(CONF_SZAMLA_MAPPA, **self._javasolt(CONF_SZAMLA_MAPPA)): SelectSelector(SelectSelectorConfig(options=mappak, custom_value=True)),
        }
        if not fix_dijas(self._adat) and self._adat.get(CONF_KOZMU) != "tavho":  # a távhőszámlán nincs mérőszám
            # A számla-mérők javasolt értéke a mérő gyári száma (közös mappánál ez választja szét az A1-et és a H-t).
            mezok[vol.Optional(CONF_SZAMLA_MEROK, **self._javasolt(CONF_SZAMLA_MEROK, self._adat.get(CONF_GYARI_SZAM)))] = TextSelector()
        dn = await self.hass.async_add_executor_job(dijnet.szolgaltatok, Path(self.hass.config.config_dir), DIJNET_MINTA)
        if dn:
            mezok[vol.Optional(CONF_DIJNET, **self._javasolt(CONF_DIJNET))] = SelectSelector(SelectSelectorConfig(options=dn, custom_value=True))
        if fiok_tipus(self._adat).utem == "beallitott":  # 2.9.1: üzemanyagkártya – az ütem a számlákból (napokban)
            mezok[vol.Optional(CONF_SZAMLAZAS_HONAP, **({"description": {"suggested_value": str(self._adat[CONF_SZAMLAZAS_HONAP])}} if self._adat.get(CONF_SZAMLAZAS_HONAP) else {}))] = SelectSelector(
                SelectSelectorConfig(options=["1", "2", "3", "4", "6", "12"], translation_key="szamlazas_honap")
            )
        if not fix_dijas(self._adat):
            mezok[vol.Optional(CONF_ELSZAMOLAS_HONAP, **({"description": {"suggested_value": str(self._adat[CONF_ELSZAMOLAS_HONAP])}} if self._adat.get(CONF_ELSZAMOLAS_HONAP) else {}))] = SelectSelector(
                SelectSelectorConfig(options=["6", "12"], translation_key="elszamolas_honap")
            )
            # Tört év (beköltözés, új szolgáltatás évközben): a szolgáltató éves ciklusa nem a kezdőnaptól indul.
            mezok[vol.Optional(CONF_KOV_EVES, **self._javasolt(CONF_KOV_EVES))] = DateSelector()
            # Diktálási ablak (pl. „8-14”): új fióknál még nincs számla, amely közölné.
            mezok[vol.Optional(CONF_DIKT_ABLAK, **self._javasolt(CONF_DIKT_ABLAK))] = TextSelector()
        # Állandó (ütemezett) banki átutalás a hónap e napján – a befizetés ebből, ha nincs más adat.
        mezok[vol.Optional(CONF_UTALAS_NAP, **self._javasolt(CONF_UTALAS_NAP))] = NumberSelector(
            NumberSelectorConfig(min=1, max=31, step=1, mode=NumberSelectorMode.BOX)
        )
        # Szüneteltetett számlázás (pl. lakatlan ingatlan): erre az időre semmi nem jár, számla sem várható.
        mezok[vol.Optional(CONF_SZUNETEL_TOL, **self._javasolt(CONF_SZUNETEL_TOL))] = DateSelector()
        mezok[vol.Optional(CONF_SZUNETEL_IG, **self._javasolt(CONF_SZUNETEL_IG))] = DateSelector()
        if self._reszszamlas():
            mezok[vol.Optional(CONF_ATALANY_MENNYISEG, **self._javasolt(CONF_ATALANY_MENNYISEG))] = NumberSelector(
                NumberSelectorConfig(min=0, max=10000000, step="any", mode=NumberSelectorMode.BOX)
            )
            mezok[vol.Optional(CONF_RESZSZAMLA_OSSZEG, **self._javasolt(CONF_RESZSZAMLA_OSSZEG))] = NumberSelector(
                NumberSelectorConfig(min=0, max=10000000, step="any", mode=NumberSelectorMode.BOX, unit_of_measurement="Ft")
            )
            mezok[vol.Required(CONF_RESZSZAMLA_DB, default=self._alap(CONF_RESZSZAMLA_DB, 11))] = NumberSelector(
                NumberSelectorConfig(min=1, max=12, step=1, mode=NumberSelectorMode.BOX)
            )
            mezok[vol.Optional(CONF_ELOZO_EV, **self._javasolt(CONF_ELOZO_EV))] = NumberSelector(
                NumberSelectorConfig(min=0, max=10000000, step="any", mode=NumberSelectorMode.BOX)
            )
            mezok[vol.Required(CONF_HASZNALAT, default=self._alap(CONF_HASZNALAT, "allando"))] = SelectSelector(
                SelectSelectorConfig(options=["allando", "nyaralo"], translation_key="hasznalat", mode=SelectSelectorMode.LIST)
            )
        return vol.Schema(mezok)

    async def _energia_betaplalas(self) -> str | None:
        """Ha a HA Energia irányítópulton van beállított hálózati betáplálás, azt ajánljuk fel."""
        try:
            from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415

            adat = (await async_get_manager(self.hass)).data or {}
            for forras in adat.get("energy_sources", []):
                if forras.get("type") == "grid" and forras.get("stat_energy_to"):
                    return forras["stat_energy_to"]
                for f in forras.get("flow_to", []) if forras.get("type") == "grid" else []:  # régebbi formátum
                    if f.get("stat_energy_to"):
                        return f["stat_energy_to"]
        except Exception:  # noqa: BLE001 – az ajánlás nem kötelező
            return None
        return None


class SzigetFlow(ConfigSubentryFlow):
    """Szigetüzemi energiarendszer (kísérleti): név és szerepkörök → szerepkörönként energia-szenzorok (akár több).

    Csak kWh-ban követ (docs/terv/06_SZIGETUZEM.md); szenzor nélkül a `hu_rezsi.sziget_leolvasas` kézi állásaiból."""

    def __init__(self) -> None:
        super().__init__()
        self._adat: dict[str, Any] = {}
        self._szerkesztes = False

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        from .motor import sziget as m  # noqa: PLC0415

        if user_input is not None:
            self._adat |= user_input
            return await self.async_step_forrasok()
        opciok = [s for s in m.SZEREPEK if s != m.FOGYASZTAS]
        mezok: dict[Any, Any] = {}
        mezok[vol.Required("nev", default=self._adat.get("nev", "Szigetüzem"))] = TextSelector()
        mezok[vol.Optional("szerepek", default=self._adat.get("szerepek", ["pv", "akku_toltes", "akku_kisutes"]))] = SelectSelector(
            SelectSelectorConfig(options=opciok, multiple=True, translation_key="sziget_szerep", mode=SelectSelectorMode.LIST)
        )
        return self.async_show_form(step_id="user", data_schema=vol.Schema(mezok))

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sub = self._get_reconfigure_subentry()
        self._adat = {**sub.data, "nev": sub.title}
        self._szerkesztes = True
        return await self.async_step_user()

    async def async_step_forrasok(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        from .motor import sziget as m  # noqa: PLC0415

        szerepek = [m.FOGYASZTAS, *[s for s in m.SZEREPEK if s in (self._adat.get("szerepek") or [])]]
        if user_input is not None:
            adat = {"szerepek": list(self._adat.get("szerepek") or [])} | {
                f"forras_{s}": user_input.get(f"forras_{s}") or [] for s in szerepek
            }
            if self._szerkesztes:
                return self.async_update_and_abort(
                    self._get_entry(), self._get_reconfigure_subentry(), title=self._adat["nev"], data=adat
                )
            return self.async_create_entry(title=self._adat["nev"], data=adat)
        mezok: dict[Any, Any] = {}
        for sz in szerepek:
            regi = self._adat.get(f"forras_{sz}")
            mezok[vol.Optional(f"forras_{sz}", **({"description": {"suggested_value": regi}} if regi else {}))] = EntitySelector(
                EntitySelectorConfig(domain="sensor", device_class="energy", multiple=True)
            )
        return self.async_show_form(step_id="forrasok", data_schema=vol.Schema(mezok), description_placeholders={"nev": self._adat.get("nev", "")})


class ReszszamlaFlow(ConfigSubentryFlow):
    """2.7.0: fogyasztói részszámla – név, a fiók, és az almérő szenzora (a fiók mértékegységében)."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return await self._urlap(user_input, None)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return await self._urlap(user_input, self._get_reconfigure_subentry())

    async def _urlap(self, user_input: dict[str, Any] | None, regi: Any) -> SubentryFlowResult:
        # 2.13.1: a tételes (előfizetéses) fióknak nincs mérése, almérős részszámlája sem lehet – nem kínáljuk; egy korábban
        # mégis hozzá kötött részszámla módosításakor a saját fiókja megmarad a listában, hogy a mentés ne vesszen el.
        r_fiok = regi.data.get("fiok") if regi is not None else None
        fiokok = {sid: s.title for sid, s in self._get_entry().subentries.items()
                  if s.subentry_type == FIOK and (not tetelekbol(s.data) or sid == r_fiok)}
        if not fiokok:
            return self.async_abort(reason="nincs_mert_fiok")
        if user_input is not None:
            adat = {"fiok": user_input["fiok"], "forras": user_input["forras"]}
            if regi is not None:
                return self.async_update_and_abort(self._get_entry(), regi, title=user_input["nev"], data=adat)
            return self.async_create_entry(title=user_input["nev"], data=adat)
        r = dict(regi.data) if regi is not None else {}
        mezok: dict[Any, Any] = {
            vol.Required("nev", default=regi.title if regi is not None else "Fűtés"): TextSelector(),
            vol.Required("fiok", **({"default": r["fiok"]} if r.get("fiok") in fiokok else {})): SelectSelector(
                SelectSelectorConfig(options=[{"value": k, "label": v} for k, v in fiokok.items()], mode=SelectSelectorMode.DROPDOWN)),
            vol.Required("forras", **({"description": {"suggested_value": r["forras"]}} if r.get("forras") else {})): EntitySelector(
                EntitySelectorConfig(domain="sensor")),
        }
        return self.async_show_form(step_id="user", data_schema=vol.Schema(mezok))


class TetelFlow(ConfigSubentryFlow):
    """07b: egy előfizetés vagy biztosítás (Netflix, lakásbiztosítás, kötelező…) egy tételes fiókban: név, szolgáltató,
    összeg, gyakoriság, esedékesség (nap; nem havinál a hónap is), fizetési mód. Az ellenőrzés a panellel közös
    (elofizetes.ervenyesit); a stabil kulcs és a kezdet (tol) módosításkor megmarad."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return await self._urlap(user_input, None)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return await self._urlap(user_input, self._get_reconfigure_subentry())

    async def _urlap(self, user_input: dict[str, Any] | None, regi: Any) -> SubentryFlowResult:
        fiokok = {sid: s.title for sid, s in self._get_entry().subentries.items() if s.subentry_type == FIOK and tetelekbol(s.data)}
        if not fiokok:
            return self.async_abort(reason="nincs_tetel_fiok")
        r = dict(regi.data) if regi is not None else {}
        hibak: dict[str, str] = {}
        if user_input is not None:
            bemenet = {k: v for k, v in user_input.items() if k != "nev" and v not in (None, "")}
            if bemenet.get(elofizetes.CONF_HONAP) is not None:
                bemenet[elofizetes.CONF_HONAP] = int(bemenet[elofizetes.CONF_HONAP])
            adat, hibak = elofizetes.ervenyesit({k: r[k] for k in ("kulcs", "tol") if r.get(k)} | bemenet, dt_util.now().date())
            if not (user_input.get("nev") or "").strip():
                hibak["nev"] = "nev_kell"
            if not hibak:
                if regi is not None:
                    return self.async_update_and_abort(self._get_entry(), regi, title=user_input["nev"].strip(), data=adat)
                return self.async_create_entry(title=user_input["nev"].strip(), data=adat)
        alap = r | ({k: v for k, v in user_input.items()} if user_input else {})
        fiok_alap = alap.get("fiok") if alap.get("fiok") in fiokok else next(iter(fiokok))

        def javasolt(k: str) -> dict[str, Any]:
            v = alap.get(k)
            return {"description": {"suggested_value": v}} if v not in (None, "") else {}

        mezok: dict[Any, Any] = {
            vol.Required("nev", default=(alap.get("nev") or (regi.title if regi is not None else ""))): TextSelector(),
            vol.Required("fiok", default=fiok_alap): SelectSelector(
                SelectSelectorConfig(options=[{"value": k, "label": v} for k, v in fiokok.items()], mode=SelectSelectorMode.DROPDOWN)),
            vol.Optional(elofizetes.CONF_SZOLGALTATO, **javasolt(elofizetes.CONF_SZOLGALTATO)): TextSelector(),
            # 2.13.0: pénznem (alap HUF); devizában az összeg két tizedesig, a forint az MNB-árfolyamból
            # A fordítási kulcs csak kisbetűs lehet (hassfest) – az űrlapon „eur”, tárolva „EUR” (ervenyesit nagybetűsít).
            vol.Required(elofizetes.CONF_PENZNEM, default=(alap.get(elofizetes.CONF_PENZNEM) or elofizetes.HUF).lower()): SelectSelector(
                SelectSelectorConfig(options=[p.lower() for p in elofizetes.PENZNEMEK], translation_key="tetel_penznem", mode=SelectSelectorMode.DROPDOWN)),
            vol.Required(elofizetes.CONF_OSSZEG, **({"description": {"suggested_value": float(alap[elofizetes.CONF_OSSZEG])}}
                                                    if alap.get(elofizetes.CONF_OSSZEG) not in (None, "") else {})): NumberSelector(
                NumberSelectorConfig(min=0.01, max=100000000, step=0.01, mode=NumberSelectorMode.BOX)),
            vol.Required(elofizetes.CONF_GYAKORISAG, default=alap.get(elofizetes.CONF_GYAKORISAG, "havi")): SelectSelector(
                SelectSelectorConfig(options=list(elofizetes.GYAKORISAG), translation_key="tetel_gyakorisag", mode=SelectSelectorMode.LIST)),
            vol.Required(elofizetes.CONF_NAP, default=alap.get(elofizetes.CONF_NAP, 1)): NumberSelector(
                NumberSelectorConfig(min=1, max=31, step=1, mode=NumberSelectorMode.BOX)),
            vol.Optional(elofizetes.CONF_HONAP, **({"description": {"suggested_value": str(alap[elofizetes.CONF_HONAP])}}
                                                   if alap.get(elofizetes.CONF_HONAP) else {})): SelectSelector(
                SelectSelectorConfig(options=[str(i) for i in range(1, 13)], translation_key="honap", mode=SelectSelectorMode.DROPDOWN)),
            vol.Required(elofizetes.CONF_FIZETESI_MOD, default=alap.get(elofizetes.CONF_FIZETESI_MOD, "kartya")): SelectSelector(
                SelectSelectorConfig(options=list(elofizetes.FIZETESI_MOD), translation_key="tetel_fizetesi_mod", mode=SelectSelectorMode.LIST)),
        }
        # módosításnál a lépés neve „reconfigure” – különben a beküldött űrlap az async_step_user-be (új tétel) menne
        return self.async_show_form(step_id="reconfigure" if regi is not None else "user", data_schema=vol.Schema(mezok), errors=hibak)


class PostafiokFlow(ConfigSubentryFlow):
    """E-mail fiók (IMAP) a számlák beolvasásához. Látható mező csak kettő: e-mail cím és (alkalmazás)jelszó; a
    szerver, a port és az SSL a cím domainjéből jön (Gmail, Freemail, Citromail, Yahoo, iCloud; ismeretlennél
    „imap.<domain>”), a név a cím „@” előtti része. A Haladó rész (összecsukva): név, szerver, port, SSL,
    visszatekintés, Kuka – ismeretlen szervernél kinyitva.

    Mentés előtt bejelentkezéssel ellenőrzi (a panel varázslójával közös úton: email_ha). Csak olvas: semmit nem
    töröl, nem helyez át, nem jelöl olvasottnak. Új postafiók után a felderítés megkeresi a számlákat."""

    def __init__(self) -> None:
        super().__init__()
        self._regi: dict[str, Any] = {}
        self._szerkesztes = False
        self._oauth_data: dict[str, Any] = {}
        self._oauth_nev = ""
        self._oauth_code: oauth.DeviceCode | None = None
        self._oauth_tokens: oauth.Tokens | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        from .email_ha import bejelentkezes_ellenorzes, postafiok_adat  # noqa: PLC0415

        hibak: dict[str, str] = {}
        bemenet: dict[str, Any] = {}
        halado_nyitva = False
        if user_input is not None:
            bemenet = {k: v for k, v in user_input.items() if k != "halado"} | dict(user_input.get("halado") or {})
            regi = self._regi if self._szerkesztes else {}
            if regi and email_szamlak.cim_domain(bemenet.get(CONF_EMAIL_CIM, "")) != email_szamlak.cim_domain(regi.get(CONF_EMAIL_CIM, "")) \
                    and bemenet.get(CONF_IMAP_SZERVER) == regi.get(CONF_IMAP_SZERVER):
                bemenet.pop(CONF_IMAP_SZERVER, None)  # más levelezőre váltott: a szerver az új címből
            adat, nev = postafiok_adat(bemenet, regi)
            if email_szamlak.levelezo(adat[CONF_EMAIL_CIM])["kulcs"] == "outlook" and adat[CONF_IMAP_SZERVER] == oauth.IMAP_HOST:
                if not email_szamlak.CIM_MINTA.match(adat[CONF_EMAIL_CIM]):
                    hibak["base"] = "cim_hibas"
                else:
                    self._oauth_data = {**adat, CONF_JELSZO: "", CONF_IMAP_SZERVER: oauth.IMAP_HOST,
                                        CONF_IMAP_PORT: 993, CONF_IMAP_SSL: True}
                    self._oauth_nev = nev
                    return await self.async_step_outlook()
            elif hiba := await bejelentkezes_ellenorzes(self.hass, adat, nev):
                hibak["base"] = hiba
                lv = email_szamlak.levelezo(adat[CONF_EMAIL_CIM])
                halado_nyitva = hiba in ("kapcsolat", "szerver_ismeretlen") or not lv["ismert"]
                bemenet.setdefault(CONF_IMAP_SZERVER, adat[CONF_IMAP_SZERVER])
            elif self._szerkesztes:
                return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(), title=nev, data=adat)
            else:
                return self.async_create_entry(title=nev, data=adat)
        alap = {**self._regi, **bemenet}
        alap.pop(CONF_JELSZO, None)  # a jelszót soha nem töltjük vissza az űrlapba
        alap.pop(oauth.REFRESH_TOKEN, None)
        cim = alap.get(CONF_EMAIL_CIM, "")
        lv = email_szamlak.levelezo(cim) if cim else None

        def javasolt(kulcs: str, ertek: Any) -> dict[str, Any]:
            return {"description": {"suggested_value": ertek}} if ertek not in (None, "") else {}

        halado = vol.Schema({
            vol.Optional("nev", **javasolt("nev", alap.get("nev"))): TextSelector(),
            vol.Optional(CONF_IMAP_SZERVER, **javasolt(CONF_IMAP_SZERVER, alap.get(CONF_IMAP_SZERVER))): TextSelector(),
            vol.Optional(CONF_IMAP_PORT, default=alap.get(CONF_IMAP_PORT, email_szamlak.ALAP_PORT)): NumberSelector(
                NumberSelectorConfig(min=1, max=65535, step=1, mode=NumberSelectorMode.BOX)),
            vol.Optional(CONF_IMAP_SSL, default=alap.get(CONF_IMAP_SSL, True)): BooleanSelector(),
            vol.Optional(CONF_EMAIL_NAPOK, default=alap.get(CONF_EMAIL_NAPOK, email_szamlak.ALAP_NAPOK)): NumberSelector(
                NumberSelectorConfig(min=1, max=400, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="nap")),
            vol.Optional(CONF_EMAIL_KUKA, default=alap.get(CONF_EMAIL_KUKA, True)): BooleanSelector(),
        })
        mezok: dict[Any, Any] = {
            vol.Required(CONF_EMAIL_CIM, default=cim): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)),
            vol.Optional(CONF_JELSZO):
                TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required("halado"): section(halado, {"collapsed": not halado_nyitva}),
        }
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(mezok), errors=hibak,
            description_placeholders={
                "levelezo": f" – {lv['nev']}" if lv and lv["nev"] else "",
                "lepesek": email_szamlak.lepesek_szoveg(lv["kulcs"] if lv else "alap"),
                "jelszo_megjegyzes": "Üresen hagyva a régi jelszó marad." if self._szerkesztes and self._regi.get(CONF_JELSZO) else "",
                **email_szamlak.JELSZO_URL,  # a hibaüzenetek linkjei (hassfest: URL nem lehet a fordításban)
            },
        )

    async def async_step_outlook(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Register a user-provided Microsoft public client; no client secret or mailbox password."""
        errors = {}
        if user_input is not None:
            try:
                self._oauth_code = await self.hass.async_add_executor_job(oauth.start, user_input[oauth.CLIENT_ID])
                self._oauth_tokens = None
                return await self.async_step_outlook_confirm()
            except oauth.OAuthError as err:
                errors["base"] = str(err)
        previous = self._regi.get(oauth.CLIENT_ID)
        field = vol.Required(oauth.CLIENT_ID, description={"suggested_value": previous}) if previous else vol.Required(oauth.CLIENT_ID)
        return self.async_show_form(step_id="outlook", data_schema=vol.Schema({field: TextSelector()}), errors=errors,
                                    description_placeholders={"email": self._oauth_data.get(CONF_EMAIL_CIM, "")})

    async def async_step_outlook_confirm(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        from uuid import uuid4
        code = self._oauth_code
        if code is None:
            return await self.async_step_outlook()
        errors = {}
        if user_input is not None:
            try:
                if self._oauth_tokens is None:
                    self._oauth_tokens = await self.hass.async_add_executor_job(oauth.poll, code)
                tokens = self._oauth_tokens
                pf = email_szamlak.Postafiok.adatbol("", self._oauth_nev, self._oauth_data)
                pf.oauth_token = tokens.access
                await self.hass.async_add_executor_job(email_szamlak.bejelentkezes_proba, pf)
            except oauth.OAuthError as err:
                if str(err) in ("oauth_expired", "oauth_declined", "oauth_client", "oauth_reauth", "oauth_failed"):
                    self._oauth_code = None
                    self._oauth_tokens = None
                    return self.async_show_form(step_id="outlook", data_schema=vol.Schema({
                        vol.Required(oauth.CLIENT_ID, description={"suggested_value": code.client_id}): TextSelector()}),
                        errors={"base": str(err)}, description_placeholders={"email": self._oauth_data[CONF_EMAIL_CIM]})
                errors["base"] = str(err)
            except email_szamlak.HitelesitesiHiba:
                self._oauth_code = None
                self._oauth_tokens = None
                return self.async_show_form(step_id="outlook", data_schema=vol.Schema({
                    vol.Required(oauth.CLIENT_ID, description={"suggested_value": code.client_id}): TextSelector()}),
                    errors={"base": "oauth_imap"}, description_placeholders={"email": self._oauth_data[CONF_EMAIL_CIM]})
            except email_szamlak.EmailHiba:
                errors["base"] = "oauth_connection"
            else:
                adat = {**self._oauth_data, oauth.CLIENT_ID: code.client_id,
                        oauth.REFRESH_TOKEN: tokens.refresh, oauth.GENERATION: uuid4().hex}
                self._oauth_code = None
                self._oauth_tokens = None
                if self._szerkesztes:
                    return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(),
                                                       title=self._oauth_nev, data=adat)
                return self.async_create_entry(title=self._oauth_nev, data=adat)
        return self.async_show_form(step_id="outlook_confirm", data_schema=vol.Schema({}), errors=errors,
                                    description_placeholders={"code": code.user_code, "login_url": oauth.LOGIN_URL,
                                                              "email": self._oauth_data[CONF_EMAIL_CIM]})

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        sub = self._get_reconfigure_subentry()
        self._regi = {**sub.data, "nev": sub.title}
        self._szerkesztes = True
        return await self.async_step_user()
