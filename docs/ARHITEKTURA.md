# Arhitektura i podaci

Aplikacija koristi Flask sa Jinja šablonima za HTML i GET rutama za javni API. Servis ne prikuplja prijave i ne zahtijeva korisnički račun. SQLite baza se reproducibilno gradi iz CSV datoteka. Na Renderu Gunicorn opslužuje Flask, a lokalno je dovoljan Werkzeug server vezan za 127.0.0.1.

```mermaid
flowchart LR
  U["Preglednik · HTML, CSS, JS"] -->|GET| F["Flask · stranice, JSON, CSV"]
  F --> A["Validacija filtera i proračun"]
  A -->|parametarski SELECT| D[("SQLite · mode=ro")]
  F --> J["Jinja šabloni"]
  J --> U
  U -->|vidljive pločice na zahtjev| O["OpenStreetMap"]
  U -->|link na tabelu izvještaja| P["Izvorni PDF"]
  I["CLI · Pandas i transakcijski uvoz"] --> D
  C["CSV · zapisi, grupe, orijentiri i kontrola"] --> I
```

## Model iz schema.sql

```mermaid
erDiagram
  SOURCES ||--|{ CLEANUP_RECORDS : izvjestava
  LOCATION_GROUPS ||--|{ CLEANUP_RECORDS : grupise
  CLEANUP_RECORDS ||--o| GEOGRAPHIC_REFERENCES : upucuje
  SOURCES {
    INTEGER year PK
    TEXT url
    INTEGER printed_page
    INTEGER pdf_page
    INTEGER published_m3
    INTEGER published_cost_cents
  }
  LOCATION_GROUPS {
    TEXT id PK
    TEXT name
    TEXT basis
    INTEGER identified
  }
  CLEANUP_RECORDS {
    TEXT id PK
    INTEGER source_year FK
    TEXT group_id FK
    INTEGER row_number
    TEXT description
    INTEGER waste_m3
    INTEGER cost_cents
  }
  GEOGRAPHIC_REFERENCES {
    TEXT record_id PK,FK
    TEXT name
    REAL lat
    REAL lon
    TEXT status
    TEXT url
    TEXT note
    TEXT verified_date
  }
```

Jedinstven par (source_year, row_number) dodatno štiti identitet zapisa. Relacija prema orijentiru je opciona. Koordinate mogu biti iste za više zapisa. Jedinice, status i referencijalni integritet provjerava baza. Objavljeni zbirovi pripadaju tabeli sources i koriste se u provjeri uvoza.

## Tok od izvještaja do portala

1. Dostavljene PDF tabele daju izvornu godinu, redni broj, opis, m³ i EUR. Ručna transkripcija čuva ponovljene opise i izvor. Zasebni CSV-ovi vežu analitičku grupu i postojeće geografske reference na isti ID.
2. Pandas čita tekstualna polja uz UTF-8 BOM, provjerava obavezna polja i duplikate i grupiše zapise za kontrolu godišnjih zbirova. Decimal pretvara iznose u cente bez gubitka preciznosti. Nakon validacije u privremenoj SQLite bazi, uspješan uvoz atomarno zamjenjuje izlaz. Greška ostavlja prethodni fajl dostupan.
3. Flask otvara bazu u read-only modu po zahtjevu i zatvara vezu po završetku. Parametarski SQL ograničava izbor prema periodu i grupi. Pretraga i analitika koriste mali, već filtrirani skup zapisa u Pythonu. Matematički indeks se računa razlomcima, uz konverziju u JSON broj tek poslije rangiranja i klasifikacije.
4. HTML i JSON dijele iste proračune. Grafikon prikazuje izabranu mjeru iz zbira redova i ima tabelarni prikaz. CSV koristi identične filtere, sortiranje i izvore kao javna evidencija.
5. Leaflet uzima polazni skup iz Jinja JSON-a, a promjena perioda osvježava ga preko /api/map. Plavi marker objedinjuje zapise sa identičnim koordinatama. Veličina mu se skaluje po kvadratnom korijenu odnosa količine na tački i najveće količine na tački u periodu, u rasponu 11–36 px. Žarište koristi zaseban CSS simbol. Ako se više grupa poklopi na istom paru koordinata, simbol uzima najvišu kategoriju i popup sadrži sve grupe. Kada su uključeni oba sloja, popup žarišta daje i sanacije na toj tački. Lista omogućava pristup svim tačkama i kada su veoma blizu.
6. Ako grupa ima više geografskih referenci, reprezentativni par se bira prema broju zapisa na paru u periodu. Pri izjednačenju prednost ima par sa statusom orijentir i zatim raniji ID; sa izabranog para uzima se zapis sa statusom orijentir, pa raniji ID. Svi parovi su u sloju sanacija i povezani uz zapise na stranici grupe. Rang svake grupe računa se jednom.
7. Ulazne datoteke su dovoljne za pokretanje. Preglednik povlači OSM pločice direktno i linkove otvara na izvoru. Pri nedostupnoj podlozi ostaju markeri i poruka. Pozadinski servis ne geokodira i ne preuzima dokumente.

## Tehnološki stek

| Komponenta | Upotreba |
|---|---|
| Python 3.12 | Uvoz, validacija, servis i testovi. |
| SQLite i sqlite3 | Relacioni uvoz, ograničenja, upiti i read-only konekcije. |
| Pandas | Učitavanje i kontrolna godišnja agregacija pri uvozu. |
| Flask, Werkzeug i Jinja | HTTP, šabloni, API, lokalni server i testni klijent. |
| HTML, CSS, JavaScript | Responzivan prikaz; grafikon sa alternativnom tabelom i kontrola Leafleta. |
| Leaflet 1.9.4 i OpenStreetMap | Interaktivno zumiranje, pomjeranje, slojevi, popup i kartografska podloga. |
| Gunicorn | Produkcijski WSGI server konfigurisan za Render. |
| unittest i Playwright | Provjera uvoza, zahtjeva i stvarnog korisničkog interfejsa. |

## Promjene od prvog prototipa

Prvi prototip je imao statičan HTML sa izvoznim JSON/JS podacima, 38 zapisa iz dvije godine, sedam zapisa sa orijentirima i koordinatni prikaz bez kartografske podloge. Ova verzija uvodi četvorogodišnji skup, read-only Flask i SQLite tok, mapu sa referentnim tačkama na OSM-u, istorijski indeks prioriteta, periodne filtere i zajednički API. Uvedeni su CSV izvoz sa izvorom, kontrola transkripcije, zasebne stranice, Windows pokretanje i produkcijska konfiguracija.

## Uloga AI alata

OpenAI Codex (GPT-6) korišćen je za razvoj novog koda i dizajna, izradu provjera i dokumentacije, pokretanje browser testova i tehnički pregled izvora. Tesseract OCR pomogao je u čitanju skeniranih izvještaja. Izvorne vrijednosti su iz dostavljene ručne transkripcije i provjeravane su uz skenirane tabele. Fotografija je stvarni licencirani rad, a snimci su iz pokrenute aplikacije. Ni indeks ni portal u radu ne koriste AI. Dokument se može navesti kao zapis upotrebe alata pri nezavisnoj reviziji.
