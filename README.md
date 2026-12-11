# Čista Podgorica

Čista Podgorica je portal za pregled sanacija neuređenih odlagališta iz četiri godišnja izvještaja Glavnog grada Podgorice (2022–2025). Povezuje pojedinačne zapise sa izvornim PDF tabelama, prikazuje provjerene geografske orijentire i računa istorijski indeks prioriteta. Na mapi žarišta koriste koncentrične talase sa opcijom za statičan prikaz.

**Autori** · Aleksa Stupar (24/105) i Dalil Hadziahmetović (24/043)  
**Predmet** · Savremene tehnologije, FIST, III godina

## Pokretanje na Windowsu

1. Raspakujte cijeli ZIP i otvorite folder CistaPodgorica. Potreban je Python 3.12 ili noviji. Na Windowsu je dovoljan Python Launcher ili Python dostupan kroz PATH.
2. Prvi put pokrenite INSTALIRAJ.bat. Skripta pravi lokalni virtuelni prostor, instalira pakete i validira uvoz.
3. Pokrenite POKRENI.bat. Skripta otvara [lokalni portal](http://127.0.0.1:5000). Server se zaustavlja kombinacijom Ctrl+C.

Prva instalacija zavisnosti traži internet. Poslije instalacije baza, dizajn, grafikoni i Leaflet rade lokalno. Online veza potrebna je za OSM kartografsku podlogu i spoljne izvore. Ako podloga nije dostupna, orijentiri, popup sadržaj, legenda i tabele ostaju funkcionalni.

## Pokretanje iz terminala

Windows PowerShell, iz korijena projekta

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 -m portal.database
.\.venv\Scripts\python.exe -X utf8 -m portal.local
```

macOS ili Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m portal.database
.venv/bin/python -m portal.local
```

Opcije lokalnog servera su `--port` i `--bez-browsera`. Primjer za zauzeti port je `python -m portal.local --port 5001` iz aktivnog virtuelnog okruženja. Server se vezuje na lokalnu povratnu adresu. Objavu pokreće Gunicorn prema [uputstvu za GitHub i Render](docs/OBJAVA.md).

## Testiranje

Sa aktivnim virtuelnim okruženjem pokrenite:

```sh
python -X utf8 docs/PROVJERI_PODATKE.py
python -X utf8 -m unittest discover -s tests -v
python -m pip install -r requirements-test.txt
python -m tests.browser_checks --channel chrome
```

Za Playwright Chromium bez instaliranog Chromea, pokrenite `python -m playwright install chromium` i izostavite `--channel chrome`. Moguće je navesti `--channel msedge`. Browser provjera pokreće sopstveni lokalni server i provjerava stvarne OSM pločice. Snimke iz novog prolaza dobijate opcijom `--snimci test-output`.

## Ažuriranje podataka

1. Po objavi godišnjeg izvještaja prepišite tabelu Glavnog grada u `data/deponije.csv`. U `data/kontrola_izvora.csv` evidentirajte PDF, brojeve strana i oba zbira. Sačuvajte ponovljene opise s izvornim rednim brojem.
2. Za svaki zapis obrazložite pripadnost grupi u `data/grupe.csv`. Geografsku referencu sa dokazivim URL-om i datumom unesite u `data/orijentiri.csv` samo kada je utvrđena. Dokumentujte sve promjene u metodologiji. Ako se uvodi nova neodređena grupa, unesite njen ID u `UNIDENTIFIED` u `portal/database.py`.
3. Nezavisno pripremite novi referentni CSV za indeks i očekivane testne vrijednosti. Fiksne kontrole u izdvojenom skriptu i testovima predstavljaju isporučeni skup 2022–2025. Ažurirajte ih tek nakon provjere novih izvora.
4. Zaustavite lokalni server, pokrenite `python -m portal.database`, zatim kontrolu i testove. Uvoz pravi novu SQLite bazu u `instance/` i zamjenjuje postojeću tek nakon potpune validacije. Render gradi bazu iz verzionisanih CSV-a pri svakom startu. Podaci za reviziju su u repozitorijumu.

## Dokumentacija

- [Arhitektura, ER model i tok podataka](docs/ARHITEKTURA.md)
- [Funkcionalni i nefunkcionalni zahtjevi i korisnički scenariji](docs/ZAHTJEVI.md)
- [API ugovor i primjeri](docs/API.md)
- [Metodologija, stranice i izvori](docs/METODOLOGIJA.md)
- [Izvještaj o testiranju i snimci](docs/TESTIRANJE.md)
- [GitHub i Render](docs/OBJAVA.md)
- [Licencirani resursi](docs/RESURSI.md)
