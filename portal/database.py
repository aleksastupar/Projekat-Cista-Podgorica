"""Transakcijski uvoz CSV-a i pristup SQLite bazi samo za čitanje."""
import argparse
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATABASE = ROOT / "instance" / "cista.sqlite3"
UNIDENTIFIED = {"toranj", "pozari_nepoznato"}
KNOWN_DIFFERENCES = {2022: (-230, 0)}


def read_csv(folder, filename, unique_field, fields):
    import pandas as pd

    path = folder / filename
    table = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
    if set(table.columns) != set(fields.split()) or table.empty:
        raise ValueError(f"{filename}: neočekivana zaglavlja ili prazan fajl")
    if table[unique_field].duplicated().any():
        raise ValueError(f"{filename}: duplirana vrijednost za {unique_field}")
    if table.apply(lambda col: col.str.strip().eq("").any()).any():
        raise ValueError(f"{filename}: nedostaje obavezna vrijednost")
    return table.to_dict("records")


def cents(value):
    amount = Decimal(value)
    pennies = amount * 100
    if not amount.is_finite() or pennies != pennies.to_integral_value():
        raise ValueError(f"Neispravan novčani iznos: {value}")
    return int(pennies)


def https_url(value):
    link = urlsplit(value)
    if link.scheme != "https" or not link.hostname or link.username or link.password or link.fragment:
        raise ValueError(f"Očekivan je HTTPS URL izvora bez fragmenta: {value}")
    return value


def import_data(db, folder):
    sources = read_csv(folder, "kontrola_izvora.csv", "godina",
                       "godina zapisi zbir_redova_m3 objavljeni_zbir_m3 razlika_m3 zbir_redova_eur "
                       "objavljeni_zbir_eur razlika_eur status strana pdf_strana izvor_url")
    source_by_year = {int(row["godina"]): row for row in sources}
    for year, row in source_by_year.items():
        db.execute("INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?)", (
            year, https_url(row["izvor_url"]), int(row["strana"]), int(row["pdf_strana"]),
            int(row["objavljeni_zbir_m3"]), cents(row["objavljeni_zbir_eur"])))
    records = read_csv(folder, "deponije.csv", "id",
                       "id godina redni_broj lokacija otpad_m3 trosak_eur strana izvor_url")
    grouping = read_csv(folder, "grupe.csv", "id", "id grupa_id grupa osnov")
    refs = read_csv(folder, "orijentiri.csv", "id",
                    "id orijentir lat lon geo_izvor geo_status napomena provjereno")
    assignments = {}
    group_names = {}
    for row in grouping:
        group_id = row["grupa_id"]
        if not re.fullmatch(r"[a-z0-9_]+", group_id):
            raise ValueError(f"Neispravan ID grupe: {group_id}")
        metadata = (row["grupa"], row["osnov"], int(group_id not in UNIDENTIFIED))
        if group_names.setdefault(group_id, metadata) != metadata:
            raise ValueError(f"Nedosljedan naziv ili osnov grupe: {group_id}")
        assignments[row["id"]] = group_id
    if assignments.keys() != {row["id"] for row in records}:
        raise ValueError("Svaki zapis mora pripadati jednoj grupi")
    db.executemany("INSERT INTO location_groups VALUES (?, ?, ?, ?)",
                   [(group_id, *metadata) for group_id, metadata in group_names.items()])
    for row in records:
        year, number = int(row["godina"]), int(row["redni_broj"])
        source = source_by_year.get(year)
        if row["id"] != f"{year}-{number:02d}" or source is None:
            raise ValueError(f"Neispravan ID ili godina: {row['id']}")
        if (row["izvor_url"], row["strana"]) != (source["izvor_url"], source["strana"]):
            raise ValueError(f"Nedosljedan izvor: {row['id']}")
        db.execute("INSERT INTO cleanup_records VALUES (?, ?, ?, ?, ?, ?, ?)", (
            row["id"], year, assignments[row["id"]], number, row["lokacija"],
            int(row["otpad_m3"]), cents(row["trosak_eur"])))
    for row in refs:
        lat, lon = float(row["lat"]), float(row["lon"])
        if not (42 < lat < 43 and 19 < lon < 20):
            raise ValueError(f"Orijentir izvan obuhvata ovih podataka: {row['id']}")
        db.execute("INSERT INTO geographic_references VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["orijentir"], lat, lon, row["geo_status"], https_url(row["geo_izvor"]),
            row["napomena"], date.fromisoformat(row["provjereno"]).isoformat()))
    validate_totals(db, source_by_year)


def validate_totals(db, controls):
    import pandas as pd

    totals = pd.read_sql_query("""
        SELECT source_year, waste_m3, cost_cents FROM cleanup_records
    """, db).groupby("source_year").agg(
        records=("waste_m3", "size"), volume=("waste_m3", "sum"), cost=("cost_cents", "sum"))
    for year, row in controls.items():
        expected = (int(row["zapisi"]), int(row["zbir_redova_m3"]), cents(row["zbir_redova_eur"]))
        if year not in totals.index or tuple(totals.loc[year]) != expected:
            raise ValueError(f"{year}: zbir pojedinačnih zapisa odstupa od kontrole")
        _, volume, cost = expected
        differences = (volume - int(row["objavljeni_zbir_m3"]),
                       cost - cents(row["objavljeni_zbir_eur"]))
        if differences != (int(row["razlika_m3"]), cents(row["razlika_eur"])):
            raise ValueError(f"{year}: razlika objavljenih i kontrolnih zbirova nije dosljedna")
        if differences != KNOWN_DIFFERENCES.get(year, (0, 0)):
            raise ValueError(f"{year}: nova ili promijenjena razlika u izvještaju: {differences}")


def build_database(destination=DATABASE, folder=DATA):
    """Validiraj cijeli uvoz prije zamjene baze; greška ostavlja prethodnu bazu netaknutom."""
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix=".uvoz-", suffix=".sqlite3", dir=destination.parent,
                            delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        with closing(sqlite3.connect(staged)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8-sig"))
            with db:
                import_data(db, Path(folder))
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite provjera integriteta nije uspjela")
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)


def open_database(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Izgradi SQLite bazu iz provjerenih CSV podataka.")
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--database", type=Path, default=DATABASE)
    args = parser.parse_args()
    try:
        build_database(args.database, args.data)
    except (ValueError, InvalidOperation, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Uvoz nije uspio: {error}\n")
    print("SQLite baza je izgrađena i provjerena.")
