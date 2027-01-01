# Változások

## Rezsikövető 2.17.3 – 2027-01-01

- **D árszabás, akadozó árforrás:** ha a HUPX-ár vagy az MNB-árfolyam lekérése nem sikerül, 5, 15, majd 45 perc múlva
  újrapróbálja (eddig 3 órát várt).
- Az ár **valóban 3 óránként** frissül: sikeres lekérés után a következő ellenőrzés eddig pár másodperc híján kimaradt,
  így a másnapi ár akár 6 órát is késhetett.
- A naplóban a **valódi ok** áll (melyik forrás, és mi történt: nem válaszolt időben, átmenetileg nem érhető el, túl sok
  kérés), nem „expected a JSON value”.
- **Figyelmeztetés** csak akkor kerül a naplóba, ha már egy napja nem sikerült friss árat lekérni, és csak egyszer; ha
  újra működik, azt is jelzi. Az egyszeri hiba infó szintű.

## Rezsikövető 2.17.2 – 2027-01-01

- **Megmaradó túlfizetés:** ha a folyószámla túlfizetése több, mint a már lezárt, még nem érkezett számla díja, a maradék
  a következő havi várható összegből is lejön (számlakimutatás, `hu_rezsi.osszesites`). Eddig a következő hónapban a
  teljes díj állt. Közös (MVM) folyószámlánál a maradék nem megy tovább, nehogy két fiók is levonja.

## Rezsikövető 2.17.1 – 2026-12-31

- **Várható (még nem érkezett) számla hónapja:** az ütemezés szerinti érkezés hónapja (a 2.17.0-ban a várható határidőé
  volt, ezért a hónap közepén érkező számlák a következő hónapra csúsztak). Ha a fióknak abban a hónapban már van
  számlája (pl. az előző havi, e hónapban fizetendő), a várható határidő hónapjába kerül, hogy ne legyen dupla. A
  megérkezett, kifizetetlen számla továbbra is a határidő hónapjában áll.
- **A folyószámla túlfizetése** a havi várható összegből is lejön (számlakimutatás, `hu_rezsi.osszesites`, Ház és rezsi
  kártya); a cella részleteiben a teljes díj és a levonás is látszik.
- Devizás előfizetésnél a következő havi várható összeg is a mai árfolyammal számol, így egyezik a tételek összegével.

## Rezsikövető 2.17.0 – 2026-12-31

- **Havi összegek a tényleges kifizetés szerint, pontosabban** (Ebben a hónapban fizetendő, számlakimutatás,
  `hu_rezsi.osszesites`):
  - a kifizetett számla a kifizetés hónapjában áll (eddig is);
  - a még kifizetetlen számla a **fizetési határidő hónapjában** – a decemberben érkezett, januári határidejű számla
    januári (eddig a mostani hónapban állt). Ami e hónapban jár le, dőlt narancs betűvel látszik; a lejárt számla a
    mostani hónapban marad, amíg ki nem fizetik;
  - a **mínuszos számla összege nem számít bele** (eddig a számlakimutatás levonta). Kivétel a lezárt (megszüntetett)
    fiók végszámlája: az valódi visszatérítés, mínuszként szerepel;
  - az utóbb sztornózott, de korábban ténylegesen kifizetett számla a kifizetés hónapjában szerepel.
- A **még meg nem érkezett (várható) számla** is a várható fizetési határidő hónapjában áll (eddig a várható kelte
  hónapjában). A határidőt a fiók korábbi számlái adják; adat híján a kelte hónapja marad. A várható mínuszos
  elszámoló sem számít a havi összegbe.
- A számlakimutatásban a következő hónapra eső, már megérkezett számlák is látszanak; ugyanígy a CSV-ben és a PDF-ben.
- **Előfizetések és biztosítások:** a tételek az ütemezés szerinti dátum sorrendjében állnak (eddig név szerint): elöl az
  e havi esedékességek, utánuk a többi a következő esedékessége szerint – a panelen, a szenzorokban és a Ház és rezsi
  kártyán is.
- **Hónaplapozás az előfizetéseknél:** a `hu_rezsi.osszesites` a kért hónap tételeit adja (melyik esedékes, mennyi,
  fizetve-e), így a Ház és rezsi kártyán lapozáskor ezek is a kiválasztott hónapra szólnak (eddig a mostanin maradtak).
- **Az előfizetések várható összege** a következő hónapban minden tételt tartalmaz (eddig csak a legkorábbit).
- A folyószámla és az egyenleg számítása nem változott (a mínuszos számla ott továbbra is jóváírás).

## Rezsikövető 2.16.2 – 2026-12-31

- **A Mátrix telefonról is fekvő A4-ben:** a telefonon a nyomtatási lap álló tájolással jött ki. Mostantól telefonon és
  tableten a Mátrix nyomtató ikonja (Elszámolás és Számlanaptár) kész, fekvő A4-es PDF-et tölt le, a színes
  cellákkal, a teendőkkel és a jelmagyarázattal – a letöltött fájlt megnyitva nyomtatható. Ha a táblázat nem fér ki egy
  oldalra, sorhatáron törik, és a fejléce minden oldalon megismétlődik. Ha a PDF nem készíthető el, a korábbi
  nyomtatási lap nyílik meg. Asztali böngészőben minden a régi.

## Rezsikövető 2.16.1 – 2026-12-31

- **Nyomtatás a HA mobilappból:** az app beépített böngészője nem nyomtat, így a nyomtató ikonok (Mátrix, éves
  kimutatás, reklamáció, kimutatások) a telefonon hatástalanok voltak. Mostantól az appban a nyomtatási lap a
  telefon böngészőjében nyílik meg (rövid ideig, 10 percig érvényes, aláírt címen – csak a nyomtató felhasználó
  nyithatja meg), és ott a nyomtatási ablak magától feljön: nyomtatható vagy menthető PDF-be. Ha a böngésző nem
  nyílik meg magától, egy „Megnyitás” link jelenik meg. Asztali böngészőben minden a régi.

## Rezsikövető 2.16.0 – 2026-12-31

- **A Mátrixban a tételes fiókok is látszanak:** az előfizetések, biztosítások (tételes) fiókja eddig kimaradt az
  elszámolási mátrixból és a számlanaptárból. Most saját sort kap: tételek száma és gyakorisága, havi átlag és éves
  összeg, a következő esedékes tétel(ek) neve és összege, nyitott / lejárt tételek (lejárt: „figyelj rá”). A
  számlanaptárban havonta egy összesítő („Sz×11”, koppintásra a hónap összege), a következő hónapokban a tételek
  gyakorisága szerinti várható összeg.
- **Nyomtatható mátrix:** nyomtató ikon a nézetváltó mellett – az éppen látott nézet (Elszámolás vagy Számlanaptár)
  A4 fekvő lapon, színes cellákkal, a teendők listájával és a jelmagyarázattal; a böngésző nyomtatási ablakából PDF
  is menthető.

## Rezsikövető 2.15.2 – 2026-12-31

- **Nem vész el az első e-mailes számla, ha a fiók még nincs a postafiókhoz kötve:** az óránkénti átnézés eddig a
  felismert, de egyik bekötött fiókhoz sem illő számlát „nem számlának” vette, és a levelet véglegesen „látottnak”
  jelölte – így pl. a Díjnet megszűnése után e-mailre váltó szolgáltató (MVM gáz, 2026. december) első számlája
  nyom nélkül kimaradt, amíg valaki kézzel el nem indította a felderítést. Mostantól az átnézés a háztartás még
  egyik postafiókhoz sem kötött fiókjai közt is keres: ha egy fiókhoz egyértelműen illik (mérő, ill. közmű és
  szolgáltató szerint), a fiókot beköti a postafiókhoz (mint a felderítés: üzenet a panelen és értesítés), a levél nem
  kerül a „látott” levelek közé, és a felzárkózó átnézés begyűjti a számlát. Ha több fiókhoz is illik, a levél a „nem
  besorolható” listára kerül (újrapróbálva). A felderítésben „Nem kell / Egyik sem” válaszú csoportot nem köti be.

## Rezsikövető 2.15.1 – 2026-12-31

- **Nincs hamis „várható ráfizetés” óra szerinti fióknál:** a panel „várható ráfizetés az elszámoláskor” figyelmeztetése
  eddig minden mért fióknál megjelent, ha a „ha ma lenne az elszámolás” összeg 10 000 Ft-nál nagyobb hiányt mutatott.
  Óra szerint (diktálás, távleolvasás) számlázott fióknál azonban nincs elszámolás – minden számla a mért fogyasztást
  rendezi –, így ott ez az összeg csak az utolsó számla óta eltelt fogyasztás díja, vagyis a következő számla. Mostantól
  a figyelmeztetés – mint a fiók részletei közt a „ha ma lenne az elszámolás” sor – csak átalányos (részszámlás) vagy
  lezárt fióknál jelenik meg. Ugyanígy a gépi tájékoztató sem kapja meg óra szerinti fióknál.

## Rezsikövető 2.15.0 – 2026-12-30

- **Hónapválasztás az összesítésben:** a `hu_rezsi.osszesites` szolgáltatás új, nem kötelező `honap` mezőt kapott
  (ÉÉÉÉ-HH). Megadva a fiókok havi számlái (`targyho`) erre a hónapra szólnak: múlt hónapnál az akkor kifizetett
  számlák, a következő hónapnál a már kiállított (pl. előre elkészült tételdíj) és a várható, még nem érkezett számlák.
  Legfeljebb a következő hónap kérhető. A háztartásonként új `honapok` mező (`tol`, `ig`) megmondja, melyik hónaptól
  melyikig van mit mutatni. Ezt használja a Ház és rezsi kártya hónaplapozása.
- **A havi számlák pénztárkönyv szerint az összesítésben is:** a fiókok `targyho` része eddig a kiállítás hónapja
  szerint gyűjtötte a számlákat; mostantól – mint a 2.14.0 óta a panel és a szenzorok – a kifizetés hónapja szerint
  (a kifizetetlen a mostani hónapé). Így a kártya havi összege egyezik a „Rezsi ebben a hónapban” szenzorral.

## Rezsikövető 2.14.1 – 2026-12-30

- **Biztosítói díjértesítő – a már meglévő levelek:** a tételekkel bíró „Előfizetések és biztosítások” fiók a
  postafiók kötött fiókjai közé kerül, így a frissítés utáni első felzárkózó átnézés (az utolsó 180 nap) egyszer a
  korábban már átnézett, akkor még fel nem ismert díjértesítőket is beolvassa. A panel e-mail blokkjában a fiók a
  bekötött fiókok között látszik.

## Rezsikövető 2.14.0 – 2026-12-30

- **Havi összeg pénztárkönyv szerint:** egy számla abba a hónapba tartozik, amikor kifizetted – nem a kiállítás és
  nem a határidő hónapjába. A 30-án kifizetett, 2-i határidejű számla az adott hónap kiadása; a határidő csak azt
  mutatja, nem késik-e a fizetés.
  - Az összesítő fő száma „Ebben a hónapban fizetendő” lett: az e hónapban kifizetett + a még kifizetetlen + a még
    nem érkezett (becsült) számlák. Alatta a bontás (kifizetve / kifizetetlen / még nem érkezett), és fiókonként, melyik
    számlát mikor fizetted, mi kifizetetlen.
  - A **Számlák kimutatása** a kifizetés hónapja szerint csoportosít; a kifizetetlen számla a mostani hónapban áll, a
    régi, fizetési adat nélküli a határidő hónapjában. A CSV és a nyomtatás ugyanígy.
  - A háztartás szenzora „Rezsi ebben a hónapban” / „Egyéb kiadások ebben a hónapban” néven, ugyanígy számol (az
    entitásazonosító nem változott).
- **Biztosítói díjértesítő e-mailből:** a PDF nélküli, a levél szövegében küldött biztosítási díjat (kötvényszám,
  számla sorszáma, fizetési határidő, fizetendő összeg) a Rezsikövető kiolvassa, és az „Előfizetések és
  biztosítások” fiók megfelelő tételének esedékességére viszi – összeggel, határidővel, a valódi sorszámmal. Nem külön
  számla, így nem számolódik kétszer. A tételt a kötvényszám vagy a biztosító neve választja ki; ha nem egyértelmű,
  külön számlaként rögzíti. Ehhez nem kell külön bekötés: a háztartás postafiókjaiban a biztosítók leveleit is nézi.

- **Melléklet nélküli számlaértesítő – bankszámlaszám:** ha a levélben az átutalási adatoknál „Számlaszám:” címkével
  a kedvezményezett bankszámlája áll (pl. biztosítói értesítő), az olvasó eddig ennek első tagját vette a számla
  sorszámának. Most a „Számla sorszáma” az elsődleges, és bankszámlaszám nem lehet sorszám.

## Rezsikövető 2.13.2 – 2026-12-26

- **DMRV becsült elszámoló számla:** ha nem diktálsz, a DMRV nem részszámlát, hanem becsült állással elszámoló
  számlát küld („Leolvasás módja: Becs – Becsült”). A mennyiség eddig mért fogyasztásnak látszott, és a számla–mérés
  összevetés is beszámolta; most átalányként (becsültként) jelölve jelenik meg, és az összevetés kihagyja. A becsült
  mérőállást továbbra sem veszi át valódi állásnak.
- **DMRV levont részszámlák:** az elszámoló számlán felsorolt részszámlák („… számú számla : X Ft”) beolvasódnak, így
  a számla teljes díja akkor is pontos, ha a részszámla nincs a Rezsikövetőben.

## Rezsikövető 2.13.1 – 2026-12-26

- **Részszámla-űrlap:** a fogyasztói részszámla felvételekor a fióklista már nem kínálja az előfizetéses (tételes)
  fiókot, mert annak nincs mérése, így almérős részszámlája sem lehet. Ha egy otthonban nincs mért fiók, az űrlap ezt
  megírja. Egy korábban mégis ilyen fiókhoz kötött részszámla módosításkor megtartja a saját fiókját.

## Rezsikövető 2.13.0 – 2026-12-26

- **Devizás előfizetés és biztosítás:** a tételnél választható a pénznem (EUR, USD, GBP, CHF, CZK, PLN és további
  gyakori pénznemek; alapból forint). Devizában az összeg két tizedesig adható meg.
  - A forintot a Rezsikövető az **MNB hivatalos napi középárfolyamából** számolja (ingyenes, kulcs nélkül; csak akkor
    kér le, ha van devizás tétel, és csak a használt pénznemeket). A letöltött árfolyamok megmaradnak, így
    újraindításkor és az MNB elérhetetlenségekor is van mivel számolni.
  - A még el nem esett díj a legutóbbi árfolyammal becsült; az elesett az **esedékesség napján érvényes**
    árfolyamon áll meg (hétvégén, ünnepen a megelőző munkanapé).
  - A **valódi terhelt forint** (a bankszámlakivonat szerint) a panelen a fiók Díjak listájában megadható – az
    felülírja az árfolyamból számoltat; üresre törölve vissza az árfolyamhoz.
  - A panelen a tétel sorában az összeg devizában, alatta a forint (≈); a szenzorok és az összesítés forintban
    számolnak, a tétellistában a deviza és az árfolyam is ott van.
- **Széles monitoron szélesebb panel:** 1600 px-nél szélesebb ablakban a panel magától kihasználja a szélességet
  (legfeljebb 2400 px, eddig 1200 px), a fiók kártyája négy oszlopba rendeződik.

## Rezsikövető 2.12.0 – 2026-12-26

- **Előfizetések a panelen:** a tételes (Előfizetések és biztosítások) fiók kártyája tétel-táblázat: tételenként név,
  szolgáltató, összeg (gyakoriság, havi átlag), esedékesség és fizetési mód, valamint az e havi állapot (fizetve –
  kártyánál, beszedésnél „automatikus” –, fizetendő, lejárt, vagy „ebben a hónapban nincs”) és a következő
  esedékesség. Fölötte a havi díj (évente, tételszám) és az e havi összeg (fizetve, fizetendő, lejárt).
- **Tétel a panelről:** „Új tétel”, ✎ (módosítás) és 🗑 (törlés) – ugyanazokkal a mezőkkel és ellenőrzéssel, mint a
  Beállításokban; a mentés után a kártya azonnal frissül. Az átutalásos tétel e havi díja a sorban lévő pipával
  jelölhető fizetettnek. A „Díjak” gomb a tételekből készült díjak listáját nyitja (fizetve-pipa, dátum).
- A tételes fiók kimarad a Mátrixból, a Fogyasztás, Egyenleg és Mérők témából, a menüjéből a folyószámla és a
  lezárás; az Áttekintés esedékes-listáján a tételek neve áll, a csempén „Következő díj”. Keskeny kijelzőn a
  táblázat tételenként két oszlopba rendeződik.

## Rezsikövető 2.11.1 – 2026-12-26

- **Az összesítésben az előfizetések tételei:** a `hu_rezsi.osszesites` szolgáltatás válaszában az előfizetéses
  (tételes) fióknál új `tetelek` lista van – tételenként név, szolgáltató, összeg, gyakoriság, esedékesség (e havi,
  következő), fizetési mód, havi és éves díj, fizetve / lejárt –, mellette a fiók `havi_dij_ft` és `eves_dij_ft`
  összege. A `targyho.szamlak` tételből készült elemein a tétel neve (`nev`) és kulcsa (`tetel`) is ott van, így egy
  kártya tételenként írhatja ki az e havi díjakat.

## Rezsikövető 2.11.0 – 2026-12-26

- **Új fióktípus: Előfizetések és biztosítások** (tételes fiók). A fix díjú előfizetéseket és biztosításokat (streaming,
  mobil, lakás- és gépjármű-biztosítás…) egy fiókban gyűjti; mérő, díjszabás és beolvasott számla nem kell. Alapból
  egyéb kiadás (nem rezsi), a fiók beállításában átkapcsolható.
- **Tételek:** a Beállítások → Rezsikövető → „Tétel hozzáadása” gombbal: név, szolgáltató, összeg, gyakoriság (havi,
  negyedéves, féléves, éves), az esedékesség napja (nem havinál a hónapja is) és a fizetési mód. A 31-ére eső tétel
  rövidebb hónapban a hónap utolsó napján esedékes. Az első esedékesség a felvétel hónapjától számít.
- **Fizetve:** a bankkártyás és a csoportos beszedéses tétel az esedékesség napján magától fizetett (határidő-értesítés
  sem megy róla); az átutalásos a panelen jelölhető fizetettnek, addig fizetendő, a határidő után lejárt.
- **Összegváltozás:** a tétel módosítása csak a még el nem esett díjat érinti; a már elesett és a kézzel fizetett díj
  marad. A tétel törlésekor az előzménye megmarad, a fiók törlésekor a tételei is törlődnek.
- **Szenzorok** a fiókhoz: havi díj (a tételek havi átlaga, attribútumban a tétellista), éves díj, e havi esedékes
  tételek (fizetve, fizetendő, lejárt), következő esedékesség, utolsó és 12 havi díjak, szolgáltatók. A tétel az
  egyéb kiadások e havi összegében az esedékesség hónapjában szerepel.
- A tétel felvétele vagy módosítása nem tölti újra az otthont, csak újraszámol.

## Rezsikövető 2.10.3 – 2026-12-25

- **Az összesítésben a tárgyhónap számlája:** a `hu_rezsi.osszesites` szolgáltatás válaszában fiókonként új `targyho` blokk van: az e hónapban kiállított számlák (kelte, összeg, határidő, fizetve-e és mikor), valamint az e hónapban esedékes, de még nem érkezett összeg (ugyanaz, mint a panelen a „még nem érkezett” sor). Ha a fiók több hónapot számláz egyszerre, és a számla nem ebben a hónapban esedékes, mindkettő üres. Stornó és stornózott számla nem számít. A Ház és rezsi kártya (Energia-ütemező 1.5.5) ebből mutatja a fiókonkénti listát. Más változás nincs.

## Rezsikövető 2.10.2 – 2026-12-25

- **Javítás – forgalmas postafiók** (#9): nem Gmail postafióknál (Outlook / Hotmail, más IMAP) a tartalom szerinti
  besorolás átnézésenként mappánként csak a legújabb 200 levelet nézte meg. Sok hírlevél mellett így egy pár napos
  szolgáltatói számla (pl. egy kéthetes DKV-számla) kimaradt, a fiók felvételekor lefutó féléves átnézésnél is. Mostantól
  az ismert szolgáltatói feladók (DKV, MVM, Telekom, Euroleasing stb.) leveleit külön keresés hozza, a 200-as korlát
  nélkül (mappánként legfeljebb 1000); a többi levélből (pl. továbbított számla) továbbra is a legújabb 200 kerül sorra.
  Ugyanígy az e-mailes felderítésnél. A kimaradt számla a frissítés utáni első átnézéskor magától bejön.

## Rezsikövető 2.10.1 – 2026-12-25

- **Saját azonosító mező:** hitel/lízing és üzemanyagkártya fióknál az e-mailes beállítás Haladó részében a „Mérő
  gyári száma” helyett „Szerződésszám, kártya- vagy ügyfélszám” mező van. Ha ugyanattól a cégtől több fiók levelei
  jönnek (pl. két autó két lízingfiókja), ez dönti el, melyik fiókhoz tartozik a levél. A mérős fiókoknál a mező
  neve ismét „Mérő gyári száma”.
- **Régi beállítás:** a 2.9.1–2.10.0-ban a „Mérő gyári száma vagy szerződésszám” mezőbe írt szerződésszám átírás
  nélkül működik tovább; a fiók szerkesztésekor előtöltve átkerül az új mezőbe.
- A hitel-értesítő szerződésszáma a rögzített tételen külön mezőben tárolódik; a fiók ebből tanulja a szerződéseit
  (a régebbi tételeknél továbbra is a sorszámból). A diagnosztika ezt a mezőt is kitakarja.
- **Dokumentáció:** a kézikönyvben új fejezet „Rezsi és egyéb kiadások” (6.10: mi hova számít, hogyan kapcsolható át);
  az integrációs leírásban a fióktípus-leíró, a panel-adat `tipus` mezője és „Új fióktípus felvétele”.

## Rezsikövető 2.10.0 – 2026-12-25

- **Rezsi és egyéb kiadás külön:** a hitel, a lízing és az üzemanyagkártya alapból **nem rezsi**. Az internet, a TV és
  a telefon rezsi marad.
  - A háztartás rezsiösszegei (eddig, várható, esedékes – a szenzorok, a panel és az `osszesites` szolgáltatás) csak a
    rezsi fiókokat tartalmazzák.
  - Az egyéb kiadás külön összegben jelenik meg: három új szenzor („Egyéb kiadások eddig / várható / esedékes ebben a
    hónapban”), a panel áttekintőjében külön sor, a Témák táblázataiban rezsi- és egyéb-részösszeg, az egyéb fiók
    kártyáján „nem rezsi” címke.
  - A **Fizetendő** továbbra is minden fiókot tartalmaz (a befizetendő számla kategóriától függetlenül befizetendő); a
    szenzor `kategoriak` attribútuma rezsi/egyéb bontásban mutatja.
- **Fiókonként átkapcsolható:** a fiók beállításában (Elszámolás lépés) új mező: „Beleszámít a rezsibe”. Így például egy
  lakáshitel a rezsihez számolható, vagy egy fiók kivehető belőle.
- **Egyszeri értesítés** a frissítés után, ha a háztartásban van olyan fiók, amely mostantól külön összegben látszik.
- **Hangvezérlés, AI-tájékoztató:** a „mennyi a rezsi?” válasz összege csak a rezsi; az egyéb kiadás külön mondatban.
- **`hu_rezsi.osszesites`:** új mezők a háztartásnál `egyeb_eddig_ft`, `egyeb_varhato_ft`, `egyeb_esedekes_ft` (`null`,
  ha nincs egyéb fiók), a fióknál `kategoria` (`rezsi` | `egyeb`).
- **Ház és rezsi kártya:** az Energia-ütemező 1.5.2-es kártyája (1.16.0) a 2.10.0-t felismeri, és nem vonja le kétszer
  a hitelt. Régebbi kártyával a rezsiösszegből a hitel kétszer jön le: a kártyát előbb frissítsd.
- **Belső:** a fióktípusok viselkedése egy leíró táblából jön (`fioktipusok.py`); a Python-kód és a panel a típus
  képességei szerint dönt, nem a típus neve szerint. A tesztek a CI-ban is futnak.

## Rezsikövető 2.9.2 – 2026-12-25

- **Javítás – üzemanyagkártya egy számlával** (#9): amíg csak egy számla van a fiókban, a számlázási ütem még nem
  ismert (a számlák időközéből a második számla után derül ki). Eddig ilyenkor a régi havi tartalék miatt „havonta”
  látszott; mostantól „még nem ismert”, a panelen „az ütem a második számla után derül ki”, a várható számla
  becslésként jelölve.

## Rezsikövető 2.9.1 – 2026-12-25

- **Javítás – üzemanyagkártya** (#9): a kéthetente érkező számlákhoz (DKV) a fiók havi ütemmel számolt. A számlák
  mind bekerültek, de a kártya csak a hónap utolsó számláját mutatta kiállítottként, a következőt egy hónappal
  későbbre és 0 Ft-tal várta. Mostantól az üzemanyag fiók ütemét a számlák tényleges időköze adja napokban
  (hetente, kéthetente, …; a beállításokban nincs számlázási gyakoriság), a várható összeg az utolsó (legfeljebb)
  három számla átlaga, becslésként jelölve; tankolás nélküli hetek után sem jelez késést.
- **Javítás – két hitel/lízing fiók ugyanattól a lízingcégtől** (#9): a törlesztő-értesítők mostantól a
  szerződésszám szerint kerülnek a fiókokba. A fiók e-mailes beállításában (Haladó) a „Mérő gyári száma vagy
  szerződésszám” mezőbe írt szám dönt; ennek híján a fiókba már rögzített értesítők szerződésszáma. Korábban mindkét
  szerződés értesítője ugyanabba a fiókba került.
- **Panel – fiókhoz nem rendelt levelek:** a „N levelet nem tudtam fiókhoz rendelni” felirat lenyitható: dátum, a
  levél tárgya, az ok és a szóba jöhető fiókok (eddig csak egérrel fölé állva, súgóbuborékban látszott).

## Rezsikövető 2.9.0 – 2026-12-25

- **Új fióktípus: Üzemanyagkártya (havi gyűjtőszámla)** (#9). Mérő és havidíj nélküli fiók, változó összegű számlákkal:
  nincs „díjváltozás” és „elmaradt számla” jelzés, a várható következő számla az utolsó három átlaga. Szolgáltató: DKV
  Mobility, Egyéb üzemanyagkártya, vagy Egyedi. A kártyán az utolsó 12 hónap literje és az átlagos literár, a
  Részletek alatt a legutóbbi számla tankolásai.
- **Új: Factur-X / ZUGFeRD e-számla olvasása.** Az EU-s szabványos e-számla (EN 16931) a PDF-be ágyazva vagy önálló
  XML-ként: sorszám, kelte, határidő, fizetendő, nettó, időszak, és a literes tételekből a tankolások. A vevő adatai
  nem kerülnek tárolásra. A DKV-számla tartalom szerint is besorolódik (fiókajánlat egy gombnyomással); más kiállító
  Factur-X számláját a fiók kézi szűrője viszi a helyére. A korábban fel nem ismert PDF-eket a mappákban újraolvassa.
- **Új: zip-melléklet.** A zipben érkező számlát (pl. DKV: e-számla + tankolási kimutatás) a levélolvasó kibontja; ha
  van benne szabványos e-számla, csak azt menti. Korlátok: legfeljebb 10 fájl, 10 MB; mappában lévő, rejtett,
  titkosított, gyanúsan tömörített fájlt és zipben zipet nem bont ki.

## Rezsikövető 2.8.2 – 2026-12-25

- **Új: Outlook / Hotmail postafiók OAuth2-vel** (közösségi hozzájárulás). A Microsoft magánfiókjai (outlook.com,
  hotmail.com, live.com, msn.com, outlook.hu, hotmail.hu) jelszóval nem engednek be levelezőprogramot; mostantól
  Microsoft-bejelentkezéssel olvashatók. Beállítások → Eszközök és szolgáltatások → Rezsikövető → **E-mail fiók
  hozzáadása**: az Outlook-cím után a jelszót üresen kell hagyni, a következő lépésben egy saját Microsoft Entra
  alkalmazás azonosítója (Client ID; személyes fiókok, nyilvános ügyfélfolyamat, delegált `IMAP.AccessAsUser.All`),
  majd a microsoft.com/devicelogin oldalon a megjelenő kód és a jóváhagyás. Kliens titkos kulcs és jelszó nem kell.
- A hozzáférési token minden lekérdezés előtt frissül; a frissítő token csak a Home Assistant bejegyzésében van: a
  Rezsikövető-mentésbe nem kerül (visszaállítás után újra be kell jelentkezni), a diagnosztikában ki van takarva,
  naplóba nem íródik, és csak az `outlook.office365.com:993` szerverre megy.
- Céges / iskolai Microsoft 365 (saját domain) fiókot ez a változat nem kezel; ott továbbra is a továbbítás a megoldás.

## Rezsikövető 2.8.1 – 2026-12-22

- **Javítás** (#9): ha egy fix díjas fiókban (hitel, lízing, közös költség, hulladék, internet) két számla vagy
  előírás ugyanazon a napon kelt – például két kézi előírás egy hitelfiókban két autó törlesztőjével –, a fiók kártyáján
  „TypeError: '<' not supported between instances of 'dict' and 'dict'” hiba jelent meg. A számlák mostantól kelte,
  azon belül sorszám szerint rendeződnek.

## Rezsikövető 2.8.0 – 2026-12-21

- **Új fióktípus: Hitel, lízing (havi törlesztő)** (#9). Lakáshitel, autóhitel, lízing, személyi kölcsön: mérő és
  fogyasztás nélküli, fix havi összegű fiók, mint az internet/TV/telefon vagy a közös költség. Szolgáltató: Euroleasing,
  Egyéb bank, hitelező, vagy Egyedi. A havi törlesztőt a fiók kártyáján a „Saját díjak” alatt lehet megadni; ha nincs
  megadva, két azonos összegű értesítő után magától átveszi (értesítéssel). Ha később eltér (kamatforduló,
  előtörlesztés), a meglévő „Ez az új havidíj / Egyszeri eltérés” gombokkal dönthetsz. A tételek a fiókban
  előírásként jelennek meg, a folyószámlán követelésként, a befizetés ugyanúgy rögzíthető, mint egy számláé.
- **Új: törlesztő-értesítő e-mailből.** A hitelezők melléklet nélküli értesítőjéből (pl. Euroleasing: „… számú
  szerződés időszakos lízingdíja … előírásra került. Esedékesség: … Fizetendő: … Ft”) a fizetendő összeg és az
  esedékesség (határidő) kerül a fiókba; a tétel azonosítója a szerződésszám és az esedékesség, a kelte a levél napja.
  A bankszámlaszámot és a befizetői azonosítót nem olvassa ki. Az Euroleasing feladója (`euroleasing.hu`) ismert: az
  e-mailes felderítés fiókot ajánl, amely egy gombnyomással elkészül. Más banknál „Egyéb bank, hitelező” fiók a
  feladó-szűrővel (cím vagy domain); a szokásos banki megfogalmazások („Esedékes törlesztőrészlet”, „Terhelés napja”,
  „Hitelszám”…) is felismerhetők.
- Hangvezérlés és AI-tájékoztató: a „hitel”, „lízing”, „törlesztő” szavakra a hitel/lízing fiók.

## Rezsikövető 2.7.0 – 2026-12-17

- **Új: fogyasztói részszámla.** Egy fiók mögötti almérő (fűtés, autótöltő, hőszivattyú, bojler) része a számlából:
  Beállítások → Rezsikövető → az otthon → **Részszámla hozzáadása** – név, a fiók, és egy folyamatosan növekvő
  számláló-szenzor a fiók mértékegységében (gázfióknál m³, pl. a HC Thermostat 0.115 „Fűtés fogyasztása”; villanynál
  kWh). Szenzorok: Fogyasztás, Költség (a fiók eddigi átlagárán, alapdíjjal) és Részarány a folyó számlázási időszakra;
  a folyó hónap, az átlagár és a következő egység ára attribútumban. Az `osszesites` válaszában a fiók alatt
  (`reszszamlak`). A számláló visszaesése (csere, nullázás) nem fogyasztás. Mentésből visszaállításkor a részszámla a
  visszaállított fiókra mutat.
- **Új: napelemes önfogyasztás, önellátás és többlet** (napelemes villanyfióknál, az új *Napelem-termelés szenzora*
  mezővel): Önfogyasztás (termelés − betáplálás, kWh), Önellátás (önfogyasztás ÷ (önfogyasztás + vételezés), %) az
  elszámolás időszakára, az önfogyasztás értéke Ft-ban; Napelem-többlet (a betáplálás átlaga az elmúlt órában, kW),
  attribútumban az átvételi és a vételi ár és a különbségük – ennyit ér egy kWh többlet, ha a házban használod fel.
  Szaldónál, amíg a vételezés több, a betáplált kWh értéke a vételi ár.
- **Új: Tarifa-ajánló (12 hónap)** A1 és A2 villanyfióknál (napelem nélkül, fogyasztás-szenzorral): az elmúlt 12 hónap
  órás fogyasztását A1-en és A2-n is kiszámolja (alapdíjjal, kerettel), az A1-nél meglévő D-összevetésből a D-t is;
  értéke a megtakarítás a legolcsóbb díjszabással, attribútumban a díjszabásonkénti összeg és az órás adat
  lefedettsége (80 % alatt nem ajánl). Naponta egyszer számol. A H, B és GEO külön mérőkörre szól, ezért nincs benne.

## Rezsikövető 2.6.0 – 2026-12-17

- **Új: Árgörbe szenzor minden villanyfióknál.** Értéke a mostani negyedóra bruttó ára (Ft/kWh, rendszerhasználati
  díjjal, ÁFÁ-val); attribútumban a görbe negyedóránként holnap éjfélig (`pontok`: időpont, ár, forrás), valamint a
  következő 24 óra legkisebb, legnagyobb és átlagos ára. Minden tarifára ugyanaz az alak: egyzónásnál (A1, B, H, GEO)
  a kedvezményes ár a várható keretátlépésig, utána a keret feletti; A2-nél a csúcs- és völgyár a völgyórák szerint;
  D-nél a keret felett a negyedórás rugalmas ár (MVM-lista vagy HUPX-ból számolt). A `pontok` nem kerül a recorderbe.
- **Új: Legolcsóbb 1, 2 és 4 órás ablak szenzorok** (A2 és D tarifánál): a következő 24 óra legolcsóbb összefüggő
  ablakának kezdete; attribútumban a vége, az átlagár, az azonnali indítás átlagára és a megtakarítás Ft/kWh-ban.
- **Új szolgáltatás: `hu_rezsi.legolcsobb_ablak`.** Villanyfiókra, tetszőleges hosszra (negyedórától 48 óráig) és
  határidőre; összefüggő vagy darabolható futás (pl. autótöltés); `kwh` megadásakor a költség és a megtakarítás
  forintban. Csak olvas.
- **Új: „Most olcsó” bináris szenzor** (A2 és D tarifánál): bekapcsolt, ha a mostani negyedóra ára a következő
  24 óra legolcsóbb negyedébe esik; attribútumban a küszöb, a mostani ár és a következő váltás ideje. Automatizálásnak
  (mosógép, bojler, töltő indítása). Lapos árnál mindig kikapcsolt.
- Az `osszesites` válaszában villanyfióknál a mostani negyedóra ára és a következő 24 óra ártartománya is.

## Rezsikövető 2.5.0 – 2026-12-17

- **Új: az Aktuális egységár szenzor attribútumai.** `kedvezmenyes_ar` és (keretes díjszabásnál) `piaci_ar` – a keret
  átlépése utáni ár, a mért egységben (gáznál Ft/m³) –, `keret_felett`, `hatralevo_keret`, `keret_egyseg`,
  `varhato_keretatlepes`, gáznál `atvaltas` (MJ/m³) és a keret m³-ben (`hatralevo_keret_mert`). Így más integráció
  (pl. egy fűtésvezérlő) előre látja, mikor és mennyire drágul az energia. A Hátralévő kedvezményes keret szenzor gáznál
  szintén megkapja a m³-es értéket.
- **Új szolgáltatás: `hu_rezsi.osszesites`.** Egy hívásra háztartásonként és fiókonként az eddigi és várható költség, a
  mennyiség, az egységárak, a hátralévő keret, a következő számla, a kifizetetlen és a lejárt összeg. Csak olvas; az
  `otthon` mezővel egy háztartásra szűkíthető. Irányítópultnak, scriptnek, hangvezérlésnek és más integrációknak.
  A háztartás-összegek ugyanabból a számításból jönnek, mint a háztartás összesítő szenzorai.

## Rezsikövető 2.4.17 – 2026-12-16

- **Új: több háztartásnál a fiók neve elé a háztartás neve kerül (#6).** Ha egynél több háztartás
  (otthon) van felvéve, a fiókok eszközneve „Otthon – Gáz”, „Nyaraló – Gáz” alakú, így az azonos nevű fiókok a műveletek
  fiókválasztójában (pl. *Számlák újraolvasása*), az eszközlistában és az entitások nevében is megkülönböztethetők. Egy
  háztartásnál semmi nem változik. A HA-ban kézzel átnevezett eszköz a saját nevét tartja. A meglévő entitásazonosítók
  (`sensor.…`) nem változnak, csak a megjelenő név; egy második háztartás felvétele, átnevezése vagy törlése után a
  nevek maguktól igazodnak.

## Rezsikövető 2.4.16 – 2026-12-15

- **Javítás: két gázfiók ugyanabból a postafiókból (#6).** Ha egy háztartásban (vagy két háztartásban, ugyanarra az
  e-mail-címre) egy mérős és egy **gázmérő nélküli (átalányos)** gázfiók is van, a mérő nélküli fiók eddig a hozzá
  került összes gázszámlát a sajátjának vette, így a mérős fiók rész- és elszámoló számlái is nála vártak jóváhagyásra.
  Most a mérő nélküli fiók nem fogad mérős számlát (mérőállás vagy mérő gyári száma van rajta), és ha egy számla mérője
  vagy **mérési pontja** (a felhasználási hely „39N…” azonosítója) egy másik, azonos közművű fiókhoz tartozik, az a
  fiók nem veszi át. A mérési pontot a fiók a mérő nélküli számláiról is megjegyzi. A már jóváhagyásra váró, másik
  fiókhoz tartozó számlák a frissítés után egyszer maguktól kikerülnek (a fájl a mappában marad).
- E-mailes besorolásnál a mérős számla nem kerül a mérő nélküli fiókba; ha nem dönthető el, a panel megkérdezi.
- A „melyik fiókhoz tartozik?” kérdés a mérő nélküli számlánál „mérési pont: …”-ot ír (eddig tévesen „mérő: …”-t).

## Rezsikövető 2.4.15 – 2026-12-14

- **Új: Telekom-számla havi eszközrészlete (#8).** Ha a Telekom-számlán „Tárgyhónapban esedékes eszközrészletek
  összege” sor van (részletre vett telefon, TV, konzol stb.), a beolvasó kiolvassa. A számla értéke a szolgáltatások díja
  marad (a rezsiköltségben ez számít), a fizetendő a részlettel együtt értendő, a Számlák listában külön megjegyzéssel
  („ebből eszközrészlet”). A folyószámlán a részlet külön követelés, így a teljes befizetés kiegyenlíti. A már
  beolvasott Telekom PDF-számlákat a frissítés után egyszer újraolvassa.

## Rezsikövető 2.4.14 – 2026-12-14

- **Javítás: mérőszám a mérőállás-táblázatban mérőcsere után (#6).** A „számla alapján” (átalányszámla szerint
  feltételezett), a „számlából számolva” és a „kezdő óraállás” sorban a fiók első (régi) mérőjének száma állt akkor is,
  ha a nap már az új mérő idejére esett. Most az adott napon működő mérő gyári száma látszik.

## Rezsikövető 2.4.13 – 2026-12-14

- **Javítás: villanyszámla nem kerül a gázfiók mappájába (#6).** Az MVM ugyanarról a címről küldi a villany- és a
  gázszámlát; a gázfiók kézi feladó-szűrője a villanyszámlát is beengedte. A felismert számla most csak a saját
  közművének fiókjába kerül, és a mappába került idegen közművű számlát a fiók nem rögzíti (a „közös költség” fiók kivétel).
- **Javítás: mérőcsere utáni számlák (#6).** Ha a fiók mérői változnak (mérőcsere a panelen), a korábban beolvasott,
  de akkor ki nem választott számlafájlokat újraolvassa. A kötőjellel beírt gyári szám („M9999000000-1234”) is egyezik
  a számlán két sorba tört, egyben olvasott számmal.
- **Javítás: mérőcsere a felderítésben (#6).** A csere hónapjának számláján a régi és az új mérő is szerepel; az
  áttekintő ezen át egy csoportba (egy fiókba) vonja a csere előtti és utáni számlákat (azonos szolgáltatónál).
- **Javítás: gáz-elszámoló mérőállásai szerkesztett PDF-ből is.** Ha a mérőtáblázat sorai a sima szövegből nem
  olvashatók (pl. utólag szerkesztett vagy újramentett PDF-ben eltűnnek az oszlopok közti közök), a beolvasó az
  oszlopokat megtartó szövegből olvassa ki a mérőállásokat.

## Rezsikövető 2.4.12 – 2026-12-13

- **Új: a Fővárosi Vízművek számlaértesítője e-mailből (#7).** A vízművek csak rövid levelet küld PDF nélkül
  („Szerződéses folyószámla”, „Számlaszám”, „Fizetési határidő”, „Összeg”). A Rezsikövető most ebből is rögzít számlát
  (tétel: számlaszám, összeg, határidő; a számla kelte a levél napja). Beállítás: a vízfiók **E-mailes számlák** lépésében
  a feladó; több vízfióknál a **mérő gyári száma** mezőbe a szerződéses folyószámlaszám kerül, az választja ki a fiókot.
  Befizetés-visszaigazolásból (határidő nélkül) nem lesz számla.

## Rezsikövető 2.4.11 – 2026-12-08

- **Közös (több tarifás) MVM-folyószámlán túlfizetés mellett nincs fizetendő.** Az A1 és H (vagy más) tarifa egy
  folyószámlán van: ha a közös egyenleg túlfizetés, a még ki nem fizetett számlák (bármelyik tarifáé) „túlfizetésből
  rendezve” állapotúak – nem nyitottak, nem lejártak, nem kérik a befizetést (fiókkártya, figyelmeztetés, indítókártya,
  „Fizetendő” szenzor, havi esedékes, kimutatás). A Teljesítés összesítőjében a túlfizetés a közös egyenleg; tarifánkénti
  nézetben is a közös egyenleg dönt.
- **A közös folyószámla egyenlege csak a fő (A1) fióknál látszik**, a többi tarifánál „lásd Villany A1” utal rá (eddig
  mindkét kártyán ugyanaz az összeg állt, a Számlák témában kétszer).
- **A túlfizetés a várható számlák időrendjében fogy:** közös folyószámlán az előbb érkező számla (pl. a H 12-24-i)
  vonja le előbb, nem mindig az A1.
- **Javítva: a stornó számla egyéb sorai (kötbér, késedelmi kamat) nem folyószámla-mozgások.** A stornó ezeket az eredeti
  számláról előjelfordítva hozza, de az MVM a kötbér jóváírását nem veszi vissza – eddig a Rezsikövető igen, így a
  túlfizetés a kötbérrel (pl. 5 000 Ft) kevesebbnek látszott.

## Rezsikövető 2.4.10 – 2026-12-08

- **Javítva: az áttekintőről felvett mérős fiók nem kapta meg a postafiókban már meglévő számlákat** (víz, villany,
  gáz). A fiók-varázsló bekötötte a postafiókot, de az egyszeri, 180 napos visszanézés kimaradt, így csak az ezután
  érkező számlák jöttek. Mostantól minden fiók, amely bárhogyan (varázsló, fiók-beállítás, besorolás) postafiókhoz
  kötődik, egyszer begyűjti a már meglévő számlákat; a teljesített „Fiók létrehozása” ajánlat lekerül a panelről. A
  frissítés után a még számla nélküli, postafiókhoz kötött fiókoknál ez egyszer magától lefut (#4).
- **MVM gázszámla PDF-ből (XML nélkül, pl. e-mailben) a mérő gyári száma és a mérőállások is beolvasódnak.** Eddig
  csak a mérési pont azonosítója jött ki, ezért a Számla-mérők szűrő minden ilyen számlát elutasított („más a mérő
  azonosító”), és az áttekintő a fogyasztási hely azonosítóját mutatta mérő helyett. A két sorba tört gyári számot
  (elszámolón kötőjellel, részszámlán anélkül) is összerakja; elszámolón az induló és záró állás az LM-kóddal, ahogy
  az MVM XML-je adja (#6).
- **Mérőcsere után a fiók a régi és az új mérő számláit is elfogadja.** A Számla-mérők szűrő mellé a fiók saját mérői
  (a mérőcserével felvett új és a lecserélt régi) is hozzá tartoznak, így egy fiókban marad a csere előtti és utáni
  történet (#6).

## Rezsikövető 2.4.9 – 2026-12-01

- **A „Fiók létrehozása” gomb (e-mailben talált, fiók nélküli szolgáltató) egyből a fiók-varázslót nyitja**, a
  panelen, előtöltve (közmű, szolgáltató). Eddig az integráció oldalára vitt, ahol az otthon ⋮ menüjéből kellett
  indítani. Ha a HA űrlapeleme nem tölthető be, marad a régi út (#4).
- **Frissítés után a régi felderítés ajánlatai / kérdései maguktól újraszámolódnak.** A postafiók felderítése csak
  egyszer fut (a postafiók felvételekor); ha az még régebbi felismerővel készült és hagyott fiók nélküli ajánlatot vagy
  nyitott kérdést, indításkor újrafut. Így a 2.4.8 előtti „DAKÖV vízszámlákat találtam” ajánlat egy DMRV-számlára a
  „Keresés újra” gomb nélkül is helyreáll (#4).

## Rezsikövető 2.4.8 – 2026-12-01

- **A „Diktáltam a szolgáltatónak” pipa átalányos részszámlás fióknál is látszik**, ha az elszámolási mód nincs
  megadva (pl. víz: DAKÖV, ALFÖLDVÍZ) – eddig csak „diktálás” / „átalány” módnál jelent meg, így a víz diktálása a
  panelről nem volt megjelölhető.
- **Javítva: „Nem sikerült: Ez a kérdés már nem aktuális.” az e-mailes kártyák gombjain** („Fiók létrehozása”, „Nem kell”,
  a fiók-választó gombok). A számlacsoport azonosítója („forrás|mérő”) maga is tartalmaz „|”-t, a panel a gomb adatait
  ennél a jelnél bontotta szét, így az azonosító csonkán ment a szerverre (#5).
- **Javítva: más vízmű számlája nem DAKÖV-számla.** A DAKÖV-felismerő minden „Víziközmű-szolgáltatás” feliratú
  PDF-et elfogadott, így pl. a DMRV számlája „DAKÖV vízszámla” lett (rossz ajánlat a postafiókban, „másik fiókhoz
  tartozik” feltöltéskor). Most csak a DAKÖV nevét viselő számla az (#4).
- **Új szolgáltató: DMRV Zrt. (Duna Menti Regionális Vízmű; víz, csatorna).** Díjszabás `viz/dmrv` (2026: ivóvíz
  216,90 Ft/m³, szennyvíz 261,00 Ft/m³ + vízterhelési díj 8,10 Ft/m³, alapdíj 252 + 297 Ft/hó, ÁFA 27%), PDF-beolvasó
  (sorszám, kelte, fizetendő, időszak, elszámoló/rész, mérőállások, elszámolt ivóvíz/szennyvíz, határidő, következő
  leolvasás és diktálás, leolvasás módja, folyószámla-egyenleg, a részszámlák havi átalány-mennyisége) és e-mailes
  felismerés („DMRV vízszámlákat találtam”, feladó dmrvzrt.hu). A DMRV a végösszeget 5 Ft-ra kerekíti: a számolt díj
  ettől legfeljebb 2 Ft-tal eltér (#4).
- **A fiók-varázsló a szolgáltató saját díjszabását ajánlja**, ha van (pl. e-mailből talált DMRV → `viz/dmrv`).
- **Beszédesebb debug-napló az e-mailes felderítéshez** (#5): átnézett levelek és felismert számlák száma,
  csoportonként a forrás és a döntés (bekötve / már bekötve / kérdés / ajánlat / mellőzve), a panel gombjainak kérése
  és eredménye. A mérőszám a naplóban csak az utolsó 3 jeggyel szerepel, e-mail cím és név nem.

## Rezsikövető 2.4.7 – 2026-12-01

- **Víz: diktálás utáni számla a szolgáltató módszerével.** Átalányos vízfióknál (pl. DAKÖV, ALFÖLDVÍZ), ha a
  legutóbbi számla után diktáltál, a következő számla várható összege a diktált állás és a legutóbbi számla szerinti
  (átalánynál feltételezett) állás különbségének díja – ahogy a szolgáltató számolja –, nem a saját mérésből. A locsolási
  almérő ugyanígy: az utolsó valódi állás + az átalányszámlák (ivóvíz − csatorna) mennyisége, a diktált almérő-állásig.
  A kijelzett mennyiség a főmérőé (az almérő a része).
- **Víz: diktálás nélkül az átalány.** Ha nem diktáltál, a várható a legutóbbi átalányszámla szerinti marad; a
  korábbi „a közelmúltban diktáltál → becsült diktálásos számla” szabály csak áramnál és gáznál él. Ha megjött a
  számla, a fizetendő a számla összege.

## Rezsikövető 2.4.6 – 2026-12-01

- **Javítva: „TypeError: 'decimal.Decimal' object cannot be interpreted as an integer” a víz kártyán.** Több havonta
  számlázó vízszolgáltatónál (pl. ALFÖLDVÍZ, DAKÖV), ha a legutóbbi számlán közölt diktálási időpont már elmúlt, a
  következő diktálási ablakot a díjszabás szabálya adja. A díjszabás-fájl napjai tizedes számként töltődtek be, a
  dátumképzés egész számot vár, ezért a fiók nem volt számolható. A napok most egész számmá alakulnak.

## Rezsikövető 2.4.5 – 2026-11-29

- **Villany: a kedvezményes keret időszaka a feliratban.** A napi arányos keret (6,91 kWh/nap) két elszámolási pont
  közötti időszakra jár; a kártya eddig csak „Kedvezményes keret”-et írt. Most: távleolvasásnál „a hónapra” (1-jétől
  a hónap végéig), diktálásnál „diktálástól diktálásig”, átalánynál „a számlázási időszakra” (a számlából számolt
  időszak), dátumokkal, napszámmal és (i) magyarázattal. A számítás nem változott.

- **Nincs tárgytalan „nem jött meg” sor.** Ha egy lezárt időszakra saját számítású számlát várt, és azt egy később
  érkezett számla elszámolta, a panel eddig 30 napig kiírta, hogy „… saját számítású számla nem jött meg – egy későbbi
  számla elszámolta, automatikusan rendezve”. Arra az időszakra számla jött, ezért ez a sor már nem jelenik meg
  (a rendezés maga változatlan).

- **Távhő (HVSZ): korábbi túlfizetésből rendezett számla.** Ha a számlán a bruttó számlaérték alatt „Túlfizetés
  beszámítása” sor áll, a beolvasó a PDF-ből kiolvassa: a számla saját értéke a bruttó számlaérték marad, a fizetendő
  a „Fizetendő összeg összesen” (pl. 0 Ft), és a beszámítás a számla tételei között látszik – ahogy az MVM
  gázszámla túlfizetés-sora. Eddig az XML-ben csak a bruttó szerepel, ezért a teljes összeget fizetendőnek vette.

- **Távhő: a túlfizetés lekövetése a következő számlákon.** A fűtési idény utáni elszámoló jóváírás (pl. −22 137 Ft)
  után a szolgáltató a következő részszámlákon sorban beszámítja a túlfizetést, ezek fizetendője 0 Ft. Eddig:
  - a 0 Ft fizetendőjű számlát a számlázási ütem nem számolta megérkezettnek, ezért a következő számlát hamisan
    „elmaradt”-nak jelezte (az elszámoló számla utáni hónapra);
  - a beszámítás csak a következő egy számlát mutatta. Most a megmaradó túlfizetés a további számlákra is előre van
    vetítve, és kiírja, melyik számlán fogy el – onnantól újra a teljes díj fizetendő.
- **Távhő: a havi hődíj-átalány a legutóbbi részszámláról.** A szolgáltató minden fűtési idényre új átalányt állapít
  meg (pl. 2,0939 → 0,4022 GJ/hó); a várható díj most a legutóbbi, hődíjat tartalmazó részszámla GJ-jével számol, a
  fiók beállítása csak számla híján számít. Eddig a régi átalánnyal a várható havi díj kétszerese lett a valósnak.
- **Távhő (HVSZ): nincs számlánkénti 1 m³-es minimum.** A HVSZ 0 m³ melegvíznél nem számláz melegvizet (szeptemberi
  számla: csak alapdíjak), ezért a becslés sem tesz hozzá 1 m³-t. A vízszolgáltatóknál a minimum marad.

- **Számlák sorrendje a szerveren is.** A fiók Számlák listáját a szerver is a panellal azonos módon rendezi
  (kelte, azonos keltén az elszámolt időszak vége, végül a sorszám számként), és így választja ki a legutóbbi 24
  számlát is. Eddig a szerver csak a kelte szerint rendezett, azonos keltén a tárolási sorrend döntött – egy régi,
  gyorsítótárból betöltött panel ezért még a régi sorrendet mutatta.

## Rezsikövető 2.4.4 – 2026-11-23

- **Díj-beállítás módosítása után újraszámolt lezárt időszakok.** Ha a fiók szolgáltatóját (területét),
  díjszabását vagy annak kezdetét, a „Kedvezményes (rezsicsökkentett) keret jár” kapcsolót, a csatornadíjat, a
  H-tarifa / A2 két regiszterét, a gáz fizetési módját vagy a fogyasztói közösséget módosítod, a már lezárt
  időszakok az új beállítással újraszámolódnak. Eddig a módosítás előtt lezárt időszakok a régi összeggel maradtak
  (pl. a H-tarifa nyári időszaka keret nélkül, ~70 Ft/kWh-n, a mérőnként járó kedvezményes sáv helyett). Ha egy régi
  időszak nem számolható újra (nincs mögötte mérés), a régi sora marad. Az első induláskor csak feljegyzi a
  beállítást, semmit nem számol újra. Egy felhasználó jelzése alapján.
- **Számlák sorrendje: felül a legújabb.** A fiók Számlák táblázata eddig a kelte szerint, régebbitől
  rendezett, azonos keltén pedig a rögzítés (javítás) sorrendjében – így két egy napon kelt számla sorrendje
  véletlenszerűnek tűnt. Most csökkenő: kelte, azonos keltén az elszámolt időszak vége, végül a sorszám (számként).
  Az összevont MVM-fiók (A + H) számlái is egy sorrendbe kerülnek. Egy felhasználó jelzése alapján.
- **Aláírt e-számla PDF (ALFÖLDVÍZ, 2026 ősz).** Az e-aláírással küldött számla oldalainak tartalma beágyazott
  sablonban van; a beolvasó eddig ebből csak üres oldalt látott, a számla „nem olvasható” maradt. Most a beágyazott
  tartalmat is kiolvassa (minden szolgáltatónál, ahol ilyen PDF jön); a rendes PDF-ek szövege nem változik.
- **ALFÖLDVÍZ új számlaelrendezés:** egysoros mérősor (időszak, induló–záró állás), két sorban az elszámolt ivóvíz és
  szennyvíz, a bruttó számlaérték az „összesen” fölötti sorban, két sorba tördelt felhasználási hely. A régi
  elrendezésű számlák ugyanúgy olvasódnak.
- **Meleg szennyvíz a melegvízmérő szerint.** A távhős melegvíz szennyvizét a vízmű (ALFÖLDVÍZ) a melegvízmérő
  állásai szerint számolja el; eddig a Rezsikövető a havi távhőszámla melegvizéből becsülte. Most:
  - a mennyiség a melegvízmérő állásaiból jön (a távhő fiók mérője és a vízszámla melegvízmérő-sora – a vízmű
    leolvasása az erősebb), napra arányosítva; állás nélküli napokra marad a távhőszámla havi melegvize / az átalány;
  - a részszámlán (havi átalány) hónaponként legalább 1 m³, az elszámolón a mért mennyiség;
  - a díj hónaponként az akkor érvényes díjszabással; az ALFÖLDVÍZ díjszabásában 2025-12-01-től (eddig 2026-05-től);
  - az elszámoló beolvasója kiolvassa a melegvízmérő sorát (mérő, időszak, induló–záró állás, m³), és a számlák
    összevetése a meleg szennyvizet is beszámítja, ha a számla is számlázza – így az elszámoló nem mutat
    indokolatlan eltérést.

## Rezsikövető 2.4.3 – 2026-11-18

- **Kímélő számlakeresés e-mailben.** A „Keresés újra” (felderítés) az utolsó fél év minden PDF-mellékletes levelét
  átnézi; egy nagy postafiókban ez gyengébb gépen fél óránál is tovább tartott, és közben az egész Home Assistant
  akadozott (a számla-PDF-ek szövegre bontása tiszta Pythonban fut). Most:
  - a felderítés a PDF teljes szövegét nem bontja ki (a besoroláshoz a számla-beolvasó eredménye elég);
  - a 8 MB-nál nagyobb vagy 20 oldalnál hosszabb PDF-et (kézikönyv, prospektus – nem számla) nem olvassa be;
  - a legújabb levelekkel kezd, és 15 perc után megáll; az addig talált számlák megmaradnak, a panel jelzi, hogy a
    keresés részleges volt;
  - levelenként rövid szünetet tart (a felderítésnél és az óránkénti átnézésnél is), hogy a Home Assistant közben is
    gyorsan válaszoljon.

## Rezsikövető 2.4.2 – 2026-11-17

- **Javítás gomb: egy kattintás, egy ablak.** A panel javítás-gombjainak figyelője eddig minden újrarajzoláskor újra
  rákerült a panelre, így néhány frissítés után egyetlen kattintás többször nyitotta meg a javítás ablakát. Most csak
  egyszer kerül fel, mint a panel többi delegált figyelője. (A HACS-bírálat – hacs/default#13437 – javaslata.)

## Rezsikövető 2.4.1 – 2026-11-13

Biztonsági és adatvédelmi javítások a HACS-bírálat (hacs/default#13437) alapján.

- **E-mail: tanúsítvány-ellenőrzés.** Az IMAP-kapcsolat (SSL és STARTTLS) a Home Assistant szabványos kliens-kontextusával ellenőrzi a szerver tanúsítványát és nevét; a jelszó csak a valódi szerverhez megy (eddig az imaplib alapértelmezése nem ellenőrzött).
- **Utolsó számla szenzor: személyes adat nélkül.** Attribútumai csak a sorszám, a kelte, az összeg, a típus, az időszak, a fizetési határidő és a számlák száma; az ügyfél adatai (név, cím, azonosítók, mérő), a tételek, a fizetési mód és a fájlnév nem kerülnek a felvevőbe és az előzményekbe. A hangválasz és a panel ugyanazt mutatja, mint eddig.
- **Mentés Home Assistant-mentésből: jelszó nélkül.** Az ebből készült Rezsikövető-mentésbe sem kerül bele az e-mail fiók jelszava (mint a saját mentésbe); visszaállítás után újra meg kell adni.
- **Titkosított Home Assistant-mentés: a kulcsot te adod meg.** A *Visszaállítás Home Assistant-mentésből* listában a titkosított mentés sorában kell beírni a titkosítási kulcsot; csak erre a kiolvasásra használja, nem tárolja. A Rezsikövető a HA saját mentéskulcsát többé nem olvassa ki. Hibás kulcsnál érthető hibaüzenet.
- **Nem akad meg a Home Assistant:** a számlamappa fájljainak vizsgálata (AI-kiolvasás, számlafeldolgozás, régi számlák pótlása) végrehajtó szálon fut, lassú tárolón (SD-kártya, hálózati mappa) sem állítja meg az eseményhurkot.

## Rezsikövető 2.4.0 – 2026-11-07

Végleges kiadás: a 2.4.0b1–b3 bétákban megjelent újdonságok (lent) és az alábbiak.

- **Év- és idényhatár a mérőállások között (◆).** Az elszámoló számla bontásából számolt állás (A1: júl. 31., H: ápr. 15. és júl. 31.), külön jelöléssel, a 15 napos listakorláton túl is. Csak akkor készül, ha a számla tételei kiadják a két mérőállás különbségét, így hibás, felcserélt regiszterű számlából nem lesz állás. A kimutatás is ettől számol.
- **Számlakifogás: időszakhoz igazított levél és mellékletek.** A levél táblázatai a jogszabály szerinti időszakot mutatják, a későbbi számlák csak akkor, ha pótlás miatt kellenek, „Kiegészítés” jelöléssel.
- Javítás (kimutatás, kifogás): mérőcsere után a fogyasztás nem jött ki (a régi és az új mérő állása egy sorba került), és a tervezet hamis követelést írhatott. Most a régi záróállástól folytat, negatív fogyasztásnál a tervezet nem készül el.
- Javítás (kimutatás, kifogás): a mérés kezdete előtt induló első számla nem ad hamis „pótolt fogyasztást”; a tervezet megáll, és az induló állást kéri.
- Javítás (kimutatás): az aug. 2. után induló, a következő aug. 1. után záró számla most a határon kettéválik, nem keletkezik hamis keret-hiány.
- Javítás (kimutatás): kiszámlázott mennyiség nélküli, régi formájú számlánál nem jelez hamis keret-hiányt és forintot.
- Javítás (kimutatás): szökőévet tartalmazó kedvezményes évben a keret napi aránya 1/366 (2023/24, 2027/28).
- Javítás (kifogás): folyamatban lévő évben a levél a fogyasztást és a keretet ugyanarra a napra veti össze; a szerkesztett levél nem zárul be magától, a benne lévő szöveg nem vész el; üres tervezetnél a nyomtatás és a másolás nem csinál semmit; a két mérőállás közt becsült érték jelölve.
- Javítás: az Utolsó számla szenzor és a hangutasítás nem stornót vagy érvénytelenített számlát mond; a számolt ◆ sor nem számít diktálásnak; az értesítő egyszerre egy újrapróbálást tart; év közben indult diktálásos gázfiók is mutatja az éves keretet.
- Karbantartás: a README és a kézikönyv már nem hivatkozik a tárolóban nem szereplő dokumentumokra.


- **Éves fogyasztás szenzor áramnál.** Már nem az éves leolvasástól számol, hanem a jogszabály szerinti évtől: aug. 1., H-tarifánál a nyári idény eleje (ápr. 16.). Új `ev_kezdete` attribútum. A többi közmű nem változott. A panel szövegei is ezt mondják: az éves leolvasás az átalány elszámolásához tartozik, a kedvezményes keret áramnál ettől független.
- **Kimutatás a jogszabály szerinti időszakokra.** Az áramfiókok kimutatásában az éves leolvasás már nem fordulópont: a választó és a kifogás-tervezet a kedvezményes éveket (A1: aug. 1. – júl. 31.), H-nál a nyári (ápr. 16. – okt. 14.) és a téli idényt kínálja, alapból az utolsó lezártat. Felül mindig látszik az utolsó lezárt és a folyamatban lévő időszak: mért fogyasztás, járó keret (H-nál a 2523 kWh időarányos része, 182/365 = 1258 kWh), a számlák tételei a dátumuk szerint, a hiány, számlánként. A kifogás-tervezet a választott időszak első számlájától a legutóbbi számláig vet össze. A számlák tételei a következő indításkor egyszer újraolvasódnak (`tetel_potlas` 3).
- **Kedvezményes keret a jogszabály szerinti évre.** Áramnál (A1, A2, B, B Komfort) a keret aug. 1. – júl. 31. között halmozódik (4/2011. NFM rendelet 6. § (3)), az éves leolvasás már nem nullázza; a H-tarifa nyári regiszterén az idény eleje az évkezdet (6. § (1)). Év közben indult mérésnél a keret az első adattól, időarányosan jár. Az éves kimutatás a teljes kedvezményes évet is mutatja, az év eleji számlákkal együtt. A díj összege az érintett fiókokon a számlák szintjén nem változott, néhány számla kerete 1 kWh-val pontosabban egyezik az MVM-mel.
- **Számlakifogás-tervezet az éves kimutatásból.** A kimutatás „Reklamáció-tervezet” gombja részletes, szerkeszthető levelet készít: a kifogás lényege, az eltérés oka, a kérések, és mellékletként a számlánkénti összevetés, a saját számítás levezetése, a közös folyószámla egyeztetése a nyomtatott egyenlegekkel, valamint az összes számla jegyzéke sztornókkal. Előtte ellenőriz (mérőállás, hiányzó időszak, nyomtatott egyenlegek, az eltérés levezethetősége), és ha valami nem jön ki, levél helyett az okot mutatja. Szabály alapú, mesterséges intelligencia nélkül (`kifogas.py`, `hu_rezsi/kifogas_tervezet`). A levélben a jogi alap (4/2011. NFM rendelet 6. §, MVM-nél az üzletszabályzat és a tájékoztató; 2025. aug. 1. előtti időszaknál a 259/2022. Korm. rendelet is), és ha egy korábban kimaradt fogyasztást későbbi számla pótol, a valós időszakra járó keret levezetése. A hivatkozások dátummal ellenőrzöttek, egy év után figyelmeztet; nem jogi tanács.
- **Éves kimutatás: kedvezményes évek és pótolt fogyasztás.** A keretet a kimutatás a kedvezményes év (aug. 1. – júl. 31., 4/2011. NFM rendelet 6. § (3)) szerint halmozza, a július 31-én fel nem használt keret nem megy át a következő évre (H-nál marad az éven átnyúló halmozás). Új táblázat: évenként a járó keret és a számlák kedvezményes tételei, a hiánnyal. Új megállapítások: „pótolt fogyasztás” (a számla több kWh-t számláz, mint a mérősora, korábban ez téves sávkorrekcióként jelent meg) és „kedvezményes keret hiánya” forint-becsléssel. A sztornózott részszámlát többé nem jelzi le nem vontként. A meglévő MVM-számlák tételei a következő indításkor egyszer újraolvasódnak (`tetel_potlas` 2).
- **Diktálásos időszak a leolvasás napjától.** A lezárt és a folyó időszak kezdete a kijelzésben a leolvasás (diktálás) napja, nem a másnapja (pl. „okt. 1. – nov. 1.”, a következő „nov. 1. –”). A beérkezett számlák a szolgáltató szerinti dátumokat mutatják. A rendezettnek jelölt időszakok azonosítója (`tol`) nem változott; új mező: `kezdet`.
- **Diktálás kész jelzése.** Ha a diktálási ablakban már van mérőállás (a korrekciós, a becsült és az átalány szerinti nem számít), a Mátrixban „✓ diktálva” látszik, a számlanaptárban „D ✓”, a fiók lapján is; a következő ablak nyitásáig nincs figyelmeztetés. Közös MVM-sorban akkor kész, ha minden tarifa megvan. Az AI-tájékoztató is megkapja az utolsó leolvasás napját.
- **„MVM Áram” egy sorban.** A közös folyószámlás áramfiókok (pl. A1 + H) a Mátrixban, a Számlák, Fogyasztás és Egyenleg táblában, valamint a számlakimutatásban egy sorban/oszlopban, alatta kisebb betűvel a fiókok neve. A Mérők tábla és a Fiókok nézet tarifánként marad.

## Rezsikövető 2.4.0b3 – 2026-11-06

- **Számlanaptár (Mátrix): diktálási ablak áramnál is, éves leolvasás ablakkal.** A „D” jel eddig csak ott látszott, ahol a számla a következő ablakot közli (víz); most az áramszámlán közölt havi ablakból (pl. „minden hónap 8–14.”) is – a mostani hónapé, ha még nem múlt el, különben a következőé; közös MVM-számlázásnál (A1 + H) a csoport másik fiókjáé. Az „É” jel az éves leolvasás ablakát mutatja (pl. „É 14.–dec. 1.”), a jel fölé húzva a pontos dátumokkal. Az Elszámolás nézet Diktálás oszlopa is ezt mutatja („havonta”).

## Rezsikövető 2.4.0b2 – 2026-11-05

- **Javítás: téves „lejárt számla” indulás után.** Közvetlenül a HA indulása után, amíg az első számolás nem futott le, a Díjneten fizetett számlák befizetetlennek látszottak: a hangutasítás lejártnak mondta őket, és az indulás utáni pótló értesítés is tévesen szólhatott. Most az értesítő ilyenkor nem küld (10 perc múlva újra próbálja), a hangutasítás pedig azt feleli: „A számlák adatai még töltődnek, próbáld újra pár perc múlva.” A próbaüzenet is megvárja.
- **Új hangutasítások** (`hang.py`, mind elhagyható `kozmu` résszel – villany/áram, gáz, víz, távhő/fűtés, szemét, internet, közös költség): `HuRezsiKovetkezoSzamla` („Mennyi lesz a következő gázszámla?”), `HuRezsiKoltseg` („Mennyi a rezsi eddig?”), `HuRezsiKeret` („Hol tartok a keretben?”), `HuRezsiUtolsoSzamla` („Mennyi volt az utolsó villanyszámla?”); a `HuRezsiBefizetendo` is szűrhető közműre („Van befizetendő gázszámlám?”). Az LLM-es ügynök mind az ötöt eszközként kapja (`hu_rezsi__befizetendo_szamlak`, `__kovetkezo_szamla`, `__koltseg_eddig`, `__kedvezmenyes_keret`, `__utolso_szamla`). A helyi Assist mondatai bővültek: `examples/custom_sentences/hu/hu_rezsi.yaml` – frissítéskor ezt is cseréld.

## Rezsikövető 2.4.0b1 – 2026-11-05

- **Értesítés a mobilra a fizetési határidő előtt** (panel → Beállítások → Panel beállításai, alapból ki): naponta a megadott időpontban (alap 9:00) a választott telefon(ok)ra (`notify.mobile_app_…`) szól a még be nem fizetett számlákról, amelyek határideje N napon belül van (alap 3, 1–14), egy üzenetben felsorolva; a lejárt, ki nem fizetett számláról a lejárat után egyszer. Minden számláról csak egyszer (a küldöttek a HA tárhelyén, `hu_rezsi_ertesites`); a csoportos beszedéses / kompenzációs és az állandó átutalásos, a 0 Ft-os és a stornózott számla kimarad. Ha a küldés időpontjában a HA nem futott, indulás után pótolja. *Próbaüzenet* gomb (websocket: `hu_rezsi/ertesites_proba`). Bekapcsolva a fejlécben telefon ikon jelzi.
- **Mely otthonokra:** az értesítés és a hangutasítás otthononként szűrhető (a beállításban jelölőkkel; mind bejelölve = minden otthon, az újak is – `hatarido_otthonok`, üres lista).
- **Hangutasítás: „Van befizetendő számlám?”** – új `HuRezsiBefizetendo` szándék: felsorolja a befizetendő számlákat összeggel, hány nap múlva esedékes / hány napja lejárt. Az LLM-es Assist-ügynök (pl. Gemini) eszközként kapja (`hu_rezsi__befizetendo_szamlak`, HA 2026.x `llm` platform); a helyi Assisthoz magyar mondatok: `examples/custom_sentences/hu/hu_rezsi.yaml`.

## Rezsikövető 2.3.1 – 2026-11-05

Karbantartás a Home Assistant Marketplace (HACS) katalógusához – a működés nem változik.

- A Home Assistant integráció-ellenőrzője (hassfest) hibátlan: a `backup` és az `energy` a manifest `after_dependencies` listájában; a fordításokban nincs link (az alkalmazásjelszó-oldalak címe helykitöltővel kerül a hibaüzenetbe és a javítási jelzésbe); a gázátalány szobaszám-választójának feliratai (1, 1,5 … 4) a kódban; a manifest kulcsai sorrendben.
- GitHub Actions: HACS-ellenőrzés és hassfest minden változáskor.

## Rezsikövető 2.3.0 – 2026-11-05

Végleges kiadás: a 2.3.0b1–b10 bétákban megjelent újdonságok és javítások (lent, bétánként). Kiemelve: lapozós tablet- és mobilnézet (Fiókok, Témák), **Mátrix** (elszámolási mátrix és számlanaptár), ismeretlen számla kiolvasása AI-val és saját beolvasó (kísérleti), beépített Mezőföldvíz-beolvasó, korrekciós leolvasás, ki nem számlázott várt számlák automatikus rendezése, MVM közös számlázási időszak, több havonta számlázott víz számlázási időszaka, MVM-stornó párosítás és folyószámla-javítások.

### 2.3.0b10

- **Beépített saját beolvasók:** a Rezsikövetővel érkező, személyes adat nélküli beolvasók (`custom_components/hu_rezsi/sablonok/`) – AI és fájlmásolás nélkül. Az első: **Mezőföldvíz** (víz, részszámla; kelte, határidő, időszak, fizetendő, díjtételek, elszámolt ivóvíz/csatorna). Azonos azonosítónál a felhasználó saját beolvasója az erősebb. A korábban fel nem ismert számlákat frissítés után újraolvassa.
- **Mérők (Témák):** a korrekciós sorok kikerültek; víznél az **almérő** állása (és mérője) a főmérő alatt. (A szeletek csatornája – `csatorna` – a panel-adatban.)
- **Mérőállás mindig egész szám** a panelen (rögzített, éves, kezdő, záró, átvett és a saját szenzor szerinti is, élőben) – ahogy az óra számlálója mutatja, a tört rész elhagyva (mint az indítókártyán).
- **Fogyasztás (Témák):** mérő nélküli (fix díjas: havi, negyedéves díj) fióknál nincs időarányos eltelt-sáv és „díj eddig” – csak a várható (időszaki) díj; az „eddig” összesen sem tartalmazza.
- **Késő várt számla törlése:** az Áttekintés teendői között a késő várt számlánál (átalány, fix díj, diktálás) „Nem jön számla – törlés…” gomb – megerősítés után csak a becslés tűnik el (kártya, fejléc, folyószámla várható sorai, e havi esedékesség); számla, befizetés, egyenleg nem változik; a következő valódi számla után hatástalan. (Pl. MVM közös folyószámla: sztornózott, másképp elszámolt H-tarifás átalány-részszámla.)
- **Ki nem számlázott várt számlák automatikus rendezése:** ha egy várt számla nem jön meg, de egy későbbi számla valószínűleg elszámolta, a Rezsikövető magától rendezettnek veszi (csak a becslés tűnik el; számla, befizetés, egyenleg nem változik), és az Áttekintés 30 napig tájékoztat róla. *Úton lévő* (lezárt, saját számítású) számla: ha azóta későbbi kelte számla jött a fióknak vagy egy társfióknak; *késő várt* (átalány, fix díj, diktálás) számla: ha a várt kelte után egy társfiók számlája jött. Társfiók = közös folyószámla (MVM: a fizetendő a folyószámla szerint, az áramfiókok összevonva). Tárolva: `rendezett_uton` / `lemondott_szamlak` (`auto`, a rendező számla sorszáma); a naplóban info sor.
- **MVM közös számlázási időszak:** egy ügyfél áramfiókjait az MVM együtt számlázza – ha a közös folyószámla egyik fiókja diktálás szerint számláz (pl. A1), a többi átalányos fiók (pl. H-tarifa) is, azonos időszakkal (pl. 10.09-i leolvasás után 10.10-től a következő diktálásig); a következő számla a mért fogyasztás díja. A várható kelte is közös: a társfiókok legutóbbi számlájától az ütem szerint (a számlák együtt jönnek).
- **Várható díj átalánynál:** az átalány összege (a számla ennyiről jön) – a kártya Folyó időszakában és a Fogyasztás táblázat „Várható díj” oszlopában; alatta összehasonlításként a mért fogyasztás szerinti díj (gáznál az évszak szerinti súlyozással). Ha a legutóbbi számla után diktáltál, a következő számláig a diktált állás szerinti díj, utána újra az átalány.
- **Több havonta számlázott víz:** a folyó időszak (a kártyán és a Fogyasztás táblázatban: fogyasztás eddig, eltelt napok, várható mennyiség és díj, átalány) a számlázási időszak – a legutóbbi számla vége utántól az ütem szerint (pl. DAKÖV kéthavi: 10.01–11.30, ALFÖLDVÍZ négyhavi: 09.01–12.31), nem a naptári hónap; a havi rész alatta. A havi lezárás (előzmények) marad havi. Az átalány időszaki összege (`atalany.idoszak_ft`) a számlázási időszak napjai szerint.
- **Mátrix (új lap a Témák és a Fiókok nézetben is – ott a fiókfülek után):** két nézet, a fiókok meglévő adataiból. *Elszámolás:* fiók × szakasz (mérés, elszámolás módja, ütem, folyó időszak, várható díj, következő számla, diktálás, éves elszámolás, folyószámla), a cella színe az állapot (pontos/mért, becsült, átalány, figyelj rá, nem vonatkozik). *Számlanaptár:* fiók × hónap (−8…+3 hónap): beérkezett számlák típusjellel, várhatók az ütem szerint, még nem érkezett számla, diktálási ablak, éves elszámolás. Felül a teendők; cellára koppintva a magyarázat és a fiók lapja. A számlanaptárban a számlára koppintva a sorszám (kézi rögzítésnél, ha nincs: „kézzel rögzítve”), a forrás (beolvasott fájl / AI / kézzel), megjegyzés, határidő és fizetés.
- **Regiszterenkénti fogyasztás:** több regiszteres mérőnél (H-tarifa téli/nyári, A2 csúcs/völgy) a fiók kártyájának Folyó időszaka és a Fogyasztás táblázat a fogyasztást regiszterenként is mutatja.
- Javítás (átnézés): közös folyószámla nélkül (pl. mért gáz) az úton lévő időszakot csak olyan saját számla rendezi automatikusan, amelynek az időszaka eléri – egy késve jött korábbi számla nem; MVM közös folyószámlán marad a „bármely későbbi számla” szabály.
- Javítás (átnézés): több havonta számlázott, mért víznél a folyó számlázási időszak havi lezárásai nem „úton lévő” számlák (nem számítanak kétszer); hónap végi számlavégnél a számlázási időszak nem csúszik el.
- Javítás (átnézés): ugyanarra a várt keltére adott két „Nem jön számla” lemondás (két gyors kérés) nem tolja el kétszer a következő részszámla időszakát; a második kérés nem ír új bejegyzést.
- **Egyenleg (Témák):** a közös folyószámlás áramfiókok (MVM A1 + H) egy sorban – az összegek összeadva, a folyószámla egyszer; az összesen-sor sem számolja kétszer.
- Javítás (folyószámla): a sztornózott számla befizetése is számít, ha a stornó előtt fizették (a szolgáltató túlfizetésként viszi tovább, pl. „túlfizetés miatt levont” az újra kiállított számlán) – eddig kimaradt, és a folyószámla hamis tartozást mutatott. A stornó utáni (beszámítással) „fizetett” jelölés továbbra sem befizetés.
- Javítás (MVM stornó): a sztornózott számla sorszáma a PDF „Stornózott számla száma” sorából is (eddig csak „Sztornózott számla sorszáma” alakban ismerte fel), és a hivatkozás nélküli stornó-XML-hez a PDF-párból; hivatkozás nélkül a párosítás a stornónál korábbi számlát választja, nem a vele egy napon újra kiállítottat. A régi, párosítatlan stornók egyszeri utólagos párosítása (`storno_potlas`; csak a hivatkozás – befizetés, mérőállás nem változik). Hatás: az újra kiállított számla időszaka nem számít kétszer (pl. „utolsó 12 hónap”).
- Javítás (Mátrix): az úton lévő időszak vége egy nappal korábbinak látszott; az automatikus rendezés tájékoztatójában a számla sorszáma kétszer volt escape-elve.
- Javítás: az átalány következő részszámlájának időszaka a sztornózott számla végéből indult (most: az érvényes számlák végéből).
- Javítás (saját beolvasó készítése): ha a tételsorban az egységár és a bruttó díj között további számoszlopok
  állnak (nettó díj, ÁFA %), a beolvasó a bruttó díjat olvassa, ne egy köztes számot (pl. Mezőföldvíz-számla).

### 2.3.0b9

- Részletes, képes leírás az AI-os számlaolvasóról: [docs/AI_szamlaolvaso.md](docs/AI_szamlaolvaso.md).
- Javítás: a figyelmeztetés-sorra (pl. a „Kiolvasás AI-val” gombra) kattintva egy üres („undefined”) buborék jelent meg.
- Javítás (saját beolvasó): ha két mező értéke azonos (pl. a kelte és az időszak vége ugyanaz a nap), a második mező
  nem ülhet az első feliratára – egy felirat csak egy mezőé.

### 2.3.0b8 – béta, 2026-11-04

> Béta: a HACS-ban a béta változatok megjelenítésével telepíthető. Az új funkciók (AI-beolvasó, saját beolvasó)
> kísérletiek; hibát a GitHub Issues-ban jelezz.

#### Új
- **Ismeretlen számla kiolvasása AI-val (kísérleti):** a fel nem ismert szöveges PDF-számlát a választott AI Task
  entitás (pl. Gemini, OpenAI, helyi Ollama) kiolvassa; elküldés előtt a személyes adatok kitakarása (feliratos név-
  és címsorok – a következő sorban álló érték is –, felirat nélküli címek, az összes otthon ismert adatai, a HA
  személyeinek neve, a fiók mérőszámai helyőrzővel, e-mail, telefon, bankszámla, adóazonosító). Jóváhagyó ablak:
  javítható mezők, mezőnkénti ellenőrzés (szó szerint szerepel-e a számlán, tételek összege, egységár × mennyiség,
  mérőállások a fiók leolvasásaihoz, dátumok, nagyságrend), a számla szövege a megtalált értékekkel kiemelve;
  ellentmondásnál csak javítás vagy megerősítés után vehető át. Az átvett számla a jóváhagyásra várók közé kerül
  („AI-val kiolvasva”), a megszokott előnézettel. Panel beállításai: kapcsoló (alapból ki) és az AI Task entitás.
- **Saját számlabeolvasó (sablon):** az „Átvétel és beolvasó mentése” a jóváhagyott számlából helyi beolvasót készít
  (`config/hu_rezsi_sablonok/`): a szolgáltató következő számláit AI nélkül olvassa, jóváhagyásra várnak („saját
  beolvasóval”). Mentés csak önpróba után (a forrásszámlán pontosan a jóváhagyott értékeket adja) és ha a
  személyesadat-szűrőn átmegy; a sorminták az első és az utolsó kiolvasott érték között (név, cím nem kerül bele);
  a típus (rész / elszámoló / sztornó) számlánként; más számlaforma külön beolvasót kap. Új beolvasó után a fel nem
  ismert fájlokat minden otthonban újraolvassa.
- **Tablet/notebook nézet:** 900 px felett lapok görgetés helyett – **Fiókok** (Áttekintés csempékkel, fiókonként egy
  lap három hasábban; lapozás fülekkel, nyilakkal, pöttyökkel, húzással) és **Témák** (Számlák, Fogyasztás, Egyenleg,
  Mérők – minden fiók egy táblázatban, összesítő sorral).
- **Mobilnézet lapokkal:** ugyanez keskenyre szabva (tömör, tapadó fülsor; a Témák kártyákon; összecsukott e-mailes
  blokk). A korábbi „minden egymás alatt” nézet a Panel beállításaiban választható (eszközönként).
- **Mérők:** a saját szenzor szerinti mostani állás (H-tarifánál téli/nyári, A2-nél csúcs/völgy, almérő), élőben, alatta
  a korrekciós szorzó (hány leolvasásból, hány napból).
- **Korrekciós leolvasás:** a Mérőállás ablakban „Csak korrekciós leolvasás” – igazítja a saját szenzor szerinti
  állást és a korrekciós szorzót, de nem diktálás, nem elszámoló leolvasás és nem időszakhatár; az aznapi rendes
  (saját vagy szolgáltatói) leolvasást nem írja felül, az azonos értékű saját leolvasást utólag megjelöli.
  Visszajelzés a panel tetején: eltérés a szenzorhoz, szorzó előtte → utána. Szolgáltatás: `hu_rezsi.leolvasas_rogzites`
  új `korrekcio` mezője.

#### Javítások
- A panel delegált kattintás-figyelői minden újrarajzoláskor újra bekötődtek – egy kattintás többször is lefuthatott.
- Az AI-val kiolvasott számla a számlamappa újraolvasásakor is megmarad (és a fájlja nem lesz újra „ismeretlen”).
- Méretváltáskor (pl. elforgatás) és a korrekció visszajelzésekor egy nyitott ablak nem tűnik el.

## Rezsikövető 2.2.1 – 2026-11-04

- **Javítás – mérő nélküli gáz (gázátalány):** a 2.2.0 „fix díj a számlákból” funkciója tévesen erre a fióktípusra is
  lefutott: a negyedéves számlából számolt havidíjat egységárként (Ft/MJ) szorozta a havi átalány-MJ-val, ezért a
  várható díj és a következő számla százezres–milliós összeg lett. A díjat itt az országos egységár × a havi
  átalány-MJ adja, így a tanulás ennél a fióktípusnál nem fut; a tévesen tanult díjat a frissítés magától visszavonja
  (a kézzel megadott díj marad). A „Saját díjak” gomb ennél a fióknál nem jelenik meg.

## Rezsikövető 2.2.0 – 2026-11-04

- **Új: Saját díjak a fiókkártyán (2.2.0b6).** A víz- és a fix díjas fiókoknál (hulladék, közös költség, távközlés) a kártyán egy **Saját díjak** gomb: a településenként, edényméret vagy ürítési gyakoriság szerint eltérő díjak a saját számláról, bruttóban (víz: ivóvíz, csatorna Ft/m³, alapdíj Ft/hó; fix díjas: havidíj), „érvényes ettől” dátummal. A háttérben felülírásként kerülnek be – a Fejlesztői eszközök nem kellenek hozzá. Csak rendszergazdának.
- **Új: a fix díj a számlákból (2.2.0b6).** A beépített díjszabás (pl. MOHU negyedévi 5 772 Ft) csak kiindulás: ha a havidíjat kézzel nem adták meg, és a legutóbbi két teljes időszakos számla ugyanannyi, de eltér tőle, a Rezsikövető a számlák díját veszi át (az azonos összegű számlák elejétől), értesítéssel. Kézi díj után nem írja felül.
- **A díjeltérés gombjai a kártyán is (2.2.0b6):** az „Ez az új havidíj” és az „Egyszeri eltérés – rendben” a fiókkártya figyelmeztetése alatt is ott van, nem csak a Teendők között.
- **Javítás – MVM-áramszámla rövidebb mérőszámmal (2.2.0b5):** az MVM számlán a mérő gyári száma 15 jegyű is lehet (pl. H-tarifás mérő); eddig csak a 16–18 jegyűt ismerte fel, így a számlán nem talált mérőt, és a fiók mérőszám-szűrője „nem ehhez a fiókhoz tartozik (más mérő)” üzenettel elutasította. A már feltöltött, így kimaradt számlák a **Rezsikövető: számlák újraolvasása** (`hu_rezsi.szamlak_ujraolvasasa`) művelettel olvastathatók be újra.
- **Javítás – mennyiségi átalány teljes hónapra (2.2.0b4):** a havi átalány (pl. 1 m³/hó víz, 293 kWh/hó villany) teljes naptári hónapban – és a 14-étől 14-éig tartó időszakban – hónaponként pontosan jár. Eddig napra osztva számolt (havi × 12 / 365), így a 30 napos hónap 1 m³-e 0,986 m³ lett, és egész m³-es számlázásnál lefelé 0-ra kerekedett: novemberben (és februárban) eltűnt a várható víz- és csatornadíj (pl. 925 helyett 318 Ft). A havi fizetendő most a 30 és a 31 napos hónapban ugyanannyi. A nem teljes hónapos időszak (pl. éves leolvasás utáni 46 nap) továbbra is napra arányos.
- **Javítás – e-mailes keresés (2.2.0b3):** a panel „Keresem a számláidat…” sora nem ragad be: amíg keresés vagy átnézés fut, a panel 5 másodpercenként frissül, időkorlát nélkül (eddig 5 perc után abbahagyta, és a fél év levelei ennél tovább is tarthatnak), és akkor is, ha a keresés már a panel megnyitásakor futott. A sor alatt: „A fél év leveleit nézem át, ez több percig is tarthat – 3 perce fut.” Az **Automatikus besorolás bekapcsolása**, a „Melyik fiókhoz tartozik?” és a fiókajánlat gombjai eddig „expected str at 'id'” hibával elutasítódtak (a kérés `id` mezője ütközött a WebSocket-üzenet saját sorszámával): a mező neve most `azon`.
- **Új: a részletező ablakok maguktól bezárulnak.** A csak megjelenítő ablakok (fiókkártya Részletek, Számlák kimutatása, Folyószámla, Éves összevetés, éves kimutatás, tételes bontás, D tarifa elemzés, Entitások, az indítókártya AI-tájékoztatója) 10 másodperc tétlenség után bezárulnak – pl. a fali tableten nem marad nyitva. Mozdulat, görgetés (az ablakban is) vagy billentyű újraindítja az időt, rejtett lapnál áll. Az űrlapok (mérőállás, számla, javítás, törlés, lezárás, beállítások, mentés, szenzor-hozzárendelés, e-mail varázsló) soha nem zárulnak be maguktól, és ha egy megjelenítő ablakból űrlap nyílik vagy mezőbe írsz, az ablak nyitva marad. Az idő a fejléc **Beállítások, mentés és visszaállítás** ablakában, a **Panel beállításai** részben állítható (rendszergazda; 0 = soha), minden felhasználóra érvényes.
- **Új: e-mailes számlák pár kattintással (2.2.0b2).** A Rezsikövető panelen, az otthon összesítőjében új **📧 Számlák e-mailből** gomb (rendszergazdának): rövid, vezetett ablak – mi kell, e-mail cím és jelszó (a levelezőt felismeri, és megmutatja, milyen jelszó kell és hol készíted el; Gmailnél közvetlen link az alkalmazásjelszóhoz), „Keresem a számláidat…”, eredmény. Nem kell a Beállítások → Eszközök és szolgáltatások útvesztőjében keresgélni.
- **Egyszerűbb e-mail fiók űrlap:** csak az e-mail cím és a jelszó látszik; a levelezőszerver a címből jön (Gmail, Freemail, Citromail, Yahoo, iCloud; más címnél a Rezsikövető kitalálja, és ha nem sikerül, kinyitja a **Haladó** részt), a név a cím „@” előtti része. A visszatekintés, a Kuka, a port a Haladó részben (összecsukva). Gmail, Yahoo, iCloud alkalmazásjelszavánál a szóközök nem számítanak. Közérthető hibák a teendővel, pl. „A Google nem engedte be: ide alkalmazásjelszó kell, nem a szokásos jelszavad” – a linkkel. Outlook/Hotmail-címnél előre szól, hogy a Microsoft jelszóval nem enged be (továbbítás egy Gmail- vagy Freemail-címre a megoldás).
- **A számlák maguktól a jó fiókba kerülnek:** új e-mail cím felvételekor (és a **Keresés újra** gombra) a Rezsikövető átnézi az utolsó fél év leveleit, beolvassa a számlákat, és a **számla tartalma** – a mérő gyári száma, a mérési pont, a szolgáltató és a közmű – alapján a fiókjaidhoz rendeli; feladót, tárgyat, irányítószámot nem kell beírni. Az MVM villany- és gázszámlája ugyanattól a feladótól jön, mégis külön fiókba kerül; a továbbított számlát is felismeri. Egyértelmű esetben bekapcsolja a fióknál az e-mailes számlákat, és szól: „Az MVM villanyszámlái mostantól e-mailből jönnek a „Villany A1” fiókhoz.” Ha nem biztos: **„Ez a számla melyik fiókhoz tartozik?”** kártya gombokkal; ha olyan szolgáltatót talál, amelyhez nincs fiók: **„Telekom-számlákat találtam, de nincs ilyen fiók. [Fiók létrehozása] [Nem kell]”** (internet/TV-nél egy gombnyomás, villany/gáz/víznél előtöltött fiók-varázsló). A „Nem kell / Egyik sem” válaszra többet nem kérdez.
- **Érthetőbb e-mail állapot a panelen:** mi van bekötve (automatikus vagy kézi szűrő), mikor nézte utoljára, mit talált, a nyitott kérdések; **Átnézés most**, **Keresés újra**. A javítandó probléma leírása lépésenként mondja el a javítást.
- **Frissítés a 2.2.0b1-ről:** a már beállított, kézi szűrős fiókok **változatlanul** működnek (a feladó-szűrő marad, semmi nem vált át magától). A panelen az **Automatikus besorolás bekapcsolása** gomb kérésre átállítja őket tartalom szerinti besorolásra (a szűrő tartaléknak megmarad). Útmutató: kézikönyv 9.8 és a nyomtatható „Számlák e-mailből – lépésről lépésre” (PDF).
- **Új: számlák e-mailből.** Ha a szolgáltató e-mailben küldi a számlát, a Rezsikövető maga kiolvassa a postafiókból – kódírás, külön szkript és automatizálás nélkül. Beállítás: az otthonnál **E-mail fiók hozzáadása** (cím, alkalmazásjelszó, IMAP-szerver – Gmailnél alapból `imap.gmail.com`, visszatekintés, Kuka), majd a fiókoknál az új **E-mailes számlák** lépésben, melyik postafiókban és melyik feladótól keresse (villanynál és MVM-gáznál előtöltve `mvmee.hu`, Telekomnál `telekom.hu`). Óránként és indulás után átnézi a leveleket: a PDF/XML mellékletet a fiók számlamappájába menti (ha nincs, létrehoz egyet), onnan jóváhagyásra váró számlaként kerül be; a melléklet nélküli Telekom-számlaértesítőből a sorszám, az összeg, a kelte, az időszak és a határidő kerül be kézi számlaként. Ha egy szolgáltató levelei több fiókot is lefednek (pl. két ingatlan villanyszámlája), a mérő gyári száma vagy a felhasználási hely irányítószáma választ. **Csak olvas:** semmit nem töröl, nem helyez át, nem jelöl olvasottnak; a Gmail „Összes levél” és Kuka mappáját is átnézi (bármilyen nyelvű Gmailben). A már ismert számlát nem tölti le újra.
- **E-mail állapot a panelen:** az otthon összesítőjében „E-mail” sor postafiókonként az utolsó átnézéssel és a talált számlákkal vagy a hibával; rendszergazdának **Átnézés most** gomb. Szolgáltatásként: `hu_rezsi.email_atnezes`. Hibás jelszónál vagy elérhetetlen szervernél javítandó probléma jelenik meg a javítás útjával, és magától eltűnik, ha újra működik; egy hibás postafiók a többit és a számolást nem akadályozza.
- **Adatvédelem:** a postafiók jelszava a diagnosztikából és a Rezsikövető-mentésből kimarad. Visszaállítás után a jelszót újra meg kell adni (az e-mail fióknál Újrakonfigurálás) – a visszaállítás eredménye és a javítandó problémák is szólnak róla.
- **Javítás – diagnosztika számlaszámok és fájlnevek nélkül:** a diagnosztikai export a fiókok tárolt adatai helyett összegzést ad (darabszám, típusok, dátumtartomány); eddig a számlák sorszáma kulcsként és a számlafájlok neve benne maradt. Krissz55555 jelezte.

## Rezsikövető 2.1.0 – 2026-11-01 – MVM díjszabások, gáz-keret, dinamikus varázsló

- **Javítás – szigetüzem: közös mérési ablak, hibás adatok, kisebb terhelés:** ha a csatornák mérése különböző időpontban indul (pl. a hálózati mérő csak okt. 26-tól), a mérleg mostantól minden csatornát ugyanattól a közös kezdettől számol – eddig a hálózat pár napja a teljes havi fogyasztással szemben hamis önellátottságot adott (400 kWh fogyasztás, 30 kWh hálózat → 92,5%, „teljes”); az adatminőség ilyenkor „hiányos”, a megjegyzés a közös kezdetet mutatja, a kártya időszaka is attól indul. Ha a hálózat → akku több a teljes hálózati vételezésnél, a hálózati útvonalak nem jelennek meg, az adatminőség új állapota „ellentmondásos mérés”, a megjegyzés megmondja, mit ellenőrizz (eddig csendben 0-ra vágta). A negatív számlálóállás ismeretlen érték, nem mérés. Mértékegység nélküli vagy nem energia-mértékegységű (pl. W) szenzort nem számolunk kWh-nak: a forrás kimarad, a csatorna „nincs adat”, a megjegyzésben az entitás és a mértékegység (a kézi leolvasás továbbra is kWh). A 800 napos napi statisztikát naponta egyszer kérdezzük le (a mai nap, az órás rész és a mostani érték minden frissítéskor friss) – eddig 10 percenként minden forrásra.
- **Javítás – MNB-árfolyam szigorú ellenőrzése (D árszabás):** az MNB árfolyam-szolgáltatása csak HTTP-n érhető el, ezért a válaszát szigorúan ellenőrizzük: csak jól formált XML, értelmes dátum és véges, 200–1000 Ft/EUR közötti árfolyam fogadható el; hibás válasznál a korábbi árfolyamok maradnak, és figyelmeztetés kerül a naplóba.
- **Javítás – szaldós napelem az éves számításban:** az éves egyenleg (tény, várható, előző év visszamérése) és a „Ha ma lenne az elszámolás” eddig a bruttó vételezéssel számolt; most a `napelem.szaldo` szerint, a vételezés és a betáplálás különbözetén (`motor/egyenleg`: `betaplalas` paraméter, a betáplálás előrejelzése a tavalyi adatból vagy új napelemes havi profillal). A kedvezményes keret szaldónál éves, a nettó vételezésre, hamis „elfogy” dátum és havi keret nélkül. Minta otthon: előző év 112 470 → 14 580 Ft (a számla 14 579), éves egyenleg −87 058 → +10 950 Ft.
- **Valódi mentés: mentési helyek, ütemezés, HA-mentésből, szenzor-hozzárendelés:** több mentési hely egyszerre (helyi + hálózati tárhely /media vagy /share alatt, pl. NAS), helyenként megtartás és ki-be kapcsolás; ütemezés a panelről (napi/heti, időpont, számlákkal vagy nélkülük; utolsó eredmény, hibánál értesítés) – a korábbi YAML-automatizálás helyett. A mentés a használt szenzorok nevét is tárolja. **HA-mentésből:** a HA mentései (helyi, Nabu Casa) listázhatók, a *Kiolvasás* a mentés Rezsikövető-adataiból (core.config_entries, .storage/hu_rezsi.*, entitás-nyilvántartás, számlamappák) szabályos Rezsikövető-mentést készít – titkosítottnál a HA mentéskulcsával (`DecryptedBackupStreamer`), folyamatos olvasással (élesben 2,6 GB titkosított mentés 76 s). **Szenzor-hozzárendelés:** visszaállítás után és bármikor táblázat a fiókok szenzoraival (szerep, mentéskori név, entitás, új szenzor), hiányzó szenzornál figyelmeztetés az összesítőben (`hu_rezsi/szenzor_lista`, `szenzor_csere`). Letöltés helyenként: `/api/hu_rezsi/mentes/<hely>/<fájl>`.
- **Mentés és visszaállítás (a HA-tól függetlenül):** `hu_rezsi.mentes` – egy zip a `config/rezsikoveto_mentes/` alá (otthonok beállításai – fiókok, szigetüzem –, minden tárolt adat, negyedórás gyorstár, kérésre a számlamappák PDF/XML fájljai; `megtart` a régiek törlésére); `hu_rezsi.visszaallitas` – fájlból vagy feltöltött zipből, mindig új otthonként (az import-lépés a régi alárendelt azonosítót a beállításban hagyja, az otthon első indulása – a koordinátor előtt – átkulcsolja a tárolt adatokat; névütközésnél „(visszaállítva)”; meglévő számla-fájlt nem ír felül; zip-útvonal elleni védelem). Panel: fejléc-gomb (csak admin), mentés most, lista letöltéssel (`/api/hu_rezsi/mentes/<fájl>`, csak admin) és visszaállítással, feltöltés. Próba-HA: az eredeti és a visszaállított otthon számai egyeznek; hiányzó számlamappa bájtra azonosan visszaíródik. `mentes.py` (4 teszt), `mentes_ha.py`.
- **Szigetüzem – Krissz visszajelzése alapján:** az önellátottság magyarázata „időszakhatár-érzékeny” (az akku az egyik időszakban felvett energiát egy másikban adhatja vissza), a ma/tegnap nézetben külön jelölve; az otthon összesítőjében Ft nélküli sor a szigetüzemi rendszer folyó havi fogyasztásáról, PV-jéről és önellátottságáról.
- **Szigetüzem – kísérleti előnézet (2–4. lépés):** új `sziget` alárendelt típus (nem fiók – a számla-, keret- és összesítő-kód nem látja): varázsló (név, mért energiaáramok, szerepkörönként több energia-szenzor), `hu_rezsi.sziget_leolvasas` kézi álláshoz, `sziget_ha.py` (HA napi statisztika + kézi állások → motor), 9 szenzor (folyó hónap), panel-kártya időszakválasztóval, energiaforrásokkal, akkuval, ellátással, mérleggel, adatminőséggel és havi bontással. Tároló: külön `szigetek` kulcs. Minta otthon: „Minta szigetüzem” 2 év generált adattal (10 kWp, akku, hálózati tartalék, téli generátor, 2025. márciusi PV-számláló-nullázódás) – 2025: 84,7%, 2026 eddig 90,0% önellátottság.
- **Szigetüzem – motor (1. lépés, Krissz55555 specifikációja):** új `motor/sziget.py`: külön rendszertípus a HMKE-től, csak kWh. Szerepkörök (fogyasztás kötelező; PV, akku töltés/kisütés, hálózat, hálózat → akku, export, generátor, egyéb termelés – mind több forrással), nyers total_increasing sorozatból folytonos számláló (ismeretlen, zaj-visszaugrás, nullázódás, túlcsordulás, kézi kezdőállás, Wh/MWh → kWh), időszak-mérleg (önellátottság, hálózati/generátor részarány, akku nettó, mérleg-eltérés, csak levezethető útvonalak), adatminőség COMPLETE / ESTIMATED / PARTIAL / INSUFFICIENT_DATA, időszakok. 32 teszt. Terv: `docs/terv/06_SZIGETUZEM.md`. A fióktípus, a szenzorok és a panel még hátra van.
- **Napelem: 2.8.0 a panelen és az összevetésben:** a kártya fejlécében az éves leolvasás és az utolsó állás mindkét regiszterrel (1.8.0, 2.8.0); a Mérőállások lista a legutóbbi 15 *nap* (nem 15 bejegyzés) állásait mutatja, így a 2.8.0 nem szorul ki. Az Éves összevetésben napelemnél *Vételezés / Betáplálás / Nettó / Költség* mérték (a nettó mínusz is lehet – tengely nulla alatt), a buborékban mindkét év mindhárom értéke, és új tábla: „Vételezés és betáplálás – tavaly és idén” hónaponként (`havi_osszevetes`: `betaplalas`, `netto`). **Javítás:** az éves leolvasás óraállása (`eves_allas`) eddig az adott nap első elszámoló állását vette csatornától függetlenül (H-nál/napelemnél akár egy regiszterét) – most az 1.8.0-t. Minta otthon A1: előző év (2024/25) is generálva – jan. 2025: 370 / 45 / 325 kWh, jan. 2026: 350 / 50 / 300 kWh.
- **Szaldós átalány a nettóval összevetve:** a kártya „Átalány az időszakra … az átalányhoz képest” sora eddig a bruttó vételezést vetette össze; most a várható nettót (vételezés − az időszak várható betáplálása: a tavalyi ugyanazon napokból, ennek híján napelemes profillal – `napelem.idoszak_betaplalas`). Új sor: „Betáplálás eddig …, várhatóan … · nettó várhatóan …”; a csempék „Vételezés eddig / Várható vételezés”. Minta A1: +190 kWh → +0,1 kWh.
- **Javítás – mellékregiszter kezdőállása:** a betáplálás (2.8.0), a H téli/nyári és a zóna-regiszter kezdőállása a varázslóban nem adható meg; eddig 0 volt a beépítés napján (az azonos napi valódi állás helyett), így az első év betáplálása a teljes óraállás lett (12 310 kWh 2 440 helyett). Most a regiszter legkorábbi leolvasása (`modell.mero_motorba`).
- **Javítás – kézi éves elszámoló ellenőrzése:** részszámlás fióknál a kézi elszámolón a levonás utáni fizetendő áll; a teljes díj ehhez adva az időszak részszámlái (`szamlak.szamla_teljes_dija`, forrás „fizetendo+reszszamlak”). Eddig hamis „103 818 Ft-tal kevesebb” eltérés (Minta víz). A diktálásos havi kézi számlák változatlanok.
- **Fizetési határidő kézi számlához:** új mező a `hu_rezsi.szamla_rogzites`-ben és az Új számla ablakban; a már rögzített kézi számláknál a Számlák listában utólag is megadható (`hu_rezsi/hatarido`). Eddig kézi számla sosem lett „nyitott” vagy „lejárt”.
- **Minta otthon (bemutató/teszt):** egyéves generált adat – A1 szaldós napelem + átalány, H diktálás, gáz és víz átalány (locsolási almérővel), kézi számlák, befizetések, egy szándékosan hibás H-számla; ez hozta elő a fenti négy hibát.

- **Pénzügyi teljesítés (fizetve, dátum):** a számlák listájában (Részletek → Számlák) új „Fizetve” oszlop: pipa és a fizetés napja, kézzel rögzíthető (`hu_rezsi/fizetes`, `fizetes.py`); a Díjnet-integráció kifizetett számlái szerint magától („Díjnet”), a kézi bejegyzés erősebb. Fizetési határidő a számláról (MVM XML `fizhatarido`, PDF „Fizetési határidő”), különben a Díjnetből (pótlás: `hatarido_potlas`). Nulla/mínusz fizetendő (visszatérítés, közös folyószámláról rendezett részszámla, sztornó): „nincs fizetendő”. Figyelmeztetés: az utolsó 90 napban lejárt, ki nem fizetett számlák. A számlakimutatásban „!” jel és a cella részleteiben határidő/fizetve; az éves kimutatásban „Fizetve” oszlop és „Befizetések – az év számlái” (fizetendő, fizetve, nyitott, jóváírás). **Javítás – folyószámla-tételek:** a késedelmi kamat sorában a „számla(k): …” sorszámai nem összegek (845900000005: kamat 15 Ft, nem 846 703 345 365); a fájlnév nélkül rögzített számlák is pótolva (`folyoszamla_potlas` 3).
- **Éves elszámolási kimutatás (A1, H):** új „Éves elszámolási kimutatás” a villanyfiók kártyáján és a Részletekben: a két éves leolvasás (vagy kezdőállás és éves leolvasás) közötti év a **mérőállások** és a díjszabás szerint – számlánként (aug. 1-jei tételhatárral) egész kWh-ra kerekített, az éven belül halmozott keret (sávkorrekció), alapdíj a hónap 1-jei szerint, H-nál téli/nyári regiszterrel – szembeállítva az elszámoló számlákkal; összesítő, számlánkénti tábla, megállapítások (kiszámlázatlan fogyasztás, regisztercsere, téves sávkorrekció, le nem vont részszámla), a még nem számlázott rész, évválasztó, nyomtatás/PDF (A4 fekvő), reklamáció-tervezet. Új számlaolvasó: `szamlak.mvm_tetelek` (régi és új MVM-formátum, XML-számlánál a PDF-párból; levont részszámlák a régi formátumban is), egyszeri pótlás (`tetel_potlas`). Ellenőrzés: Kertes ház A1 2025/26 – 5 számla forintra, 846900000006: 1 201 kWh kiszámlázatlan (63 188 Ft), 845900000005: téves sávkorrekció (1 754 Ft); H 2026: regisztercsere (−1 678 Ft), 845500000004 nincs levonva. `kimutatas.py`, `hu_rezsi/eves_kimutatas`.
- **Az éves leolvasás külön számlát zár (diktálás szerint számlázott átalányos fióknál is):** a következő számla a legutóbbi számla után az éves leolvasás napjáig tart (MVM, Kertes ház A1 2025: 09-10 – 10-01), a 20 napon belüli diktálás kimarad (`motor/kovetkezo_szamla`: `evhatar`, min. 20 nap); ha a leolvasás már megvolt, az addigi rész „még nem érkezett számla” a valódi állással, a kártya a leolvasás másnapjától számol. A „még nem érkezett” időszak diktálásos fióknál a számla szerinti „előző leolvasás másnapja – leolvasás napja”. Diktálásos időszak egy számla akkor is, ha átnyúlik a következő hónapba (nem „negyedéves”). Kertes ház A1: 09-10 – 09-29, 111 kWh (eddig 09-10 – 10-11 egyben, az éves határon át).
- **Validálás strukturáltan (Krissz55555 javaslata):** a `szamlaval_egyezik` állapothoz kötelező `validalas` lista – számlacsoportonként szolgáltató/elosztó, elszámolási mód, számlatípusok, időszak, számlák / forintra egyező, legnagyobb eltérés; HMKE-nél `hmke: szaldo | brutto` is. A betöltő ellenőrzi; a panel Díjszabás-buborékában „Validáló számlák”. Kitöltve: A1 (Városi lakás diktálás 14/17, Kertes ház átalány 14/19), H (Városi lakás 10/17), gáz lakossági (Kertes ház 1/3, ±8 Ft), mérő nélküli gáz (8/8), MOHU (9/9), DAKÖV (18/20).
- **Új fiók az első számla előtt (birtokba vétel → éves leolvasás → diktálás):** a Mérőállás ablakban új **„Éves (elszámoló) leolvasás”** jelölő (eddig a panelről nem lehetett évkezdetet rögzíteni; egy már rögzített állás utólag is megjelölhető). Új fiókbeállítás: **Diktálási ablak** (pl. `8-14`), amíg nincs számla, amely közli. A diktálásos időszak legalább 20 napos maradt (valódi számlák igazolják: Kertes ház A1 2024/2025 – az éves leolvasás után az októberi diktálás kimaradt, a számla 10-02 – 11-10/11; Városi lakás H 2025: 10-15 – 11-15). A megadott „következő éves leolvasás” teljesültnek számít, ha ±31 napon belül éves leolvasás van rögzítve (a következő onnan egy év). Kártya: *Kezdőállás*, *Éves leolvasás* óraállással, *Következő éves leolvasás*, *Diktálás: okt. 8–14.*, és **„Az első számla”** magyarázó doboz. Otthon A1: még nem érkezett szept. 10. – 29. (111 kWh), folyó időszak szept. 30. – nov. 14., következő éves leolvasás 2027. szept. 29. (2026. okt. 1.).
- **Javítás – sávkorrekció a folyó időszakban:** levonás csak valódi túllépésnél (a teljes időszak keretével is túl); az eltelt napok kereténél gyorsabb fogyasztás még nem túllépés (Otthon: „−30 kWh” eltűnt, Kertes ház A1 eddig 6 797 → 5 617 Ft; a várható nem változik).
- **Havi átlag rövid/hosszú időszaknál:** a hónaptól lényegesen eltérő (25–35 napon kívüli) egyhavi időszak várható díja havira arányosítva, az alapdíj egyszer (Otthon: 7 577 → 15 169 Ft/hó); a kártyán „havi átlagban kb.”.
- **Számla-ellenőrzés („könyvvizsgálói” réteg, `ellenorzes.py`):** minden elszámoló számla összevetve a saját méréssel és a számla saját adataival; talált hibák az összesítőben forint-hatással: *nem kiszámlázott fogyasztás* (a mérősorok szerint több fogyott, mint amennyit kiszámláztak – pótszámla várható), *felcserélt regiszterek* (H: téli/nyári fordítva – reklamálható), *eltérés* (tájékoztató). **Reklamáció-tervezet** (levél a számla adataival, másolás, nyomtatás/PDF) és **Rendezve** jelölés (`hu_rezsi/ellenorzes_dontes`). Kertes ház: A1 846900000006 – 1 201 kWh nincs kiszámlázva (~63 157 Ft), H 847900000007 – regisztercsere (1 674 Ft).
- **Közös MVM-folyószámla:** a számlaolvasó kiolvassa a folyószámla-tételeket (*Egyéb fizetendőt csökkentő tétel*, *Túlfizetés*), az egyenleget, a kiszámlázott mennyiséget, H-nál a téli/nyári kiszámlázott mennyiséget és a felhasználó adatait (meglévő számlákra pótolva). A költség (utolsó 12 hónap, befizetés, egyenleg) a **számla saját értékével** számol, nem a másik fiók jóváírását is tartalmazó fizetendővel (Kertes ház H: −21 165 → 26 964 Ft). Az összesítőben „MVM folyószámla” sor: egyenleg a legutóbbi számla szerint, és a talált hibák kijavítása utáni becslés (Kertes ház: −7 382 → kb. +54 101 Ft).
- **Javítás – H-regiszter hézagkitöltése:** két leolvasás között szenzoradat nélkül a regiszter csak a saját idénye napjain nő (`motor/szamlalo.idenyre_szoritva`); eddig a nyári regiszter 349 kWh-jából 133 kWh télre, piaci árra került (Kertes ház H elszámoló: 28 791 → 24 299 Ft, a helyes díj).
- **Átalányos, de diktálás szerint számlázott fiók = diktálásos kártya:** ha az utolsó két számla elszámoló (vagy 120 napon belül diktáltál), a kártya időszaka a legutóbbi számla utántól a diktálásig tart, *Eddig/Várható* (= a következő számla) és a keret erre számol; az átalány csak tájékoztató sor („most nem ezt számlázzák”); *Havi fizetendő (átalány)*, *Ha ma lenne az elszámolás*, éves egyenleg és az éves ráfizetés-figyelmeztetés nincs (havonta elszámoló jön, éves ráfizetés nem gyűlik). A Havi átlag is a mért díjjal számol. Kertes ház A1: a hamis „−75 985 Ft éves ráfizetés” eltűnt; szept. 10. – okt. 11., várható 9 625 Ft.
- **D tarifa elemzés csak, ha van értelme:** a gomb csak akkor látszik, ha az elmúlt 12 hónapban volt kereten felüli fogyasztás (a D tarifa csak azt árazza másképp; enélkül minden sor 0 lett volna – pl. Városi lakás A1).
- **Értelmezhetőbb kártya:** az *Eddig* csak a már elmúlt hónapfordulók alapdíját tartalmazza (nem a jövő hónapét), szenzor nélkül „becsült” jelzéssel; a *Várható* idényszakos díjszabásnál (H) a másik idényre eső napokra a tavalyi ugyanazon napok fogyasztását veszi (télen a H-kör a nyárinak többszöröse – Városi lakás H: 627 → 1 257 Ft); a *Ha ma lenne az elszámolás* csak átalányos fióknál (havonta elszámolt fióknál a még nem érkezett számlát ismételte).
- **Várható számla tételesen:** a kártya „Számlák” sorában és a számlakimutatás narancs celláinál „tételesen ›”: számlaszerű tájékoztató bontás a még nem érkezett számlára – tételenként fogyasztási időszak, mennyiség, nettó egységár, nettó érték, ÁFA, bruttó (energiadíj kedvezményes / keret feletti, H téli/nyári, rendszerhasználati díj, csatornadíj, alapdíj), alul nettó összesen, ÁFA, bruttó (várható fizetendő). A motor szeletei tételsorokat is adnak (`hu_rezsi/varhato_tetelek`).
- **Javítás – H-tarifa nyári alapdíja:** nyáron az A1 havi alapdíja kerül a számlára (nettó 121 → bruttó 154, mint a számlán; eddig 155). Városi lakás H: 17 számlából 12 forintra (eddig 10).
- **Mérőállás H-nál:** csak 1.81 és 1.82 (mint az MVM alkalmazásában), az 1.8.0 = összegük; a listában regiszter-címke és idény szerinti szűrés.
- **Javítás – mért fiók következő számlája:** ha egy lezárt időszakról még nem jött számla, az a következő számla (a lezárt díjával); a folyó időszak becslése az azutáni hónapra kerül. A „még nem érkezett” felismerés az előző számla utolsó napját (= a lezárt időszak első napja) már nem veszi átfedésnek. Városi lakás: okt. 9. körül A1 2 372 Ft, H 701 Ft (eddig a folyó időszak 3 195 / 451 Ft-ja).
- **Jóváhagyásos számla-befogadás:** a számlamappába érkezett új számla előbb jóváhagyásra vár: a panelen előnézet (a számla díja a saját méréshez képest, figyelmeztetés nagy eltérésnél / ellentmondó állásnál, előtte–utána táblázat, átvett mérőállások), **Jóváhagyás** / **Elvetés** (`hu_rezsi/fuggo_dontes`). A panelről feltöltött számla azonnal rögzül.
- **A következő számla – közös motor-szabály** (`motor/kovetkezo_szamla.py`): a legutóbbi számla utolsó napja utántól a következő diktálásig (ablak nélkül az ütem szerint), a saját mérésből kivetítve; átalányos fióknál, ha diktálás szerint számláznak (utolsó két számla elszámoló, vagy 120 napon belül diktálás). Kertes ház A1: szept. 10. – okt. 11., ~8 260 Ft.
- **Javítás – havi átalány:** a „Havi fizetendő (átalány)” és az éves egyenleg hátralévő részszámlái valóban havi összeggel (eddig a folyó, akár 46 napos időszak összegével: Kertes ház A1 20 650 → 13 654 Ft/hó, éves egyenleg +1 695 → −75 261 Ft).
- **Újraszámolás (2026-10-05):** minden fiók lezárt időszakai újraszámolva, számla-összevetés: Kertes ház A1 19/14 forintra, Városi lakás A1 17/14 (±2 Ft), H 17/10 (±24 Ft), víz 13/11, szemét 8/8, Városi lakás gáz 8/8.
- **Várható (még nem érkezett) számlák:** a számlakimutatásban narancs „várható” sorok (saját mérés, diktált állás, átalány, fix díj, közelgő elszámolás – a várható kelte hónapjában, jövő hónap is), lábléc: beérkezett / várható / együtt; CSV, nyomtatás, mobilos PDF is. A kártyákon és az összesítőben minden becsült fizetendő azonos narancs jelölést kap. Mért fióknál a „következő számla” a folyó időszak mért, előrevetített díja (nem a legutóbbi számla összege).
- **Mérőállás ablak:** a mezők a legutóbb rögzített állásokkal indulnak (csatornánként); H-nál elég egy mezőt átírni (1.8.0-ból a futó regiszter, regiszterből az 1.8.0); a Mentés csak változás után aktív.
- **H-tarifa regiszterek a számlákból:** az MVM-számla két mérősora (első 1.82 nyári, második 1.81 téli; tisztán téli/nyári időszakban a fogyasztással ellenőrizve) a h_nyari/h_teli csatornára kerül, importkor és egyszeri pótlással (Városi lakás H: 38 állás 2024-10 óta). Kertes ház H 2026-08-08: a telefonos diktáláskor felcserélt regiszterek javítva (téli 474, nyári 349).
- **Számlák kimutatása – mindig a fizetendő:** kikerült a Fizetendő/Számlaérték kapcsoló; a táblázat, az összesen, a CSV és a PDF a fizetendőt mutatja (a ténylegesen kifizetett összeg). A számlaérték nem adható össze: az elszámoló (pl. H-tarifa félév) számlaértéke a korábbi havi számlákat is magában foglalja. A számlaérték a cella részleteiben tájékoztatásként marad. Fájlnév: `<otthon>_számlák.csv/pdf`.
- **Számlák kimutatása – többhavi elszámoló:** a cella részleteiben a számlaérték mellett az is áll, hány hónap és mekkora elszámolt mennyiség (kWh, m³) díja, és mennyit vontak le belőle (részszámlák, túlfizetés) – pl. Városi lakás H 2025-05: a teljes téli szezon, 6 hónap, 496 kWh, 11 689 Ft, ebből 10 197 Ft levonva → 1 492 Ft. Az elszámolt mennyiség egyszeri pótlással a régi (13 hónapnál régebbi) számlákra is (`mennyiseg_potlas`).
- **Munkarend rendelet szerint (A2):** saját munkaszüneti-nap számítás (Mt. 102. §, húsvét/pünkösd) és rendeletenkénti áthelyezés-tábla forrással (2024–2026; `motor/munkarend.py`); a `holidays` csomag csak tartalék, a manifestből kikerült (régi változata 2026.01.02-t nem ismerte – Krissz55555 észrevétele).
- **Díjszabások forrása, érvényessége, ellenőrzöttsége:** új `ellenorzes` (állapot, dátum, mivel) és opcionális `ervenyes_ig` mező minden verzión, betöltéskor ellenőrizve; a Részletekben „Díjszabás” blokk.
- **Számla-összevetés:** új `hu_rezsi.szamla_osszevetes` szolgáltatás – valódi számlák vs. számítás, forintra. A számlákról a bruttó számlaérték és a levont részszámlák is tárolódnak (MVM XML/PDF, DAKÖV), a meglévőkre egyszeri pótlással. Jelentés: `docs/ellenorzes/szamla_osszevetes_2026-10-04.md`.
- **Számla-összevetés fix díjas fióknál** (hulladék, gázmérő nélküli gáz): állandó számlálóval, mérés nélkül; az MVM gáz-PDF régebbi nyomatán a számlaérték a „Bruttó számlaérték összesen” sorból (újrapótlással). Városi lakás gáz 8/8, Kertes ház szemétszállítás 9/9 számla forintra.
- **Gázmérő nélküli átalány számlái:** új MVM gáz-PDF-beolvasó (XML nélkül, `mvm_gaz_szoveg`: sorszám, kelte, elszámolási időszak, fizetendő, számlaérték, elszámolt MJ/m³); a varázsló gázmérő nélküli fióknál is kéri a számlamappát és a számlázási ütemet; a többhavi számlázás időszaka a számlák szerint (`szamlazasi_eltolas`: MOHU utólagos −3, mérő nélküli gáz a negyedév közepén −1); a kártyán negyedéves díj az időszakkal és a számla napjával. Városi lakás gáz: 8 negyedéves számla (2024 Q4 – 2026 Q3, mind 3 475 Ft).
- **Locsolási almérő egész évben (DAKÖV):** a számlák szerint idényen kívül is levonódik a csatornadíjból – a `viz/dakov` díjszabásból kikerült az idénykorlát (az egyedi víz-sablonban `almero_idoszak` maradt), az almérőre egész évben rögzíthető állás. Kertes ház víz: 20 számlából 18 forintra.
- **Víz alapdíj a hónap 1-jei szerint (DAKÖV):** a `viz/dakov` alapdíja `idoszakonkent` (számlával ellenőrizve: 09.26–10.22 → 1 hónap). **Javítás – hónap végi állás:** a hónap utolsó napjára eső, számlából átvett állás nem tolódik a nap végére (csak a saját diktálás). Kertes ház víz: 20 számlából 16 forintra (előtte 1).
- **Lezárás fix díjas fióknál (hulladék):** a díj a lezárás napjáig jár (töredék negyedév); a hátralévő számlák az ütem szerint (a lezárás előtti negyedév teljes összeggel), majd a végszámla a töredék időszakról – a kártyán a napjával és összegével; a megérkezése után nincs több esedékes számla. A lezárt fiók végszámlája a háztartás esedékes összegében is szerepel.
- **Tört év:** új opcionális fiókmező „A szolgáltató következő éves leolvasása” (beköltözés, évközben induló szolgáltatás): ha a számlán nincs közölt időpont, ebből a következő elszámolás, az átalányos éves egyenleg időszaka és a részszámlák száma; legfeljebb 12 hónap + 1 hónap a kezdőnaptól.
- **Elszámolási év legfeljebb 12 hónap (+ 1 hónap tűrés):** kimaradt éves leolvasásnál (és éves leolvasás nélkül a kezdőnaptól) az évfordulón virtuális évhatár – a keret nem csúszik át a következő évbe.
- **Mérőcsere a panelen:** a Mérőállás ablak *Mérőcsere* kapcsolója (régi mérő záró, új mérő kezdő állása, gyári szám; H-nál a két regiszter is, víznél az almérő). A `hu_rezsi.merocsere` ellenőrzi a záró állást a régi mérő leolvasásaihoz, H-regiszterekkel bővült, és *visszavonas* kapcsolóval az utolsó csere törölhető (ha az új mérőn még nincs leolvasás).
- **Fiók lezárása (végelszámolás):** új `hu_rezsi.fiok_lezarasa` szolgáltatás és ⋮ menüpont (költözés, lemondás, szolgáltatóváltás): végleolvasás a lezárás napján, a számolás ott megáll, az utolsó időszak lezárul, a kártya „Lezárva” jelzést és **Végelszámolás**t mutat (mért díj − befizetések), előrejelzés, diktálás és mérőállás-rögzítés nélkül; a lezárás hónapja után a fiók kimarad a havi összegekből. Visszavonható.
- **Kényszerített évkezdet:** új `evkezdet` kapcsoló a `hu_rezsi.leolvasas_rogzites`-ben (pl. végszámla utáni új MVM-év – Kertes ház A1 2026.02.02.), és a kezdő óraállás (a mérő felszerelése) is mindig évkezdet; mindkettő a 10 hónapos szűrőtől függetlenül.
- **Keret számlánként kerekítve:** az összesített (halmozott) kedvezményes keret a számlázási időszakonként (diktálásnál diktálásonként, naptári elszámolásnál havonta) és aug. 1-jén tételenként kerekített részek összege, mint az MVM-számlán (díjszabás: `tetel_hatar: "08-01"`); diktálásnál az alapdíj hónap-1-jei a számla „másnaptól – diktálás napjáig” napjai közül. Kertes ház A1: 19 számlából 14 forintra (előtte 9), a maradék az MVM saját ±1 kWh-s korrekciós soraiból.
- **Gáz korrekciós tényező:** az elszámoló gázszámla XML-jéből a korrekciós tényező (pl. 1,018) és a végleges fűtőérték a tétel minden hónapjára; az elszámoló felülírja a részszámlák becsült havi értékét, más hónapra a legutóbbi elszámoló korrekciója számít (egyszeri pótlás a tárolt számlákból). Kertes ház éves gázelszámolók: +8 / +5 Ft (előtte −2 861 / −3 142 Ft).
- **Javítás – alapdíj:** havonta annyi alapdíj, ahány hónap 1-je esik az elszámolt időszakba (korábban időszakonként egy – a többhavi időszakokon, pl. az éves gázelszámolón kevés volt); H-tarifánál az alapdíj idényfüggő (télen 39,50, nyáron az A1 120,50 Ft-ja). Városi lakás: 34 számlából 24 forintra, mind ±24 Ft-on belül.
- **Kezdőnap/kezdőállás módosítása után a lezárt időszakok újraszámolódnak** (a régi és az új kezdőnap közül a korábbitól). Korábban a korábbra tett kezdőnap előtti hónapok nem zárultak le (pl. egy víz- és gázfióknál hiányzott a lezárt időszak).
- **Diktálás: lezárt időszak = két leolvasás között.** Tiszta diktálásos villanyfióknál (új időszakmód: `leolvasas`) minden mérőállás – a kezdő óraállás is – időszakhatár, a számlák elszámolt időszaka nem; a lezárt időszak az előző leolvasástól az utolsóig tart, fogyasztása a két állás különbsége (a számlától eltérhet). Az utolsó leolvasás után nincs havi „becsült” lezárás: az időszak a következő leolvasásig nyitott. A lezárt időszakok minden frissítéskor a leolvasásokhoz igazodnak (utólag rögzített vagy törölt állás után is). Javítva: a városi lakásban hiányoztak a lezárt időszakok, egy új fióknál a kezdőállás és az első diktálás közti időszak helyett egy hibás, 2 napos lezárás jött létre.
- **Elszámolási módok tisztázása:** *távleolvasásnál* nincs diktálási sor, ablak és figyelmeztetés (a szolgáltató olvas le). *Átalánynál* nincs „Fizetendő eddig”; a fizetendő a számlázási ütemre számolva és megnevezve (*Havi* / *Kéthavi* / *Negyedéves fizetendő (átalány)*, kéthavinál 2 × havi). Ha a legutóbbi számla elszámolt időszaka után diktált állás van, az **egyszer** felülírja az átalányt: „Következő számla (diktálás alapján)” = a diktált fogyasztás díja, ez kerül az esedékes összegbe is; az azutáni számla újra átalány. Átalányszámlánként **„számla alapján”** mérőállás-bejegyzés (a mérő utolsó valódi állása + az azóta számlázott átalány-mennyiségek: villany kWh, gáz m³, víz ivóvíz m³) – tájékoztató, a számolást nem befolyásolja.
- **Kezdő óraállás = elszámolási origó:** a fiók létrehozásakor vagy módosításakor beírt kezdő óraállás (a kezdőnapon) éves elszámoló leolvasásként számít – innen indul az elszámolási év és a „Ha ma lenne az elszámolás”, amíg egy későbbi éves leolvasás át nem veszi –, és a Részletek → Mérőállások között „kezdő óraállás” bejegyzésként (★) látszik. Az üresen hagyott (szenzorból vett) kezdőállás nem origó.
- **Hosszú magyarázatok buborékban:** a fiókkártyán a két sornál hosszabb magyarázó sor helyett a megnevezése után ⓘ gomb, a teljes szöveg buborékban (ha már volt ⓘ, a meglévő magyarázat elé kerül); megnevezés nélküli sornál a „Név: …” eleje marad, végső esetben két sorra rövidül. Kirajzoláskor mérve, szélességváltáskor újramérve.
- **Számlák kimutatása:** az otthon összesítőjének jobb felső sarkában új gomb; ablakban táblázat az otthon minden fiókjának számláiról – sorok a hónapok (kelte szerint), oszlopok a fiókok (szolgáltatóval), sor- és oszlopösszeg; *Utolsó 12 hónap* vagy naptári év, *Fizetendő* / *Számlaérték*; elszámoló jelölés, cellára koppintva a számlák adatai. Nyomtatás (számítógépen világos A4 fekvő lap; telefonon/tableten – az eltérő mobilos nyomtatás miatt – letöltött PDF-fájl, a böngészőben előállítva, külső könyvtár nélkül) és CSV-letöltés (pontosvessző, UTF-8 BOM, Excel-barát); fájlnév: `<otthon>_<fizetendő|számlaérték>`. Új websocket: `hu_rezsi/szamla_kimutatas`.
- **D tarifa elemzés:** az A1 kártyáján a korábbi „D árszabással” blokk helyett egy „D tarifa elemzés” sor; rákoppintva ablak hónap- (a folyóval kezdve) és napválasztóval, negyedórás vonalas grafikonnal (A1 kék, D narancs; Költség / Halmozott / Egységár nézet), összesítéssel (A1, D, eltérés, súlyozott D-ár) és magyarázattal. Új websocket: `hu_rezsi/d_elemzes`. Naptári havi számolás: a hónap kerete (napi 6,91 kWh × napok) a hónap elejétől fogy, az átlépés negyedórájától (arányosan) A1 piaci ár, ill. D negyedórás ár; a grafikonon a „kedvezményes keretben” szakasz és az átlépés jelölve, az összesítőben a keret és az átlépés időpontja; választható számítás: **MVM szerint** (keret feletti mennyiség × a hónap teljes fogyasztásával súlyozott ár – ahogy a D-számla) vagy **átlépés szerint** (az átlépés utáni negyedórák saját árán). **Havi kimutatás** táblázat (folyó + 12 naptári hónap, átlépés időpontja, A1, D, eltérés, 12 havi összeg; sorra koppintva megnyílik). A „D árszabással – különbség (12 hónap)” szenzor szenzoros fióknál a 12 lezárt naptári hónapból (MVM szerint; attribútum: átlépés szerinti), 6 óránként háttérben. Szenzor nélküli fióknál a havi fogyasztás a mérőállásokból, egyenletes elosztással (≈); az utolsó mérőállás utáni hónap hiányos (‡), nem számít az összegbe.
- **D-árak negyedórásan, a folyó hónapra is:** az MVM-árlista negyedórás árai is tárolódnak; a még közzé nem tett napokra (holnap éjfélig) az ár a HUPX másnapi árából × MNB EUR-árfolyam + 13,70 Ft/kWh (az MVM képlete, a közzétett listával fillérre egyezik) – a korábbi „legutóbbi hónap súlyozott ára” becslés helyett. Ellenőrzés 3 óránként.
- **Negyedórás fogyasztás gyűjtése:** A1/D fióknál a forrás-szenzor 5 perces statisztikája óránként a saját tárba (`.storage/hu_rezsi_negyedek.<entry_id>`, ~15 hónapig), mert a recorder csak néhány napig őrzi.
- **Javítás – számla másolata:** ha a számlamappába egy már rögzített számla másolata kerül más néven (pl. `<sorszám>.pdf`), nem jelez „fel nem ismert fájlt”.
- **Számla részletei:** a Részletek → Számlák táblázatban egy sorra koppintva lenyílik a számla minden tárolt adata (típus, időszak, árszabás, elszámolt mennyiség, következő részszámla-mennyiség, következő leolvasás/diktálás, forrás, fájlnév, megjegyzés).
- **H-tarifa mérőállás egy ablakban:** a rögzítő H-nál az 1.8.0 (összes), 1.81 (téli) és 1.82 (nyári) állást együtt kéri (mint az MVM-diktálás), az összeset a kettőből kiszámolja, eltérésnél figyelmeztet; mindhárom külön csatornán tárolódik.
- **Javítás – MVM részszámla összege:** részszámlánál a „Bruttó számlaérték összesen” a befizetés, nem a „Fizetendő összeg” (az a közös folyószámla egyenlegét is tartalmazhatja – pl. 991 Ft-os H-részszámlán −47 138 Ft).
- **Javítás – éves évkezdet:** a számla belső vágása (pl. 07.31., a kedvezményes év fordulója) nem jelölődik többé éves elszámoló leolvasásnak; évkezdet csak olyan elszámolási leolvasás lehet, amely legalább ~10 hónappal az előző után van (egy évközi végszámla/sztornó „Leol” állása nem).
- **Hónap végi diktálás:** naptári havi fióknál a hónap utolsó napjára rögzített saját (kézi) állás a hónap zárása (a nap vége); hónap közben induló fióknál a töredék első hónap is lezárul. Új (még számla nélküli) fióknál a 120 napon belül lezárt időszakok mind „még nem érkezett” számlaként jelennek meg.
- **Még nem érkezett számla:** fogyasztás szerinti fióknál a lezárt (az elmúlt 45 napban zárult) időszak, amelyre még nincs számla, becsült összeggel megjelenik a kártyán és az otthon esedékes számlái között (összegben és szenzorban is), amíg a számla meg nem érkezik.
- **Javítás – gáz sávkorrekció:** gáznál a ki nem használt keret csak előre vihető át (MVM GYIK), a korábbi túllépést a későbbi keret nem írja jóvá visszamenőleg (díjszabás: `visszamenoleges: false`). A folyó időszakban a halmozott keret csak az eltelt napokig jár (villanynál is). Korábban egy túllépéses diktálás után a következő hónap „eddig” összege nagy mínuszba fordult.
- **Gáz – éves keretcsík:** diktálásnál és átalánynál is az éves keret (63 645 MJ), az év elejétől ténylegesen felhasznált mennyiséggel (szenzorból vagy a rögzített mérőállásokból); diktálásnál alatta a számla havonta súlyozott kerete. Gázmérő nélküli átalánynál egyszerű kártya: havi és éves díj, a számlázás alapja táblázatban (szobaszám, tűzhely, MJ/hó, egységár a díjszabásból, nettó + ÁFA).
- **Panel – mindig a friss változat:** a panel egy kis betöltőn át indul, amely a valódi panelfájlt (`frontend/rezsi-panel-fo.js`) a módosítási ideje szerint tölti be – a mobilalkalmazás gyorsítótára nem ad régi változatot. A ⟳ gomb és a háttérből visszatérő alkalmazás új változatnál újratölti az oldalt.
- **Gáz – fejléc:** a gázszámlából (XML mellé a PDF) a következő leolvasás, az elszámolt mennyiség (m³, MJ) és a következő részszámla becsült mennyisége is beolvasódik (tárolt számlákba pótlással). A fejlécben: éves és következő leolvasás, átalány m³/hó és Ft/hó, számla szerint elszámolt. Minden kártyán: „Éves leolvasás” és „Következő leolvasás” külön sorban; elmaradt számlánál „esedékes volt … – még nem érkezett meg”.
- **Villany – fejléc és tiszta lap:** a fejlécben külön sorban az éves leolvasás, a következő elszámolás, a diktálás (víznél és villanynál is); átalányos villanynál az átalány alapja (kWh/hó, Ft/hó), alatta a legutóbbi számla szerint elszámolt kWh (részszámlán „Elszámolt mennyiség”, elszámolón a mérőállásokból). A „Ha ma lenne az elszámolás” az éves leolvasástól indul – az előző év számlái nem számítanak bele.
- **Villany – közös éves leolvasás egy otthonban:** az MVM-számla „Következő leolvasás várható időpontja” is beolvasódik (a tárolt számlákba egyszeri pótlással, újraolvasás nélkül). Ha az otthon bármelyik villanymérőjén van ebbe az időszakba eső mérőállás, az lesz minden villanyfiók elszámolási évének kezdete (keret-halmozás, éves egyenleg), a következő elszámolás egy évvel később. A kártyán „Éves leolvasás: … · következő elszámolás: … körül”, illetve a közölt leolvasási időszak.
- **Panel:** a H-tarifa téli/nyári táblázata diktálásos fióknál is három oszlopos (a Ft a kWh alatt), nem lóg ki.
- **Szemétszállítás (fix díj):** a kártyán csak a számla hónapjában „Ebben a hónapban fizetendő”, máskor „Esedékes: <hónap>” az összeggel szürkén, dőlten; a „Havonta” mező megszűnt. A háztartás havi összegeiben (panel és szenzorok) csak az esedékesség hónapjában, a teljes összeggel.
- **Panel – fiókkártya fejléce:** a szolgáltató, a számlázási ütem, az elszámolás, a következő leolvasás/diktálás és a számla szerinti mennyiség az ikon melletti keskeny oszlop helyett teljes szélességben, tagolt sorokban. Víznél a lezárt számlázási időszakban a fizetendő és a fogyasztás egy sorban.
- **Víz – almérő csak a locsolási idényben:** a locsolási almérő levonása a csatornadíjból csak május 1. – szeptember 30. között (díjszabás-szabály `almero_idoszak`; az időszak a határokon kettéválik). Azon kívül az almérő fogyasztása nem vonódik le és nem számolódik (bontásban 0 m³), és az almérőre mérőállás sem rögzíthető (a panel nem kínálja, a szolgáltatás elutasítja; az október 1-jei záró állás még rögzíthető).
- **Víz – éves elszámolás a számla szerint:** a DAKÖV-számla aljáról a „Következő leolvasás várható időpontja” (éves elszámolás) és a „Következő diktálás / mérőállás bejelentés” időszaka, a tetejéről az „Elszámolt mennyiség” (ivóvíz, csatorna) is beolvasódik. Az elszámolási ciklust (éves/féléves) a program a következő leolvasásból veszi (a beállítás helyett), ebből a következő elszámolás dátuma, az éves egyenleg időszaka és a részszámlák száma (kéthavi számlázásnál 5). A kártya fejlécében: leolvasás, diktálás, számla szerinti elszámolt mennyiség; a diktálási időszak előtt egy héttel figyelmeztetés. Víznél az „Átalány az időszakra” és az átalány Ft/nap sorok elmaradnak.
- **Víz egész m³-ben:** a vízdíj és a csatornadíj (az almérő levonása is) egész m³-re lefelé kerekített óraállások különbségéből számol, ahogy a szolgáltató számláz (új díjszabás-szabály: `mennyiseg_egesz`). A számlázási ablak díjbontása a számlázott mennyiséget mutatja, mellette a mértet.
- **D (dinamikus) árszabás:** új `villany/d` díjszabás – a keretig az A1 kedvezményes ára, felette a hónap órás fogyasztásával súlyozott rugalmas egységár. Az árakat az MVM havonta közzétett negyedórás árlistájából (HUPX × MNB + 13,70 Ft/kWh kereskedői díj) a Rezsikövető magától letölti és tárolja; a még közzé nem tett napokra a legutóbbi hónap súlyozott árával becsül. Az elszámolás mindig naptári havi.
- **„Mi lenne D-n?”** minden A1 fióknál: a panelen és új szenzorban („D árszabással – különbség (12 hónap)”) mennyivel kerülne többe/kevesebbe D-vel a folyó időszak és az elmúlt 12 hónap. Szaldós napelemnél figyelmeztet, hogy a D nem választható.
- **Gázmérő nélküli átalány** (új díjszabás „Földgáz – gázmérő nélkül”): ahol nincs gázóra, csak gáztűzhely, havi fix mennyiség a szobaszám (1–4, félszobával) és a tűzhely (2 lángú, 3–4 lángú, 4 lángú elektromos sütővel, 5+ lángú, garzon) szerint az MVM-táblázatból (Átalány_országos_2023/1), × 2,465 Ft/MJ nettó; keret nélkül, fix díjas fiókként (havi díj, nincs mérő, nincs elszámolás).
- **Dinamikus fiók-varázsló:** új „Elszámolás” lépés a díjszabás kiválasztása után, csak az ahhoz tartozó kérdésekkel (villany: elszámolás módja; gáz/víz: fizetés módja, időszak; keret-kapcsoló csak kerettel rendelkező díjszabásnál; gázmérő nélkül csak szobaszám és tűzhely, utána kész). A „havi elosztás szenzora” csak gáznál és víznél. Területhez kötött díjszabás (B Komfort, B GEO) más szolgáltatóval hibaüzenetet ad. Díjszabás-váltáskor a már nem érvényes mezők mentéskor törlődnek. Gáznál az alapértelmezett díjszabás a lakossági.
- Verzió: a 2.0.0b11 fejlesztései ezzel együtt **2.1.0**.

### Korábbi 2.0.0b11-es tételek – kedvezményes keret: A1, B, H nyári

- **Javítás – B (vezérelt) tarifa kerete:** a vezérelt mérő külön felhasználási hely, saját 2 523 kWh/év kedvezményes kerettel; felette lakossági piaci ár (bruttó 60,935 Ft/kWh a rendszerhasználati díjjal, nettó energiadíj 31,80 Ft/kWh). Eddig tévesen keret nélkül, minden kWh-t kedvezményes áron számolt. A B fióknál újra megjelenik a „Hátralévő kedvezményes keret” szenzor.
- **Javítás – sávkorrekció a B-n és a H nyári (1.82) regiszterén is:** eddig csak az A1-nél halmozódott a keret. Most mindhárom kerettel rendelkező villanytarifán az elszámolási évben halmozódik. H-nál csak az idényen kívüli napok és fogyasztás számít; a fűtési idény (okt. 15. – ápr. 15.) téli H-áras fogyasztására nincs keret, és a keretbe sem számít bele (egyregiszteres H-mérőnél is).
- **Árak az MVM hivatalos árlapjáról** (VE_Lakossági_Árak_2025/1), mind a négy elosztói területre: A1 kedvezményes energiadíj E.ON / OPUS TITÁSZ 4,39, ELMŰ 5,11, MVM Émász 4,94 (eddig bruttóból visszaszámolt közelítések); B Démász 1,90, E.ON / OPUS TITÁSZ 2,34, ELMŰ 2,05, MVM Émász 1,68 (eddig mindenhol az ELMŰ-s 2,05); H téli energiadíj és a 16,18-as rendszerhasználati díj külön tételként (eddig összevont, visszaszámolt ár). Az „ELMŰ-ÉMÁSZ” szolgáltató neve „MVM Émász” lett (a kulcs nem változott). Kézikönyv: területenkénti ártáblázat.
- **A2 regiszter-szenzorok nélkül is:** a fogyasztás-szenzor órás statisztikájából órára pontosan bontja csúcsra és völgyre (völgy munkanapon 22–06, nyári időszámításban 23–07, hétvégén, ünnepnapon és áthelyezett pihenőnapon egész nap; a ledolgozós szombat munkanap – `holidays` csomag, új függőség). Órás adat híján az órák arányából becsül. A csúcs és a völgy külön tételsoron, a saját árán; a panelen csúcs/völgy táblázat.
- **Új villanytarifák az MVM árlapjáról:** **A2** kétzónás (csúcs / völgy regiszter-szenzorral – új fiókmezők –, saját kedvezményes árral zónánként, a 2 523 kWh-s keret a mérési pontra közös, a zónák között fogyasztásarányosan, sávkorrekcióval; a panelen csúcs/völgy táblázat), **B Komfort** (vezérelt, 12 óra; saját keret, felette piaci ár) és **B GEO** (keret és piaci ár nélkül). A mérőállás-rögzítőben a H és az A2 regiszterei is választhatók.
- **Gáz – kedvezményes keret a fizetés módja szerint** (MVM lakossági rezsi GYIK – földgáz): fogyasztás szerinti (diktálásos) fióknál a 63 645 MJ/év keret **havonta súlyozott** (2024.08.01-től rögzített MVM-táblázat: január 12 365 … július 512 MJ/hó), a számla napjai szerint, és a **kedvezményes évben (aug. 1. – júl. 31.)** halmozódik (sávkorrekció; az évfordulón a szelet is kettéválik, ahogy a számla). Részszámlás (átalányos) fióknál a keret éves, mint eddig. A panel keretcsíkja diktálásnál az e havi számla keretét, átalánynál az egész évet mutatja (év eleje óta felhasznált / teljes éves keret).
- **Gáz díjszabások az MVM árlapjáról** (Gáz_2026/2): lakossági 20 m³/h alatti mérő (A1; piaci ár 17,324 Ft/MJ nettó, eddig visszaszámolt 17,3239), **új:** 20 m³/h és afeletti mérő (B1: 1,943 Ft/MJ, alapdíj 14 633 Ft/(m³/h)/év × a mérő teljesítménye – új fiókmező) és **fogyasztói közösség** (A3: 2,373 Ft/MJ, keret (lakásszám + 1) × 63 645 MJ társasháznál, lakásszám × családi közösségnél – új fiókmezők).
- **Elszámolási év pontosítva a leírásokban:** az éves elszámoló leolvasástól a következő éves elszámoló leolvasásig tart; a keret csak ezen belül csoportosítható át, a következő évre nem vihető át. README, kézikönyv (új 6.3 fejezet: B tarifa), INTEGRACIO.md, panel-súgó és díjszabás-megjegyzések javítva.

## [Fejlesztés] Rezsikövető 2.0.0b10 (2026-10-02, nem kiadott) – kiadás előtti átnézés

- **Javítás – szenzor nélküli fiók előrejelzése:** az utolsó leolvasás után az „eddig” és a „várható” fogyasztás 0 volt (a kártya csak az alapdíjat mutatta). Most az utolsó, legalább 20 napos leolvasási szakasz napi ütemével becsül, „becsült” jelöléssel. Szenzoros fióknál nincs változás.
- **Javítás – lezárt időszakok újraszámolása:** egy a kezdeten átnyúló régi (pl. v1-ből átvett) időszak bennmaradt, és átfedett az újakkal (Részletek, CSV-export). Most az ő elejétől számol újra – se átfedés, se hézag.
- **Javítás – automatikus kezdőpont:** ha a kezdőnapra nincs statisztika, de későbbre van, a legkorábbi napi statisztikától indul (nem a mostani értéktől).
- **Javítás – mérőállás rögzítése:** számláló-szenzoros automatikus kezdésnél az első valódi leolvasást nem utasítja el „kisebb, mint a kezdőállás” hibával.
- **Javítás – HA 2027.8 kompatibilitás:** a megszűnő `device_registry.async_get_device` helyett a bejegyzés eszközei közül keresi a fiók eszközét.
- A lezárt időszak mennyisége 3 tizedesre kerekítve tárolódik (eddig 28 tizedes).
- **Gyorsabb HA-indulás:** induláskor az első számolás a háttérben fut (a recorder ilyenkor terhelt), nem tartja fel a HA indulását; a számolások sorban futnak (zár), hogy ne módosítsák egyszerre a tárolt adatot.
- A „Hátralévő kedvezményes keret” szenzor csak kerettel rendelkező díjszabásnál jön létre (víznél, B tarifánál eddig állandóan elérhetetlen volt; a meglévő ilyen entitás törlődik). A H-tarifa nyári kerete is számít.
- Angol fordítás: a beállítási mezők magyarázó szövegei.

## [Fejlesztés] Rezsikövető 2.0.0b9 (2026-10-02, nem kiadott)

- **Automatikus kezdőpont** (Krissz55555 javaslata): a kezdőnap és a kezdő óraállás opcionális. Üresen hagyva: a szenzor HA-statisztikája a kezdőnapra (üres kezdőnapnál a folyó elszámolási időszak elejére) – így az egész folyó időszak rögtön számolható; ha nincs statisztika, a szenzor mostani értéke a mai nappal, és a kártya kiírja, hogy a költségkövetés ettől indul. A kézzel megadott érték mindig nyer. Nincs többé mesterséges 0 kWh óraállás (eddig az üres mező 0 lett, mérőóra-állás szenzornál ez az első napon a teljes óraállást fogyasztásnak vette). Amíg a szenzor nem ad értéket, a fiók „várakozás…” állapotban van, és újrapróbálja.
- Számláló típusú szenzornál (pl. Shelly összes energia) az automatikus kezdőállás az első valódi leolvasáskor óraállásra igazodik.
- Javítás: számláló típusú szenzornál, ha a szenzor előzménye a kezdőnap után indult, egyetlen szenzorpont sem került át; most a szenzor első értékétől számol.
- Ha a fiók beállításaiban utólag kiürítik a kezdőállást, újra automatikusan meghatározza.

## [Fejlesztés] Rezsikövető 2.0.0b8 (2026-10-02, nem kiadott)

- **Javítás – hónap közben felvett fiók:** ha a mérő kezdőnapja a folyó időszak kezdete után van (pl. ma felvett fiók a mai óraállással), a fiók nem számolódott („nem számolható: …-01 00:00:00” figyelmeztetés). Most a kezdőnap előtti részre 0 a fogyasztás; a teljesen a kezdőnap előtti időszakokat továbbra sem zárja le.
- **Éves összevetés grafikon:** a fiókkártya fejlécében (📊) vagy a ⋮ menüben megnyíló ablak: havi fogyasztás vagy költség az előző év ugyanazon hónapjaival, tooltip, évválasztó, összesítés (azonos hónapok, eltérés %, előző év egésze), táblázat. A mennyiség a mérő szenzorából (leolvasásokhoz igazítva), ahol nincs, leolvasások közt elosztva (csíkozott: becsült); a költség a díjszámítás naptári hónapokra bontva. Új websocket: `hu_rezsi/osszevetes`. **Havi elosztás szenzora** (új, opcionális fiókmező): ritka (pl. éves) leolvasásnál a két leolvasás közti fogyasztást e szenzor napi alakja (pl. a kazán működési idejéből becsült gáz) + egyenletes alap (melegvíz, főzés) szerint osztja hónapokra; a végösszeg pontosan a leolvasások különbsége. Csak az összevetést érinti, a számlaszámítást nem.
- **Sávkorrekció (összesített kedvezményes keret):** villany A1-nél a kedvezményes rész az elszámolási évben halmozódik – az év elejétől a halmozott fogyasztás és a halmozott keret kisebbike –, ahogy az MVM számláz. A korábban ki nem használt keret később piaci helyett kedvezményes áron jár (és fordítva). Évhatár: az elszámoló leolvasás. Ellenőrizve valódi számlákon (2024/25-ös év: 2523 vs 2524 kWh; 2026.08.09–09.09: 221 + 52 kWh). A panel keretsávja mutatja a korrekciót.
- **Évhatár a számláról:** az MVM villanyszámla időszakon belül kettévált mérősora (pl. 04.11–07.31 + 07.31–08.08) valódi, elszámoló leolvasásként kerül be (eddig „köztes” állásként kimaradt); a már rögzített számláknál egyszeri pótlással.
- **Automatikus mérő-korrekció:** a HA-forrás (pl. Shelly) mérését a valódi leolvasásokhoz igazítja – az arányt a leolvasások közti fogyasztásból becsli (robusztus, egy-egy rossz leolvasás nem viszi el), a kézi eltolás-igazítást (ugrást) és a nullázódást nem veszi fogyasztásnak. Csak hihető aránynál (0,8–1,25) korrigál; ha a forrás a kör egy részét látja, csak jelez. A panelen nem jelenik meg (csak a számításban dolgozik); a gyanús leolvasásokat (a 4 legközelebbi leolvasás többségével nem egyezők) a `hu_rezsi/adatok` websocket adja vissza. Fiókonként kikapcsolható.
- **Javítás:** a panel oldalsáv-menüpontjának regisztrációja több otthonnál versenyhelyzetbe került, és egy otthon nem töltődött be.

## [Fejlesztés] Rezsikövető 2.0.0b7 (2026-10-02, nem kiadott)

- **B tarifa** (vezérelt, „B Alap”) díjszabás egy ELMŰ-számla alapján (energiadíj 2,05, rendszerhasználati díj 16,18 Ft/kWh nettó, alapdíj 39,50 Ft/hó, keret nélkül); a számlákon a „B Alap” árszabás is felismerve.
- **Időszakok újabb diktálás/számla nélkül:** havonta új időszak kezdődik (az évente leolvasott, havonta részszámlás fióknál is), nem nyúlik meg az utolsó.
- **0 kWh átalány** érvényes érték (napelemes, szaldós fiók: csak alapdíj); a napelem-mezők csak A1 díjszabásnál jelennek meg.
- **MVM végszámla** beolvasása (más nyomtató: „VÉGSZÁMLA” fejléc, szóközzel tagolt számok, 18 jegyű gyári szám, árszabás a tételsorból, „Következő részszámla becsült mennyisége: 106 KWH”); a beolvasó új verziója csak a korábban fel nem ismert fájlokat próbálja újra.
- **Több otthon fülekkel:** a panelen otthononként egy fül (név, e havi esedékes összeg, teendő-jelzés); csak a kiválasztott otthon látszik, a választás böngészőnként megmarad.
- **Lépésenkénti fiók-varázsló** (név és közmű → szolgáltatás → mérő → számlák és fizetés), mindig csak az adott fióknál érvényes mezőkkel (H-regiszterek csak H-nál, napelem csak A1-nél, almérő csak víznél, átalány-mezők csak átalányos/részszámlás fióknál; hulladéknál nincs mérő lépés), részletes magyarázatokkal és példákkal. A kezdőnapnak nincs „mai nap” alapértéke.
- **Szerkesztéskor a mérő kezdőnapja, kezdőállása és gyári száma is módosítható**, és egymérős fióknál a tárolt mérőre is átvezetődik.
- **Automatikus újraolvasás**, ha a számlamappa, a számla-mérők, a díjszabás vagy a mérő kezdő adatai megváltoznak (a kézi számlák maradnak).
- **Válogatás árszabás szerint:** üres számla-mérőknél a villanyszámla árszabása (A1/H; PDF és XML) a fiók díjszabásával egyeztetve dönt.
- **Érthető figyelmeztetés**, ha egy számla állása a mérő kezdőnapja előtti („állítsd korábbira a kezdőnapot”) a félrevezető „ismeretlen mérő” helyett.

## [Fejlesztés] Rezsikövető 2.0.0b6 (2026-10-02, nem kiadott)

- **Villany: elszámolás módja** (Diktálás / Átalány / Távleolvasás) – ez dönti el az időszakot és a fizetés módját. Diktálás: az előző diktálás másnapjától a diktálás napjáig, keret = napi rész × az időszak napjai; Átalány: a számlán megadott havi mennyiség szerint; Távleolvasás: naptári hónap.
- **Diktáltam a szolgáltatónak** jelölés a Mérőállás ablakban és a `hu_rezsi.leolvasas_rogzites` szolgáltatásban (`diktalt`): diktálásos fióknál itt zárul az időszak.
- **Átalánynál is a diktálási időszakok** (MVM: diktálás nélkül a számlán szereplő diktálási ablak végéig, pl. „minden hónap 08–14 között” → 14-éig); a diktálás napja még az időszakhoz tartozik.
- **Diktálási ablak a számláról** („Következő diktálási időszak”), a következő határ becsléséhez.
- **Lezárt időszakok újraszámolása** (`hu_rezsi.lezartak_ujraszamolasa`) a fiók mostani módja szerint.
- **Átalány a számláról:** az MVM-számla „A következő részszámla becsült mennyisége” sora (PDF; XML+PDF párnál a friss számlák PDF-jéből), egyszeri pótlással a már rögzített számlákra; a fiókban beírt érték elsőbbséget élvez.

## [Fejlesztés] Rezsikövető 2.0.0b5 (2026-10-01, nem kiadott)

- **Számla feltöltése a panelről** (PDF/XML, az „Új számla” ablakban; `hu_rezsi.szamla_feltoltes`): a fiók számlamappájába, azonnali feldolgozás, eredmény az ablakban.
- **Fel nem ismert fájlok jelzése:** értesítés és panel-figyelmeztetés a számlamappában lévő, fel nem ismert fájlokról (az XML-párral rendelkező PDF nem számít annak; a mappából törölve eltűnik).
- **MVM áram-PDF: a fizetendő összeg** kerül befizetésként (elszámolónál a részszámlák, közös ügyfélszámlán a túlfizetés levonása után, negatív is lehet), nem a bruttó számlaérték.
- Dokumentáció: „Számlák felvitele” fejezet; GitHub hibajegy-sablon „Új szolgáltató / számlaformátum”.
- Név: „Rezsikövető” az oldalsávban és a panel fejlécében.

## [Fejlesztés] Rezsikövető 2.0.0b4 (2026-10-01, nem kiadott)

- **Kézi számla:** új `hu_rezsi.szamla_rogzites` (kelte, összeg, típus, sorszám, elszámolt időszak, záró mérőállás és módja, gáznál fűtőérték) és `hu_rezsi.szamla_torles`. A kézi számla ugyanúgy számít, mint a beolvasott (befizetés, mérőállás, fűtőérték), „kézi” jelöléssel; a számlák újraolvasása nem törli. Panel: „Új számla” gomb; ellentmondó záró állásnál figyelmeztetés.
- **Jelölős számlatörlés a panelen:** jelölőnégyzetek a Részletek → Számlák listában (24 számla), „Kijelöltek törlése (n)”, megerősítő ablak a listával és a Díjnet-mappás számlákra külön figyelmeztetéssel.
- **ⓘ magyarázat-buborék** a hosszú magyarázó szövegek helyett (átalány forrása, „Ha ma lenne az elszámolás”, egyenleg, víz tételes díja, háztartás-összesítő); az átalányhoz viszonyított eltérés röviden a sorban.
- **Utólagos többhavi számlázás** (víz kéthavi, hulladék negyedéves): a számla hónapjában a megelőző, lezárt időszak számlája (kiállított összeg vagy átalány × napok, mért fogyasztás); máskor a folyó időszak szürkén.
- **Víz tételes díja** a számlázott időszakra: vízdíj a főmérő, csatornadíj a főmérő − locsolási almérő után, alapdíj.
- **Gáz időszaka egyedi nappal** (a számla szerint pl. 14-től 13-ig); éves keretnél a panel nem adja össze a szeletek keretét (`keret_eves`).
- **MVM áram-PDF** (XML nélkül) beolvasása, kétregiszteres (H) mérőnél a regiszterek összegével; MVM-PDF felismerése a metaadatból.
- **Számla-újraolvasás** szolgáltatás (`hu_rezsi.szamlak_ujraolvasasa`, opcionálisan minden mérőállás törlésével); a számlahatáron az előző záró = következő induló állás nem duplikálódik.
- **Indulás:** a számlamappák feldolgozása a HA elindulása után fut (a lassú PDF-olvasás nem akaszthatja meg az indulást); fájlgyorsítótár a közös mappájú fiókokhoz.
- Magyarázat a mínuszos sorokhoz; a „Számlák” sor következő számlája az ütem szerinti várható összeg; nyitott párbeszédablak alatt nincs automatikus újrarajzolás.

## [Fejlesztés] Rezsikövető 2.0.0b2 (2026-10-01)

- **H-tarifa két regiszterrel:** a téli (1.81) és a nyári (1.82) regiszter külön szenzorból és külön leolvasással mérődik, és külön számolódik (téli: H-ár, nyári: A1 ár saját kerettel, amely csak nyáron gyűlik). Az októberi és áprilisi váltás hónapjában mindkét tarifa külön sorban látszik (panel, `idenyszakok` attribútum). Az előrejelzés a két regiszter együttes napi átlagát naptár szerint osztja szét (okt. 15-től a téli, ápr. 15-től a nyári).
- **Átalány bármely szolgáltatásnál:** „átalány” jelzés; **Havi fizetendő (átalány)** entitás = az átalány napra leosztva × a hónap napjai (az utolsó részszámla összege / időszakának napjai, vagy a beállított havi átalány × 12 / 365); a háztartás havi összesítőjében átalánynál a fizetendő szerepel.
- DAKÖV-számlák elszámolt időszaka (import-verzió 4); üres háztartás a panelen.
- **Mennyiségi átalány** (pl. 293 kWh/hó): napra leosztva × a hónap napjai, a fiók díjszabásával beárazva (H-nál a téli/nyári ár naptár szerint). Átalányos fióknál a panel tételes forintszámítás helyett a fogyasztást mutatja, az átalány mennyiségével összevetve.
- Éves egyenleg: az előző év kezdete legalább ~10 hónappal korábbi elszámoló leolvasás; rövid év esetén a mérő felszerelése óta mért fogyasztásból becsül; H-tarifánál a két regiszter együtt, naptár szerint szétosztva.
- H-kártya: „Nyári (1.82) rezsicsökkentett keret – a téli H-árra nincs keret”.
- **Számlázási ütem és elszámolási ciklus** fiókonként (havonta / kéthavonta / negyedévente; félévente / évente): a kártyán a szolgáltató, az ütem és a következő elszámolás; az egyenleg az elszámolási ciklusra számol (pl. DAKÖV: félév, 2 részszámla).
- **Ebben a hónapban esedékes számlák:** a háztartás összesítője a számlázási ütem szerint ebben a hónapban kiállított és várható számlák összege (pl. víz kéthavonta, MOHU negyedévente), késő számla jelzéssel; új entitás: „Rezsi esedékes ebben a hónapban”. A havi átlag másodlagosan.
- Víz-átalány: a locsolási almérő tavalyi aránya a csatornadíjból levonódik.
- Panel: minden kártya jobb felső sarkában hárompontos menü – **Előzmények** (HA előzmény-nézet), **Beállítások** (a fiók entitásai értékkel; koppintásra az entitás beállításai, „Eszköz oldala” gomb), **Kapcsolódó** (eszköz, integráció).
- Saját ikon minden szenzorhoz (`icons.json`).
- Új entitások fiókonként: **Szolgáltató**, **Számlázási ütem**, **Elszámolási ciklus**, **Következő elszámolás**.
- „Utolsó lezárt időszak”: az első lezárásig „ismeretlen” (nem elérhetetlen), attribútumban az első lezárás napjával.

## Rezsikövető 2.0.0b1 – 2026-10-01 (első béta)

- **„Rezsi” oldalsáv-panel** (HTML/JS webkomponens + websocket-végpont): háztartás-összesítő, figyelmeztetések, fiókonkénti kártyák (eddig/várható, keret, várható elszámolás, éves egyenleg, számlák, napelem), részletek, mérőállás rögzítése; mobilon is.
- Az integráció verziószáma a v1 csomag utódjaként 2.x (a korábbi 0.1–0.4 fejlesztői változatok tartalma alább).

## [Fejlesztés] Rezsikövető 0.4.0-dev (2026-10-01)

- **Automatikus számlafeldolgozás** fiókonként egy mappából (pl. a Díjnet letöltési mappája): MVM áram/gáz és MOHU XML, DAKÖV PDF (pypdf). Rögzíti a befizetést, a valódi (diktált/leolvasott) mérőállást, gáznál a havi fűtőértéket; a becsült és a számla időszakán belüli számított állás kimarad; mérők gyári szám szerint (közös mappa szétválasztható); értesítés az új számlákról; „Utolsó számla” entitás.
- Befizetések számlaszám szerint egyesítve (számlamappa + Díjnet; sorszám híján nap + összeg egységes formában).
- **Fix díjas fiók** (hulladékszállítás, MOHU): mérő nélkül, naptári negyedéves időszak (a havi rész attribútumban, a háztartás havi összesítőjében a havi rész), `hulladek/mohu` díjszabás.
- Új entitások számlamappás fiókoknál: **Számlák az utolsó 12 hónapban**, **Következő számla várható** (szokásos időköz alapján; figyelmeztet elmaradt számlára, fix díjnál díjváltozásra).
- Új időszakmód: naptári negyedév.
- **Várható elszámolás** entitás minden fióknál: az utolsó valódi elszámolás óta mért fogyasztás költsége mínusz az azóta kiállított számlák.

## [Fejlesztés] Rezsikövető 0.3.0-dev (2026-10-01)

- Napelem (kísérleti): bruttó és szaldó elszámolás, betáplálás-szenzor (Energia-beállításból ajánlva), 2.8.0-s leolvasás; `villany/hmke` forrásokkal; `docs/terv/05_NAPELEM.md`.
- Víz: `viz/dakov` (két DAKÖV-számlán forintra pontos: 8 013 és 11 202 Ft), végösszeg-kerekítési mód, locsolási **almérő** a főmérő mögött (levonás a csatornadíjból), naptári havi alapdíj; HA-ban almérő kezdőállással, leolvasással és mérőcserével (`csatorna: almero`).
- Részszámlás fiók: opcionális részszámla-összeg és előző évi fogyasztás; a hátralévő részszámlákhoz nem az elszámoló számla összege számít; megbízhatósági jelzés; az almérő arányos előrejelzése.
- Javítás: új fiók felvételekor az entitásai azonnal elérhetők (újraszámolás, ha a fiók még hiányzik).

## [Fejlesztés] Rezsikövető 0.2.0-dev (2026-10-01)

- Nettó tételsoros számlázás ÁFÁ-val: mindkét valódi számla forintra pontos.
- Gáz MJ-ban (havi fűtőérték, `futoertek_rogzites`), éves keret MJ-ban.
- Víz: vízdíj + csatornadíj (kikapcsolható), `viz/egyedi` sablon.
- Részszámlás (átalány) fiók: befizetve, várható éves költség és egyenleg, Díjnet-forrás, tavalyi visszamérés.
- A forrás-szenzor érvényességi dátuma, ellentmondásszűrés.

## [Fejlesztés] Rezsikövető integráció 0.1.0-dev (2026-10-01)

- Új: `custom_components/hu_rezsi` HA-integráció (1. lépcső): fiókok felületről, verziózott díjfájlok, elszámoló motor (HA nélkül tesztelhető), leolvasás/mérőcsere/felülírás/napló/CSV szolgáltatások, automatikus hónapzárás, v1-importáló, diagnosztika.
- Számlák alapján: a keret egész kWh-ra kerekítve, az alapdíj számlánként egy hónap; gáz díjai (99,163 Ft/m³, alapdíj 972,82 Ft/hó) a 2026-08-as számlából. Számlatesztek.
- A v1 YAML-csomag változatlan.

## 1.0.0 – 2026-09-30

Első kiadás:

- Havi villany-elszámolás mérőóránkénti rezsisávval (A1 és H nyári külön), H-tarifa téli/nyári bontás.
- Szolgáltató-választó díjtáblázattal: MVM Démász, E.ON, OPUS TITÁSZ, ELMŰ, ELMŰ-ÉMÁSZ.
- „Eddig” és „Várható” összeg, megosztott hónap éves leolvasáskor, automatikus hónapzárás naplóval és CSV-vel.
- Lezárt hónapok táblázat éves elszámolás összesítővel.
- Mérőóra-leolvasás, korrekció és mérőcsere (villany A, villany H, gáz), leolvasási napló szűrővel.
- A mérő-források a felületen megadhatók, A1 szorzóval.
- `hu-szam-sor`: input_number beviteli sor tizedesvesszővel.
