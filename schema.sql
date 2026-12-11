CREATE TABLE sources (
    year INTEGER PRIMARY KEY CHECK (year BETWEEN 1900 AND 2100),
    url TEXT NOT NULL,
    printed_page INTEGER NOT NULL CHECK (printed_page > 0),
    pdf_page INTEGER NOT NULL CHECK (pdf_page > 0),
    published_m3 INTEGER NOT NULL CHECK (published_m3 >= 0),
    published_cost_cents INTEGER NOT NULL CHECK (published_cost_cents >= 0)
) STRICT;

CREATE TABLE location_groups (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    basis TEXT NOT NULL,
    identified INTEGER NOT NULL CHECK (identified IN (0, 1))
) STRICT;

CREATE TABLE cleanup_records (
    id TEXT PRIMARY KEY NOT NULL,
    source_year INTEGER NOT NULL REFERENCES sources(year),
    group_id TEXT NOT NULL REFERENCES location_groups(id),
    row_number INTEGER NOT NULL CHECK (row_number > 0),
    description TEXT NOT NULL,
    waste_m3 INTEGER NOT NULL CHECK (waste_m3 > 0),
    cost_cents INTEGER NOT NULL CHECK (cost_cents >= 0),
    UNIQUE (source_year, row_number)
) STRICT;

CREATE TABLE geographic_references (
    record_id TEXT PRIMARY KEY NOT NULL REFERENCES cleanup_records(id),
    name TEXT NOT NULL,
    lat REAL NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lon REAL NOT NULL CHECK (lon BETWEEN -180 AND 180),
    status TEXT NOT NULL CHECK (status IN ('orijentir', 'podrucje')),
    url TEXT NOT NULL,
    note TEXT NOT NULL,
    verified_date TEXT NOT NULL
) STRICT;

CREATE INDEX records_group ON cleanup_records(group_id);
