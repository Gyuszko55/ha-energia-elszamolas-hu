# 07b – „Előfizetések és biztosítások” fióktípus (tételes, egyéb kiadás)

> **Kinek szól:** a kódot módosító fejlesztőnek / AI-ügynöknek. A felhasználói leírás a `KEZIKONYV.md` 6.7.5 és 7.2a
> pontjában, a műszaki az `INTEGRACIO.md` „Előfizetések és biztosítások – tételes fiók” részében van.
> **Állapot (2026-12-26):** E1–E6 kész – Rezsikövető 2.11.0 (E1–E2, PR #12–#13), 2.11.1 (E3, PR #14), 2.12.0 (E4,
> PR #15), Energia-ütemező 1.6.0 (E5, Ház és rezsi kártya 1.19.0), E6 dokumentáció. Eltérések a leírttól: a tétel
> mentése / törlése a panelről csak a tételes fiókot számolja újra (`koord.tetel_frissites`), a teljes számolást a
> subentry-változás kéri a háttérben; a fiók varázslója rövid úton megy (`async_step_tetelfiok`).

Kiindulás: main 5fb5602 (2.10.3). Felhasználói döntések (2026-12-25): tétel = név, összeg, gyakoriság (havi/negyedéves/féléves/éves),
nap, hónap (nem havinál), fizetési mód (beszedés/kártya/átutalás), szolgáltató; fizetve: beszedés+kártya automatikusan a napon,
átutalás kézzel; szerkesztés HA Beállításokban ÉS a panelen; megjelenés: kártya, panel, szenzorok.
A 07a szabályai érvényesek (lépésenként ág+PR, leíró képességre ágazás, nincs config entry verzióemelés).

## Döntések
- Típuskulcs `elofizetes`, FiokTipus(…, sorrend 9, kategoria "egyeb", mert False, osszeg "tetelek", utem "tetelek",
  bizonylat "tetel", havidij False, elmaradt_jelzes False, azonosito "nincs", …, egyseg "db", alap_dijszabas
  "elofizetes/tetelek", mod_felirat "tételes"). Segéd: beallitas.tetelekbol(data). Kísérők: Kozmu.ELOFIZETES,
  dijszabasok/elofizetes/tetelek.yaml (sablon), szolgaltatok.yaml egyedi.kozmu, hang/ai/sablon felirat-táblák;
  ai_beolvaso.KOZMUVEK nem bővül (teszt igazítása).
- Tétel = subentry `tetel` (TETEL), data: fiok, kulcs (uuid4 hex[:10], stabil), szolgaltato, osszeg, gyakorisag, nap,
  honap, fizetesi_mod, tol (alap: a felvétel hónapjának 1-je). Egy igazságforrás: HA-űrlap (TetelFlow) és panel-websocket
  (hu_rezsi/tetel_ment, tetel_torles → async_add/update/remove_subentry), közös ervenyesit().
- Számolás: tételenként és esedékességenként előállított számla a tarolt["szamlak"]-ban, sorszám T-<kulcs>-<ÉÉÉÉ-HH>,
  forras "tetel", auto_fizetes beszedés/kártya esetén. Így fizetes_allapotok, kézi fizetés (fizetes_rogzit csak létező
  sorszámra – koordinator.py:1916), fiok_fizetendok, targyho, folyószámla, CSV, mentés változatlanul működik.
  szinkron(): ablak max(tol, ma−13 hó)…folyó hónap vége; befagy, ami kelte<=ma vagy kézzel fizetett; a többit frissíti/törli.
- esedekes(): a szamla_import.esedekes kulcsaival azonos szótár (periodus 1, e_havi_szamlak = e havi tétel-számlák,
  e_havi_varhato 0) → haztartas_reszek, targyho, szenzorok módosítás nélkül.
- Új tiszta modul elofizetes.py (HA-import nélkül): honapok, esedekessegek, havi_atlag, eves, ervenyesit, szinkron,
  esedekes, tetel_lista.
- Koordinátor: _szamol ciklusban a mérő-ágak előtt elágazás → _tetel_fiok (FiokAllapot: nyitott egyszeletes, esedekes,
  utolso_szamla ma-val, tetelek lista); automatikus_rendezes kihagyja.
- fizetes.allapot: auto_fizetes és hatarido<=ma → fizetve (forras beszedes / kartya). folyoszamla.FIZETES_NEV "kartya".
  hatarido_ertesites: auto_fizetes-nél nincs emlékeztető.
- __init__._lenyomat: TETEL subentryk kihagyva (különben minden tételváltozás újratölti az otthont – __init__.py:114-132);
  tételváltozáskor async_request_refresh.
- Szenzorok: FIX_KULCSOK; ezen felül szamlazasi_utem, utolso_lezart ki; attribútumban tetelek, havi_atlag_ft, eves_ft.
- Védőfeltételek: éves elszámolás/kifogás/összevetés/D-elemzés stb. ValueError; mérőállás-szolgáltatás nem mért típusnál
  hiba; ReszszamlaFlow fióklistája csak mért fiók; e-mail ajánlat nem kínálja.
- mentes_ha.py:314 remap a TETEL-re is.

## Lépések
- E1 – elofizetes.py tiszta modul + fizetes.allapot auto_fizetes ág (láthatatlan). Tesztek: sorozatok, 31-e februárban,
  honap kötelező, szinkron fagyasztás, esedekes kulcsok, auto/átutalás állapot.
- E2 (2.11.0) – típus, TetelFlow, FiokFlow rövid út, koordinátor-ág, szenzorok, mentés, lenyomat, védőfeltételek, fordítások.
- E3 (2.11.1) – osszesites: fiók["tetelek"], targyho elemei nev/tetel (csak tétel-forrásnál). INTEGRACIO.
- E4 (2.12.0) – panel: tételtábla, szerkesztés, fizetve-jelölés átutalásnál, websocketek, elrejtések.
- E5 – Ház és rezsi kártya: _tetelSorok (behúzott alsorok a Számla és Szerződés felugróban, tárgyhavi logika).
- E6 – dokumentáció (KEZIKONYV, INTEGRACIO, CHANGELOG, README).

## Eldöntött kérdések (2026-12-25)
1. Első esedékesség: a felvétel hónapjától (az e havi, már elmúlt napú díj is).
2. Esedékesség: naptári nap, munkanapra igazítás nélkül.
3. Gazdátlan tétel a fiók törlésekor: törlődik, naplózva.

Később: tétel vége-dátum, tételenkénti kategória.
