# 07 – Fióktípusok: a „közmű” szétválasztása képességekre

> **Állapot:** megvalósítva (2026-12-25, M0–M6, 2.10.0–2.10.1; lásd `07a_FIOKTIPUSOK_MEGVALOSITAS.md` és `04_UTEMTERV.md`). A tünet-tábla a kiinduló állapotot írja le.
> **Dátum:** 2026-12-25
> **Kiindulás:** a 2.8.0–2.9.2 kiadások (hitel/lízing, üzemanyagkártya, #9) átnézése.

## Miért kell?

Az eredeti terv (`00_ATTEKINTES.md`) lakossági rezsiről szól: villany, gáz, víz. A fiók `kozmu` mezője eredetileg
azt mondta meg, **melyik modul számol**. Azóta ugyanez a mező dönt a számlázási ütemről, a felület feliratairól, az
e-mailes besorolásról és a díjtanulásról is – kilenc értékkel, amelyekből öt mérő nélküli.

A hitel/lízing (2.8.0) még belefért a fix díjas útba. Az üzemanyagkártya (2.9.0) már nem:

| Tünet | Hol látszik |
|---|---|
| „Fix díjas, ami nem fix”: az `uzemanyag` a `FIX_DIJAS` tagja, a `VALTOZO_OSSZEGU` pedig 11 helyen kikapcsolja a fix díjas viselkedést | `const.py`, `koordinator.py` (1431, 1642, 1646, 2074, 2136), `config_flow.py` 526, `email_ha.py` 654, `szamla_import.py` |
| Ál-díjszabás: `hitel/torleszto.yaml`, `uzemanyag/kartya.yaml` 0 Ft-os havidíjjal, `db` egységgel – csak hogy a díjszabás-motor elfogadja | `dijszabasok/` |
| Beégetett havi ütem: három javítás egy nap alatt (2.9.0 → 2.9.1 → 2.9.2) a napos, majd az ismeretlen ütemhez | `fejlec.py`, `sensor.py`, `szamla_import.esedekes` |
| Kölcsönvett mező: a szerződésszám a „mérő gyári száma” (`email_mero`) mezőben; a tanult szerződésszám a tétel sorszámából regexszel | `email_szamlak.py` 858–870 |
| Típusnévre elágazás: a `"hitel"` és az `"uzemanyag"` 21–21 helyen a Pythonban, plusz a panelben; ugyanaz a közműlista hat helyen külön felsorolva | `ai_beolvaso.py`, `config_flow.py`, `motor/dijszabas.py`, `panel.py`, `hang.py`, `sablon.py`, `rezsi-panel-fo.js` |
| Hatókör: a háztartás „eddig / várható / esedékes” összege minden fiókot összead, a lízinget és a tankolást is | `osszesites.haztartas_reszek` |

Egy új típus ma kb. 15 fájlt érint. A következő kérések (biztosítás, bérleti díj, autópálya-matrica, streaming)
ugyanezt az utat járnák be.

## Döntések

| # | Kérdés | Javaslat |
|---|---|---|
| F1 | Mi tartozik a Rezsikövetőbe? | **Eldöntve (2026-12-25):** a hitel, a lízing és az üzemanyagkártya nem rezsi; az internet, TV, telefon rezsi marad. Két **kategória**: `rezsi` (az otthon fenntartása) és `egyeb` (egyéb rendszeres kiadás: hitel, lízing, üzemanyag, biztosítás…). Mindkettő követhető, de külön összesítve. |
| F2 | Mi számít a háztartás fő számaiba? | Alapból csak a `rezsi`. Az `egyeb` külön sor és külön szenzor („Egyéb kiadások”), fiókonként átkapcsolható (pl. a lakáshitelt valaki a rezsihez számolja). |
| F3 | Marad-e a `kozmu` mező? | Igen, a tárolt adatban változatlanul (nincs adatátállás). A kód viszont nem a nevére ágazik el, hanem a típus leírójának képességeire. |
| F4 | Kell-e díjszabás-fájl a mérő nélküli, tarifa nélküli típusoknak? | **Módosítva (2026-12-25, a kód átnézése után):** a sablon-díjszabások maradnak – a havidíj felülírása és dátumozása a díjszabás-motoron megy át, a kiváltásuk nagy kockázat kis haszonért. Az üzemanyagé technikai marad, a felületen nem látszik. |
| F5 | Üzleti használat? | Továbbra sem cél (ÁFA-visszaigénylés, költséghely, több jármű kimutatása). Az `egyeb` kategória magánkiadásra szól; ezt a kézikönyv kimondja. |

## A fióktípus leírója

Egyetlen tábla (`fioktipusok.py`, HA-függőség nélkül, a panel a websocket-válaszban kapja meg), típusonként egy sor:

| Képesség | Értékek | Mit vált ki a mai kódból |
|---|---|---|
| `kategoria` | `rezsi` \| `egyeb` | új (F1, F2) |
| `mert` | igen / nem | `FIX_DIJAS`, `kozmu not in FIX_DIJAS` |
| `osszeg` | `mert` \| `fix` \| `valtozo` | `VALTOZO_OSSZEGU`, a `valtozo=` paraméterek |
| `utem` | `beallitott` \| `szamlakbol` | `szamlazas_honap` / `szamlazas_nap` / `utem_ismeretlen` hármasa |
| `bizonylat` | `szamla` \| `eloiras` | a panel `ELOIRAS` halmaza, `kozmu === "kozos"` feliratok |
| `dijszabas` | `tarifa` \| `sajat_dij` \| `nincs` | ál-YAML-ok, `_sajat_dij_mezok`, a „Saját díjak” gomb feltétele |
| `dij_tanulas` | igen / nem | `_fix_dij_tanul` elágazásai |
| `elmaradt_jelzes` | igen / nem | a „késik a számla” és a díjváltozás-jelzés kikapcsolása |
| `azonosito` | `mero` \| `szerzodes` \| `kartya` \| `nincs` | az `email_mero` kettős jelentése |
| `egy_gombos` | igen / nem | `EGY_GOMBOS`, a panel `["tavkozles","hitel","uzemanyag"]` listája |
| `nev`, `ikon`, `szin`, `szavak` | megjelenítés, hang, AI | `KOZMU`, `IKON`, `KOZMU_NEV`, `KOZMU_SZAVAK` hat példánya |
| `extra` | pl. `uzemanyag_statisztika` | a típus saját kártyasora (liter, literár) |

A mai kilenc típus ebben a táblában:

| Típus | kategória | mért | összeg | ütem | bizonylat | díjszabás | azonosító |
|---|---|---|---|---|---|---|---|
| villany, gáz, víz, távhő | rezsi | igen | mért | beállított | számla | tarifa | mérő |
| hulladék | rezsi | nem | fix | beállított | számla | tarifa | nincs |
| közös költség | rezsi | nem | fix | beállított | előírás | saját díj | nincs |
| internet, TV, telefon | rezsi | nem | fix | beállított | számla | saját díj | nincs |
| hitel, lízing | egyéb | nem | fix | beállított | előírás | saját díj | szerződés |
| üzemanyagkártya | egyéb | nem | változó | számlákból | számla | nincs | kártya |

A mérő nélküli gázátalány (`gaz/mero_nelkuli`) díjszabás-szintű kivétel marad (`FIX_DIJSZABASOK`), az nem fióktípus.

## Adatmodell-kiegészítés

- **Fiók azonosítója:** új `azonosito` mező (szerződésszám, kártyaszám utolsó jegyei, ügyfélszám). Az e-mailes
  besorolás ezt használja; a mérős típusoknál a mérő gyári száma marad. A meglévő `email_mero` érték hitel-fióknál
  egyszeri átvétellel kerül át, a mező neve a felületen típus szerint „Mérő gyári száma” vagy „Szerződésszám”.
- **Bizonylat szerződésszáma:** a tételen külön `szerzodes` mező; a sorszámból visszafejtés megszűnik (a régi
  tételeknél egyszeri kitöltés).
- **Ütem:** egy szerkezet – `{mod: honap|nap|ismeretlen, ertek}` – a három külön kulcs helyett. **Elhalasztva:** a panel sok helyen olvassa a mai kulcsokat; ebben a körben nem változik.

## Amit szándékosan NEM csinálunk

- Nem lesz hitelkalkulátor (tőke, kamat, futamidő, hátralévő tartozás) – a fiók a havi terhet követi.
- Nem lesz járműnyilvántartás (fogyasztás l/100 km, kilométeróra) – az üzemanyagkártya a számlát követi.
- Nem írjuk újra az elszámoló motort: a mért típusok útja változatlan.

## Lépések

- [~] **F0** Döntés F1–F5-ről: a kategória-besorolás megvan (hitel/lízing, üzemanyagkártya: egyéb; internet/TV/telefon: rezsi); hátra: FQ1, FQ2, és a #9 kérőjének tájékoztatása
- [ ] **F1** `fioktipusok.py` a kilenc típussal; teszt: a tábla minden típusra ugyanazt adja, mint a mai `FIX_DIJAS` / `VALTOZO_OSSZEGU` / `ELOIRAS` – viselkedésváltozás nélkül
- [ ] **F2** A Python-elágazások átkötése a leíróra (koordinátor, config flow, e-mail, számlaimport); a hat közműlista egy forrásból
- [ ] **F3** A panel a leírót kapja; a `kozmu === "…"` feltételek és a felirat-táblák kivezetése
- [ ] **F4** Kategória: külön összesítés (`haztartas_reszek`, háztartás-szenzorok, panel-áttekintő, `osszesites` válasz), fiókonkénti kapcsoló
- [ ] **F5** `azonosito` és `szerzodes` mező, a régi beállítás tartalékként olvasva
- [ ] **F6** Kézikönyv, INTEGRACIO, változásnapló; az új fióktípus felvételének leírása (egy sor a táblában + beolvasó)

Az F1–F3 tiszta átszervezés: a meglévő tesztek (`test_hitel_280`, `test_uzemanyag_290` és a fix díjas tesztek)
változatlanul zöldek kell maradjanak. Felhasználó által látható változás az F4-ben és az F5-ben van.

A lépések részletes, fájlra és helyre lebontott utasítása: **`07a_FIOKTIPUSOK_MEGVALOSITAS.md`** (ott M0–M6; az M0
a tesztek bekötése a CI-ba).

## Addig

Új fióktípus az F3 végéig ne kerüljön be. Hibajavítás a meglévő típusokhoz igen.

## Nyitott kérdések

| # | Kérdés |
|---|---|
| FQ1 | Az `egyeb` kategória fiókjai kapjanak-e külön fület a panelen, vagy a fiókok közt maradjanak megkülönböztető jelöléssel? |
| FQ2 | A meglévő telepítéseknél a hitel és az üzemanyag a frissítés után kikerül a havi rezsi-összegből. Kell-e erről egyszeri értesítés? |
| FQ3 | ~~Az internet/TV/telefon rezsi-e?~~ – **eldöntve (2026-12-25): rezsi marad.** |
| FQ5 | ~~Az üzemanyagkártya besorolása~~ – **eldöntve (2026-12-25): nem rezsi (`egyeb`).** |
| FQ4 | A Factur-X beolvasó ma csak üzemanyag-tételt értelmez. Legyen-e általános (bármely `egyeb` típus számlája)? |
