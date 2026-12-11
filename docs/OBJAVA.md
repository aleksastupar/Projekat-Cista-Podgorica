# Uputstvo za GitHub i Render

Pripremljeni paket je za nezavisnu provjeru prije objave. Korijen novog repozitorijuma je folder CistaPodgorica. U isporuci su kôd, originalni ulazni CSV-ovi, biblioteke, testovi, dokumentacija i stvarni snimci. Posebno dostavljene referentne arhive, skenirani PDF-ovi i fakultetski obrasci ostaju u izvornom paketu. PDF izvori su dostupni putem direktnih linkova.

## GitHub

1. Nakon revizije napravite prazan repozitorijum na GitHub nalogu koji će biti vlasnik projekta, bez automatskog kreiranja README-a, licence ili .gitignore. [GitHub uputstvo za postojeći lokalni projekat](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
2. Iz raspakovanog projekta izvršite sljedeće komande. Git će primijeniti .gitignore za lokalnu bazu, virtuelno okruženje, cache i uobičajene fajlove sa tajnama.

```sh
git init -b main
git add .
git status --short
git commit -m "Čista Podgorica – završna aplikacija"
```

3. Sa stranice repozitorijuma kopirajte njegov stvarni Git URL. Na primjer, u aktivnom PowerShell-u ga unesite na upit i pošaljite granu.

```powershell
$repoUrl = Read-Host "Unesite URL svog GitHub repozitorijuma"
git remote add origin $repoUrl
git push -u origin main
```

## Render

1. Na Render nalogu izaberite **New → Blueprint** i povežite stvarni repozitorijum. Blueprint automatski učitava render.yaml iz korijena. Konfiguracija bira Python Web Service i verziju iz .python-version.
2. Provjerite da je komanda za build `pip install -r requirements.txt`, a komanda za start `python -m portal.database && gunicorn --bind 0.0.0.0:$PORT --workers 2 'portal.app:create_app()'`. Putanja zdravstvene provjere je /health. Render dodjeljuje PORT pri pokretanju. Automatsko ponovno objavljivanje iz commit-a je isključeno u konfiguraciji.
3. Na startu se validirana baza izgradi iz repozitorijumskih CSV-ova prije starta WSGI radnika. Lokalni disk treba samo za izvedenu bazu. Njeno ponovno stvaranje pri restartu daje iste podatke. Nema upisnih HTTP ruta ni sačuvanih korisničkih izmjena.
4. Po prvoj stvarnoj objavi kopirajte URL servisa iz Render Dashboard-a. Ako postoji više servisa, koristite adresu samo onog čiji commit odgovara revidiranoj verziji.

## Provjera javnih adresa

Otvorite GitHub i Render link u privatnom prozoru, provjerite početnu stranicu, /health, /api/years, /api/records i uvjerite se da mapa u učitanom demou prikazuje OSM pločice i žarišta. Trenutni skup u /api/records treba da vrati totals.record_count 74. Provjerite bar jedan PDF i CSV izvoz. Tek poslije te provjere zabilježite stvarne adrese za fakultetske obrasce.

Podešavanja komandi i polja upoređena su sa [Render uputstvom za Flask](https://render.com/docs/deploy-flask), [Blueprint specifikacijom](https://render.com/docs/blueprint-spec) i [opisom izbora Python verzije](https://render.com/docs/python-version).
