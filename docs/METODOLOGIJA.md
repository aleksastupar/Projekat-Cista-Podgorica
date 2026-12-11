# Podaci i metodologija (verzija 1, 11.12.2026.)

## Izvori i obuhvat
Iz godišnjih izvještaja Glavnog grada ručno su prenesene tabele saniranih neuređenih odlagališta. Jedan red je jedan zapis izvještaja, ne nužno jedinstvena deponija niti pojedinačan događaj sa poznatim datumom. Nazivi su prepisani uz sitne tipografske razlike. Godina je godina izvještavanja; datum sanacije nije poznat. Količina je m³, ne tona. Troškovi su nominalni EUR, bez inflacione korekcije. Godišnje ažuriranje nakon objavljivanja i provjere izvještaja; nije live feed.

| Godina | Broj redova | Zbir redova m³ | Objavljeni zbir m³ | EUR | Strana dokumenta / PDF stranica |
|---|---:|---:|---:|---:|---|
| 2022 | 18 | 5070 | 5300 | 60538.55 | 8 / 9 |
| 2023 | 18 | 11830 | 11830 | 168208.40 | 10 / 11 |
| 2024 | 16 | 6310 | 6310 | 99922.80 | 9 / 10 |
| 2025 | 22 | 4920 | 4920 | 89852.85 | 10 / 11 |
| Ukupno | 74 | 28130 | 28360 | 418522.60 | |

Izvori:
- 2022: https://starisajtskupstine.podgorica.me/wp-content/uploads/2023/06/25.Izvje%C5%A1taj-o-sprovo%C4%91enju-Plana-upravljanja-komunalnim-i-neopasnim-gra%C4%91evinskim-otpadom-u-Glavnom-gradu-Podgorica-za-2022.-godinu.pdf#page=9
- 2023: https://gg.podgorica.me/wp-content/uploads/2024/05/31.Izvjestaj-o-sprovodenju-Plana-upravljanja-komunalnim-i-neopasnim-gradevinskim-otpadom-u-Glavnom-gradu-Podgorica-za-2023.-godinu.pdf#page=11
- 2024: https://skupstina.podgorica.me/wp-content/uploads/2025/04/47.-Izvjestaj-o-sprovodenju-Plana-upravljanja-komunalnim-i-neopasnim-gradevinskim-otpadom-u-Glavnom-gradu-Podgorica-za-2024.-godinu.pdf#page=10
- 2025: https://skupstina.podgorica.me/wp-content/uploads/2026/07/image2026-07-10-183111.pdf#page=11

2022: zasebnu tabelu za Zetu (8 redova, 790 m³) ne uključivati. Sačuvati 5300 kao objavljeni zbir, 5070 kao reprodukovani zbir pojedinačnih redova i razliku −230 (redovi minus objavljeno). Aplikacija koristi 5070 za konzistentnost sa tabelama, izvozom, mapom i analizom. U korisničkom interfejsu, posteru i izlaganju koristiti neutralnu oznaku „zbir pojedinačnih zapisa“ za agregate. Razliku čuvati u internoj kontroli izvora; nema potrebe za posebnim upozorenjem na početnoj stranici ili grafikonima. Ako se prikazuju oba zbira, jasno razlikovati njihove definicije. Ne ispravljati pojedinačne redove bez izvora. Nema neslaganja troškova. Odsustvo zapisa ne znači odsustvo otpada; ne praviti zaključke o uspješnosti prevencije samo iz količine uklonjenog otpada. 2026. nije obuhvaćena jer godišnji podaci nijesu pripremljeni.

## Struktura i validacija
`deponije.csv` — id, godina, redni_broj, lokacija, otpad_m3, trosak_eur, strana, izvor_url. ID je godina i redni broj (npr. 2024-01). Čuvati sve redove, uključujući iste opise sa različitim ID. `grupe.csv` — tačno jedna analitička grupa po zapisu, dokumentovan osnov. `orijentiri.csv` — 50 zapisa, 22 različita para koordinata; preostala 24 zapisa nemaju utvrđene koordinate. `kontrola_izvora.csv` — kontrolni godišnji zbirovi i linkovi. `referentni_rezultati_zarista.csv` — izvedeni kontrolni rezultati; nije izvor novih mjerenja.

CSV UTF-8 sa BOM, decimalna tačka za mašinsku obradu. U bazi trošak kao cjelobrojni centi; Decimal pri uvozu. Odbiti nepoznate/duple ID, negativne troškove, količine <=0, neispravne godine i reference. Ne brisati zapise na osnovu sličnog naziva. Transakcijski uvoz; sačuvati porijeklo svake stavke. Izvještaj o kontroli mora razlikovati poznato neslaganje 2022. od nove greške pri uvozu.

## Geografski prikaz
Koordinate su orijentiri ili referentne tačke naselja, ne GPS deponija. Izvori su u svakom redu orijentira (Mapcarta, GeoView, imenik Stočne pijace uz potvrdu službenog opisa). Npr. carinski terminal ima koordinate 42.41437, 19.26254; sanacije su opisane preko puta ili na prilazu. Jedna referentna tačka može imati više redova iz različitih godina ili zona. Ne pomjerati marker da bi se izbjeglo preklapanje; objediniti zapise u popup/listi na istoj koordinati. Prikaži status `orijentir` ili `podrucje` i link izvora, bez lažnog radijusa preciznosti. Nepoznate lokacije prikazati u tabeli, a na mapi jasno navesti koliko je zapisa prikazano/izostavljeno. Grupa može imati više orijentira: pri prikazu žarišta ne duplirati zbir grupe; prikazati povezane orijentire i isti ID grupe uz jasno označavanje ili po jedan dokumentovani reprezentativni orijentir sa oznakom šireg područja. Ne računati gustinu na osnovu dupliranih referentnih tačaka; heatmap nije obavezna i izostavlja se zbog preciznosti podataka. OSM atribucija, dozvoljen pristup pločicama, bez masovnog preuzimanja. Ne geokodirati pri svakom učitavanju.

## Žarišta: istorijski indeks prioriteta
Ručno definisane analitičke grupe (32) koriste naziv područja ili zajedničkog orijentira. Grupisanje šireg područja ne dokazuje ponovnu pojavu na identičnoj tački. Primjeri: Carinski terminal i prilaz, Stočna pijaca i okolina, Kakaricka gora, City kvart. Dva neodređena opisa (`toranj`, `pozari_nepoznato`) zadržati u ukupnim statistikama ali izostaviti iz rangiranja jer se područje ne može identifikovati. Za grupisanje nepoznatih koordinata dovoljni su jasni tekstualni nazivi; rangiranje uključuje i grupe bez markera. Ne povezivati automatski opšte protivpožarne puteve 2025. sa konkretnim Ćemovskim poljem 2023.

Za izabrani vremenski period sa N dostupnih izvještajnih godina računamo po grupi V (zbir m³), C (zbir troškova), Y (broj različitih godina u kojima je grupa evidentirana), R (broj redova). Vmax i Cmax su najveći V i C među svim identifikovanim grupama u tom vremenskom periodu, prije pretrage ili filtera prikaza. Formula:

I = 50 × V / Vmax + 30 × Y / N + 20 × C / Cmax.

Ako je imenilac nula, odgovarajući član je 0. Prazan period daje prazne rezultate; nema beskonačnosti. N predstavlja dostupne izvještajne godine u izboru, ne broj godina sa zapisom u pojedinačnoj grupi. Prioritet: visok I>=70; srednji 40<=I<70; niži I<40. Prikaz zaokružiti na dvije decimale, a kategorije i poredak računati prije zaokruživanja (kod jednakosti stabilno sortirati po ID). Ponderi i pragovi su projektna heuristika, nisu službeni standard niti predviđanje rizika. Količina i trošak povezani su; indeks predstavlja istorijsko komunalno/finansijsko opterećenje, ne vjerovatnoću, zdravlje ili opasnost. Omogućiti zasebno rangiranje po količini, trošku i godinama evidentiranja. Oznaka `evidentirano u više godina` kad Y>=2; ne tvrditi tačnu frekvenciju događaja. Jednogodišnji izbor opisati kao poređenje unutar godine; međugodišnje ponavljanje nije mjerljivo u tom izboru. Pri promjeni perioda normalizacija se mijenja; indeksi iz različitih perioda nijesu direktno uporedivi.

Kontrolni rezultati za 2022–2025: terminal 4530 m³ / 68585.30 EUR / 3 godine / I=92.50; City kvart 3780 m³ / 52279.80 EUR / 2 godine / I≈71.97; Novi Duvanski 3250 m³ / 43789.20 EUR / 2 godine / I≈63.64; Kakaricka gora 1850 m³ / 26101.55 EUR / 4 godine / I≈58.03. Kompletna tabela u CSV.

## Informacije za korisnika
Zbir količina, zbir troškova, broj redova, trošak/m³ kao odnos zbirova (ne prosjek odnosa), poređenje godina, rangiranje grupa, izvor za svaki red, broj mapiranih i nemapiranih zapisa. Grafikon ne sugeriše trenutno stanje. Preporuke su uslovne: istorijski opterećene oblasti razmotriti za dodatni nadzor i provjeru na terenu; potrebni aktuelni podaci za operativne odluke. Bez anketa, simulacije, automatskog predviđanja i izmišljanja GPS podataka.
