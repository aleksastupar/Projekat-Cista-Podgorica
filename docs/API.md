# Read-only API

Rute se koriste metodom GET. JSON je UTF-8 i ima tip application/json. Vrijednosti m³ i broj zapisa su cijeli brojevi. Troškovi u JSON-u su brojčani iznosi EUR. Sufiks cost_per_m3 označava EUR/m³. Količine i troškovi se sabiraju kao cijeli m³ i centi, prije konverzije. Null označava podatak koji nije raspoloživ ili odnos sa imeniteljem nula. Redosljed ključeva JSON objekta nije dio ugovora.

## Rute i filteri

| Ruta | Parametri | Odgovor |
|---|---|---|
| /health | Nema | status ok (200) ili unavailable (503). Provjerava pristup tabeli sa zapisima i njenu popunjenost. |
| /api/years | Nema | years, niz dostupnih izvještajnih godina po rastućem redosljedu. |
| /api/sources | Nema | sources, niz objekata year, printed_page, pdf_page, url sa PDF fragmentom. |
| /api/records | start, end ili year, group, q, sort, order | years, totals, records. |
| /api/export | Isti kao /api/records | UTF-8 CSV sa BOM i zaglavljem, decimalnom tačkom, direktnim izvorom i oba broja strane. Vraća se kao datoteka cista-podgorica.csv. |
| /api/stats | start, end, compare_start, compare_end, metric, sort | years, totals, annual, metric, sort, ranking, comparison. |
| /api/map | start, end | years, points, hotspot_points, unmapped_records, unmapped_groups, coverage. |
| /api/hotspots | start, end, category, q, sort | years, normalization, groups. |

Start i end su uključive granice iz /api/years. Svaka izostavljena granica obuhvata najraniju ili najnoviju godinu, kako odgovara. Poređenje se aktivira sa dvije validne granice compare_start i compare_end. Ako obje izostaju ili su prazne, comparison je null. Year bira pojedinačnu godinu i ne kombinuje se sa start/end. Prazno year, group, q ili category znači da taj filter nije primijenjen.

Group je ID iz `group_id` zapisa. Pretraga zapisa q traži sve riječi u opisu, grupi, ID-u ili nazivu orijentira. Na /api/hotspots q traži po nazivu grupe. Pretraga prihvata do 120 znakova, bez obzira na velika slova ili dijakritike (đ prihvata i zamjene d i dj).

| Parametar | Vrijednosti i podrazumijevani izbor |
|---|---|
| sort zapisa | record (godina i redni broj, podrazumijevano), waste_m3 ili cost_eur. |
| order zapisa | asc (podrazumijevano) ili desc. Jednake brojčane vrijednosti zadržavaju izvorni redosljed ID-a. |
| sort grupa | score (podrazumijevano na /api/hotspots), waste_m3 (podrazumijevano na /api/stats), cost_eur ili years_count. Opadajuće, uz ID grupe kod jednakosti. |
| category | high, medium, low, unidentified ili prazno za sve. Filter se primjenjuje poslije izračuna indeksa i dodjele ranga. |
| metric | waste_m3 (podrazumijevano), cost_eur, record_count ili cost_per_m3. Određuje izabranu mjeru grafikona. |

## Formati odgovora

- totals ima record_count, waste_m3, cost_eur i cost_per_m3. Svaki annual element dodaje year. Comparison, kada je izabran, sadrži svoje years, totals i annual.
- Record ima id, year, row_number, description, group_id, group, waste_m3, cost_eur, source i reference. Source sadrži url, printed_page i pdf_page. Reference je null ili sadrži name, lat, lon, status (orijentir ili podrucje), url, note i verified_date kao ISO datum.
- Grupa u groups ili ranking ima id, name, basis, četiri polja totals, years (godine sa zapisima), years_count, recurring, category, score, components, record_ids, reference, reference_record_id, reference_count, sources i rank. Components sadrži volume, years i cost (doprinosi indeksu na skali od 0 do 100). Za neodređene grupe score, components, reference, reference_record_id i rank su null. Izlazne vrijednosti score i components su JSON brojevi bez zaokruživanja na prikazne dvije decimale. Rang i kategorija koriste egzaktan razlomak prije JSON konverzije. Normalization sadrži max_waste_m3, max_cost_eur i available_years.
- Svaka points stavka mape sadrži lat, lon, totals kao pojedinačna zbirna polja i records sa svim zapisima na tom paru koordinata. Stavke hotspot_points imaju lat, lon i groups koje dijele reprezentativni par. Unmapped_records i unmapped_groups sadrže odgovarajuće objekte kao gore. Coverage ima total_records, mapped_records, unmapped_records, coordinate_pairs, mapped_groups i ranked_groups. Rangiranje uključuje identifikovane grupe bez orijentira.
- /api/records vraća prazan niz i zbirove nula kada filter nema pogodaka. CSV u tom slučaju sadrži zaglavlje.

## Primjeri sa isporučenim podacima

```http
GET /api/years
```

```json
{"years":[2022,2023,2024,2025]}
```

```http
GET /api/records?year=2024&group=terminal&sort=waste_m3&order=desc
GET /api/export?year=2024&group=terminal&sort=waste_m3&order=desc
GET /api/stats?start=2024&end=2025&compare_start=2022&compare_end=2023
GET /api/map?start=2024&end=2024
GET /api/hotspots?start=2022&end=2025&category=high
```

Prvi zahtjev vraća zapise 2024-01 do 2024-04 sa ukupno 3.480 m³ i 50.019,00 EUR. Izvoz koristi isti filter i numerički redosljed. Za cio period Carinski terminal i prilaz ima indeks 92,50 u visokoj kategoriji.

## Greške

Nepoznati ili ponovljeni parametri, nepodržana vrijednost, obrnuti period ili preduga pretraga daju HTTP 400. Nepostojeća ruta daje 404, a upisne HTTP metode daju 405. Neočekivana greška daje generičan 500 bez traga izvršavanja u odgovoru. Health check daje 503 za praznu ili nedostupnu bazu.

```json
{"error":{"code":"invalid_query","message":"Početna godina ne može biti poslije završne godine."}}
```
