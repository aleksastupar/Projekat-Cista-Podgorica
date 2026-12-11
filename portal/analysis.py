"""Filtriranje i analitika zajednički za HTML, JSON i izvoz."""
from collections import defaultdict
from fractions import Fraction
import re
import unicodedata


RECORD_SQL = """
SELECT r.id, r.source_year, r.row_number, r.description, r.waste_m3, r.cost_cents,
       g.id AS group_id, g.name AS group_name, g.basis, g.identified,
       s.url AS report_url, s.printed_page, s.pdf_page,
       geo.name AS reference_name, geo.lat, geo.lon, geo.status,
       geo.url AS reference_url, geo.note, geo.verified_date
FROM cleanup_records AS r
JOIN location_groups AS g ON r.group_id = g.id
JOIN sources AS s ON r.source_year = s.year
LEFT JOIN geographic_references AS geo ON r.id = geo.record_id
"""
CATEGORIES = {"high": "Visoki", "medium": "Srednji", "low": "Niži", "unidentified": "Neodređeno"}
RANK_SORTS = {"score": "Indeks prioriteta", "waste_m3": "Količina otpada",
              "cost_eur": "Trošak sanacije", "years_count": "Broj godina evidencije"}
METRICS = {"waste_m3": ("Količina otpada", "m³"), "cost_eur": ("Troškovi sanacije", "€"),
           "record_count": ("Broj zapisa", ""), "cost_per_m3": ("Trošak po m³", "€/m³")}


class InvalidQuery(ValueError):
    """Značenje neispravnog parametra namijenjeno korisniku."""


def check_params(args, allowed):
    for key in args:
        if key not in allowed:
            raise InvalidQuery(f"Nepoznat parametar: {key[:60]}.")
        if len(args.getlist(key)) != 1:
            raise InvalidQuery(f"Parametar {key} može se zadati samo jednom.")


def choice(args, key, options, default=""):
    value = args.get(key, default)
    if value not in options:
        raise InvalidQuery(f"Parametar {key} ima nepodržanu vrijednost.")
    return value


def parse_year(value, years, key):
    if not re.fullmatch(r"[0-9]{4}", value) or int(value) not in years:
        raise InvalidQuery(f"Parametar {key} mora biti dostupna izvještajna godina.")
    return int(value)


def period_filter(args, years, prefix=""):
    start_key, end_key = prefix + "start", prefix + "end"
    start = parse_year(args.get(start_key, str(years[0])), years, start_key)
    end = parse_year(args.get(end_key, str(years[-1])), years, end_key)
    if start > end:
        raise InvalidQuery("Početna godina ne može biti poslije završne godine.")
    return [year for year in years if start <= year <= end]


def text_filter(args):
    query = args.get("q", "").strip()
    if len(query) > 120:
        raise InvalidQuery("Pretraga može sadržati najviše 120 znakova.")
    return query


def normalize(text):
    folded = text.casefold().replace("đ", "d").replace("dj", "d")
    decomposed = unicodedata.normalize("NFKD", folded)
    return "".join(character for character in decomposed if not unicodedata.combining(character))


def load_records(db, years, group="", query=""):
    sql = RECORD_SQL + " WHERE r.source_year BETWEEN ? AND ?"
    params = [years[0], years[-1]]
    if group:
        sql += " AND r.group_id = ?"
        params.append(group)
    rows = db.execute(sql + " ORDER BY r.source_year, r.row_number", params)
    data = [dict(row) for row in rows]
    if query:
        words = normalize(query).split()
        data = [row for row in data if all(word in normalize(
            f"{row['id']} {row['description']} {row['group_name']} {row['reference_name'] or ''}"
        ) for word in words)]
    return data


def source_link(url, page):
    return f"{url}#page={page}"


def sources(db):
    return [
        {"year": row["year"], "printed_page": row["printed_page"], "pdf_page": row["pdf_page"],
         "url": source_link(row["url"], row["pdf_page"])}
        for row in db.execute("SELECT year, printed_page, pdf_page, url FROM sources ORDER BY year")
    ]


def groups(db):
    return [dict(row) for row in db.execute("SELECT id, name FROM location_groups ORDER BY name, id")]


def geo_reference(row):
    if row["reference_name"] is None:
        return None
    return {"name": row["reference_name"], "lat": row["lat"], "lon": row["lon"],
            "status": row["status"], "url": row["reference_url"], "note": row["note"],
            "verified_date": row["verified_date"]}


def as_record(row):
    return {"id": row["id"], "year": row["source_year"], "row_number": row["row_number"],
            "description": row["description"], "group_id": row["group_id"], "group": row["group_name"],
            "waste_m3": row["waste_m3"], "cost_eur": row["cost_cents"] / 100,
            "source": {"url": source_link(row["report_url"], row["pdf_page"]),
                       "printed_page": row["printed_page"], "pdf_page": row["pdf_page"]},
            "reference": geo_reference(row)}


def totals(rows):
    volume = sum(row["waste_m3"] for row in rows)
    cost_cents = sum(row["cost_cents"] for row in rows)
    return {"record_count": len(rows), "waste_m3": volume, "cost_eur": cost_cents / 100,
            "cost_per_m3": cost_cents / (volume * 100) if volume else None}


def period_summary(rows, years):
    return {
        "years": years, "totals": totals(rows),
        "annual": [{"year": year, **totals([row for row in rows if row["source_year"] == year])}
                   for year in years],
    }


def split_coordinates(rows):
    locations = defaultdict(list)
    for row in rows:
        if row["lat"] is not None:
            locations[row["lat"], row["lon"]].append(row)
    return locations


def representative(locations):
    if not locations:
        return None
    # Više relevantnih zapisa ima prednost, zatim orijentir nad područjem, pa prvi ID.
    chosen = min(locations.values(), key=lambda rows: (
        -len(rows), all(row["status"] != "orijentir" for row in rows), min(row["id"] for row in rows)
    ))
    return min(chosen, key=lambda row: (row["status"] != "orijentir", row["id"]))


def category(score):
    if score is None:
        return "unidentified"
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def rank_groups(rows, years, sort="score", priority="", query=""):
    by_group = defaultdict(list)
    for row in rows:
        by_group[row["group_id"]].append(row)
    summaries = {gid: totals(records) for gid, records in by_group.items()}
    known = [gid for gid, records in by_group.items() if records[0]["identified"]]
    costs = {gid: sum(row["cost_cents"] for row in records) for gid, records in by_group.items()}
    max_waste = max((summaries[gid]["waste_m3"] for gid in known), default=0)
    max_cost = max((costs[gid] for gid in known), default=0)
    ranked, unidentified = [], []
    for gid, records in by_group.items():
        first = records[0]
        recorded_years = sorted({row["source_year"] for row in records})
        metrics = summaries[gid]
        identified = bool(first["identified"])
        components = None
        score = None
        if identified:
            components = {
                "volume": Fraction(50 * metrics["waste_m3"], max_waste) if max_waste else Fraction(0),
                "years": Fraction(30 * len(recorded_years), len(years)) if years else Fraction(0),
                "cost": Fraction(20 * costs[gid], max_cost) if max_cost else Fraction(0),
            }
            score = sum(components.values(), Fraction(0))
        locations = split_coordinates(records)
        chosen = representative(locations) if identified else None
        entry = {
            "id": gid, "name": first["group_name"], "basis": first["basis"], **metrics,
            "years": recorded_years, "years_count": len(recorded_years),
            "recurring": len(recorded_years) >= 2,
            "category": category(score), "score": score, "components": components,
            "record_ids": [row["id"] for row in records],
            "reference": geo_reference(chosen) if chosen else None,
            "reference_record_id": chosen["id"] if chosen else None,
            "reference_count": len(locations),
            "sources": [{"year": row["source_year"],
                         "url": source_link(row["report_url"], row["pdf_page"])}
                        for row in {row["source_year"]: row for row in records}.values()],
        }
        if identified:
            ranked.append(entry)
        else:
            unidentified.append(entry)
    ranked.sort(key=lambda entry: (
        -(costs[entry["id"]] if sort == "cost_eur" else entry[sort]), entry["id"]
    ))
    unidentified.sort(key=lambda entry: entry["id"])
    for i, entry in enumerate(ranked, 1):
        entry["rank"] = i
    for entry in unidentified:
        entry["rank"] = None
    visible = [
        entry for entry in ranked + unidentified
        if (not priority or entry["category"] == priority)
        and all(word in normalize(entry["name"]) for word in normalize(query).split())
    ]
    for entry in visible:
        if entry["score"] is not None:
            entry["score"] = float(entry["score"])
            entry["components"] = {key: float(value) for key, value in entry["components"].items()}
    return {"years": years, "normalization": {"max_waste_m3": max_waste,
                                             "max_cost_eur": max_cost / 100,
                                             "available_years": len(years)},
            "groups": visible}


def map_data(rows, years):
    points = [{"lat": lat, "lon": lon, **totals(records),
               "records": [as_record(row) for row in records]}
              for (lat, lon), records in split_coordinates(rows).items()]
    ranked = rank_groups(rows, years)["groups"]
    hotspot_points = {}
    missing = []
    for entry in ranked:
        ref = entry["reference"]
        if not ref:
            missing.append(entry)
            continue
        key = (ref["lat"], ref["lon"])
        hotspot_points.setdefault(key, []).append(entry)
    unmapped = [as_record(row) for row in rows if row["lat"] is None]
    return {"years": years, "points": points,
            "hotspot_points": [{"lat": lat, "lon": lon, "groups": entries}
                               for (lat, lon), entries in hotspot_points.items()],
            "unmapped_records": unmapped, "unmapped_groups": missing,
            "coverage": {"total_records": len(rows), "mapped_records": len(rows) - len(unmapped),
                         "unmapped_records": len(unmapped), "coordinate_pairs": len(points),
                         "mapped_groups": sum(len(entries) for entries in hotspot_points.values()),
                         "ranked_groups": sum(entry["score"] is not None for entry in ranked)}}
