# Izvještaj o testiranju

**Datum provjere** · 11.12.2026.  
**Okruženje** · Windows, Python 3.12.14, SQLite 3.53.1, Playwright 1.66.0 i Chrome 158.0.8127.108.  
**Obuhvat** · Instalacija, integritet podataka, GET API, izvještaji, mapa, žarišta, prikaz na računaru i mobilni viewport.

## Reprodukcija

Iz korijena projekta i aktivnog virtuelnog okruženja

```sh
python -X utf8 docs/PROVJERI_PODATKE.py
python -X utf8 -m unittest discover -s tests -v
python -m pip install -r requirements-test.txt
python -X utf8 -m tests.browser_checks --channel chrome --snimci test-output
```

Očekivani izlaz unittest paketa je **21 test, OK**. Browser provjera pokreće sopstveni lokalni server i koristi stvarni skup u privremenoj bazi. Za test stvarne podloge potrebna je mreža. Skripta posebno blokira OSM zahtjeve u jednom testu kako bi provjerila ponašanje u slučaju mrežne greške. Snimci za nezavisnu provjeru već su u ovom paketu.

## Kontrola podataka i izvora

Svih 53 PDF stranica iz četiri skenirana izvještaja pregledane su i obrađene OCR-om kao pomoć pri čitanju. Količine i troškovi poređeni su za svaki red direktno sa slikom izvorne tabele. Potvrđeno je svih 74 parova m³ i EUR, kao i četiri HTTP 200 odgovora tipa application/pdf sa dostavljenih direktnih URL-ova.

| Godina | Zapisi | Zbir pojedinačnih zapisa u m³ | Trošak u EUR | Štampana strana / PDF stranica |
|---|---:|---:|---:|---|
| 2022 | 18 | 5.070 | 60.538,55 | 8 / 9 |
| 2023 | 18 | 11.830 | 168.208,40 | 10 / 11 |
| 2024 | 16 | 6.310 | 99.922,80 | 9 / 10 |
| 2025 | 22 | 4.920 | 89.852,85 | 10 / 11 |
| Ukupno | 74 | 28.130 | 418.522,60 | |

Interna provjera potvrdila je 2022. razliku −230 m³ (5.070 zbir zapisa i 5.300 objavljeno). Sa zasebne PDF stranice 10 za Zetu izostavljeno je svih osam redova, ukupno 790 m³. Svih 32 grupe imaju stabilne ID-eve. Geografski podaci imaju 50 zapisa sa orijentirima i 22 jedinstvena para koordinata. Preostalih 24 zapisa vidljiva su u listi. U punom periodu 20 rangiranih grupa ima reprezentativni orijentir, 10 rangiranih grupa ga nema, a dvije grupe ostaju neodređene.

Cjelokupna referentna tabela žarišta provjerena je prema aplikaciji. Kategorija se provjerava iz nezaokruženog indeksa, a podudarnost sa zaokruženim referentnim rezultatom kroz toleranciju 0,00005. Zbirovi svih analitičkih grupa odgovaraju ukupnom zbiru.

## Provjere i zapažanja

| Oblast | Provjera koja je izvršena | Rezultat |
|---|---|---|
| Uvoz i rebuild | Novi start bez baze, ponovno građenje, FK, unique, integritet, read-only konekcija i očuvanje stare baze nakon greške u CSV-u. | Prošlo. Start i rebuild vraćaju 74 zapisa. |
| API i izvoz | Sve tražene rute, parametri i statusi grešaka, pretraga sa dijakriticima i bez njih, ponovljeni opisi, numeričko sortiranje, prazni setovi, CSV i direktni izvori. | Prošlo, zajedno sa ostalim backend provjerama. |
| Statistika i indeks | Glavni i uporedni period, odnos zbirova, normalizacija bez pretrage, pragovi, stabilne veze, rangiranje bez koordinata, podudarnost mape sa rangom za svaku pojedinačnu godinu. | Prošlo. |
| Mapa i preklapanje | Uključivanje i isključivanje slojeva, stvarni OSM raster, zum i pomjeranje, tri prečnika (64/48/32 px), animacija, popup, sve sanacije na istoj tački, promjena perioda, legenda i liste bez orijentira. | Prošlo u desktop Chromeu. Terminal dijeli piksel centra sa plavom oznakom. Tekstualna lista omogućava izbor oba sloja. |
| Tačan isti par za dvije grupe | U posebnoj privremenoj kopiji baze postojeći orijentir dodijeljen je drugoj postojećoj grupi radi provjere rijetkog slučaja. | Prošlo. API vraća obje grupe zajedno, bez dupliranja agregata. Isporučeni CSV-ovi i produkcijska baza nijesu mijenjani za taj test. |
| Tastatura i smanjeno kretanje | Fokus skip veze, aktiviranje popup-a sa markera razmaknicom, pauza i nastavak prstenova, sistemsko prefers-reduced-motion i statični koncentrični prstenovi. | Prošlo. |
| Navigacija i mobilni prikaz | 1440 × 1100 desktop i 390 × 844 mobilni viewport, dodir, otvaranje grupe sa mape, grafikon i tabela, preuzimanje CSV-a, čitljivost i prelivanje stranica. | Prošlo. Pregledani su sačuvani stvarni snimci. |
| Konzola i nedostupna podloga | Normalne sesije, lokalni HTTP/JS, namjerni HTTP 400 za obrnuti period i namjerno blokiranje tile zahtjeva. | Normalni tokovi bez grešaka. U negativnim testovima vidljivi su očekivani HTTP 400 i mrežni neuspjesi, uz jasne poruke i upotrebljive kontrole. |
| Automatska pristupačnost | axe-core 4.10.3, WCAG 2.0/2.1 A i AA pravila na svih osam stranica, uključujući detalj grupe. | Nula zabilježenih kršenja u tim automatizovanim provjerama. |
| Windows instalacija | Raspakovan ZIP u čist folder sa razmakom u putanji, nova .venv preko INSTALIRAJ.bat, pokretanje preko POKRENI.bat i HTTP provjera početne, /health, /api/records i /mapa. | Prošlo. |
| Produkcijska objava | Provjerena konfiguracija prema službenoj Render specifikaciji. | GitHub repozitorijum i Render servis čekaju objavu nakon nezavisne revizije. Javni URL-ovi i produkcijski Gunicorn na Linuxu nijesu testirani. |

Browser test simulira uređaj sa dodirom i smanjenim kretanjem. Fizički telefoni, Safari i Firefox nijesu dio ovog prolaza. Axe provjera i tastaturni scenariji pokrivaju navedene automatske i ručne kriterijume, bez formalnog audita pristupačnosti.

## Snimci interfejsa

Snimci su napravljeni sa pokrenute aplikacije. Desktop snimci mape prikazuju pauzirane prstenove da se sve kategorije vide u jednom kadru. U mobilnom snimku statičan prikaz odgovara sistemskoj postavci za smanjeno kretanje.

1. [Početna, desktop](snimci/01-pocetna.png)
2. [Mapa sa žarištima i legendom, desktop](snimci/02-mapa-zarista.png)
3. [Popup istorijskog žarišta, desktop](snimci/03-detalji-zarista.png)
4. [Rangiranje žarišta, desktop](snimci/04-rangiranje.png)
5. [Godišnji grafikon i poređenje perioda, desktop](snimci/05-statistika.png)
6. [Filtrirana evidencija sa CSV izvozom, desktop](snimci/06-filtrirani-podaci.png)
7. [Početna, mobilni viewport](snimci/07-pocetna-mobilni.png)
8. [Mapa sa žarištima, mobilni viewport](snimci/08-mapa-mobilni.png)
9. [Rezervni prikaz mape pri blokiranoj podlozi](snimci/09-mapa-bez-podloge.png)
