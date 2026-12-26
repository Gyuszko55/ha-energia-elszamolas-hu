# Hogyan kapcsolódik egymáshoz a Rezsikövető, a HC Thermostat, a Ház és rezsi és a hőfoktárcsa

A **[Rezsikövető](https://github.com/Gyuszko55/ha-energia-elszamolas-hu)** adja az árakat és a számlákat. A **[HC Thermostat](https://github.com/Gyuszko55/hc-thermostat)** fűt, és visszaadja a Rezsikövetőnek, mennyi gáz vagy áram ment el fűtésre. Az **[Energia-ütemező](https://github.com/Gyuszko55/hu-energia-utemezo)** a Rezsikövető árgörbéjéből tervezi meg, mikor menjenek a nagy fogyasztók. A vele együtt települő **Ház és rezsi kártya** mindhármat egy helyen mutatja. A **[HC hőfoktárcsa](https://github.com/Gyuszko55/hc-dial-card)** a fali termosztát: ezzel kezeled a HC-t.

A kapcsolatok mind szenzorokon és szolgáltatásokon mennek át, amelyeket a beállításnál kell kiválasztani. Egyetlen kötelező függés van: az Energia-ütemezőhöz kell a Rezsikövető Árgörbe szenzora. A többi bővítmény egyedül is működik, a kapcsolat csak több tudást ad.

![Kapcsolati ábra: a Rezsikövető árat, keretet, árgörbét és napelem-többletet ad a HC Thermostatnak és az Energia-ütemezőnek, összesítést a Ház és rezsi kártyának; a HC a fűtés fogyasztását adja vissza a Rezsikövető részszámlájának, állapotát a kártyának és a hőfoktárcsának; az ütemező a tervét adja a kártyának; a tárcsa célhőt és módot állít a HC-n.](kapcsolatok.svg)

*A kék nyíl a legtöbb adatot vivő kapcsolat: a Rezsikövető árai és kerete ebből jut el a HC-hez. A HC innen tudja, melyik hőforrás olcsóbb, és mikor érdemes előfűteni. A szaggatott keret jelzi, hogy a Ház és rezsi kártya és az Energia-ütemező egy integráció.*

## Kapcsolatonként: mi megy át, és hol kell beállítani

Minden sor egy irány. Ha a mezőt üresen hagyod, a „Ha nincs megadva” oszlop mondja meg, mi marad ki.

| Irány | Mi megy át | Hol állítod be | Mire jó | Ha nincs megadva |
|---|---|---|---|---|
| Rezsikövető → HC | A gázfiók **Aktuális egységár** szenzora (Ft/m³), és ha van klíma vagy hőszivattyú, a villanyfiók egységára (Ft/kWh) | HC beállításai: *Kazán energiaár-szenzora*, *Másik hőforrás energiaár-szenzora* | Az „olcsóbb hőforrás” tanács: a HC a COP-pal és a kinti hőmérséklettel összeveti a kazánt és a klímát | A kézzel beírt árral számol |
| Rezsikövető → HC | A **Hátralévő kedvezményes keret** szenzor, és az egységár jellemzői (piaci ár, keretátlépés várható napja). Ez utóbbi a Rezsikövető 2.5.0-tól van meg. | HC: a kazán keret-szenzora | Tanács arra az időre is, amikor elfogy a rezsicsökkentett keret, és piaci áron megy tovább | Nincs „keret után” tanács |
| Rezsikövető → HC | Az **Árgörbe** (negyedórás árak) és a **Napelem-többlet** | HC árkövetés (0.116-tól): *árgörbe-szenzor*, *napelem-többlet szenzor* | Árkövető előfűtés: villamos hőforrással az olcsó negyedórákban vagy napelem-többletből előfűt | Nincs előfűtés. Alapból ki van kapcsolva, és csak villamos hőforrásnál kapcsolható be. |
| HC → Rezsikövető | A HC **Fűtés fogyasztása** szenzora (0.115-től): folyamatosan növekvő számláló, abban az egységben, amelyben fizetsz (m³ gáz, kWh) | Rezsikövető → az otthon → *Részszámla hozzáadása*: név, a fiók (pl. gáz) és ez a szenzor | A fűtés része a számlából: mennyiség, költség, arány. A szenzor az Energia irányítópulton is használható. | A számla egyben látszik, fűtés-rész nélkül |
| Rezsikövető → Energia-ütemező | Az **Árgörbe** (kötelező; a beállításnál csak Rezsikövető-szenzor választható), és a **Napelem-többlet** a betáplálási árral | Energia-ütemező fő beállításai | A legolcsóbb negyedórák kiválasztása, és annak eldöntése, hogy a többletet érdemes-e helyben elhasználni | Árgörbe nélkül az ütemező nem állítható be |
| Rezsikövető → kártya | A **hu_rezsi.osszesites** szolgáltatás: háztartások, fiókok, tárgyhavi számlák, szerződések, előfizetési tételek. Mellette az Árgörbe, a tarifa-ajánló és a D-különbség szenzor. | Kártya: *Háztartás* (üresen az első), *argorbe*, *tarifa_ajanlo*, *d_kulonbseg* | A Számla és a Szerződések csempe, az árgrafikon, a tarifa-tanács | Rezsikövető nélkül a rezsi-csempék üresek |
| Energia-ütemező → kártya | A **hu_energia_utemezo.terv** szolgáltatás: eszközönként a terv, a „Miért (nem) megy?” sor és a szabad teljesítmény | Nem kell beállítani, a kártya magától megtalálja | Az ütemező csempe és felugró, a Vezérlés és az Azonnal gomb | Az ütemező-csempe nem látszik |
| HC → kártya | A HC termosztát (climate), benne a „Miért fűt?” összegzéssel (summary_headline), a HC költség- és fogyasztás-szenzora, valamint a klíma és a mért teljesítménye | Kártya: *futes* (üresen az első fűtő termosztát, a HC előnyben), *futes_koltseg*, *futes_fogyasztas*, *klima*, *klima_teljesitmeny* | A Fűtés és melegvíz csempe: a HC saját szavaival, mit csinál és miért, mennyibe kerül ma | Bármely termosztáttal működik, de akkor csak az üzemmódot mutatja |
| HC ↔ hőfoktárcsa | Olvas: a termosztát hőmérséklete, célhője, üzemmódja, előbeállításai és „Miért fűt?” sora; ha megadod, a HC döntés-szenzora is (igénysávok, nyitott ablak). Ír: célhő, üzemmód, előbeállítás, a felügyelet szüneteltetése. | Tárcsa: *entity* (a HC termosztát), *decision* (a HC döntés-szenzora), *power*, *heating* | Fali termosztátként kezeled a HC-t, és alatta olvasod, miért fűt | Bármely termosztáttal működik, de HC-s extrák nélkül |

## Ki mit csinál, és mit nem

- **Rezsikövető:** beolvassa a számlákat, követi a mérőállásokat, kiszámolja az egységárat, a keretet és a negyedórás árgörbét. Semmit nem kapcsol.
- **HC Thermostat:** eldönti, mikor fűtsön a kazán vagy a klíma, és kapcsolja őket. Méri a fűtés fogyasztását. A Rezsikövetőből csak árat és keretet olvas.
- **Energia-ütemező:** megtervezi, és ha bekapcsolod a Vezérlést, kapcsolja az autótöltőt, az energiatárolót, a bojlert és az átidőzíthető gépeket. A fűtéshez nem nyúl.
- **Ház és rezsi kártya:** csak megjelenít. Az egyetlen kivétel az ütemező Vezérlés és Azonnal gombja: ezeket a kártyáról is kapcsolhatod.
- **HC hőfoktárcsa:** a HC kezelőfelülete: célhő, üzemmód, előbeállítás. Saját logikája nincs, mindent a termosztát dönt el.

## Beállítási sorrend

A kapcsolatokhoz a forrás szenzorának már léteznie kell, ezért ebben a sorrendben érdemes haladni:

1. **Rezsikövető:** otthon és fiókok (gáz, villany). Ezután jön létre az Aktuális egységár, a keret és az Árgörbe szenzor.
2. **HC Thermostat:** a beállításnál válaszd ki a Rezsikövető ár- és keret-szenzorát. A HC ezután létrehozza a Fűtés fogyasztása szenzort.
3. **Részszámla:** Rezsikövető → az otthon → *Részszámla hozzáadása* → a gázfiók és a HC Fűtés fogyasztása szenzora. A mértékegységnek egyeznie kell a fiókéval (gáznál m³).
4. **Energia-ütemező:** fő beállításként a Rezsikövető Árgörbéje, utána az eszközök. Vele települ a Ház és rezsi kártya is.
5. **Kártyák az irányítópulton:** Ház és rezsi kártya (a háztartás, a HC termosztát és a HC szenzorai), és a HC hőfoktárcsa (entity: a HC termosztát, decision: a HC döntés-szenzora).

Az ütemező indulás után egy-két percig „nincs árgörbe” állapotot mutathat, amíg a Rezsikövető első számolása le nem fut. Ez várt viselkedés.

## Egy téli nap, végig a láncon

1. A Rezsikövető a legutóbbi gázszámlából kiszámolja az egységárat (Ft/m³) és a hátralévő kedvezményes keretet.
2. A HC összeveti a kazán gázárát a klíma áramárával, és a kinti hőmérséklet alapján eldönti, melyik az olcsóbb. Ennek megfelelően fűt.
3. Fűtés közben nő a HC Fűtés fogyasztása szenzora. A Rezsikövető ebből számolja a gázfiók „Fűtés” részszámláját: mennyi a fűtés aránya, és mennyibe került.
4. A hőfoktárcsán a célhő és alatta a „Miért fűt?” sor látszik, ugyanaz, amit a HC a döntéséről ír.
5. A Ház és rezsi kártya Fűtés és melegvíz csempéjén ugyanez a sor áll, a mai költséggel együtt. A Számla csempén a havi gázszámla várható összege látszik. Mindkettő ugyanabból az adatból jön, ezért nem mondanak ellent egymásnak.
6. Közben az Energia-ütemező az árgörbe olcsó negyedóráiban felfűti a bojlert, és a kártyán megmutatja, miért akkor.

## Ha valami nem úgy látszik, ahogy várod

| Jelenség | Ok | Teendő |
|---|---|---|
| A kártyán „Nincs termosztát” | A *futes* mező üres, és nincs fűtésre képes termosztát | Add meg a HC termosztátot a kártya beállításaiban |
| A részszámla hibát jelez | A szenzor mértékegysége nem egyezik a fiókéval | Gáznál m³-es, villanynál kWh-s (Wh, MWh) szenzort válassz |
| Nincs olcsóbb hőforrás tanács | A HC-ben nincs megadva a két ár-szenzor (vagy kézi ár) | HC beállításai → a kazán és a másik hőforrás energiaár-szenzora |
| A klíma „nem fűt”, pedig megy | Sok klíma „idle”-t jelez, miközben alacsony fokozaton fűt | Kártya: *klima_teljesitmeny* = a klíma teljesítménymérője (Ház és rezsi kártya 1.20.0-tól) |
| Az ütemező: „nincs árgörbe” | Közvetlenül indulás után még nem futott le a Rezsikövető első számolása, vagy a villanyfióknak nincs ára | Várj egy-két percet, és nézd meg a villanyfiók tarifáját a Rezsikövetőben |
| A tárcsán nincsenek igénysávok | A *decision* mező üres | Add meg a HC döntés-szenzorát a tárcsa beállításaiban |

*A leírás a Rezsikövető 2.13.1, a HC Thermostat 0.116.1, az Energia-ütemező 1.7.0 (Ház és rezsi kártya 1.20.0) és a HC hőfoktárcsa 1.19.0 alapján készült, 2026. december 26-án. Ugyanez a leírás mind a négy tároló `docs/KAPCSOLATOK.md` fájljában megtalálható.*
