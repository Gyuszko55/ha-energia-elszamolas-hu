# 07a – Fióktípusok: megvalósítási utasítás

> **Kinek szól:** a kódot módosító fejlesztőnek / AI-ügynöknek. A „miért” a `07_FIOKTIPUSOK.md`-ben van; ez a „mit és hogyan”.
> **Kiindulási állapot:** `main`, 2.9.2 (`8190d1e`). A sorszámok erre a változatra értendők – módosítás előtt
> kereséssel (`grep`) ellenőrizd őket, ne a sorszámra hagyatkozz.
> **Dátum:** 2026-12-25
> **Állapot (2026-12-25):** M0–M6 kész (PR #3–#8, Energia-ütemező #25). Eltérések a leírttól: M2-ben a „nincs saját díj”
> feltétele `not t.mert and not t.havidij` (a `havidij` a mért típusoknál nem értelmezett); M5-ben az `azonosito` mezőnek
> egy közös felirata van („Szerződésszám, kártya- vagy ügyfélszám”), mert egy mező fordításának egy felirata lehet.

## Általános szabályok

1. **Lépésenként egy ág és egy PR** (M0 … M6), ebben a sorrendben. Egy lépés nem nyúl a következő lépés dolgaihoz.
2. **M1–M3 tiszta átszervezés:** a felhasználó semmilyen változást nem láthat. Meglévő tesztet ezekben a lépésekben
   módosítani tilos; ha egy teszt elpirosodik, a kód a hibás.
3. **Tárolt adat:** a fiók `kozmu` mezője és a tárolt számlák szerkezete nem változik. Nincs config entry
   verzióemelés; az új mezők opcionálisak, hiányuk a régi viselkedést adja.
4. **Mit szabad, mit nem a típusnévvel:**
   - Szabad: típus szerint kulcsolt **felirat-tábla** (név, ikon, szín, hang-szavak), ha minden típusra van sora.
   - Nem szabad: `if kozmu == "hitel"` jellegű **logikai elágazás** a mérő nélküli típusokra (`hulladek`, `kozos`,
     `tavkozles`, `hitel`, `uzemanyag`). Helyette a leíró egy képessége.
   - Maradhat: a mért közművek saját logikája (`villany`, `gaz`, `viz`, `tavho`) – az valódi modul-különbség.
5. **Importok:** a HA nélküli modulok a tesztekben a csomag mappájából közvetlenül töltődnek (`tests/conftest.py`).
   Az új modulra is a meglévő minta kell: `try: from . import x` / `except ImportError: import x`.
6. **Verzió és napló:** M1–M3 nem emel verziót (belső változás, a CHANGELOG-ba egy sor „Belső” címkével az M3
   végén). M4 → 2.10.0, M5 → 2.10.x vagy 2.11.0. Stílus: a meglévő CHANGELOG és kézikönyv szerint, valódi
   személyes adat (számlaszám, szerződésszám, név) sehol.
7. **Minden lépés végén:** teljes `pytest`, `hassfest`, és a panel kézi megnyitása a próba-HA-ban (`dev/ha/`).

## M0 – Tesztek a CI-ban (előfeltétel)

A `.github/workflows/validate.yml` ma csak `hassfest`-et és HACS-ellenőrzést futtat; a `tests/` nem fut a CI-ban.

- Új job: `pytest` (Python a HA aktuális követelménye szerint; `homeassistant`, `pytest` és a tesztek által használt
  csomagok telepítése – a pontos listát a tesztek importjaiból állítsd össze).
- **Kész, ha:** a `main` mostani állapotán a job zöld, és PR-on is fut.

## M1 – `fioktipusok.py`: a leíró tábla

Új fájl: `custom_components/hu_rezsi/fioktipusok.py` – tiszta Python, HA-import nélkül.

```python
@dataclass(frozen=True)
class FiokTipus:
    kulcs: str            # a tárolt `kozmu` érték
    sorrend: int          # megjelenítési sorrend (a panel.py mai `sorrend` táblája)
    kategoria: str        # "rezsi" | "egyeb"
    mert: bool            # van-e mérő és fogyasztás
    osszeg: str           # "mert" | "fix" | "valtozo"
    utem: str             # "beallitott" | "szamlakbol"
    bizonylat: str        # "szamla" | "eloiras"
    havidij: bool         # van-e beállítható / számlákból tanulható havidíj („Saját díjak”)
    elmaradt_jelzes: bool # jelez-e késő számlát és díjváltozást
    azonosito: str        # "mero" | "szerzodes" | "kartya" | "nincs"
    egy_gombos: bool      # e-mailes ajánlatból egy gombnyomással létrehozható
    mappa_nelkul_tanul: bool  # számlamappa nélkül is tanul havidíjat (ma: csak hitel)
    tanulas_uzenet: str   # "szamla" | "torleszto" – a díjtanulás értesítésének szövegváltozata
    egyseg: str           # const.EGYSEG mai értéke
    alap_dijszabas: str   # config_flow.ALAP_DIJSZABAS mai értéke
    mod_felirat: str | None      # a panel kártyájának mód-címkéje (rezsi-panel-fo.js ~868)
    mod_magyarazat: str | None
```

A tábla (a mai viselkedés pontos leképezése):

| kulcs | sorrend | kategoria | mert | osszeg | utem | bizonylat | havidij | elmaradt_jelzes | azonosito | egy_gombos | mappa_nelkul_tanul | tanulas_uzenet | mod_felirat |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `villany` | 0 | rezsi | igen | mert | beallitott | szamla | – | igen | mero | nem | nem | szamla | – |
| `gaz` | 1 | rezsi | igen | mert | beallitott | szamla | – | igen | mero | nem | nem | szamla | – |
| `viz` | 2 | rezsi | igen | mert | beallitott | szamla | – | igen | mero | nem | nem | szamla | – |
| `tavho` | 3 | rezsi | igen | mert | beallitott | szamla | – | igen | mero | nem | nem | szamla | – |
| `hulladek` | 4 | rezsi | nem | fix | beallitott | szamla | igen | igen | nincs | nem | nem | szamla | „fix díj” |
| `kozos` | 5 | rezsi | nem | fix | beallitott | eloiras | igen | igen | nincs | nem | nem | szamla | „előírás” |
| `tavkozles` | 6 | rezsi | nem | fix | beallitott | szamla | igen | igen | nincs | igen | nem | szamla | „fix díj” |
| `hitel` | 7 | egyeb | nem | fix | beallitott | eloiras | igen | igen | szerzodes | igen | igen | torleszto | „törlesztő” |
| `uzemanyag` | 8 | egyeb | nem | valtozo | szamlakbol | szamla | nem | nem | kartya | igen | nem | szamla | „tankolás szerint” |

A mért típusoknál a `havidij` nem értelmezett (ott a `SAJAT_DIJ_MEZOK` közmű szerinti sora dönt, az marad).
A `mod_magyarazat` szövegei a `rezsi-panel-fo.js` 868–869. sorából, betűre azonosan.

Függvények és állandók:

- `TIPUSOK: dict[str, FiokTipus]`, `KOZMUVEK: list[str]` (sorrend szerint), `tipus(kozmu) -> FiokTipus`
  (ismeretlen kulcsra `KeyError`, nem csendes alapérték).
- `MERO_NELKULI = {k for k,t in TIPUSOK.items() if not t.mert}`, `VALTOZO = {… if t.osszeg == "valtozo"}`.

Átkötés ebben a lépésben (csak az állandók forrása változik, a használatuk nem):

- `const.py`: `EGYSEG`, `FIX_DIJAS`, `VALTOZO_OSSZEGU` a táblából származik (ugyanazzal a tartalommal).
- `config_flow.py` 125, 127: `KOZMUVEK`, `ALAP_DIJSZABAS` a táblából.
- `panel.py` 678: `sorrend` a táblából.
- `motor/dijszabas.py` 129: az engedett `kozmu` értékek `KOZMUVEK`-ből.
- `ai_beolvaso.py` 24: `KOZMUVEK` a táblából – előbb ellenőrizd, hogy a sorrend (ott a `hulladek` a `tavho` előtt
  áll) nem kerül-e be tesztelt sémába vagy promptba; ha igen, ott a mai sorrend marad.
- `motor/tipusok.py` `Kozmu` enum: marad; teszt biztosítja, hogy az értékei megegyeznek `KOZMUVEK`-kel.

Új teszt (`tests/test_fioktipusok.py`):

- `MERO_NELKULI == {"hulladek","kozos","tavkozles","hitel","uzemanyag"}`, `VALTOZO == {"uzemanyag"}`.
- Minden típusra van sor ezekben a felirat-táblákban: `hang.KOZMU_SZAVAK`, `hang.KOZMU_NEV`,
  `ai_tajekoztato.KOZMU_NEV`, `sablon.KOZMU_SZAVAK`, a `dijszabasok/szolgaltatok.yaml` `egyedi` sora.
- `alap_dijszabas` létező díjszabás-fájlra mutat.

**Kész, ha:** a teljes tesztcsomag változtatás nélkül zöld; `git grep` szerint a közműlista már csak a
`fioktipusok.py`-ban van felsorolva (a felirat-táblákon és a JS-en kívül).

## M2 – Python: névre elágazás helyett képesség

Segédfüggvény a `beallitas.py`-ba: `tipus(data) -> FiokTipus` (a `data[CONF_KOZMU]` alapján). A `fix_dijas(data)`
marad (a mérő nélküli gázátalányt is fedi), a belsejében `not tipus(data).mert or …`.

| Hely (2.9.2) | Ma | Legyen |
|---|---|---|
| `koordinator.py` 1042 | `kozmu == "hitel"` | `t.mappa_nelkul_tanul` |
| `koordinator.py` 1431–1435 | `kozmu in VALTOZO_OSSZEGU` → napos ütem, átlag | `t.utem == "szamlakbol"` |
| `koordinator.py` 1642, 1646 | `VALTOZO_OSSZEGU` a statisztika `honap=` és `valtozo=` paraméterénél | `t.utem == "szamlakbol"`, ill. `not t.elmaradt_jelzes` |
| `koordinator.py` 2072, 2120, 2201 | `kozmu not in FIX_DIJAS` (gázátalány kiszűrése) | `t.mert` |
| `koordinator.py` 2074, 2136 | `kozmu in VALTOZO_OSSZEGU` → nincs saját díj, nincs tanulás | `not t.havidij` |
| `koordinator.py` 2174 | `kozmu == "hitel"` → törlesztős szöveg | `t.tanulas_uzenet == "torleszto"` (a két szöveg betűre marad) |
| `config_flow.py` 434 | `kozmu not in FIX_DIJAS` | `t.mert` |
| `config_flow.py` 526 | `not in VALTOZO_OSSZEGU` → ütem-mező | `t.utem == "beallitott"` |
| `email_ha.py` 59 | `EGY_GOMBOS` szótár | `{k: t.alap_dijszabas for … if t.egy_gombos}` |
| `email_ha.py` 654 | `in VALTOZO_OSSZEGU` → nincs `szamlazas_honap` | `t.utem == "szamlakbol"` |
| `email_szamlak.py` 860 | `kozmu == "hitel"` → szerződésszám tanulása | `t.azonosito == "szerzodes"` |
| `szamla_import.py` `szamla_statisztika(valtozo=…)` | egy kapcsoló két dologra | két paraméter: `elmaradt_jelzes`, `atlag_osszeg` (a hívó a leíróból adja) |

A `szamla_import.py` 52–54 (`FORRAS_KOZMU`: beolvasó → típus) és az `email_szamlak.py` 806–807 (`FORRASOK`) adat,
nem elágazás: marad.

**Kész, ha:** `git grep -nE '"(hitel|uzemanyag)"' -- 'custom_components/hu_rezsi/*.py'` csak a `fioktipusok.py`-t,
felirat-táblákat és a beolvasó → típus táblákat adja; a `VALTOZO_OSSZEGU` és a `FIX_DIJAS` neve a `const.py`-on
kívül nem szerepel; a tesztek változtatás nélkül zöldek.

## M3 – Panel: a leíró a websocket-válaszban

`panel.py` `_fiok_adat` (~184): új kulcs a fiók adatában:

```python
"tipus": {"kategoria", "mert", "osszeg", "utem", "bizonylat", "havidij", "mod_felirat", "mod_magyarazat"}
```

Az e-mailes ajánlatok szótárába (`email_ha.py`, ahol az ajánlat `kozmu` kulcsa keletkezik) új `egy_gombos` kulcs.

`frontend/rezsi-panel-fo.js`:

| Hely | Ma | Legyen |
|---|---|---|
| 107 és használatai (1478, 1540, 1845, 1869) | `ELOIRAS.has(f.kozmu)` | `f.tipus.bizonylat === "eloiras"`; az `ELOIRAS` állandó törlendő |
| 868–869 | `f.kozmu === …` lánc a mód-címkére | `f.tipus.mod_felirat`, `f.tipus.mod_magyarazat` |
| 1354 | `["tavkozles","hitel","uzemanyag"].includes(a.kozmu)` | `a.egy_gombos` |
| 1870 | `f.fix_dij && !f.gaz_atalany && f.kozmu !== "uzemanyag"` | `f.fix_dij && !f.gaz_atalany && f.tipus.havidij` |

Marad: az `IKON`, `KOZMU`, `KOZMU_T` táblák és a `.km-*` színek (felirat-tábla); a mért közművek feltételei
(`f.kozmu === "gaz"`, `"viz"`); a közös költség saját szövege (1936).

**Megvizsgálva, nem hiba (2026-12-25):** 4780–4789 – az „Új előírás” űrlap `tipus` mezője `kozos`-nál `"eloiras"`,
hitelnél `"egyeb"`. A Pythonban az `"eloiras"` típus csak a folyószámla feliratát adja (`folyoszamla.py` 31:
„Közös költség előírás”); a hitel törlesztőjére az `"egyeb"` („Számla”) a helyes, az `"eloiras"` rossz feliratot
adna – a `tipus` ne változzon. Egyetlen apróság: a párbeszédablak címe hitelnél „Számla – …” (785. sor, csak `kozos`-nál
„Előírás – …”). Ez az M3-ban a `f.tipus.bizonylat === "eloiras"` feltételre köthető (a cím, nem a `tipus` mező) –
látható változás, ezért nem az M3-ban, hanem az M4-gyel együtt, a CHANGELOG-ban jelezve.

A panel-fájl gyorsítótár-verzióját (ahol a `panel.py` a JS-t regisztrálja) emelni kell.

**Kész, ha:** a próba-HA-ban minden fióktípus kártyája, a Témák táblái és az e-mailes ajánlatok ugyanúgy néznek
ki, mint előtte; a JS-ben `"hitel"` és `"uzemanyag"` csak felirat-táblában szerepel.

## M4 – Kategória: rezsi és egyéb kiadás (2.10.0)

Döntés (2026-12-25): hitel, lízing, üzemanyagkártya **nem rezsi**; internet, TV, telefon **rezsi**.

1. **Beállítás:** új opcionális fiókmező `CONF_KATEGORIA = "kategoria"` (`rezsi` | `egyeb`). `beallitas.kategoria(data)`
   = a mező értéke, hiányában `tipus(data).kategoria`. A fiók-varázsló Elszámolás lépésében választó
   („Beleszámít a rezsibe: igen / nem”), `translations/hu.json` és `en.json`.
2. **`osszesites.haztartas_reszek(koord, fajta, kategoria="rezsi")`:** csak az adott kategória fiókjai.
3. **`osszesites.osszesites()` válasza:** az `eddig_ft`, `varhato_ft`, `esedekes_ft` mostantól csak a rezsi;
   új `egyeb_eddig_ft`, `egyeb_varhato_ft`, `egyeb_esedekes_ft`; minden fiók kap `kategoria` kulcsot. A
   `fizetendo_ft`, `lejart_ft`, `kovetkezo_hatarido` **minden fiókra** szól (a befizetendő számla kategóriától
   függetlenül befizetendő).
4. **Szenzorok (`sensor.py` ~638, 738):** a három `HaztartasOsszesen` a rezsit mutatja; három új szenzor
   `egyeb_eddig`, `egyeb_varhato`, `egyeb_esedekes` (unique_id: `{entry_id}_egyeb_{fajta}`, fordítási kulcsokkal,
   „Egyéb kiadások – …” névvel); értékük `None`, ha a háztartásban nincs egyéb fiók. A `HaztartasFizetendo`
   változatlan, attribútumban kategória szerinti bontással.
5. **`panel.py` `ws_adatok` (~460–491):** az `osszesen.eddig / varhato / esedekes` csak a rezsi fiókokból; új
   `osszesen.egyeb = {eddig, varhato, esedekes}`. Az `ai_tajekoztato.py` 188 és a `hang.py` „rezsi eddig”
   válasza ugyanígy a rezsi; az egyéb külön mondatban.
6. **Panel (JS):** az áttekintő „esedékes” és „havi átlag” csempéje a rezsi; alatta külön sor „Egyéb kiadások”
   (csak ha van ilyen fiók). A Témák tábláinak összegsora (1078, 1097) rezsi-részösszeg + egyéb-részösszeg. Az
   egyéb fiók kártyáján „nem rezsi” címkeszalag. Külön fül nem készül.
7. **Ház és rezsi kártya (Energia-ütemező, külön tároló, nyilvános) – együtt kell kiadni.** A kártya
   (`hu_energia_utemezo/frontend/haz-es-rezsi-kartya.js`, `_hitelBontas`, 1.9.2 óta) ma maga vonja ki a hitelfiókok
   részét a `hu_rezsi.osszesites` háztartási `varhato_ft`-jéből (és a `fizetendo_ft` / `lejart_ft` rezsi-részéből).
   Ha az M4 után a `varhato_ft` eleve csak a rezsi, a kártya **kétszer vonja le** a hitelt (hibás, akár negatív
   összeg). Teendő a kártyában:
   - ha a válaszban van `egyeb_varhato_ft` (vagy a fiókoknál `kategoria`), **ne vonjon le**: a rezsi a `varhato_ft`,
     az egyéb az `egyeb_*`; a fiókok szétválasztása a `kategoria` kulcs szerint (nem `kozmu === "hitel"`), így az
     üzemanyag és a felhasználó által átkapcsolt fiók is jó helyre kerül;
   - régi Rezsikövetőnél (nincs `egyeb_*`) a mai kivonás marad – a kártya mindkét változattal működjön;
   - a fizetendő továbbra is minden fiókot tartalmaz, a rezsi/egyéb bontás fiókonként.
   Kiadási sorrend: előbb a kártya (visszafelé kompatibilis), utána a Rezsikövető 2.10.0. **Kész, ha:** a kártya a
   2.9.x és a 2.10.0 Rezsikövetővel is ugyanazt a rezsi- és hitel-összeget mutatja egy villany + hitel háztartásban.
8. **Más fogyasztók, teendő nélkül, csak dokumentálni:** a `*_rezsi_eddig_osszesen` / `*_rezsi_varhato_osszesen`
   szenzorokat olvasó saját kártyák (pl. fali tablet ház-lapja) mostantól csak a rezsit mutatják – ez a cél; a
   `rezsikoveto-kartya.js` fiókonkénti `varhato_ft`-t összegez, nem a háztartási összeget (ellenőrizni, hogy a
   „nyitott” listába az egyéb fiókok is kellenek-e – a fizetendő szempontjából igen).
9. **Egyszeri értesítés** frissítés után, ha a háztartásban van egyéb fiók: a hitel/lízing/üzemanyag mostantól
   külön összegben látszik, a fiók beállításában visszakapcsolható. Tárolt jelzővel, egyszer.

Új tesztek (`tests/test_kategoria_2100.py`): alapértelmezés típusonként; felülírás mindkét irányban; a háztartás
összegei kategóriánként; a `fizetendo_ft` mindent tartalmaz; régi (kategória nélküli) fiókadat változatlanul töltődik.

**Kész, ha:** egy villany + hitel + üzemanyag háztartásban a „rezsi” összeg csak a villanyé, az „egyéb” a másik
kettőé, a „Fizetendő” mindháromé. A Ház és rezsi kártya (7. pont) ugyanezt mutatja, kettős levonás nélkül.

## M5 – Saját azonosító mező

1. **Fiók:** új opcionális `CONF_AZONOSITO = "azonosito"`. A fiók e-mailes lépésében (`config_flow.py` ~354):
   `t.azonosito == "mero"` → a mai `email_mero` mező változatlanul; `"szerzodes"` → helyette `azonosito`
   „Szerződésszám” felirattal; `"kartya"` → `azonosito` „Kártya- vagy ügyfélszám” felirattal; `"nincs"` → a mai mező
   (változatlan viselkedés). Szerkesztéskor a régi `email_mero` értéke előtöltődik az `azonosito`-ba.
2. **Olvasás (`email_szamlak.py` ~858):** `data.get("azonosito") or data.get("email_mero")` – a régi beállítás
   átírás nélkül működik tovább.
3. **Tétel:** a hitel-értesítő `szerzodes` értéke a rögzített tételen külön mezőben tárolódik
   (`szamla_import.rogzit`). A tanult szerződésszámok forrása ez a mező; a régi tételeknél tartalék a
   `hitel_szerzodes_sorszambol`.
4. **Titkosság:** az `azonosito` a `diagnostics.py` kitakart kulcsai közé; a hibaüzenetekbe és a naplóba nem kerül.
5. **Fordítások:** a `translations/hu.json` 177, 183 „Mérő gyári száma vagy szerződésszám” szövege visszaáll
   „Mérő gyári száma”-ra; az új mezők saját szöveget kapnak.

Új tesztek: a `test_hitel_280.py` két lízingfiókos esete `azonosito`-val is, és régi `email_mero`-val is.

**Kész, ha:** két azonos lízingcéges fiók az új mezővel és a régi beállítással is helyesen válik szét.

## M6 – Dokumentáció

- `docs/KEZIKONYV.md`: Rezsi és egyéb kiadások (mi hova számít, hogyan kapcsolható át); az üzleti használat nem cél.
- `docs/INTEGRACIO.md`: az `osszesites` új mezői, az új szenzorok, a fiók `tipus` leírója a panel-adatban, és
  **„Új fióktípus felvétele”**: egy sor a `fioktipusok.py` táblájában + felirat-táblák + beolvasó + teszt.
- `docs/terv/04_UTEMTERV.md`: a lépések állapota. `CHANGELOG.md`, `README.md` újdonságok.

## Amit ez a munka nem érint

- A díjszabás-fájlok: a `hitel/torleszto.yaml`, `uzemanyag/kartya.yaml` és társaik **maradnak** – a havidíj
  felülírása és dátumozása a díjszabás-motoron megy át.
- Az ütem szerkezete (`szamlazas_honap`, `szamlazas_nap`, `utem_ismeretlen`) – a panel sok helyen olvassa.
- Az elszámoló motor (`motor/`) és a mért közművek logikája.
- Új fióktípus (biztosítás, bérleti díj…): csak M3 után, külön kérésként.
