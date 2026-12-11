# Zahtjevi i scenariji korišćenja

| ID | Tip i zahtjev | Stanje u isporuci |
|---|---|---|
| F01 | Funkcionalni · Početna sa stvarnom fotografijom, ukupnim zapisima, količinom, troškom, godinama i glavnim prečicama. | Implementirano. Fotografija ima atribuciju i licencu. Statistika se računa iz baze. |
| F02 | Funkcionalni · Leaflet/OSM, period, nezavisni slojevi, proporcionalne plave oznake, združeni zapisi, popup, pokrivenost i lista bez orijentira. | Implementirano. Tačni parovi iz CSV-a, izvor svakog zapisa, pristup preko markera ili liste. |
| F03 | Funkcionalni · Indeks, kategorije i neodređene grupe, pretraga i rangiranje, detalji formule, ponavljanje i talasi. | Implementirano. Tačan obračun prije zaokruživanja, dokazivo reprezentativne reference i statični režim. |
| F04 | Funkcionalni · Godišnji grafikoni, poređenje perioda, zbir i odnos troška i količine, izvori i rangiranja. | Implementirano. Svi agregati koriste pojedinačne zapise, uz tabelarnu alternativu grafikona. |
| F05 | Funkcionalni · Evidencija, pretraga, godina, grupa, brojčano sortiranje, prazno stanje i CSV. | Implementirano. Izvoz dijeli filtere sa evidencijom i ima link za svaki izvor. |
| F06 | Funkcionalni · Izvori, stranice tabela, metodologija, ograničenja i ritam ažuriranja. | Implementirano. Četiri direktna PDF linka i obrazložen izbor orijentira i normalizacije. |
| F07 | Funkcionalni · O projektu, svrha, autori i tehnološki stek. | Implementirano. Jasno je označen akademski status. |
| N01 | Nefunkcionalni · Tačnost i reproduktivnost iz CSV-a, parametarski SQL, provjera ID-a, FK-a i zbirova. | Implementirano. Uvoz je transakcijski, pogrešan unos čuva prethodnu bazu. |
| N02 | Nefunkcionalni · Responzivan tamnoplavi dizajn, tastatura, fokus, alt tekst, semantika, scroll tabela i kontrola pokreta. | Implementirano. Metod i obuhvat provjere su u [izvještaju](TESTIRANJE.md). |
| N03 | Nefunkcionalni · Rad osnovnih funkcija bez pristupa internetu poslije instalacije i rezerva za podlogu. | Implementirano. SQLite, Leaflet, fotografija i fontovi su lokalni. Kartografske pločice i PDF linkovi koriste mrežu. |
| N04 | Nefunkcionalni · Javni GET, stabilne jedinice, razumljive greške, API ugovor. | Implementirano. HTTP 400, 404, 405 i health odgovor. |
| N05 | Nefunkcionalni · Windows start i priprema za GitHub i Render. | Lokalni start provjeren. Render i Gunicorn konfiguracija su spremni za aktivaciju poslije nezavisne revizije. Status mrežne objave u [izvještaju](TESTIRANJE.md). |
| N06 | Nefunkcionalni · Provjerljivost rezultata i jednostavan izvorni kod. | Implementirano. Testovi, stvarni snimci, dokumentovani model i tok. |

## Akteri

```mermaid
flowchart LR
  V["Posjetilac / istraživač"] --> M([Istraži mapu])
  V --> H([Provjeri istorijski prioritet])
  V --> S([Uporedi periode])
  V --> P([Pronađi zapis i preuzmi CSV])
  V --> I([Provjeri izvor i metodologiju])
  O["Održavalac projekta"] --> U([Ažuriraj i provjeri podatke])
  O --> D([Pokreni ili objavi portal])
  J["Nezavisni recenzent"] --> U
  J --> T([Ponovi testove i provjeri API])
```

## Scenariji

| Slučaj i akter | Tok | Očekivani rezultat i alternativni tok |
|---|---|---|
| UC01 · Posjetilac · F01, F02 | Sa početne otvori mapu, bira 2024. kao obje granice, uključuje oba sloja i otvara Carinski terminal. | Vidi kategoriju, zbir 3.480 m³, 50.019,00 EUR, četiri zapisa, izvještaj i detalje grupe. Tačke se mogu otvoriti i iz liste. Obrnute granice daju poruku i zadržavaju prethodni prikaz. |
| UC02 · Istraživač · F02, F03 | Zaustavlja talase, otvara sloj žarišta, zatim rangiranje za isti period. Bira kriterijum i otvara grupu. | Prikazani indeks i istorijski period su usklađeni. Detalji navode pojedinačne članove formule. Identifikovane grupe bez geografske reference ostaju u listi. Neodređena grupa prikazuje zapise uz prazan indeks. |
| UC03 · Istraživač · F04 | U statistici izabere 2022–2023. i 2024–2025. kao poređenje, bira trošak po m³ i čita tabelu. | Za oba perioda dobija odnos zbirova, uz godišnji grafikon osnovnog perioda i izvorne izvještaje. Ako odabere samo jednu granicu poređenja, dobija poruku o potrebnom rasponu. |
| UC04 · Posjetilac · F05 | Traži „Cemovsko” u 2024, bira sortiranje po količini i preuzima CSV. | Isti identifikatori i redosljed u tabeli i CSV-u, sa izvorom. Upit bez pogodaka prikazuje prazno stanje, a CSV zadržava zaglavlje. |
| UC05 · Recenzent · F06, F07, N04, N06 | Otvara izvještaj i odgovarajuću stranu, upoređuje zapis sa PDF-om, provjerava autore i pokreće testove. | Dostupno porijeklo podataka i ponovljiva tehnička provjera. Dokumentacija navodi ograničenja i način rada projekta. |
| UC06 · Održavalac · N01, N03, N05 | Dopunjava verzionisane CSV-ove, ažurira kontrolu, pokreće uvoz i testove, pa pokreće lokalno ili objavljuje nakon revizije. | Ispravan uvoz izgradi novu bazu. Odstupanje prekida uvoz i čuva prethodnu bazu. Gubitak OSM veze prikazuje poruku, a lokalni zapisi i analitika ostaju dostupni. |

## Granice tumačenja

Izvještajne godine opisuju evidentirane sanacije i ne daju datume pojedinačnih događaja. Troškovi su nominalni. Ponovljeni opis, čak i na istom geografskom orijentiru, ne potvrđuje identitet fizičke lokacije. Indeks je projektna heuristika istorijskog opterećenja. Terenska provjera i noviji podaci potrebni su za procjenu aktuelnog stanja. Obuhvat i matematički kriterijumi navedeni su u [metodologiji](METODOLOGIJA.md).
