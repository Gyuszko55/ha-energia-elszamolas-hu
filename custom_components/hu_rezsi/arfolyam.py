"""Rezsikövető – devizaárfolyam az MNB-től (2.13.0, devizás előfizetési tételekhez).

Az MNB hivatalos napi középárfolyama (ingyenes, kulcs nélküli SOAP-szolgáltatás, `GetExchangeRates`). A Rezsikövető
csak akkor kér le, ha van devizás tétel, és csak a használt pénznemeket; naponta legfeljebb néhányszor (MNB a
munkanapokon délelőtt teszi közzé). A letöltött napok a HA tárhelyén maradnak (`hu_rezsi_arfolyam`), így
újraindításkor és az MNB elérhetetlenségekor is van mivel számolni.

Keresés (`ar`): egy napra az aznap vagy előtte közzétett utolsó árfolyam (hétvégén, ünnepen a megelőző munkanapé);
jövőbeli napra a legutóbbi. Az egység (pl. JPY: 100) szerint egy egységre számolva.

A feldolgozás (`feldolgoz`, `keres`) tiszta függvény; a lekérés és a tár a `Arfolyamok` osztályban.
"""

from __future__ import annotations

import asyncio
import logging
import re
import xml.etree.ElementTree as ET  # noqa: N817 – csak az MNB válaszának szigorú ellenőrzésére (nincs DTD/entitás)
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

_LOGGER = logging.getLogger(__name__)

# Az MNB SOAP-végpontja csak a http címen válaszol a POST-ra (a https 404-et ad); nyilvános, nem személyes adat.
MNB_URL = "http://www.mnb.hu/arfolyamok.asmx"
MNB_ACTION = "http://www.mnb.hu/webservices/MNBArfolyamServiceSoap/GetExchangeRates"
TAR_KULCS = "hu_rezsi_arfolyam"
UJRA_PERC = 180  # ennyi percenként próbálja újra, ha a mai (munkanapi) árfolyam még nincs meg
MAX_NAP = 420  # ennyi napnál régebbit nem tart meg



def keres_xml(tol: date, ig: date, penznemek: list[str]) -> str:
    return ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">'
            '<soap:Body><GetExchangeRates xmlns="http://www.mnb.hu/webservices/">'
            f"<startDate>{tol.isoformat()}</startDate><endDate>{ig.isoformat()}</endDate>"
            f"<currencyNames>{','.join(sorted(penznemek))}</currencyNames>"
            "</GetExchangeRates></soap:Body></soap:Envelope>")


def feldolgoz(valasz: str) -> dict[str, dict[str, str]]:
    """Az MNB GetExchangeRates SOAP-válasza → {nap: {pénznem: Ft/egység szövegként}}.

    Szigorú (a végpont csak http-n érhető el, ezért a választ nem hisszük el vakon – mint a D-árszabás
    `motor.rugalmas.mnb_arfolyamok`-ja): jól formált boríték és benne jól formált MNBExchangeRates, értelmes dátum,
    pozitív, véges, észszerű sávba eső árfolyam; bármilyen eltérésnél ValueError, a válasz egésze eldobandó."""
    try:
        boritek = ET.fromstring(valasz)
    except ET.ParseError as err:
        raise ValueError(f"nem jól formált XML: {err}") from err
    eredmeny = next((el for el in boritek.iter() if el.tag.rsplit("}", 1)[-1] == "GetExchangeRatesResult"), None)
    if eredmeny is None or not (eredmeny.text or "").strip():
        raise ValueError("a válaszban nincs GetExchangeRatesResult")
    try:
        lista = ET.fromstring(eredmeny.text)
    except ET.ParseError as err:
        raise ValueError(f"az árfolyamlista nem jól formált XML: {err}") from err
    if lista.tag != "MNBExchangeRates":
        raise ValueError(f"váratlan gyökérelem: {lista.tag!r}")
    ki: dict[str, dict[str, str]] = {}
    for nap in lista.findall("Day"):
        try:
            d = date.fromisoformat(nap.get("date") or "")
        except ValueError as err:
            raise ValueError(f"hibás dátum: {nap.get('date')!r}") from err
        for r in nap.findall("Rate"):
            curr = r.get("curr") or ""
            if not re.fullmatch(r"[A-Z]{3}", curr):
                raise ValueError(f"hibás pénznemkód: {curr!r}")
            try:
                a = Decimal((r.text or "").strip().replace(",", ".")) / Decimal(int(r.get("unit") or "1"))
            except (InvalidOperation, ValueError, ZeroDivisionError) as err:
                raise ValueError(f"hibás árfolyam: {curr} {r.text!r}") from err
            if not a.is_finite() or not Decimal("0.0001") <= a <= Decimal(100000):
                raise ValueError(f"sávon kívüli árfolyam: {curr} {a}")
            ki.setdefault(d.isoformat(), {})[curr] = str(a.normalize())
    return ki


def keres(napok: dict[str, dict[str, str]], penznem: str, nap: date) -> tuple[Decimal, date] | None:
    """A nap (vagy előtte) utolsó árfolyama; ha a napnál nincs korábbi, de későbbi van (a tár eleje), az elsőt adja."""
    iso = nap.isoformat()
    jo = sorted(k for k, v in napok.items() if penznem in v)
    if not jo:
        return None
    elotte = [k for k in jo if k <= iso]
    k = elotte[-1] if elotte else jo[0]
    return Decimal(napok[k][penznem]), date.fromisoformat(k)


class Arfolyamok:
    """Integráció szintű árfolyam-tár (minden otthon közös): `hass.data[DOMAIN]["arfolyam"]`."""

    def __init__(self, hass: Any) -> None:
        from homeassistant.helpers.storage import Store

        self.hass = hass
        self._tar = Store(hass, 1, TAR_KULCS)
        self.napok: dict[str, dict[str, str]] = {}
        self.lekerve: dict[str, str] = {}  # pénznem → az utolsó sikeres lekérés ideje (iso)
        self.probalva: datetime | None = None
        self.hiba: str | None = None
        self._zar = asyncio.Lock()

    async def betolt(self) -> None:
        adat = await self._tar.async_load() or {}
        self.napok = adat.get("napok") or {}
        self.lekerve = adat.get("lekerve") or {}

    def ar(self, penznem: str, nap: date) -> tuple[Decimal, date] | None:
        return keres(self.napok, penznem, nap)

    def _kell(self, penznemek: set[str], tol: date, most: datetime) -> tuple[date, list[str]] | None:
        """Mit kell lekérni: az új pénznemet tol-tól, a meglévőt az utolsó tárolt naptól (ha a mai még nincs meg)."""
        ma = most.date()
        hianyzo = sorted(p for p in penznemek if not any(p in v for v in self.napok.values()))
        regi = [p for p in penznemek if p not in hianyzo]
        if hianyzo:
            if self.probalva and most - self.probalva < timedelta(minutes=15):
                return None
            return tol, sorted(penznemek)
        utolso = max((k for k, v in self.napok.items() if any(p in v for p in regi)), default=None)
        if utolso and utolso >= ma.isoformat():
            return None
        if self.probalva and most - self.probalva < timedelta(minutes=UJRA_PERC):
            return None
        kezd = date.fromisoformat(utolso) + timedelta(days=1) if utolso else tol
        return min(kezd, ma), sorted(penznemek)

    async def frissit(self, penznemek: set[str], tol: date, most: datetime) -> None:
        """Lekérés az MNB-től, ha kell (új pénznem, vagy a mai árfolyam még nincs meg). Hiba esetén a tárolttal megy
        tovább (naplóz, nem dob)."""
        penznemek = {p for p in penznemek if p and p != "HUF"}
        if not penznemek:
            return
        async with self._zar:
            kell = self._kell(penznemek, tol, most)
            if not kell:
                return
            kezd, lista = kell
            self.probalva = most
            try:
                from homeassistant.helpers.aiohttp_client import async_get_clientsession

                sess = async_get_clientsession(self.hass)
                async with asyncio.timeout(30):
                    v = await sess.post(MNB_URL, data=keres_xml(kezd, most.date(), lista).encode(),
                                        headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": f'"{MNB_ACTION}"'})
                    v.raise_for_status()
                    szoveg = await v.text()
            except Exception as err:  # noqa: BLE001 – hálózati / szolgáltatási hiba: marad a tárolt árfolyam
                self.hiba = f"{type(err).__name__}: {err}"[:200]
                _LOGGER.warning("MNB-árfolyam lekérése nem sikerült (%s) – a tárolt árfolyammal számolok", self.hiba)
                return
            try:
                uj = feldolgoz(szoveg)
            except ValueError as err:
                self.hiba = f"hibás MNB-válasz: {err}"[:200]
                _LOGGER.warning("MNB-árfolyam: %s – a tárolt árfolyammal számolok", self.hiba)
                return
            if not uj and any(p not in str(self.napok) for p in lista):
                self.hiba = "az MNB nem adott árfolyamot"
                _LOGGER.warning("MNB-árfolyam: üres válasz (%s, %s–%s)", ",".join(lista), kezd, most.date())
            for nap, ertekek in uj.items():
                self.napok.setdefault(nap, {}).update(ertekek)
            hatar = (most.date() - timedelta(days=MAX_NAP)).isoformat()
            self.napok = {k: v for k, v in self.napok.items() if k >= hatar}
            if uj:
                self.hiba = None
                for p in lista:
                    self.lekerve[p] = most.isoformat()
            await self._tar.async_save({"napok": self.napok, "lekerve": self.lekerve})
