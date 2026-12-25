"""Rezsikövető – a fióktípusok leírója (07a M1).

Egy fióktípus (a tárolt `kozmu` érték) minden olyan tulajdonsága, ami miatt a kód ma a típus nevére ágazik el, egy
helyen: mért-e, hogyan alakul az összeg és az ütem, előírás vagy számla jön-e, van-e havidíj, jelez-e késést… A
tábla a 2.9.2 viselkedését képezi le, betűre; az M2–M3 lépés köti át rá a névre ágazó feltételeket.

Tiszta Python, Home Assistant-import nélkül (a tesztek a csomag mappájából közvetlenül töltik).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FiokTipus:
    kulcs: str  # a tárolt `kozmu` érték
    sorrend: int  # megjelenítési sorrend (a panel fióklistája)
    kategoria: str  # "rezsi" | "egyeb" – az M4 (2.10.0) használja; addig csak leírás
    mert: bool  # van-e mérő és fogyasztás
    osszeg: str  # "mert" | "fix" | "valtozo" | "tetelek" (07b: a fiók tételeiből)
    utem: str  # "beallitott" (számlázási gyakoriság a beállításban) | "szamlakbol" (a számlák időközéből, napokban) | "tetelek"
    bizonylat: str  # "szamla" | "eloiras" | "tetel" (07b: a tételekből előállított)
    havidij: bool  # van-e beállítható / számlákból tanulható havidíj („Saját díjak”) – mért típusnál nem értelmezett
    elmaradt_jelzes: bool  # jelez-e késő számlát és díjváltozást
    azonosito: str  # "mero" | "szerzodes" | "kartya" | "nincs" – mi választja szét az azonos szolgáltatós fiókokat
    egy_gombos: bool  # e-mailes ajánlatból egy gombnyomással létrehozható
    mappa_nelkul_tanul: bool  # számlamappa nélkül is tanul havidíjat (e-mailes értesítőkből, kézi előírásból)
    tanulas_uzenet: str  # "szamla" | "torleszto" – a díjtanulás értesítésének szövegváltozata
    egyseg: str  # a mért (óra) egység; mérő nélkül "db"
    alap_dijszabas: str  # a fiók-varázsló alapértelmezett díjszabása
    mod_felirat: str | None = None  # a panel fiókkártyájának mód-címkéje (mérő nélküli típusnál)
    mod_magyarazat: str | None = None  # a mód-címke magyarázata


_FIX_MAGYARAZAT = "Az összeg időszakonként azonos (a díjszabás vagy az előírás szerint)."

_TABLA = (
    FiokTipus("villany", 0, "rezsi", True, "mert", "beallitott", "szamla", False, True, "mero", False, False, "szamla",
              "kWh", "villany/a1"),
    FiokTipus("gaz", 1, "rezsi", True, "mert", "beallitott", "szamla", False, True, "mero", False, False, "szamla",
              "m³", "gaz/lakossagi"),
    FiokTipus("viz", 2, "rezsi", True, "mert", "beallitott", "szamla", False, True, "mero", False, False, "szamla",
              "m³", "viz/dakov"),
    FiokTipus("tavho", 3, "rezsi", True, "mert", "beallitott", "szamla", False, True, "mero", False, False, "szamla",
              "m³", "tavho/hvsz"),
    FiokTipus("hulladek", 4, "rezsi", False, "fix", "beallitott", "szamla", True, True, "nincs", False, False, "szamla",
              "db", "hulladek/mohu", "fix díj", _FIX_MAGYARAZAT),
    FiokTipus("kozos", 5, "rezsi", False, "fix", "beallitott", "eloiras", True, True, "nincs", False, False, "szamla",
              "db", "kozos/tarsashaz", "előírás", _FIX_MAGYARAZAT),
    FiokTipus("tavkozles", 6, "rezsi", False, "fix", "beallitott", "szamla", True, True, "nincs", True, False, "szamla",
              "db", "tavkozles/elofizetes", "fix díj", _FIX_MAGYARAZAT),
    FiokTipus("hitel", 7, "egyeb", False, "fix", "beallitott", "eloiras", True, True, "szerzodes", True, True, "torleszto",
              "db", "hitel/torleszto", "törlesztő", _FIX_MAGYARAZAT),
    FiokTipus("uzemanyag", 8, "egyeb", False, "valtozo", "szamlakbol", "szamla", False, False, "kartya", True, False,
              "szamla", "db", "uzemanyag/kartya", "tankolás szerint",
              "A havi gyűjtőszámla összege a tankolt mennyiségtől függ: nincs havidíj."),
    # 07b: tételes fiók (előfizetések, biztosítások) – az összegek a tételekből (elofizetes.py), nincs mérő és számla
    FiokTipus("elofizetes", 9, "egyeb", False, "tetelek", "tetelek", "tetel", False, False, "nincs", False, False,
              "szamla", "db", "elofizetes/tetelek", "tételes",
              "Fix díjú előfizetések és biztosítások: minden sor egy tétel saját összeggel, gyakorisággal és esedékességgel."),
)

TIPUSOK: dict[str, FiokTipus] = {t.kulcs: t for t in sorted(_TABLA, key=lambda t: t.sorrend)}
KOZMUVEK: list[str] = list(TIPUSOK)  # megjelenítési sorrendben
MERO_NELKULI: frozenset[str] = frozenset(k for k, t in TIPUSOK.items() if not t.mert)
VALTOZO: frozenset[str] = frozenset(k for k, t in TIPUSOK.items() if t.osszeg == "valtozo")


def tipus(kozmu: str) -> FiokTipus:
    """A fióktípus leírója. Ismeretlen kulcsra KeyError (nem csendes alapérték)."""
    return TIPUSOK[kozmu]
