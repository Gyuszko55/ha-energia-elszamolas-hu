# Rezsikövető integráció (2.4.1, 2026-11-13)

> **Tájékoztató jellegű számítás, a hivatalos számlát nem helyettesíti.**
> A 0.1 a v1 YAML-csomag tudását hozza integrációként. A víz, a gáz MJ-alapú elszámolása és a napelem a következő lépcsőkben jön (lásd `docs/terv/04_UTEMTERV.md`).

## Mennyire pontos?

Két valódi MVM Next számlán ellenőrizve (`tests/motor/test_szamlak.py`):

| Számla | Számla végösszege | Rezsikövető |
|---|---|---|
| Villany A1, 2026.05.14–06.08 (293 kWh) | 14 624 Ft | **14 624 Ft** |
| Gáz, 2026.07.15–08.13 (103 m³ = 3 564 MJ) | 11 185 Ft | **11 185 Ft** |

A számlákból átvett szabályok: a díjak nettók, a számla tételsoronként forintra kerekít, és az ÁFA a nettóra jön; a kedvezményes keret egész kWh-ra kerekítve jár (26 nap → 180 kWh); az alapdíj számlánként egy teljes hónap; a gáz MJ-ban számol (m³ × korrekció × havi fűtőérték, egész MJ, hónaponként).

**Fontos:** a szolgáltató részszámlái gyakran becsült mennyiségről szólnak (a fenti gázszámla 103 m³-t számlázott, a gázóra valójában ~20 m³-t mért). A Rezsikövető a mért fogyasztásból számol, ezért egy-egy részszámlától eltérhet; az éves elszámolással kell egyeznie.

## Telepítés

1. Másold a `custom_components/hu_rezsi` mappát a HA `config/custom_components/` mappájába (később: HACS egyéni tároló).
2. Indítsd újra a Home Assistantot.
3. **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Rezsikövető**, add meg a háztartás nevét.
4. A háztartás bejegyzésén: **Fiók hozzáadása**. Egy fiók = egy szerződés egy mérővel (pl. „Villany A1”, „Villany H”, „Gáz”).

### A fiók beállításai

| Mező | Mire jó |
|---|---|
| Szolgáltató, díjszabás | A hivatalos díjak ezekből töltődnek be (`dijszabasok/`), később felülírhatók |
| Elszámolási időszak | Naptári hónap, vagy egyedi kezdőnap (pl. minden hónap 12-e) |
| Automatikus mérőállás-szenzor | Opcionális. Statisztikával rendelkező szenzor (`state_class: total_increasing`) |
| A szenzor értéke | **Mérőóra-állás:** a szenzor értéke maga az óraállás (pl. a v1 `sensor.meroora_allas`). **Számláló:** csak a változását vesszük át, a kézi leolvasásokhoz igazítva (pl. Shelly összes energia). |
| A szenzor érvényes ettől | A szenzor ez előtti adatait figyelmen kívül hagyja (pl. hibás régi képlet). A leolvasásoknak ellentmondó (visszafelé futó) értékeket a motor magától is eldobja. |
| Szenzor-szorzó | Ha a szenzor rendszeresen eltér az órától |
| Kedvezményes keret | Kikapcsolva minden mennyiség a keret feletti áron számol |
| Mérő beépítése, kezdőállás | Innen indul a számítás |

## Részszámlás (átalány) fiók

Ha a fiók fizetési módja „Részszámlás”, három entitás jön létre: **Befizetve (részszámlák)**, **Várható éves költség** és **Várható éves egyenleg** (pozitív: visszatérítés, negatív: ráfizetés). Az elszámolási év az utolsó elszámoló leolvasástól tart egy évig.

- A befizetések a Díjnet-integráció kifizetett számláiból (a fiókban kiválasztott szolgáltató) és kézzel rögzített részszámlákból jönnek (`hu_rezsi.reszszamla_rogzites`). Az év kezdete utáni 20 napon belül kelt számla az előző év elszámolója.
- A hátralévő részszámlák: (évi darabszám − eddigi) × az utolsó összeg.
- Az előrejelzés a tavalyi éves fogyasztás és egy havi profil (gáznál fűtési profil) alapján készül; az attribútumokban a tavalyi év **visszamérése** is látszik (befizetve vs. számított).

Gáznál a havi fűtőérték a számláról rögzíthető: `hu_rezsi.futoertek_rogzites` (hónap `ÉÉÉÉ-HH`, MJ/m³).

## Napelemes fiók (kísérleti)

Villanyfióknál a „Napelem” mező: **bruttó** (havi; a vételezés a rendes díjszabás szerint, a betáplálás az elosztó átvételi árán jóváírva) vagy **szaldó** (éves nettózás az elszámolási évre; vételezési többletnél a nettó a rendes díjszabás szerint, betáplálási többletnél alacsony átvételi ár). A betáplálást (2.8.0) egy szenzor adja – ha a HA Energia irányítópulton be van állítva a hálózati betáplálás, azt ajánlja fel –, vagy kézi leolvasás `csatorna: betaplalas` értékkel. Entitások: **Betáplálás**, **Betáplálás jóváírása**, **Napelemes egyenleg**.

> A szabályok nyilvános forrásokon alapulnak, valódi napelemes számlán még nem ellenőriztük. Esetek, források, nyitott kérdések: `docs/terv/05_NAPELEM.md`. **Ha van napelemed, egy anonimizált számlád sokat segítene.**

## Víz

A `viz/dakov` díjszabás a DAKÖV lakossági díjaival (számlán ellenőrizve: 8 013 Ft forintra pontos); más vízműnél a `viz/egyedi` sablon díjait felülírással kell megadni. A locsolási mérő külön fiók vagy csatorna, csatornadíj nélkül.

## Számlák felvitele

A számlákból jönnek a befizetések (ezekből az egyenleg és a várható elszámolás), a valódi mérőállások és gáznál a havi fűtőérték. Négy út van, a legkényelmesebbtől:

1. **Automatikusan a Díjnetről (ajánlott).** A Díjnet-integráció (HACS) letölti a számlákat egy mappába; a fiók **Számlamappa** mezőjében ezt a mappát add meg (a felület felajánlja a számlát tartalmazó mappákat, pl. `Dijnet /<szolgáltató>`). Az új fájlokat a Rezsikövető 10 percenként feldolgozza.
2. **Feltöltés a panelről.** Rezsikövető panel → a fiók kártyáján **Új számla** → **PDF vagy XML számla feltöltése**. A fájl a fiók számlamappájába kerül, és azonnal feldolgozódik; az ablak kiírja az eredményt (beolvasva / már szerepelt / más mérőé / nem ismertem fel). Telefonról is működik. (Szolgáltatásként: `hu_rezsi.szamla_feltoltes`.)
3. **Fájl bemásolása** a számlamappába (Samba, File editor, Studio Code Server) – ugyanúgy feldolgozódik, mint a letöltött.
4. **Kézi rögzítés:** **Új számla** → kelte, fizetendő összeg (visszatérítésnél mínusz), típus; ha a számlán szerepel: sorszám, elszámolt időszak, záró mérőállás (és hogy a szolgáltató olvasta-e le), gáznál fűtőérték. Bármelyik szolgáltatónál és szkennelt számlánál is működik. (Szolgáltatásként: `hu_rezsi.szamla_rogzites`.)

### Támogatott számlák

| Szolgáltató | XML | PDF | Mit vesz át |
|---|---|---|---|
| MVM Next – áram | ✅ (Díjnet `*_szamla.xml`) | ✅ (XML nélkül is; H-mérőnél a két regiszter összege; a mérő gyári száma 8–18 jegyű – 2.2.0 előtt csak 16–18) | fizetendő, diktált/leolvasott mérőállás |
| MVM Next – gáz | ✅ | – | fizetendő, mérőállás, havi fűtőérték |
| DAKÖV – víz | – | ✅ | fizetendő, fő- és almérő állása |
| MOHU – hulladék | ✅ | – | fizetendő |

- Ha egy számlához XML és PDF is van, az XML-t olvassa (pontosabb).
- A **fizetendő összeg** kerül befizetésként a számításba – elszámoló számlánál a részszámlák, az MVM közös ügyfélszámláján a korábbi túlfizetés levonása után; ez lehet negatív (visszajár).
- Becsült állás nem kerül be; a számla időszakán belüli, a szolgáltató által számított bontás (pl. az éves gázszámla jan. 1-je) sem. Elszámoló leolvasás csak egy elszámoló számla időszakának végén. A számlahatáron az előző záró és a következő induló állás (ugyanaz az érték egy nappal később) csak egyszer kerül be.
- A kézzel rögzített adat mindig erősebb: azonos napra nem ír felül leolvasást, és a kézzel megadott fűtőértéket sem. Ha egy záró állás ellentmond a meglévőknek (a mérő nem mehet visszafelé), a számla bekerül, az állás kimarad.
- Közös mappánál (pl. A1 és H egy szerződésen) a „Számla-mérők” mezőben a mérő gyári számával választható szét (`szamla_import.hozzatartozik`: szűrővel a számla mérői ∩ szűrő; szűrő nélkül villanynál az árszabás). Ha a beolvasó a számlán nem talál mérőt, a szűrős fiók elutasítja („más mérő”) – így járt 2.2.0 előtt a 15 jegyű MVM-mérőszám; a kimaradt számlák a `hu_rezsi.szamlak_ujraolvasasa` szolgáltatással jönnek be.
- Az új számlákról értesítés jön; az „Utolsó számla” entitás mutatja a legutóbbit.

### Ha egy fájlt nem ismer fel

Más szolgáltató számlája, szkennelt (képként mentett) PDF vagy nem számla: a Rezsikövető **értesítést küld** a fájl nevével, és a panel figyelmeztetései között is jelzi. Ilyenkor:

- rögzítsd a számlát kézzel (**Új számla**), vagy
- olvastasd ki AI-val (2.3.0b1, lásd lent: „AI-számlabeolvasó”), és/vagy
- kérj beolvasót: GitHubon **Issues → New issue → „Új szolgáltató / számlaformátum”**, és csatolj egy **kitakart** mintaszámlát. Kitakarandó: név, cím, ügyfél- és szerződésszám, mérési pont azonosító, bankszámla. Az összegek, dátumok, mérőállások és a számla szerkezete maradjon – ezekből készül a beolvasó. XML-nél ugyanezeket a mezőket írd át (pl. „Minta Elek”).

A fel nem ismert fájlt a mappából törölve a figyelmeztetés is eltűnik.

### Számla törlése, újraolvasás

- Panel → **Részletek** → Számlák: jelöld be a törlendőket → **Kijelöltek törlése** → a megerősítő ablakban **Végleges törlés** (a befizetéssel és a mérőállással együtt). Szolgáltatásként: `hu_rezsi.szamla_torles`.
- A mappából beolvasott számla törlés után csak a **Számlák újraolvasása** (`hu_rezsi.szamlak_ujraolvasasa`) szolgáltatással jön vissza; ez a kézzel rögzített számlákat nem törli.

## Villany: az elszámolás módja

Villanyfióknál az **Elszámolás módja** mező dönti el az időszakot és a fizetés módját:

- **Diktálás** – időszak: az előző diktálás napjától a diktálás napjáig (`idoszak_mod: diktalas`; az úton lévő időszak `tol` mezője azonosítóként a másnap, a kijelzett kezdet a `kezdet`); határ a számlákból jött leolvasás és elszámolt időszak, valamint a `diktalt: true` jelölésű leolvasás (`hu_rezsi.leolvasas_rogzites`). Keret: napi rész × az időszak napjai. Elmaradt diktálásnál a várható határ havonta tolódik.
- **Átalány** – részszámlás; a havi mennyiség a fiókban beírt *Átalány mennyisége havonta*, különben a legutóbbi MVM-számla „A következő részszámla becsült mennyisége” sora (PDF-ből; XML+PDF párnál a 13 hónapon belüli számlák PDF-jéből).
- **Távleolvasás** – naptári hónap, keret: napi rész × a hónap napjai.

Mód nélküli (régebbi) villanyfióknál az *Elszámolási időszak* és a *Fizetés módja* mező érvényes.

## D (dinamikus) árszabás és „mi lenne D-n”

`d_arak.py`: az MVM D-oldaláról a „negyedórás rugalmas egységárak” PDF (Ft/kWh nettó, kereskedői díjjal) letöltése naponta legfeljebb egyszer, órás átlagárrá alakítva, tárolva (`.storage/hu_rezsi_d_arak`, a régebbi hónapok megmaradnak). A koordinátor a fiók forrás-szenzorának órás statisztikájából naponként (q, q×ár, becsült) összegeket képez (`Fiok.d_napok`); a motor (`motor/rugalmas.py`) a szelet napjaira súlyoz. A `villany/d` díjszabás `rugalmas: true`: a keret feletti rész ára ez; közzétett ár híján a legutóbbi közzétett hónap súlyozott ára (`d_tartalek`, becsült). A1 fióknál `FiokAllapot.d_osszevetes`: időszakonként keret feletti kWh × (D-ár − A1 piaci ár) × ÁFA, az elmúlt 12 hónapra.

Negyedórás árak: a PDF negyedórás sorai is (`negyedek`, ~15 hónap). A közzétett lista utáni napokra `DArak.hupx_frissit` (3 óránként): energy-charts.info `price?bzn=HU` (EUR/MWh, negyedórás) × MNB SOAP `GetExchangeRates` EUR (munkaszüneti napon az előző jegyzés) / 1000 + 13,70 → `szamitott` és `szamitott_orak`; a `DArak.ar()` ezt is használja, így a folyó hónap nem becsült. Az MVM-lista megjelenésekor a számolt napok törlődnek.

**Számlák kimutatása** (`hu_rezsi/szamla_kimutatas`, `entry_id`): az otthon fiókjai (`sid`, `nev`, `kozmu`, `szolgaltato` – a díjszabás-tár neve) és fiókonként a tárolt számlák (`sorszam`, `kelte`, `osszeg`, `szamlaertek`, `tipus`, `idoszak`, `kezi`, 2.14.0-tól `penztar_ho`, `penztar_jelleg`) kelte szerint rendezve – a panel a `penztar_ho` (a kifizetés hónapja) szerint csoportosít; fiókrend: villany, gáz, víz, hulladék. A havi bontást, az összegzést (stornó = 0) és a Fizetendő/Számlaérték váltást a panel végzi. A nyomtatás a megjelenített táblázat klónjából önálló HTML-lapot ír egy rejtett iframe-be és annak `print()`-jét hívja (a panel árnyék-DOM-ja és sötét témája nélkül); a CSV ugyanebből az adatból Blob-letöltés (`;`, `\ufeff`, CRLF). Mobilon (`_mobil()`: mobil/„Home Assistant/” user-agent vagy durva mutató) a nyomtatás helyett `_kimutatasPdf()`: a táblázat 150 dpi-s fekvő A4-es vásznakra rajzolva (oldaltörés, a betűméret a szélességhez igazodik), oldalanként JPEG, ebből saját, minimális PDF 1.4 (DCTDecode képobjektum, xref) – beágyazott betűkészlet és külső könyvtár nélkül, az ékezeteket a vászon a rendszer betűjével rajzolja.

**D tarifa elemzés** (`hu_rezsi/d_elemzes`, `sid`, opcionális `honap`): a koordinátor `negyedek_frissit` óránként a forrás 5 perces statisztikájából negyedórás fogyasztást ment (`Store hu_rezsi_negyedek.<entry_id>`); hiányzó órára az órás statisztika negyede. A hónap kerete `_keret_nyers(keret, hónap eleje, következő hónap) × keret_szorzo` (kerekítve; a fő csatorna `keret_aktiv`-ja szerint), és időrendben fogy: negyedóránként a keret feletti rész `min(q, max(0, halmozott + q − keret))`; ebből `atlepes` (az első keret feletti negyedóra), `osszeg.keret_felett`, valamint `d_szamla` / `d_atlag` (az MVM számlázása: keret feletti mennyiség × a hónap teljes fogyasztásával súlyozott ár). A negyedórás mennyiség a motor havi `szamol` kWh-jához arányosítva (0,5–2 közötti szorzónál). Egy hónap: `_d_honap`; havi kimutatás: `d_havi_kimutatas` (folyó + 12 hónap; lezárt hónap gyorsítótárban `(fajl, szamitott_ig ha a hónap az MVM-lista után van)` kulccsal), ebből `_d_12ho` → a `d_kulonbseg` szenzor (`kulonbseg_12ho` = Σ(d_mvm − a1), `kulonbseg_12ho_sajat`); a koordinátor 6 óránként háttérfeladatban számolja. Forrás-szenzor nélkül `_d_honap` a motor havi mennyiségét (mérőállásokból) a hónap eltelt negyedóráira egyenletesen osztja (`egyenletes`), és `adat_ig` jelzi, ha az utolsó leolvasás a hónap vége előtt van (ilyen hónap nem kerül a 12 havi összegbe). A panel „MVM szerint” módja negyedóránként a hónap keret feletti arányát (felett/összes) alkalmazza egyformán – összege megegyezik a `d_szamla`-val. Visszaadja az idősort (`idok`, `fogyasztas`, `d_ar`), az árakat, az arányt és az összesítést; a költséget a panel számolja negyedóránként.

## Gáz mérő nélkül (átalánydíj)

`gaz/mero_nelkuli`: fix díjas fiók (`beallitas.fix_dijas` – a díjszabás is lehet fix díjas, nem csak a közmű), havi díj = `alapdij_ho` (2,465 Ft/MJ nettó) × `szorzok["atalany_mj"]`, ahol az MJ/hó a fiók `szobaszam` és `tuzhely` mezőjéből jön (`gaz_atalany.py`, MVM-táblázat). A varázsló ennél a díjszabásnál a mérő és a számla lépést kihagyja.

## A2 kétzónás tarifa: csúcs és völgy regiszter

Az A2 fióknál megadható a **csúcs (1.8.1)** és a **völgy (1.8.2)** regiszter szenzora (`a2_csucs_forras`, `a2_volgy_forras`). Ekkor a két regiszter külön csatorna (`zona_csucs` / `zona_volgy`, leolvasásnál is), saját kedvezményes áron; a 2 523 kWh/év keret a mérési pontra közös, a zónák között fogyasztásarányosan oszlik meg (egész kWh-ra, kumulatív kerekítéssel), és az elszámolási évben halmozódik. Regiszter-szenzorok nélkül a fiók fogyasztás-szenzorának **órás statisztikájából** bont (`motor/zona.py`): völgy munkanapon 22–06 (nyári időszámításban 23–07), nem munkanapon (hétvége, ünnep, áthelyezett pihenőnap – a `holidays` csomag szerint; a ledolgozós szombat munkanap) egész nap. Órás adat híján az órák arányából becsül.

## Gáz: kedvezményes keret a fizetés módja szerint

Fogyasztás szerinti (diktálásos) gázfióknál a 63 645 MJ/év keret **havonta súlyozott** (MVM, 2024. augusztus 1-jétől: január 12 365 … július 512 MJ/hó; a díjszabás `keret.havi` listája), a számla napjai szerint, és a **kedvezményes évben** (`keret.ev_kezdet: "08-01"`, aug. 1. – júl. 31.) halmozódik (sávkorrekció). Részszámlás (átalányos) fióknál a díjszabás `keret.reszszamla` változata érvényes: éves keret. Díjszabások: `gaz/lakossagi` (A1, 20 m³/h alatti mérő), `gaz/lakossagi_b1` (B1, alapdíj × a fiók `gazmero_teljesitmeny` m³/h-ja), `gaz/fogyasztoi_kozosseg` (A3, keret × (lakásszám + 1) vagy lakásszám).

## H-tarifa: téli és nyári regiszter

A H-tarifás fióknál megadható a **téli (1.81)** és a **nyári (1.82)** regiszter szenzora. Ekkor a két regiszter külön mérődik (külön leolvasás: `csatorna: h_teli` / `h_nyari`) és külön számolódik: a téli a H-áron, a nyári az A1 áron, saját 2 523 kWh/év kedvezményes kerettel (felette piaci ár), amely csak a nyári időszakban (ápr. 15. – okt. 15.) gyűlik, és az elszámolási évben (éves leolvasástól éves leolvasásig) halmozódik (sávkorrekció). A téli fogyasztásra nincs keret, és a keretbe sem számít bele. Októberben és áprilisban mindkét tarifa külön sorban jelenik meg.

## Átalány

Bármely fiók lehet **részszámlás (átalány)**. Ilyenkor a panelen „átalány” jelzés látszik, és a **Havi fizetendő (átalány)** = az átalány napra leosztva × a hónap napjai. A napi összeg az utolsó részszámla összege osztva az időszakának napjaival, vagy a beállított havi átalány × 12 / 365. Ha a szolgáltató **mennyiséget** számláz átalányként (pl. MVM: 293 kWh/hó), az „Átalány mennyisége havonta” mezőben adható meg: a fiók díjszabásával beárazva. **Teljes hónapos időszakban** (`motor.egyenleg.teljes_honapok`: azonos napon kezdődik és végződik, 28-a előtt) hónaponként pontosan a havi mennyiség jár – a halmozott érték közvetlenül számolva (nem összeadással, hogy a Decimal-kerekítés 0,999…-et ne adjon, ami egész m³-nél 0 lenne), a hónap napjaira egyenletesen; a koordinátorban a havi = időszak / hónapok, a napi = havi × 12 / 365. Nem teljes hónapos időszakban napra leosztva (havi × 12 / 365) × napok (2.2.0b4; előtte mindig így, és a 30 napos hónap 1 m³-e 0-ra kerekedett). A háztartás havi összesítőjében az átalányos szolgáltatás a fizetendővel szerepel; a panel tételes forintszámítás helyett a fogyasztást mutatja, összevetve az átalány mennyiségével. A várható elszámolás és az éves egyenleg a tényleges fogyasztásból számol.

## Számlázási ütem, elszámolási ciklus, esedékes számlák

Fiókonként megadható a **számlázási ütem** (havonta, kéthavonta, negyedévente) és az **elszámolási ciklus** (félévente, évente). A kártya mutatja a szolgáltatót, az ütemet és a következő elszámolás várható idejét; az egyenleg az elszámolási ciklusra számol (pl. DAKÖV: félévente, közben 2 kéthavi részszámla). A háztartás összesítőjének fő száma 2.14.0-tól **pénztárkönyv szerinti** (`penztar.py`): a fiókonkénti `penztar.honap()` = az e hónapban kifizetett (a `fizetes.allapot` `datum`-a szerint) + a kifizetetlen, friss (határidő – ennek híján kelte – a legutóbbi 90 napon belül) számlák + a még nem számlázott összeg (`e_havi_varhato` + úton lévő számlák). A nincs fizetendő (nulla, mínusz, túlfizetésből rendezett, stornó) számla nem számít; a régi, fizetési adat nélküli számla a határidő hónapjába sorolódik. A fiók `esedekes` szótára (a számlázási ütem: kiállított és várható, a következő számla = az utolsó + az ütem; összege átalánynál az ütem hónapjainak átalánya, fix díjnál a díj) változatlan, és a fiók szintjén megmarad – a „késik” jelzés innen jön. A panel `hu_rezsi/adatok` fiókjaiban `penztar` (kifizetett, nyitott, `*_ft`, `osszesen`), a `hu_rezsi/szamla_kimutatas` számláin `penztar_ho` és `penztar_jelleg` (kifizetve | nyitott | feltetelezett | nincs_fizetendo).

## Fix díjas fiók (hulladékszállítás)

Közmű: „Hulladékszállítás (fix díj)”. Nincs mérő: a költség a díjszabás havi díjrésze, az időszak a naptári negyedév (a számlázás ütemezése szerint), a havi rész a `havi_resz` attribútumban; a háztartás havi összesítőjébe a havi rész kerül. A számlák a számlamappából (pl. `Dijnet /mohu_zrt`) jönnek; a „Következő számla várható” figyelmeztet, ha a díj változik vagy egy számla elmarad.

### Saját díjak és a fix díj tanulása (2.2.0)

- **Websocket `hu_rezsi/sajat_dijak`** (`entry_id`, `sid`; opcionálisan `ertekek: {kulcs: bruttó Ft}` és `tol: "ÉÉÉÉ-HH-NN"`): `ertekek` nélkül olvas – a fiók mostani díjai bruttóban (`koordinator.sajat_dijak`: díjszabás + felülírás a mai napon, válasz: `afa`, `mezok`: `kulcs`, `nev`, `egyseg`, `ertek`, `kezi` – van-e már felülírás). `ertekek`-kel ír (csak rendszergazda, különben `unauthorized`): `sajat_dijak_ment` az értéket ÁFA nélkül, `dijak.<kulcs>` felülírásként tárolja a `tol` naptól (alapból ma), és a válasz az új állapot. Mezők: víznél `viz_m3`, `csatorna_m3`, `alapdij_ho`; fix díjas fióknál `alapdij_ho`. Más fióknál hiba (`hiba`). A panelen a fiókkártya **Saját díjak** gombja (`_sajatDijNyit`, csak adminnak, víz- és fix díjas fióknál).
- **A fix díj a számlákból** (`koordinator._fix_dij_tanul`, a számlamappa feldolgozása után): fix díjas fióknál, ha nincs `dijak.alapdij_ho` felülírás és még nem tanult (`fix_dij_tanulva` a tárban), a legutóbbi két *teljes* időszakos (az időszak hossza ≈ számlázási ütem × 30,4 nap ± 6), érvényes számla összege 1 Ft-on belül egyezik, és eltér a díjszabás díjától (bruttó havidíj × ütem): az azonos összegű számlák sorozatának első számlájától `dijak.alapdij_ho` felülírás (a számla időszakának hónapja 1-jétől, ÁFA nélkül, az ütem hónapjaira osztva – ugyanaz, mint a díjeltérés „Ez az új havidíj” döntése), és HA-értesítés (`hu_rezsi_fixdij_<sid>`). Idényes díjnál (`alapdij.honapok`) nem tanul. A Saját díjak mentése után `fix_dij_tanulva = {kezi: true}`: kézi díj után nem írja felül.
- **Díjeltérés** (`hu_rezsi/dij_elteres`, `dontes`: `uj_dij` / `egyszeri`): a gombok a Teendők mellett a fiókkártya figyelmeztetése alatt is (csak adminnak).

## Entitások (fiókonként)

| Entitás | Tartalom |
|---|---|
| Költség eddig | A nyitott időszak eddigi költsége; a keret és az alapdíj a teljes időszakra jár, ahogy a számlán. Attribútumban a szeletek (díjváltozás, idényváltás, elszámoló leolvasás szerint). |
| Várható költség | Időszak végére, az utolsó 7 nap napi átlagával |
| Fogyasztás az időszakban | |
| Hátralévő kedvezményes keret | Attribútum: várható keretátlépés napja |
| Aktuális egységár | A következő egység ára – a HA Energia irányítópulthoz ár-entitásként is megadható |
| Éves fogyasztás | Áramnál a jogszabály szerinti év eleje óta (aug. 1., H-tarifánál a nyári idény eleje, ápr. 16.), a többi közműnél az utolsó elszámoló (éves) leolvasás óta; `ev_kezdete` attribútum |
| Várható elszámolás | „Ha ma lenne az elszámolás”: az utolsó valódi elszámoló számla időszakának vége óta mért fogyasztás költsége (alapdíjjal) és az azóta kiállított számlák különbsége. Pozitív: visszatérítés, negatív: ráfizetés. Ha nincs elszámoló számla, az első számla időszakától számol. |
| Utolsó számla | A számlamappából feldolgozott legutóbbi számla összege (attribútumok, 2.4.1: sorszám, kelte, összeg, típus, időszak, határidő, számlák száma – személyes adat nélkül) |
| Utolsó lezárt időszak | Az időszak végén automatikusan lezárul (a következő időszak első napján 01:00 után) |

A háztartáson: **Rezsi eddig összesen**, **Rezsi várható összesen**, **Rezsi ebben a hónapban** (2.14.0-tól pénztárkönyv szerint; korábbi neve „Rezsi esedékes ebben a hónapban”), **Fizetendő**, és a 2.10.0-tól **Egyéb kiadások eddig / várható / ebben a hónapban** (unique_id `{entry_id}_egyeb_{eddig|varhato|esedekes}`). A rezsiösszegek csak a rezsi fiókokat tartalmazzák; a hitel, a lízing és az üzemanyagkártya alapból egyéb kiadás (fiókonként a `kategoria` mező: `rezsi` | `egyeb`, hiányában a fióktípus alapértéke). A Fizetendő minden fiókra szól (`kategoriak` attribútum: rezsi/egyéb bontás).

## Szolgáltatások

| Szolgáltatás | Mire jó |
|---|---|
| `hu_rezsi.leolvasas_rogzites` | Kézi vagy szolgáltatói leolvasás. Az „elszámoló” leolvasástól indul az átalány elszámolási éve, és ott kettéválik az időszak; áramnál a kedvezményes keret ettől független (aug. 1. – júl. 31.). |
| `hu_rezsi.leolvasas_torles` | Egy nap leolvasásainak törlése |
| `hu_rezsi.merocsere` | A régi mérő lezárása és új nyitása – a fogyasztás folytonos marad |
| `hu_rezsi.feluliras` | Díj felülírása dátumtól, pl. `dijak.energia_piaci` |
| `hu_rezsi.naplo` | Lezárt időszakok, mérők, leolvasások (válaszként) |
| `hu_rezsi.legolcsobb_ablak` | Villanyfiók árgörbéjén a legolcsóbb ablak (`hossz` óra, `hatarido`, `darabolhato`, `kwh`); válaszként kezdés, vége, átlagár, megtakarítás, szakaszok. Görbe: `motor/argorbe.py` (`gorbe`, `legolcsobb`), koordinátor `_argorbe` |
| Részszámla (2.7.0) | `reszszamla` alárendelt bejegyzés (fiók + számláló-szenzor); számolás `reszszamla_ha.py` (`novekmeny`, `szorzo`, `eredmeny`), a fiókok után, a koordinátor `reszszamla_allapot`-jában |
| Önfogyasztás, tarifa-ajánló (2.7.0) | `motor/napelem.onfogyasztas`, `betap_ar`; `motor/tarifa_ajanlo.ajanlas` (A1/A2 az órás statisztikán, naponta egyszer, koordinátor `_tarifa_ajanlo`) |
| `hu_rezsi.osszesites` | 2.15.0: `honap` (ÉÉÉÉ-HH, nem kötelező, legfeljebb a következő hónap; `osszesites._honap_param`) → `targyho` = `osszesites.targyho(ho=…)` a tárolt számlákból `penztar.besorolas` szerint (múlt: kifizetett + feltételezetten fizetett `feltetelezett: true`; mostani: + kifizetetlen + `nem_szamlazott`; következő: a hónapra besorolt + `_jovo_varhato` a `varhato_szamlak`-ból, havi ütemnél a mostani várható másolata), háztartásonként `honapok: {tol, ig}` (`legelso_honap`), a válasz tetején `honap`. 2.11.1: tételes (előfizetéses) fióknál fiókonként `tetelek` (tételenként `kulcs`, `nev`, `szolgaltato`, `osszeg_ft`, `gyakorisag`, `gyakorisag_honap`, `nap`, `honap`, `fizetesi_mod`, `havi_ft`, `eves_ft`, `e_havi`, `esedekes_datum`, `kovetkezo_datum`, `sorszam`, `fizetve`, `fizetve_datum`, `fizetve_forras`, `lejart`; forrás `elofizetes.tetel_lista`), `havi_dij_ft`, `eves_dij_ft`; a `targyho.szamlak` tétel-forrású elemein `nev` és `tetel` (a tétel kulcsa). Háztartásonként és fiókonként költség, egységárak (kedvezményes / keret feletti), keret, következő számla, fizetendő (válaszként, csak olvas; `otthon` szűrő). 2.10.0: `eddig_ft` / `varhato_ft` / `esedekes_ft` csak a rezsi; új `egyeb_eddig_ft` / `egyeb_varhato_ft` / `egyeb_esedekes_ft` (`null`, ha nincs egyéb fiók); fiókonként `kategoria`; `fizetendo_ft` / `lejart_ft` minden fiókra 2.10.3: fiókonként `targyho` = `osszesites.targyho()`: `{ho, szamlak: [{kelte, osszeg_ft, hatarido, fizetve, fizetve_datum, fizetve_forras, nincs_fizetendo, lejart}], varhato_ft, varhato_datum, elmaradt}` – az `esedekes` `e_havi_szamlak` (stornó/sztornózott nélkül) a `fizetes_allapotok` szerint, `varhato_ft` = `e_havi_varhato` + úton lévő számlák. |
| `hu_rezsi.csv_export` | CSV a `/config/hu_rezsi/` mappába |
| `hu_rezsi.v1_import` | Átvétel a v1 csomagból (alapból próbafuttatás) |
| `hu_rezsi.szamla_rogzites` | Kézi számla (kelte, összeg, típus, sorszám, időszak, záró mérőállás, fűtőérték) – mint egy beolvasott; időszak nélkül a kelte előtt zárult, még nem számlázott időszakhoz rendeli |
| `hu_rezsi.szamla_feltoltes` | PDF/XML számla feltöltése a fiók számlamappájába és azonnali feldolgozás (válaszként az eredmény) |
| `hu_rezsi.szamla_torles` | Egy számla törlése sorszám szerint, a befizetéssel és a mérőállással együtt |
| `hu_rezsi.szamlak_ujraolvasasa` | A mappából jött számlák törlése és teljes újraolvasás (a kézi számlák maradnak; opcionálisan minden mérőállás törlése) |
| `hu_rezsi.email_atnezes` | Az otthon(ok) e-mail fiókjainak átnézése most (admin; `otthon` = bejegyzés-azonosító, üresen mind); válaszként postafiókonként mentett / rögzített / kihagyott / nem besorolható, ill. a hiba |

## Panel: tablet/notebook nézet (2.3.0b3)

- **Választás:** `_nezetMod()` – `localStorage.hu_rezsi_nezet` (`auto` | `tablet` | `mobil` | `regi`); `auto`: a panel szélessége ≥ 900 px → `tablet`, alatta `mobil` (2.3.0b4: lapozós, keskeny); `regi`: a korábbi, egymás alatti nézet (`_haztartas`). `ResizeObserver` a panelen: határátlépéskor újrarajzol. Tabletnézeten belül `hu_rezsi_tablet_mod` (`fiok` | `tema`), a kiválasztott lap otthononként és módonként: `hu_rezsi_lap` (`{"<entry_id>|<mód>": lap}`). Mind eszközönként (böngészőnként), szerveroldali beállítás nincs.
- **Rajzolás:** `_haztartasTablet(h)` – fülsor (`_lapok`: Fiókok módban Áttekintés + fiókok, Témák módban Áttekintés, Számlák, Fogyasztás, Egyenleg, Mérők), nézetváltó, lap, lapozó. `_osszesito(h)` (a korábbi `_haztartas` felső része; a mobilnézet változatlan: összesítő + `.racs`), `_attekintes(h)` (csempék, `data-lapra`), egy fiók lapja: `<div class="egylap">${_fiok(f)}</div>` – CSS-hasábok (`column-count: 3`, 1150 px alatt 2; a fejléc, a `.fejlec`, a gombsor és a Részletek `column-span: all`). `_temaLap(h, tema)` – adatmodell (fej, sorok `{f, cellak}`, összesen) → tableten `<table class="tematabla">`, mobilon `.temakartya` (címke–érték rács); a meglévő mezőkből (`fejlec.kovetkezo/folyo/egyenleg`, `esedekes`, `szamla_stat`, `szamlak`, `eddig`, `varhato`, `keret`, `elszamolas`, `egyenleg`, `utolso_allasok`, `leolvasasok`, `utem`); a folyószámla előjele a táblázatban: plusz = túlfizetés (`-fejlec.egyenleg.osszeg`).
- **Események:** `_tabletKezelo` (egyszer kötve): `data-lap`, `data-lapra` (Fiókok módba vált), `data-tabletmod`, `data-lapnyil`; billentyű ←/→ a fülsoron; húzás a `.lapter`-en (|dx| > 70, |dy| < 50; táblázat-görgetőn, űrlapmezőn nem). A teendőre kattintás (`li[data-ugrik]`) tabletnézetben a fiók lapjára vált. A Panel beállításaiban `nezetbeall`.
- **Mérők – saját szenzor (2.3.0b4):** a panel adataiban `szenzor_allasok` (a koordinátor `mero_allasok`-a, mint az indítókártyán: `szerep`, `allas`, `alap`, `szorzo`, `entity_id`, `becsult`); a cellák (`.szelo`) a `set hass`-ban élőben: `allas + szorzo × (állapot − alap)`.
- **Korrekciós leolvasás (2.3.0b6):** `hu_rezsi.leolvasas_rogzites` `korrekcio: true` – csak saját (`kezi`) leolvasás; tárolva `korrekcio: true`, `elszamolasi: false`, `diktalt`/`evkezdet` nélkül, megjegyzés „korrekciós leolvasás”; nem írja felül az aznapi rendes saját leolvasást (hiba), a rendes viszont felülírja az aznapi korrekciósat. `modell.diktalasi_hatarok(minden_leolvasas=True)` kihagyja (nem időszakhatár); a számlálóba és a kalibrációba (`_kalibracio`: minden nem automatikus leolvasás) bekerül. Panel: a Mérőállás ablak `korrekcio` jelölője (`_korrValt`: a többi jelölés tiltva; csak `szenzor_allasok`-os fióknál), a mező alatt a szenzor szerinti állás; mentés után `_korrekcioEredmeny` (újratöltés, amíg az `utolso_allasok` a beírt állást mutatja, ≤ ~15 s) → `_sav` (sáv a panel tetején: eltérés, szorzó előtte → utána). A Részletekben a forrás „korrekció”.
- **Mobil (2.3.0b4):** `.lapos.keskeny` – tapadó fülsor (`top: 56px`), a fiók lapja a sima kártya (hasábok nélkül), `.mobilemail` (összecsukott e-mailes blokk), `.nagyszamok` két oszlopban.
- **Delegált figyelők:** `_egyszer(kulcs, fn)` – a shadow-gyökér szintű figyelők egyszer kötődnek (korábban minden `_rajzol` újra bekötötte őket).

## Előfizetések és biztosítások – tételes fiók (2.11.0)

- **Típus:** `fioktipusok.py` `elofizetes` (sorrend 9, `kategoria` `egyeb`, `mert` nem, `osszeg`/`utem` `tetelek`,
  `bizonylat` `tetel`, `havidij` és `elmaradt_jelzes` nem, `azonosito` `nincs`, `egyseg` `db`, alap díjszabás
  `elofizetes/tetelek` – sablon, díj nincs benne). Segéd: `beallitas.tetelekbol(data)` (a leíró `osszeg == "tetelek"`).
  A fiók varázslója rövid úton megy (`FiokFlow.async_step_tetelfiok`: név, kategória; szolgáltató `egyedi`).
- **Tétel = subentry `tetel`** (`const.TETEL`, `TetelFlow`; a fiók subentry mellett, ugyanabban az otthonban). Adat:
  `fiok` (a tételes fiók subentry-azonosítója), `kulcs` (stabil, 10 hexa, a számla-sorszám része), `szolgaltato`,
  `osszeg` (egy esedékesség, Ft), `gyakorisag` (`havi` / `negyedeves` / `feleves` / `eves`), `nap` (1–31),
  `honap` (nem havinál kötelező: egy esedékesség hónapja), `fizetesi_mod` (`kartya` / `beszedes` / `atutalas`), `tol`
  (a felvétel hónapjának 1-je). A cím a tétel neve. Az ellenőrzés közös: `elofizetes.ervenyesit(adat, ma)` →
  `(adat, hibak)`; a HA-űrlap (`step_id` `user` / `reconfigure`) és a panel websocketje (lent) is ezt hívja.
- **`elofizetes.py`** (tiszta modul, HA-import nélkül): `esedekessegek` (a 31-ére eső nap rövidebb hónapban az utolsó
  nap), `kovetkezo`, `havi_atlag`, `eves`, `sorszam` (`T-<kulcs>-<ÉÉÉÉ-HH>`), `szamla`, `szinkron`, `esedekes`,
  `tetel_lista`.
- **Számolás:** a koordinátor `_szamol`-ja a mérős ágak előtt ágazik el (`_tetel_fiok`). A `szinkron(tarolt, tetelek, ma)`
  tételenként és esedékességenként számlát állít elő a fiók tárolt `szamlak`-jában (`forras` `tetel`, kelte = határidő =
  az esedékesség napja, `auto_fizetes` kártyánál és beszedésnél), az ablak `max(tol, ma − 13 hónap)` … a folyó hónap
  vége. **Befagy** (nem írja át, nem törli), ami már elesett (kelte ≤ ma) vagy kézzel fizetett; a többit a tételhez
  igazítja – így a módosítás csak a jövőt érinti, a törölt tétel előzménye megmarad. Ettől a fizetési állapot
  (`fizetes.allapot`: `auto_fizetes` és határidő ≤ ma → fizetve, forrás `kartya` / `beszedes`), a kézi fizetés
  (`hu_rezsi/fizetes`), a Fizetendő, a folyószámla, a CSV és a mentés a meglévő úton működik.
  `esedekes()` a `szamla_import.esedekes` kulcsaival ad szótárat (e havi tétel-számlák, `e_havi_varhato` 0), ezért a
  háztartás-összegek és a `targyho` nem igényel külön ágat. A határidő-értesítés az `auto_fizetes` számlát kihagyja.
- **Újratöltés nélkül:** `__init__._lenyomat` a `tetel` subentryket kihagyja; ha csak a tételek változnak
  (`_tetel_lenyomat`), az update listener `async_request_refresh`-t kér, nem tölti újra az otthont.
- **Fiók törlése:** a gazdátlan tételeket a koordinátor törli (`async_remove_subentry`, naplózva). Mentésből
  visszaállításkor (`mentes_ha.py`) a tételek `fiok` mezője az új fiók-azonosítóra képződik le.
- **Szenzorok** (tételes fióknál csak ezek): `tetel_havi` (Havi díj – tételek átlaga; attribútum `tetelek`),
  `tetel_eves`, `tetel_e_havi` (E havi esedékes tételek; `fizetve`, `fizetendo`, `lejart`), és a közös `utolso_szamla`,
  `eves_szamlaosszeg`, `kovetkezo_szamla`, `szolgaltato`.
- **Nem érhető el** tételes fióknál (a mérő nélküli fiókokra vonatkozó `fix_dijas` védelmek szerint, a panel menüje
  is elrejti): mérőállás, éves elszámolás és kimutatás, számlakifogás, folyószámla-lezárás; az e-mailes felderítés
  nem ajánlja (nincs ismert feladó).

### Deviza (2.13.0)

- **Tétel:** `penznem` (hiányzik = HUF; `elofizetes.PENZNEMEK`), devizában az `osszeg` szövegként két tizedesig.
  Forint: `elofizetes.ft(t, nap, arf)`, ahol `arf(penznem, nap)` → `(Ft/egység, az árfolyam napja)` vagy `None`.
- **Előállított díj:** devizásnál `deviza`, `penznem`, `arfolyam`, `arfolyam_datum`; az `osszeg` forint. Árfolyam (és
  kézi összeg) híján nem készül díj, a tétel `arfolyam_hiba`. A befagyott (elesett) devizás díjnál a szinkron még a
  forintot igazítja: a kézi terhelt összegre (`tarolt["tetel_terhelt"]` sorszám → Ft, `terhelt: true`), ennek híján az
  esedékesség napján érvényes árfolyamra (ha a díj készültekor az még nem volt meg) – a tétel módosítása az elesett
  díj devizaösszegét nem írja át.
- **`arfolyam.py`:** `Arfolyamok` (integráció szintű, `hass.data[hu_rezsi]["arfolyam"]`, tár `hu_rezsi_arfolyam`,
  420 napig): az MNB `GetExchangeRates` SOAP (`http://www.mnb.hu/arfolyamok.asmx` – a https 404-et ad), csak a
  használt pénznemekre; új pénznemnél a legkorábbi díjtól, különben az utolsó tárolt nap után; ha a mai még nincs meg,
  legfeljebb 3 óránként (új pénznemnél 15 percenként) próbálja újra. A válasz szigorúan ellenőrzött (`feldolgoz`:
  jól formált boríték és lista, dátum, kód, sáv), hibánál a tárolt marad. Keresés (`keres`): a nap vagy előtte utolsó
  közzétett; jövőre a legutóbbi. A koordinátor a tételes fiókok előtt hívja (`arfolyam_frissit`), a panel gyors útja
  (`tetel_frissites`) is.
- **Websocket (`require_admin`):** `hu_rezsi/tetel_terhelt` `{entry_id, sid, sorszam, osszeg_ft | null}` – csak
  devizás tétel-díjra (`nincs_szamla`).
- **Szenzor-attribútum:** a tétellistában devizásnál `penznem`, `osszeg_deviza`, `arfolyam`.

## Panel: tételes (előfizetéses) fiók (2.12.0)

- **`hu_rezsi/adatok`:** tételes fióknál (`beallitas.tetelekbol`) a fiókadat `panel._tetel_fiok_adat`-ból jön:
  `teteles: true`, `fix_dij`, `tetelek` (az `elofizetes.tetel_lista` elemei + `sid`), `havi_dij`, `eves_dij`,
  `esedekes` (a koordinátor `_tetel_fiok` szerint), `szamla_stat`, `utem`, `szamlak` (`_szamla_lista`, a tétel-forrású
  díjnál `nev`, `tetel`), `fizetes`; a mérős mezők üresek. Az otthon `osszegek` eddig / várható összegébe a tételes
  fiók e havi díja is beleszámít.
- **Websocket (`require_admin`):** `hu_rezsi/tetel_ment` `{entry_id, tetel_sid?, nev, adat}` – a fióknak tételesnek
  kell lennie (`fiok_rossz`), ellenőrzés `elofizetes.ervenyesit` + `nev_kell`; hibánál `{ok: false, hibak}`, különben
  új vagy módosított `tetel` subentry (a `kulcs` és `tol` módosításkor marad) és `{ok: true}`. `hu_rezsi/tetel_torles`
  `{entry_id, tetel_sid}`. Hibakódok: `nincs_otthon`, `nincs_tetel`. Mindkettő után `koord.tetel_frissites(fiok_sid)`:
  csak a tételes fiók újraszámolása (`_tetel_fiok`, `async_set_updated_data`) – a teljes számolást a subentry-változás
  update listenere kéri a háttérben. A fizetve-pipa a meglévő `hu_rezsi/fizetes`.
- **Frontend:** `_elofKartya`, `_elofUrlap`, `_elofKotes` (`rezsi-panel-fo.js`); a hibakódok szövege `ELOF_HIBA`.

## Panel: automatikus bezárás (integráció szintű beállítás)

- **Tár:** `hu_rezsi_panel` (`panel_beallitas.py`; az otthonoktól független, `async_setup`-ban betöltve, `hass.data[hu_rezsi]["panel_beallitas"]`). Mezők: `auto_bezaras_mp` (egész, 0–600, alapból 10; 0 = soha); `ai_beolvasas` (bool, alapból `false` – az AI-számlabeolvasó engedélyezése); `ai_entitas` (`ai_task.…` vagy `null` = az első elérhető); 2.4.0b1: `hatarido_ertesites` (bool, alapból `false`), `hatarido_napok` (egész, 1–14, alapból 3), `hatarido_celok` (`notify.…` szolgáltatások listája, rendezve, ismétlés nélkül), `hatarido_ido` (`"ÓÓ:PP"`, alapból `"09:00"`), `hatarido_otthonok` (config entry id-k; üres lista = minden otthon, az újak is) – lásd lent, *Értesítés a fizetési határidő előtt*. Bekapcsolt értesítés telefon nélkül nem menthető (`hibas_ertek`).
- **Websocket:** `hu_rezsi/panel_beallitas` – `beallitas` nélkül olvas (mindenki), `beallitas: {auto_bezaras_mp}` ír (csak rendszergazda: `unauthorized`; hibás érték: `hibas_ertek`); mentés után a határidő-értesítés újraütemeződik (`Ertesito.utemez`). A `hu_rezsi/adatok` és a `hu_rezsi/kartya` válasza is tartalmazza (`panel_beallitas`).
- **Panel (rezsi-panel-fo.js):** megjelenítő ablakok: `grafdlg`, `reklamdlg`, `evesdlg`, `teteldlg`, `kimutdlg`, `fszdlg`, `ddlg`, `beallit`, és a fiókkártya lenyitott Részletek része (`_nyitva`). Tétlenség: `pointerdown`, `pointermove`, `wheel`, `scroll`, `keydown`, `touchstart`, `touchmove` a `window`-n és a shadow-gyökéren (capture – a nem buborékoló, nem composed `scroll` az ablakok belsejéből is). Másodpercenkénti ellenőrzés; rejtett lapnál (visibilityState) az idő újraindul. Ha bármely más (űrlapos) ablak nyitva van, szünetel; a legfelső megjelenítő ablakot zárja, ha nincs benne fókuszált szerkesztőmező (`input` – nem jelölőnégyzet –, `textarea`), nem írtak bele (`data-szerkesztett`, az `input` eseményből), és nincs nyitva a folyószámla kézi tétel-szerkesztője. A Részletek nem csukódik össze kijelölt számlánál, nyitott menünél, fókuszált mezőnél. Beállítás: a fejléc „Beállítások, mentés és visszaállítás” ablakában, „Panel beállításai”.
- **Indítókártya (rezsikoveto-kartya.js):** az AI-tájékoztató felugró ablaka ugyanígy (a `hu_rezsi/kartya` válaszának `panel_beallitas`-a szerint); amíg az AI dolgozik, nem zárul.
- **Tesztek:** `tests/test_panel_beallitas.py`.

## Értesítés a fizetési határidő előtt, hangutasítások (2.4.0b1–b2)

- **Modul:** `hatarido_ertesites.py` – `indit(hass)` egyszer, az `async_setup`-ban: `Ertesito` (`hass.data[hu_rezsi]["ertesito"]`), ütemezés, pótlás az indulás után, a szándékok regisztrálása (`hang.regisztral`). Leírás a felhasználónak: kézikönyv 7.5.2 és 7.5.3.
- **Befizetendő számlák** (`tetelek`, tiszta függvény): otthononként és fiókonként a `koord.javitott_szamlak(sid)` és a `koord.fizetes_allapotok(sid)` alapján a még nem fizetett, pozitív összegű, határidős számlák, határidő szerint rendezve (`otthon`, `fiok`, `sid`, `sorszam`, `osszeg`, `hatarido`, `nap` – negatív: lejárt, `lejart`). Kimarad: `fizetve`, `nincs_fizetendo`, `utemezett` (állandó átutalás), a csoportos beszedéses / kompenzációs fizetési mód (`fizetesi_mod` eleje: `beszed`, `csoportos`, `kompenz`), a 0 Ft-os, a stornózott és a 90 napnál régebbi határidejű. Az otthonok a `hatarido_otthonok` szerint szűrve (üres: mindegyik); több otthonnál az üzenetben az otthon neve is.
- **Ütemezés:** `async_track_time_change` a `hatarido_ido` órájára és percére, csak bekapcsolt értesítésnél; `fut()`: `kuldendok` – határidő előtt `0 ≤ nap ≤ hatarido_napok`, lejárt `−7 ≤ nap ≤ −1` –, egy üzenet (`uzenet`: cím + soronként egy számla), küldés minden választott `notify.…` szolgáltatásra (`data`: `url`/`clickAction` = `/rezsi`, `group: hu_rezsi`, `tag: hu_rezsi_hatarido`); hiányzó szolgáltatás vagy hiba: figyelmeztetés a naplóban, a többi telefonra megy. **Pótlás:** `async_at_started` után, ha ma a küldés időpontja elmúlt és ma még nem futott (`utolso`), 300 s múlva lefut.
- **Tár:** `hu_rezsi_ertesites` (`Store`, a HA tárhelyén): `kuldott` (`"<sid>|<sorszám>|elotte"` / `"…|lejart"` → a küldés napja; 200 napig megőrizve) és `utolso` (az utolsó futás napja). Így minden számláról egyszer előtte és egyszer lejárt után – újraindítás után sem ismétel.
- **Websocket `hu_rezsi/ertesites_proba`** (`celok`: `["notify.…"]`; `require_admin`): `Ertesito.proba` – azt küldi el, ami ma kimenne (a küldött-jelölések figyelembevétele és módosítása nélkül; ha nincs ilyen számla, egy „Az értesítés működik” üzenet), válasz: `{szoveg}`; hibák: `hibas_ertek` (nincs telefon), `kuldes_hiba` (egyik telefonra sem ment el).
- **Panel (rezsi-panel-fo.js):** a Panel beállításai *Értesítés a mobilra a fizetési határidő előtt* blokkja: kapcsoló, napok, időpont, telefonok (`_ertesitoCelok`: a `notify` tartomány `mobile_app_…` szolgáltatásai + a már választottak), otthonok (ha mind be van jelölve, `hatarido_otthonok: []`), Mentés, Próbaüzenet. Bekapcsolva a fejlécben `_ertesitesIkon()` (`mdi:cellphone-message`; föléhúzva napok, időpont, telefonok száma, otthonok; adminnak a beállításhoz visz).
- **Indulás utáni készenlét (2.4.0b2):** amíg egy (kiválasztott) otthon első számolása nem futott le (`koordinator.data is None` – addig a Díjnet-fizetések, várható összegek hiányoznak), az értesítő nem küld (`UJRA_MP` = 600 mp múlva újra), a próbaüzenet hibát ad, a hangutasítás pedig `hang.BETOLT_SZOVEG`-et mond.
- **Hangutasítások – szándékok (`hang.py`, 2.4.0b2):** közös alap `RezsiIntent` (`slot_schema`: elhagyható `kozmu` szöveg → `kozmu_kod`: villany/áram, gáz, víz, távhő/fűtés, szemét, internet, közös költség; ékezet nélkül is), a `hatarido_otthonok` szűrővel, az értesítés kapcsolójától függetlenül, magyar válasszal. `HuRezsiBefizetendo` (a befizetendő számlák, `hatarido_ertesites.hang_valasz`), `HuRezsiKovetkezoSzamla` (`esedekes` / `szamla_stat` `kovetkezo_datum`, `kovetkezo_osszeg`), `HuRezsiKoltseg` (`nyitott.eddig` / `nyitott.varhato` `osszesen_ft`), `HuRezsiKeret` (`nyitott.hatralevo_keret`, `varhato_keretatlepes`), `HuRezsiUtolsoSzamla` (`utolso_szamla`). Regisztrálás: `hang.regisztral` (a `hatarido_ertesites.indit`-ból). Helyi Assist: `examples/custom_sentences/hu/hu_rezsi.yaml` (a HA `config/custom_sentences/hu/` mappájába; `kozmu` lista).
- **Hangutasítások – LLM-eszközök:** `llm.py` (HA 2026.x `llm` platform; `manifest.json` `after_dependencies`: `llm`): `async_get_tools` az Assist API-nak (`LLM_API_ASSIST`) szándékonként egy `IntentTool`-t ad: `hu_rezsi__befizetendo_szamlak`, `__kovetkezo_szamla`, `__koltseg_eddig`, `__kedvezmenyes_keret`, `__utolso_szamla` (paraméter: `kozmu`). Régebbi HA-n a fájl nem töltődik be; ott az Assist API a regisztrált szándékokat magától adja az ügynöknek.
- **Tesztek:** `tests/test_hatarido_ertesites.py`, `tests/test_hang.py`, `tests/test_panel_beallitas.py`.

## Éves kimutatás és számlakifogás-tervezet (2.4.0)

- **Websocket:** `hu_rezsi/eves_kimutatas` és `hu_rezsi/kifogas_tervezet` (`entry_id`, `sid`, elhagyható `ev_tol`). A választó (`jeloltek`, `valasztott`) áramnál a jogszabály szerinti időszakokat adja (A1: aug. 1. – júl. 31., H: nyári és téli idény); `jogi_idoszakok`: az utolsó lezárt, a folyamatban lévő és a választott. `allasok_becsult`: a két mérőállás közt arányosan becsült napok.
- **Modulok:** `kimutatas.py` (az összevetés), `kifogas.py` (a levél, szabály alapú). Állapot: `kesz`, `nincs_elteres`, `nem_keszitheto`; a blokkoló okok a `figyelmeztetesek` között (hiányzó időszak, nem levezethető eltérés, eltérő nyomtatott egyenleg, negatív fogyasztás, a mérés előtt induló számla).
- **Mérőcsere:** a kimutatás a mérőállásokat a régi mérő záróállásától folytatja (`tarolt_pontok(folytonos=True)`), ezért a táblázatban az új mérő állása nem a valódi állás; a tervezet erre figyelmeztet.
- **Év- és idényhatár (◆):** `evhatar_allasok` – A1: júl. 31., H: ápr. 15. és júl. 31. Csak akkor készül, ha a számla tételei kiadják a két mérőállás különbségét; `tipus: evhatar`, a diktálásnak nem számít.
- **Régi formájú számla:** nincs kiszámlázott mennyiség, a tételek dátuma nem a fogyasztás időszaka; ilyenkor az évre nincs hiány-számítás.

## AI-számlabeolvasó (2.3.0b1) – műszaki jegyzet

- **Folyamat:** fel nem ismert PDF (`ismeretlen_fajlok`) → `hu_rezsi/ai_kiolvasas` → kitakarás → `ai_task.generate_data` (kötött `structure`, 90 s időkorlát) → helyőrzők visszaírása → `normalizal` → `szamla_ellenorzo.ellenoriz` → a panel jóváhagyó ablaka → `hu_rezsi/ai_atvetel` (szerveroldali újraellenőrzés) → függő számla `{"fajl", "sorszam", …, "ai": <jóváhagyott adat>}` → a meglévő `hu_rezsi/fuggo_dontes` (előnézet: `_fuggo_elonezet`; a Számla az `ai` adatból: `ai_beolvaso.szamlava`, forrás `"ai"`). Jóváhagyás/elvetés után a fájl kikerül az `ismeretlen_fajlok`/`nem_olvasott_fajlok` közül. Az AI válasza és a számla szövege nem tárolódik.
- **Modulok:** `ai_beolvaso.py` (HA nélkül is: `Kitakaro` – visszafejthető helyőrzők `KITAKART_n`, a fiók mérői `MERO_n` (csak ≥ 5 jelentős karakter, pontos egyezés); a felirat bárhol a sorban vagy oszlop elején, az érték a sorban vagy a következő sorban; felirat nélküli cím (irányítószám + település + közterület + házszám); ismert adatok: minden otthon számláinak `ugyfel` mezői és mérési pontjai, a `person` entitások neve; minták: e-mail, IBAN, bankszámla, telefon, adóazonosító jel, a „Felhasználási hely / Felhasználó / Vevő / Fizető / Ügyfél / Név / Cím …:” utáni sor; ismert adatok: a tárolt számlák `ugyfel` mezői, mérési pontok; `STRUKTURA` – object selector `multiple` + `fields` a `merok`, `mennyisegek`, `tetelek` listákhoz; `utasitas`, `normalizal`, `datum`, `szam`, `szamlava`), `szamla_ellenorzo.py` (`ellenoriz` → `{mező: {jel: ok|figy|ellentmondas, uzenet}, "_osszes": {...}}`; mezőnevek: `sorszam`, `merok.0.ig_allas`, `tetelek.2.brutto` …).
- **Szabályok:** kötelező sorszám/kelte/fizetendő; szó szerinti egyezés (számok bármely magyar tagolással – a szöveg összes számából épített halmaz; dátumok ÉÉÉÉ.HH.NN / ÉÉÉÉ-HH-NN / „ÉÉÉÉ. hónap NN.”; szövegek szóköz nélkül); a sorszám még nincs a fiókban; tételek bruttó összege ≈ számlaérték (± tételenként 1 Ft); egységár × mennyiség ≈ bruttó (×1 / 1,27 / 1,18 / 1,05, ±0,5%); időszak és határidő; záró ≥ induló; `_illeszkedik` a fiók leolvasásaihoz (a cél mérő `_cel_mero`/`_aktiv`, másolaton); ismeretlen mérő; havi fogyasztás közművenkénti felső határa (`HAVI_MAX`).
- **Websocket (rendszergazda):** `hu_rezsi/ai_kiolvasas` `{entry_id, sid, fajl}` → `{fajl, adat, jelolesek, szoveg, entitas, kitakarva}`; hibák: `ki_van_kapcsolva`, `nincs_ai`, `hiba` (pl. szkennelt PDF, érvénytelen fájlnév – csak a fiók mappájában lévő `.pdf`), `ai_hiba`. `hu_rezsi/ai_atvetel` `{entry_id, sid, fajl, adat, megerosit}` → `{ok: true, sorszam}` vagy `{ok: false, jelolesek}` (ellentmondás, megerősítés nélkül).
- **Panel:** `_aiNyit`, `_aiRajzol`, `_aiGyujt`, `_aiKiemel` (a szövegben `<mark data-k="mező">`), `aiablak` dialógus; a figyelmeztetések közt `data-aifajl="sid|fájl"`; a feltöltés „nem ismertem fel” üzenete; Panel beállításai: `aibeolvasas`, `aientitas`. Beleegyezés: `window.confirm` az első bekapcsoláskor.
- **Próba:** a próba-HA-ban egy `proba_ai` ál-AI Task entitás (csak a próba-konfigurációban) adja vissza a rögzített választ; valódi Gemini-próba kitalált mintaszámlával (`tests/test_ai_beolvaso.py`: `SZAMLA`). **Tesztek:** `tests/test_ai_beolvaso.py`.
- **Sablon (2.3.0b2, `sablon.py`, HA nélkül is):** `keszit(adat, sima, tabla)` – felismerés: a szolgáltató neve + adószáma (szóköz nélkül, kisbetűvel a szövegben); mezők: az érték előtti, a soron utolsó oszlop (3+ szóköz választja el) a felirat, `_altalanosit` (a benne álló dátum/szám `{DATUM}`/`{SZAM}`, a betűhöz tapadó számjegy marad, pl. „m3”), rangsor: kettőspontos, változó rész nélküli, a szövegben az első; sorszám: karakterosztály + hossz ±3; mérősor: névvel ellátott csoportok (`gyari_szam` – alak, nem a szám –, `tol_datum`, `tol_allas`, `ig_datum`, `ig_allas`, `mod` + `mod_jelentes`, ismeretlen szónál szótő szerint), tételsor: a megnevezés szó szerint, a számok csoportban; mennyiség: megnevezés + szám + egység. `alkalmaz` → normalizal-alakú adat (vagy None: nem ez a szolgáltató), `hianyzo` (sorszam, kelte, fizetendo), `onproba` (az összevetett mezők listája), `szemelyes` (tiltott értékek + a `Kitakaro` mintái), `betolt`/`ment` (`<config>/hu_rezsi_sablonok/*.yaml`; ha már van ilyen azonosítójú, az új számlaforma `<azonosito>_<n>.yaml` – a régi is aktív). 2.3.0: a minták atomi csoportokkal (`(?>…)`, Python 3.11+) és soronként (≤ 400 karakter) illesztve, `[ \t]` köz – nincs robbanásszerű visszalépés; a sorminta az első és az utolsó kiolvasott érték között (a hosszabb szavak helyett `[^\n]*?`), a típus számlánként (`_tipus`), a felismerésben a közmű szava (`KOZMU_SZAVAK`); a személyesadat-szűrő minden mintát „visszaszövegesít” (`_lathato`).
- **Bekötés:** `szamlak.SABLONOK` (az `async_setup` tölti be); `szamlak.sablonnal` a beépített PDF-olvasók után (`_beolvas_fajl`), Számla forrás `sablon:<azonosito>`; `hozzatartozik`: mérő nélküli sablonos számla a mappa fiókjáé. `hu_rezsi/ai_atvetel` `sablon: true` → `_sablon_keszit` (önpróba, szűrő a fiók ismert adataival és mérőszámaival, mentés) → `_sablon_utan`: újratöltés, minden otthon `_fajl_cache` ürítése és `nem_olvasott_fajlok` törlése (a fel nem ismertek újraolvasása), értesítés. Válasz: `sablon: {mentve, azonosito, nev, verzio, fajl, uzenet}`. A függő tétel `forras` mezője a panel címkéjéhez.
- **Tesztek:** `tests/test_sablon.py` (készítés, önpróba, második – azonos formájú, más értékű – számla, más szolgáltató, személyes adat, hiányzó mező, tár és verzió, `szamlak.sablonnal`, koordinátor).
- **Terv:** a következő lépések (egységár → Saját díjak, szkennelt PDF, sablonkezelés és megosztás a panelen) a 2.3.0 tervben.

## Számlák e-mailből (IMAP) – műszaki jegyzet

Felhasználói leírás: `KEZIKONYV.md` 9.8. A régi, telepítésenként kézzel írt `szamla_email.py` + `shell_command` + automatizálás helyett.

- **Felépítés:** `email_szamlak.py` (HA-független, végrehajtó szálon fut: IMAP, mappák, keresés, besorolás, mentés, értesítő-olvasás), `email_ha.py` (`EmailFigyelo` otthononként: ütemezés, tár, javítandó probléma, értesítő-rögzítés, panel), `config_flow.PostafiokFlow` és `FiokFlow.async_step_email`.
- **Alárendelt típus:** `postafiok` (az otthon bejegyzése alatt, a `fiok` és a `sziget` mellett). Adatai: `email_cim`, `jelszo`, `imap_szerver`, `imap_port` (993), `imap_ssl` (be; ki: `IMAP4` + `STARTTLS`), `email_napok` (45), `email_kuka` (be). **Űrlap (2.2.0b2):** látható mező csak az `email_cim` és a `jelszo`; a többi egy összecsukott `halado` szakaszban (`data_entry_flow.section`, ismeretlen szervernél kinyitva, `imap.<domain>` javaslattal). A szerver, a port és az SSL a cím domainjéből (`email_szamlak.LEVELEZOK`/`levelezo()`): gmail.com, googlemail.com → `imap.gmail.com`; freemail.hu → `imap.freemail.hu`; citromail.hu → `imap.citromail.hu` (a `mail.citromail.hu` nem létezik; hivatalos súgót nem találtunk, a szerver kapcsolódással ellenőrizve 2026-11-01); outlook.com/hotmail.com/live.com/msn.com → `outlook.office365.com`, a szerver `LOGINDISABLED` + csak `AUTH=XOAUTH2`: **2.8.2-től OAuth2** (`outlook_oauth.py`: eszközkódos bejelentkezés a `consumers` végponton, saját Entra Client ID `oauth_client_id`, frissítő token `oauth_refresh_token` + `oauth_generation` az alárendelt adatban; a varázsló `outlook` → `outlook_confirm` lépése; `email_ha.aktualis_postafiok` minden futás előtt frissít, a forgatott tokent visszaírja, zárral; `kapcsolodik` XOAUTH2-vel, csak `outlook.office365.com:993` SSL; a token nincs a mentésben, a diagnosztikában és a `_lenyomat`-ban); yahoo.com → `imap.mail.yahoo.com`; icloud.com/me.com/mac.com → `imap.mail.me.com`; más → `imap.<domain>`. A név alapból a cím „@” előtti része. A jelszóból a szóközök kimaradnak a Gmail, Yahoo, iCloud és Outlook szerverénél (`jelszo_tisztitas`; az alkalmazásjelszót csoportokban mutatják), máshol nem. Az ellenőrzés közös a panellel (`email_ha.postafiok_adat` + `bejelentkezes_ellenorzes`): hibakulcsok `cim_hibas`, `jelszo_kell`, `nem_tamogatott`, `hitelesites_<gmail|yahoo|icloud|outlook|freemail|citromail>`, `hitelesites`, `kapcsolat`, `szerver_ismeretlen` (a kitalált `imap.<domain>` nem él), `ismeretlen` – a fordításban közérthető szöveg a javítás módjával és a közvetlen linkkel (Gmail: https://myaccount.google.com/apppasswords); a leírás `{lepesek}` helyőrzője a felismert levelező számozott lépései (`email_szamlak.LEPESEK`). Újrakonfiguráláskor az üres jelszómező a régit hagyja; a jelszó soha nem töltődik vissza az űrlapba.
- **Fiók mezői** (`E-mailes számlák` lépés, csak ha van postafiók): `email_postafiokok` (postafiók-azonosítók listája), **`email_auto`** (tartalom szerinti besorolás – új fióknál és szűrő nélküli fióknál alapból be; a 2.2.0b1-ben kézi szűrővel beállított fiók `email_auto` nélkül marad kézi), és a `halado` szakaszban a kézi szűrők: `email_feladok` (vesszős lista; teljes cím vagy domain, a domain az aldomainjeivel), `email_targy`, `email_mero` (mérős fióknál) vagy `azonosito` (2.10.1, mérő nélküli fióknál, ha a fióktípus `azonosito` képessége `szerzodes` vagy `kartya`: szerződés-, kártya- vagy ügyfélszám; szerkesztéskor a régi `email_mero` előtöltődik, és a mentéskor az `azonosito`-ba költözik; az olvasás `azonosito`, hiányában `email_mero`), `email_irsz`. A hitel-értesítő szerződésszáma a rögzített tételen `szerzodes` mezőben (a tanult szerződésszámok forrása; régi tételnél a sorszámból). `email_auto` nélkül feladó kell (`felado_kell`). A feladó javasolt értéke a `dijszabasok/szolgaltatok.yaml` `email_feladok` mezőjéből jön (villany minden elosztói területen és MVM Next gáz: `mvmee.hu`; Telekom: `telekom.hu`; a többinél nincs ellenőrzött érték, üres). Ha postafiók van kiválasztva, de a fióknak nincs számlamappája, a lépés `Szamlak/<fióknév>`-et ír be (`email_ha.alap_mappa`, más fiók mappájával nem ütközve).
- **Ütemezés:** `async_track_time_interval` óránként; a HA elindulása után 120 s-mal (futó HA-n, pl. az otthon újratöltésekor 30 s-mal) háttérfeladatként. Egy otthonon belül a postafiókok egymás után (`asyncio.Lock`), postafiókonként `try/except` – egy hiba nem állítja meg a többit, a koordinátor számolását nem érinti. Postafiókhoz rendelt fiók nélkül nem kapcsolódik.
- **IMAP – csak olvasás:** `select(..., readonly=True)` (EXAMINE), előbb `BODY.PEEK[HEADER.FIELDS (FROM SUBJECT MESSAGE-ID DATE)]`, csak a szűrőnek megfelelő levélnél `BODY.PEEK[]`. Nincs `STORE`, `COPY`, `MOVE`, `EXPUNGE`. Mappák a `LIST` special-use jelzői szerint (a nevük nyelvfüggő): `\All` („[Gmail]/Összes levél”), ennek híján `INBOX`; `\Trash`, ha a Kuka be van kapcsolva; `\Noselect` kimarad. Keresés: Gmailnél (`X-GM-EXT-1`) `X-GM-RAW "from:(a OR b) newer_than:Nd"`, máshol `SINCE <dátum> OR FROM "a" (FROM "b")` (angol hónapnév, nem helyi beállítás szerint). Tartalom szerinti besorolásnál nem Gmail szerveren a keresés `SINCE <dátum>` (minden levél): ebből mappánként a legújabb `MAX_LEVEL` (200), és 2.10.2-től külön `SINCE … OR FROM …` kereséssel az ismert feladók minden levele (`MAX_ISMERT_LEVEL`, 1000) – `keresett_uidok()`; a felderítés ugyanígy (`FELDERITES_MAX`). Mappánként legfeljebb 200 levél; Message-ID szerint egyszer (az Összes levél és a Kuka ugyanazt a levelet adja).
- **Besorolás:** a feladó-/tárgy-szűrőnek megfelelő fiókok közül, ha valamelyiknek van megkülönböztetője, az nyer, amelyiknek a mérője (szóközök és vezető nullák nélkül, min. 5 jegy) vagy az irányítószáma a levélben / a PDF szövegében (pypdf, `\x00` nélkül) szerepel; az irányítószámnál a „Felhasználási hely (címe): NNNN” felirat erősebb a levelezési címnél. Ennek híján a megkülönböztető nélküli fiók; ha több jelölt marad, és a mappájuk azonos, oda ment (a mappa feldolgozása a `szamla_merok` szerint választ), különben „nem besorolható” (nem végleges: nem kerül a látott levelek közé).
- **Mentés:** a levél (a továbbított, csatolt levélben lévő is) PDF/XML mellékletei; csak a felismert (`szamlak.beolvas_fajl`) vagy számlának látszó nevű (számla/invoice/villany/gáz/víz, ill. legalább 8 jegyű szám) melléklet. A továbbított MVM-levélben a „<sorszám>.PDF” villanyszámla-tárgynál `Villany_<sorszám>.pdf` néven. Kihagyja, ha a levél minden sorszáma ismert (az otthon rögzített, jóváhagyásra váró és elvetett számlái) vagy a célmappa egy fájlnevében szerepel; azonos nevű, azonos tartalmú fájlt sem ír újra, eltérő tartalomnál `_2` utótag. A PDF és az XML-pár együtt dönt (ugyanaz a sorszám). Csak a konfigurációs mappán belüli számlamappába ír. Mentés után `async_request_refresh` – a fájl a szokásos módon jóváhagyásra váró számla lesz.
- **Hitel/lízing törlesztő-értesítő** (2.8.0, `email_szamlak.hitel_ertesito`, az `ertesito_szamla` tartaléka): kell a hitel/kölcsön/lízing/törlesztő szó, egy összeg-címke (`HITEL_OSSZEG`) és egy esedékesség-címke (`HITEL_NAP`); sorszám `<szerződésszám>/<esedékesség>` (híján `torleszto/<nap>`), kelte a levél napja, határidő az esedékesség, időszak az esedékesség hónapja (a fix díj tanulásához); `kozmu: hitel` → `ertesito_jel` a feladó és a közmű szerint (`ERTESITO_FORRASOK`). Fiók: `kozmu: hitel`, díjszabás `hitel/torleszto` (`alapdij_ho`, ÁFA nélkül), `FIX_DIJAS`; ajánlatból egy gombnyomással (`email_ha.EGY_GOMBOS`).
- **Factur-X / ZUGFeRD e-számla, üzemanyagkártya** (2.9.0, `szamlak.facturx_xml`, `facturx_pdf`): `rsm:CrossIndustryInvoice` (EN 16931 CII) önálló XML-ként vagy a PDF beágyazott fájljaként (`factur-x.xml`, `zugferd-invoice.xml`, `xrechnung.xml`; legfeljebb 2 MB); fizetendő `DuePayableAmount` (híján `GrandTotalAmount`), határidő `DueDateDateTime`, időszak a tételek `BillingSpecifiedPeriod`-jából, jóváíró (`TypeCode 381`) negatív; csak HUF. Literes tételek (`unitCode LTR`) → `Szamla.uzemanyag` (liter, nettó, tankolások). Forrás a kiállító adószáma szerint (`FACTURX_KIALLITOK`: DKV → `dkv`), különben `facturx` (közmű nélkül). Zip-melléklet: `email_szamlak.zip_tartalom` (korlátok `ZIP_MAX_*`; ha van e-számla, csak az). Fiók: `kozmu: uzemanyag`, díjszabás `uzemanyag/kartya`, `FIX_DIJAS` és `VALTOZO_OSSZEGU` (nincs díjtanulás, díjváltozás- és elmaradt-jelzés); statisztika `szamla_import.uzemanyag_statisztika`. 2.9.1: az ütem napokban (`szamla_import.valtozo_utem`: a keltek medián időköze 7–92 nap, várható összeg az utolsó három átlaga) → `esedekes(idokoz_nap=…)`, `utem.szamlazas_nap`, nincs havi számlázási ablak; a `szamlazas_honap` beállítást figyelmen kívül hagyja (a varázsló nem kérdezi).
- **Melléklet nélküli értesítő** (Telekom-forma: „Számla sorszáma”, „Számla kelte”, „Számlázott összeg” kötelező; „Elszámolási időszak”, „Beérkezési/Fizetési határidő” opcionális): `szolgaltatasok.kezi_szamla_rogzitese` – ugyanaz az út, mint a `hu_rezsi.szamla_rogzites` (tipus `egyeb`, megjegyzés „Számlaértesítő e-mailből”), a koordinátor zárja alatt; sorszám szerint egyszer. Sikertelen rögzítésnél a levél kikerül a látott levelek közül (újrapróba).
- **Tár** (`hu_rezsi.<entry_id>` → `postafiokok.<postafiók-azonosító>`): `utolso_atnezes`, `utolso_sikeres`, `hiba`, `hiba_tipus` (`hitelesites` / `kapcsolat` / `jelszo_hianyzik` / `egyeb`), `fiokok`, `utolso_talalt`, `osszes_talalt`, `kihagyva`, `nem_besorolhato`, `utolso_talalatok` (max. 10: nap, fiók, fájl/sorszám, típus), `latott` (a feldolgozott levelek Message-ID-kivonata → nap; a visszatekintés + 7 napnál régebbiek törlődnek – maga a cím nem kerül a tárba). Törölt postafiók állapota és problémája az otthon újratöltésekor törlődik.
- **Javítandó probléma:** `email_hiba_<postafiók>` (`email_hiba`, ill. `jelszo_hianyzik` fordítási kulcs; `otthon`, `postafiok`, `hiba`), sikeres átnézéskor törlődik.
- **Panel / websocket:** a `hu_rezsi/adatok` válaszában otthononként `email` (`postafiokok`: név, utolsó/utolsó sikeres átnézés, hiba, talált, nem besorolható, hozzárendelt fiókok, legutóbbi találatok; `fut`), `null`, ha nincs postafiók. `hu_rezsi/email_atnezes` (`entry_id` opcionális; `require_admin`). Amíg felderítés vagy átnézés fut, a panel 5 másodpercenként újratölti az adatokat, időkorlát nélkül (2.2.0b3; előtte 5 perc után abbahagyta), és a blokkban kiírja, mióta fut.
- **Adatvédelem:** a diagnosztika kitakarja: `jelszo`, `email_cim`, `email_feladok`, `email_mero`, `azonosito`, `szerzodes`, `email_irsz`, `latott`, `utolso_talalatok`, `felderites`, `kerdesek`, `ajanlatok`, `uzenetek`, `email_felderites`. A Rezsikövető-mentés (`mentes.titkok_nelkul`) a `jelszo`-t kihagyja; visszaállításkor a fiókok `email_postafiokok` hivatkozásai az új azonosítókra íródnak (`mentes.email_hivatkozas_atkulcsol`), a tár `postafiokok` része is átkulcsolódik; a visszaállítás válasza `email_jelszo_kell` listában adja a jelszó nélküli postafiókokat (a panel kiírja), és az első átnézés `jelszo_hianyzik` problémát jelez.
- **Tartalom szerinti besorolás (`email_auto`, 2.2.0b2):** a melléklet a szokásos beolvasóval (`szamlak.beolvas_fajl`, ideiglenes mappában, hogy a PDF–XML pár együtt legyen) → `SzamlaJel` (forrás → közmű és szolgáltató-kulcsok: `FORRASOK`; sorszám, mérők, mérési pont, árszabás A1/H, felhasználási hely). A fiók oldalán `AutoFiok`: közmű, szolgáltató, árszabás (`villany/a1|h|b`), mérők (`gyari_szam` – `+`-szal több is –, `szamla_merok`, a tárolt mérők és a `meresi_pontok` térkép mérői), mérési pontok, ismert sorszámok, `email_irsz`. `tartalom_valasztas`: 1. ismert sorszám → az a fiók („ismert”); 2. mérő / mérési pont egyezés („mero”), árszabás szerint szűkítve; 3. közmű + szolgáltató („szolgaltato”), árszabás szerint; ha a számlán van mérő, csak a még mérő nélküli fiókok, ha nincs ilyen, „mas_mero” (kérdés – mérőcsere vagy másik ingatlan); több jelöltnél az `email_irsz` szűkít. Egy jelölt (nem „mas_mero”) = egyértelmű. Melléklet nélküli értesítő: a feladó domainje adja a szolgáltatót (`felado_terkep`), az egyetlen ilyen szolgáltatójú fiók kapja. Az óránkénti átnézés `email_auto` fióknál: Gmailnél `X-GM-RAW "newer_than:Nd {from:(…) filename:pdf filename:xml}"` (ismert feladó VAGY PDF/XML melléklet – a továbbított számla is), máshol `SINCE` + a levél `BODYSTRUCTURE`-ja (letöltés nélkül) dönt a mellékletről; előbb a tartalom (csoportonként: PDF + XML-pár), ha az nem dönt, a kézi szűrők (régi út); a felismert, de kétes számla „nem besorolható” (nem végleges), a nem számla levél „látott”. Csak kézi szűrős postafióknál a keresés és a besorolás változatlan (a régi kód útja).
- **Felderítés** (`email_szamlak.felderit` + `osztalyoz`, `EmailFigyelo.felderit`): új postafióknál (a tárban még nincs állapota – a panelről és a beállító felületről felvett is), és kérésre („Keresés újra”, `hu_rezsi/email_felderites`): az utolsó **180 nap**, Gmailnél „Összes levél” + Kuka, máshol minden mappa az Elküldött és a Piszkozatok kivételével; mappánként legfeljebb 400 levél; csak olvas. Csoportosítás: `forrás|mérők` (vagy mérési pont / `-`). Egyértelmű → a fiók `email_postafiokok`-jához hozzáadja a postafiókot, `email_auto: true`, kell esetén számlamappa (`hass.config_entries.async_update_subentry`, a frissítések egyszerre, a végén – utána az otthon újratöltődik; az `__init__._ujratolt` több egyidejű változásra egyszer tölt újra); a postafiókhoz már bekötött (kézi vagy automatikus) fiókot nem írja át, csak `mar_bekotve`-ként jelzi. Kétes → kérdés, nincs fiók → ajánlat (`tarolo.adat.email_felderites.kerdesek|ajanlatok`, a postafiók `pf` mezőjével); a „Egyik sem” / „Nem kell” válasz a `mellozott` listába kerül (a felderítés kihagyja). A már ismert számla is számít (bizonyítja a hozzárendelést), de nem töltődik be újra. Bekötés után `felzarkozas_kell`: az újratöltött otthon (`EmailFigyelo.indit` → `teendok`) a postafiók utolsó 180 napját a „látott” levelek nélkül átnézi (a sorszám-szűrő a duplikációt kizárja). Üzenetek (`uzenetek`, max. 10, a panel 14 napig mutatja): „Az MVM villanyszámlái mostantól e-mailből jönnek a „Villany A1” fiókhoz.” – értesítés is.
- **Panelről (websocket, mind `require_admin`):** `hu_rezsi/postafiok_felismeres` (`email` → levelező, szerver, alkalmazásjelszó kell-e, lépések, link), `hu_rezsi/postafiok_hozzaad` (`entry_id`, `email_cim`, `jelszo`, opcionálisan `nev`, `imap_szerver`, `imap_port`, `imap_ssl`; ugyanaz az ellenőrzés, mint a varázslóban; siker: `ConfigSubentry(subentry_type="postafiok")` + `hass.config_entries.async_add_subentry`, és előtte `felderites_kell` a tárban – az újratöltött otthon indítja; hiba: `{hiba, szoveg, levelezo, link, halado}`; ugyanaz a cím kétszer: `mar_van`), `hu_rezsi/email_felderites` (`entry_id`, opcionálisan `sid`; a háttérben indul), `hu_rezsi/email_valasz` (`tipus`, `azon` – a kérdés / ajánlat / üzenet / postafiók azonosítója; a 2.2.0b3 előtt `id` volt, ami ütközött a WebSocket-üzenet saját `id` sorszámával („expected str at 'id'”) –, `ertek`; `tipus`: `kerdes` – `ertek` a jelölt fiók vagy `egyik_sem`; `ajanlat` – `letrehoz` / `nem_kell`; `uzenet` – nyugtázás; `auto` – `azon` a postafiók: a kézi szűrős fiókjai `email_auto: true`-ra váltanak, a szűrő marad). Ajánlat „letrehoz”: távközlésnél (fix díj, mérő nélkül) közvetlenül új `fiok` alárendelt bejegyzés (`tavkozles/elofizetes`, `dijszabas_tol` 2000-01-01, havi számlázás, számlamappa, e-mail beállítás); mérős közműnél előtöltés (`hass.data[hu_rezsi].elotoltes[entry_id]`: közmű, szolgáltató – MVM villanynál üresen –, postafiók), a panel az integráció oldalára navigál, és a `FiokFlow` első lépése és a mentése ezt használja (a fiók `email_postafiokok` + `email_auto`).
- **Panel adat:** a `hu_rezsi/adatok` `email` mezője: `postafiokok` (név, cím, levelező, `bekotott` – fiók + mód auto/kézi –, utolsó/utolsó sikeres átnézés, hiba, talált, nem besorolható, legutóbbi találatok, `felderites` – idő, talált, összekötve, már bekötve –, `felderites_fut`, `felzarkozas`), `kerdesek` (a nem létező fiókok kiszűrve, a nevek frissen), `ajanlatok`, `uzenetek`, `fut`.
- **Tesztek:** `tests/test_email_szamlak.py` és `tests/test_email_felderites.py` (hamis IMAP-klienssel és hamis beolvasó-eredményekkel, hálózat nélkül, kitalált adatokkal).

## Átállás a v1 YAML-csomagról

1. Telepítsd az integrációt, és vedd fel a fiókokat. Forrásnak a v1 óraállás-szenzorait add meg „Mérőóra-állás” módban: `sensor.meroora_allas`, `sensor.meroora_allas_h`, `sensor.gaz_meroora_allas`.
2. Futtasd a `hu_rezsi.v1_import` szolgáltatást **próbafuttatással**, és nézd át a jelentést.
3. Ha rendben van, futtasd `probafuttatas: false`-szal. Átkerül a leolvasási napló (elszámoló leolvasásként, a mérők kezdetével és a H-óra felszerelésével) és a lezárt havi elszámolások (A1/H szétbontva).
4. **Egy hónapig fusson párhuzamosan a két rendszer.** A v1 csomagot csak azután töröld, ha a hónapzárások egyeznek.

A korrekció-típusú v1 bejegyzéseket az importáló kihagyja; ezeket kézi leolvasásként rögzítsd.

## Hibakeresés

**Beállítások → Eszközök és szolgáltatások → Rezsikövető → ⋮ → Diagnosztika letöltése.** Benne vannak a fiókok beállításai, a tárolt adatok és a számláló utolsó pontjai.

## Kezdő óraállás mint elszámolási origó

`modell.kezdo_origo_szinkron`: ha a fiók beállításában van kézzel megadott `kezdo_allas` (a `beepitve` kezdőnappal), a tár `kezdo_origo` mezőjébe kerül ({datum, allas}); minden frissítéskor szinkronizálódik (kiürítve törlődik). A `_eves_napok` az elszámolási leolvasások mellé ezt a napot is felveszi, így `eves_bazis`, `elszamolasi_napok`, `elozo_bazis` is számol vele (a ≥300 napos szűrés szerint egy későbbi éves leolvasás átveszi a helyét). A panel a mérőállások közé `tipus: "kezdo"` sorként teszi (mindig látszik). A számláló a kezdőállást továbbra is a mérő `kezdo_allas`-ából veszi (egymérős fióknál `mero_szinkron`).

## Elszámolási módok: távleolvasás, diktálás, átalány

- Távleolvasásnál (`elszamolas_mod == "tavleolvasas"`) az ütem `kovetkezo_diktalas` és `diktalasi_ablak` mezője üres – a panel nem mutat diktálást.
- Átalánynál `koordinator._diktalt_szamla`: a legutóbbi számla elszámolt időszakának (`_szamlazott_idoszak`) vége utáni legutolsó `diktalt` saját állásig `szamol` (alapdíjjal) → `FiokAllapot.diktalt_szamla`; ez a `varhato_szamla` (esedékesség) és a nem kiállított kéthavi ablak fizetendője. Egyszeri: a következő beolvasott számla időszaka átlépi a diktálás napját, és a felülírás megszűnik.
- `koordinator._szamla_alapu_allasok`: részszámlánként (`_atalany_mennyiseg_szamlan`: `elszamolt_kwh`, `elszamolt_gaz.m3`, átalányos `elszamolt_viz.ivoviz`) az időszak elején aktív mérő utolsó valódi állása (vagy kezdőállása), ill. ha azóta nem volt valódi állás, az előző becsült állás + a számlázott mennyiség, az időszak utolsó napjára. A panel `tipus: "szamla_atalany"` sorként mutatja; a számlálóba nem kerül.

## Diktálás: időszak két leolvasás között

`beallitas.idoszak_mod`: tiszta diktálásnál (`elszamolas_mod == "diktalas"`) `"leolvasas"`, átalánynál `"diktalas"`. `modell.diktalasi_hatarok(tarolt, minden_leolvasas=True)`: minden vételezési leolvasás, a mérők beépítése és a `kezdo_origo` (számla-időszakok nélkül). `motor/elorejelzes.idoszak(..., "leolvasas")`: mint a diktálási, de az utolsó határ után nem görget havonta (`gorget=False`). `koordinator._leolvasasos_lezartak`: a lezárt lista = egymást követő határpárok a nyitott időszakig; a hiányzót `szamol`-lal pótolja, az átfedő, nem egyező régi bejegyzést törli, `nyitott_tol` = az utolsó határ.

## Munkarend, díjszabás-metaadat, számla-összevetés

- `motor/munkarend.py`: `unnepnapok(ev)` (Mt. 102. §, `husvetvasarnap`), `ATHELYEZESEK` (év → rendelet, ellenőrizve, (munkanap, pihenőnap) párok), `munkanap(nap)`; a `motor/zona.py` ezt használja. Ismeretlen évre a `holidays` csomag „…-től helyettesítve” bejegyzései (ha telepítve), különben áthelyezés nélkül.
- Díjszabás-verzió: `ellenorzes: {allapot, datum, mivel, validalas}` (`ELLENORZES_ALLAPOTOK`), `ervenyes_ig`; a betöltő ellenőrzi, egy teszt minden beépített fájlra megköveteli. Panel: `dijszabas_info` (a Részletek „Díjszabás” ⓘ buborékában a validáló számlák is).
- **Validálás (2026-10-05):** díjszabás csak akkor `szamlaval_egyezik`, ha **valódi számlákkal** is forintra egyezik – a unit tesztek csak regresszióvédelem. Ilyenkor kötelező a `validalas` lista, számlacsoportonként: `szolgaltato` (a `szolgaltatok.yaml` kulcsa – villanynál ez az elosztói terület is, pl. `mvm_demasz`), `elszamolas` (`diktalas` / `atalany` / `leolvasas` / `tavleolvasas` / `fix`), `szamla_tipusok` (`havi`, `resz`, `elszamolo`, `ketthavi`, `negyedeves`, `vegszamla`), `szamlak` és `forintra` (egész), opcionálisan `hely`, `idoszak`, `max_elteres_ft`, `megjegyzes`. **HMKE-nél** kötelező a `hmke: szaldo | brutto` is (`VALIDALAS_*` a `motor/dijszabas.py`-ban). Példa:
  ```yaml
  ellenorzes:
    allapot: szamlaval_egyezik
    datum: 2026-10-04
    mivel: "hu_rezsi.szamla_osszevetes …"
    validalas:
      - {hely: Városi lakás, szolgaltato: mvm_demasz, elszamolas: diktalas, szamla_tipusok: [havi, elszamolo], idoszak: "2024-12 – 2026-09", szamlak: 17, forintra: 14, max_elteres_ft: 2}
  ```
- `Szamla.szamlaertek`, `Szamla.levont_szamlak` ([sorszám, összeg|None]); tárolva `szamlaertek`, `levont_szamlak` (meta-pótlás v4, ~3 év). `koordinator._szamla_teljes_dija`: számlaérték + levont részszámlák (hiányzó összeg a tárolt részszámlából; lista híján az időszakba eső részszámlák). `koordinator.szamla_osszevetes(sid, honap)` → `hu_rezsi.szamla_osszevetes`; az ablak a leolvasási napokhoz igazodik.
- Alapdíj `mod: idoszakonkent`: szeletenként `havi × (hónap 1-jei a [a, b) szeletben)`; idényszakos díjszabásnál a hónap 1-jén érvényes idény díjszabásának `alapdij_ho`-ja.
- Gáz: `Szamla.korrekciok` és a tételidőszak minden hónapjára `futoertekek` (`_honapok`); `rogzit`: elszámolónál felülír, és `tarolt["korrekciok"]`; `Fiok.korrekciok`, `motor/elszamolas.korrekcio()` (hónap → legutóbbi elszámolóé → díjszabás alapértéke). Meta-pótlás v5: a tárolt gázelszámolók újraolvasva (csak ezek az értékek).
- Keret kerekítés: `Fiok.szamlazasi_hatarok` (diktálási/leolvasási határok, `modell._szamlazasi_hatarok`) ill. `Fiok.szamlazas_havi`; `_osszesitett_kedvezmenyes` ezek (és a keret `tetel_hatar`) mentén szakaszonként kerekít (`szamlankent`), a gáz (`visszamenoleges: false`) változatlan. Alapdíj: diktálásnál a hónap-1-jei az (a, b] napok közül, egyébként [a, b).
- `modell._eves_napok`: a `evkezdet` jelölésű leolvasások és a `kezdo_origo` napja mindig évkezdet (`kenyszer`), a többi elszámolási leolvasásra a ≥300 napos szűrő.

## Fiók lezárása (végelszámolás)

`hu_rezsi.fiok_lezarasa` (`datum`, `zaro_allas`, `visszavonas`): `tarolt["megszunt"] = {datum, allas}`, a záró állás `vegleolvasas: true, diktalt: true` leolvasásként (diktálásnál határ). `_fiok`: ha a lezárás napja elmúlt, `most` = a lezárás napja 0:00, az időszak `idoszak(veg − 1 nap)`–`veg`; leolvasásos módban a `_leolvasasos_lezartak` `veg`-ig zár, egyébként egy „végelszámolás” forrású lezárt bejegyzés; `nyitott_tol` = `veg`. `_varhato_elszamolas` lezárt fióknál számla nélkül is az éves bázistól számol. Panel: `megszunt`; a havi összegekből a korábbi hónapban lezárt fiók kimarad. Visszavonás: a `megszunt`, a végleolvasás és a „végelszámolás” bejegyzés törlése, `nyitott_tol` újraszámolva.

## Mérőcsere

`hu_rezsi.merocsere`: a nap aktív mérője `kiszerelve` + `zaro_allas` (H-nál `zaro_h_teli`/`zaro_h_nyari`), új mérő `beepitve` + `kezdo_allas` (`kezdo_h_teli`/`kezdo_h_nyari`); a záró állás nem lehet kisebb a régi mérő leolvasásainál, és a csere utáni napra nem lehet rajta leolvasás. `visszavonas: true`: az utolsó mérő törlése (ha nincs rajta leolvasás), az előző újra nyitott. Diktálásnál a mérő beépítése időszakhatár (`diktalasi_hatarok(..., minden_leolvasas=True)`). Panel: a Mérőállás ablak „Mérőcsere” módja.

## Tört év, az elszámolási év hossza

`CONF_KOV_EVES` (`kovetkezo_eves_leolvasas`, a varázsló számla-lépésében): `koordinator._ciklus` a számlán közölt következő leolvasás híján ebből adja a következő elszámolást (ha elmúlt, ciklusonként tovább; 12 hónap + 31 napnál távolabbit figyelmen kívül hagy). `_egyenleg`: ha ez >45 nappal eltér a bázis + ciklustól, `eves_egyenleg(ev_ig=…)` és a részszámlák száma a tört év hónapjaiból. `modell._eves_napok`: két (valódi vagy kényszerített) évkezdet között, ill. az utolsó után a mai napig, ha a különbség > 12 hónap + `EVES_TURES_NAP` (31), évfordulónként virtuális évhatár; `eves_bazis` éves leolvasás nélkül is évfordulónként lép.
- Lezárt fióknál az esedékesség a mai nap szerint számol; fix díjnál a `vegszamla` (az első várható számla, amelynek hónapja a lezárás időszaka után van, a töredék díjjal), és `nincs_tobb`, ha egy számla időszaka eléri a lezárás időszakát (mért fióknál mindig – ott a „még nem érkezett számla” jelzi a végszámlát).

## MVM gáz PDF (XML nélkül), többhavi számlázás eltolása

`szamlak.mvm_gaz_szoveg`: a `beolvas_fajl` XML nélküli PDF-ágában a DAKÖV és az MVM-áram után; a számlaérték a „Számla összesen:” sor utolsó (bruttó) száma (a „Bruttó számlaérték összesen** 27 3 475” sorban az ÁFA-kulcs összeolvad). `szamla_import.szamlazasi_eltolas(tarolt)`: a legutóbbi időszakos számla elszámolt időszakának kezdete − a kiállítás hónapja (hónapban); a `szamlazasi_ablak` ezzel számol (alapból −periódus, utólagos). A varázsló fix díjas fióknál (hulladék, `gaz/mero_nelkuli`) a számla-lépést mutatja, a mérő-mezők nélkül.

## Fióktípusok: leíró tábla (2.10.0)

A fiók `kozmu` mezője (tárolt érték, nem változik) a `fioktipusok.py` leíró táblájának kulcsa. A Python-kód és a panel
a leíró **képességei** szerint dönt, nem a típus neve szerint. A mért közművek (`villany`, `gaz`, `viz`, `tavho`) saját
számolási logikája marad – az valódi modul-különbség.

| Mező | Értékek | Mire jó |
|---|---|---|
| `kategoria` | `rezsi` / `egyeb` | a fiók alapértelmezett kategóriája (felülírja a fiók `kategoria` mezője) |
| `mert` | igen / nem | van-e mérő és fogyasztás (nem: fix díjas út – `beallitas.fix_dijas`) |
| `osszeg` | `mert` / `fix` / `valtozo` | a számla összege a mérésből, időszakonként azonos, vagy számlánként változó |
| `utem` | `beallitott` / `szamlakbol` | a számlázási ütem a beállításból, vagy napokban a számlák időközéből |
| `bizonylat` | `szamla` / `eloiras` | a panel feliratai: „Számlák / Új számla” vagy „Előírások / Új előírás” |
| `havidij` | igen / nem | van-e saját havidíj (Saját díjak gomb, díjtanulás a számlákból) |
| `elmaradt_jelzes` | igen / nem | díjváltozás- és elmaradt-számla-jelzés |
| `azonosito` | `mero` / `szerzodes` / `kartya` / `nincs` | az e-mailes megkülönböztető mező (`email_mero` vagy `azonosito`) |
| `egy_gombos` | igen / nem | az e-mailes ajánlatból egy gombnyomással kész fiók (alap díjszabással) |
| `mappa_nelkul_tanul` | igen / nem | számlamappa nélkül is tanul a rögzített tételekből |
| `tanulas_uzenet` | `szamla` / `torleszto` | a díjtanulás értesítésének szövege |
| `egyseg`, `alap_dijszabas` | | a mértékegység; az egygombos fiók díjszabása |
| `mod_felirat`, `mod_magyarazat` | | a Mátrix mód-cellája mérő nélküli típusnál |

**A panel adatában** (`hu_rezsi/adatok`, fiókonként): `tipus` – a leíró panelnek szóló része (`kategoria`, `mert`,
`osszeg`, `utem`, `bizonylat`, `havidij`, `mod_felirat`, `mod_magyarazat`), és `kategoria` – a fiók tényleges
kategóriája. A háztartásnál `osszesen.egyeb` (`null`, ha nincs egyéb fiók). Az e-mailes ajánlatoknál `egy_gombos`.

`beallitas.tipus(data)` adja a fiók leíróját; hiányzó vagy ismeretlen `kozmu` esetén semleges leírót (mért, beállított
ütemű). `beallitas.kategoria(data)` a fiók `kategoria` mezője, hiányában a leíró alapértéke.

### Új fióktípus felvétele

1. **Leíró:** egy sor a `fioktipusok.py` `_TABLA`-jában (a `sorrend` a varázsló listájának helye). Ebből jön a
   `const.EGYSEG`, `FIX_DIJAS`, `VALTOZO_OSSZEGU`, a varázsló közmű-listája és az alap díjszabás.
2. **Díjszabás:** mérő nélküli típusnál egy `dijszabasok/<típus>/<név>.yaml` (havidíj, `db` egység) – a leíró
   `alap_dijszabas`-a erre mutat; a szolgáltatók a `dijszabasok/szolgaltatok.yaml`-ban (az `egyedi` szolgáltató
   `kozmu` listájába is).
3. **Felirat-táblák** (minden típusra kell sor, a teszt ellenőrzi):
   - Python: `motor/tipusok.Kozmu`, `hang.KOZMU_SZAVAK`, `hang.KOZMU_NEV`, `ai_tajekoztato.KOZMU_NEV`,
     `sablon.KOZMU_SZAVAK`, `ai_beolvaso.KOZMUVEK`;
   - fordítások: `translations/hu.json` és `en.json` – `selector.kozmu.options`;
   - panel: `rezsi-panel-fo.js` `IKON`, `KOZMU` (és az e-mailes ajánlat `KOZMU_T`), indítókártya
     `rezsikoveto-kartya.js` `IKON`; a Ház és rezsi kártya (Energia-ütemező) `KOZMU`.
4. **Beolvasó** (ha van saját számlaformátum): a felismerő az `email_szamlak.FORRASOK`-ba és a
   `szamla_import.FORRAS_KOZMU`-ba (forrás → típus).
5. **Teszt:** a `tests/test_fioktipusok.py` halmazai (a 9 elemű listák), és egy saját teszt a típus viselkedésére.

Logikai elágazás a típus nevére (`if kozmu == "..."`) mérő nélküli típusnál nem kell: ha új viselkedés kell, az egy
új képesség a leíróban.

## Fejlesztés: panel-próbapad

A panel HA nélkül, anonimizált mintaadattal futtatható: `python3 dev/proba/szerver.py` → `http://<gép>:8765/dev/proba/` (mobil/tablet/asztali nézet, világos/sötét téma, rögzíthető „mai nap”, a szolgáltatáshívások naplója, élő újratöltés a JS mentésekor). Mintaadat: `dev/proba/gyujt.py` (élő websocket-válaszok) → `dev/proba/anonimizal.py`. Részletek: `dev/proba/README.md`.

A háttér (Python) próbájához külön próba-HA: `dev/ha/ha.sh start` → `http://localhost:8124` (az élő Rezsikövető-beállításokból, mintaszenzorokkal és az élő statisztikával; `keszit.py` → `utana.py`). Python-módosítás után `ha.sh restart`, az élő HA érintetlen marad. Részletek: `dev/ha/README.md`.
