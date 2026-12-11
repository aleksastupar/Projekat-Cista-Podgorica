import csv
from contextlib import closing
from decimal import Decimal
from fractions import Fraction
import io
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from portal.analysis import category, map_data, rank_groups, representative
from portal.app import create_app
from portal.database import DATA, build_database, open_database


def read_csv(name, folder=DATA):
    with (folder / name).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class PortalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.database = Path(cls.directory.name) / "test.sqlite3"
        build_database(cls.database)
        cls.app = create_app(cls.database)
        cls.app.testing = True

    def setUp(self):
        self.client = self.app.test_client()

    def get(self, path, **params):
        response = self.client.get(path, query_string=params)
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True)[:800])
        return response.get_json()

    def test_db_integrity_and_readonly(self):
        with closing(open_database(self.database)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            for table, count in [("sources", 4), ("cleanup_records", 74), ("location_groups", 32),
                                 ("geographic_references", 50)]:
                self.assertEqual(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], count)
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM cleanup_records")

    def test_invalid_import_keeps_prior_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / "data"
            target = path / "kept.sqlite3"
            shutil.copytree(DATA, source)
            shutil.copyfile(self.database, target)
            previous = target.read_bytes()
            for filename, before, after in [
                ("deponije.csv", "2022-02,", "2022-01,"),
                ("deponije.csv", "250,2601.57", "250,2601.571"),
                ("deponije.csv", "250,2601.57", "251,2601.57"),
                ("deponije.csv", "250,2601.57", "250,-2601.57"),
                ("deponije.csv", "250,2601.57", "0,2601.57"),
                ("orijentiri.csv", "2022-01,", "2022-99,"),
                ("orijentiri.csv", "42.4186", "999.4186"),
                ("orijentiri.csv", ",orijentir,", ",gps,"),
                ("grupe.csv", "2022-01,", "2022-99,"),
                ("kontrola_izvora.csv", "5300,-230", "5301,-231"),
            ]:
                with self.subTest(filename=filename, changed=after):
                    item = source / filename
                    original = item.read_bytes()
                    item.write_bytes(original.replace(before.encode(), after.encode(), 1))
                    self.assertNotEqual(original, item.read_bytes())
                    with self.assertRaises((ValueError, sqlite3.Error)):
                        build_database(target, source)
                    self.assertEqual(target.read_bytes(), previous)
                    self.assertFalse(list(path.glob(".uvoz-*")))
                    item.write_bytes(original)

    def test_first_start_and_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fresh.sqlite3"
            first = create_app(path).test_client().get("/api/records").get_json()
            assert path.is_file()
            build_database(path)
            second = create_app(path).test_client().get("/api/records").get_json()
            self.assertEqual(len(first["records"]), 74)
            self.assertEqual(first, second)

    def test_annual_totals_and_zeta_exclusion(self):
        stats = self.get("/api/stats")
        expected = [(2022, 18, 5070, 60538.55), (2023, 18, 11830, 168208.40),
                    (2024, 16, 6310, 99922.80), (2025, 22, 4920, 89852.85)]
        self.assertEqual([(r["year"], r["record_count"], r["waste_m3"], r["cost_eur"])
                          for r in stats["annual"]], expected)
        self.assertEqual(stats["totals"]["waste_m3"], 28130)
        self.assertEqual(stats["totals"]["cost_eur"], 418522.60)
        with closing(open_database(self.database)) as db:
            published = db.execute("SELECT published_m3 FROM sources WHERE year=2022").fetchone()[0]
        self.assertEqual(published, 5300)
        self.assertEqual(stats["annual"][0]["waste_m3"] - published, -230)
        zeta = ("Vukovački most", "Bistrice poslije pružnog prelaza", "Lazova ograda",
                "Berislavci", "Gostilj", "Pantovac", "Žaborovo", "Baljinice")
        descriptions = [row["description"] for row in self.get("/api/records", year=2022)["records"]]
        self.assertFalse(any(term in item for term in zeta for item in descriptions))

    def test_years_and_original_links(self):
        self.assertEqual(self.get("/api/years"), {"years": [2022, 2023, 2024, 2025]})
        results = self.get("/api/sources")["sources"]
        control = read_csv("kontrola_izvora.csv")
        self.assertEqual(len(results), 4)
        for result, expected in zip(results, control):
            self.assertEqual(result, {"year": int(expected["godina"]),
                                      "printed_page": int(expected["strana"]),
                                      "pdf_page": int(expected["pdf_strana"]),
                                      "url": expected["izvor_url"] + "#page=" + expected["pdf_strana"]})

    def test_health_and_http_readonly(self):
        self.assertEqual(self.get("/health")["status"], "ok")
        for path in ("/api/years", "/api/records", "/api/stats", "/api/map", "/api/hotspots",
                     "/api/sources", "/api/export"):
            response = self.client.post(path)
            self.assertEqual(response.status_code, 405)
            self.assertIn("error", response.get_json())
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.sqlite3"
            client = create_app(missing).test_client()
            missing.unlink()
            self.assertEqual(client.get("/health").status_code, 503)

    def test_repeated_descriptions_and_numeric_sort(self):
        records = self.get("/api/records", start=2024, end=2024, group="stocna", sort="waste_m3",
                           order="desc")["records"]
        by_id = {row["id"]: row for row in records}
        self.assertEqual(by_id["2024-14"]["description"], by_id["2024-15"]["description"])
        self.assertNotEqual(by_id["2024-14"]["waste_m3"], by_id["2024-15"]["waste_m3"])
        values = [row["waste_m3"] for row in records]
        self.assertEqual(values, sorted(values, reverse=True))
        all_records = self.get("/api/records", sort="cost_eur", order="desc")["records"]
        self.assertEqual([row["id"] for row in all_records if row["cost_eur"] == 3629],
                         ["2024-16", "2025-17", "2025-18"])

    def test_search_diacritics_and_period(self):
        self.assertEqual(self.get("/api/records", q="CEMOVSKO", year=2025),
                         self.get("/api/records", q="ćemovsko", start=2025, end=2025))
        self.assertGreater(self.get("/api/records", q="Gradjevinski")["totals"]["record_count"], 0)
        self.assertEqual(self.get("/api/records", q="Đukova"),
                         self.get("/api/records", q="Dukova"))
        self.assertEqual(self.get("/api/records", q="xxyyzz", year=2023)["totals"]["cost_per_m3"], None)
        self.assertEqual(len(self.get("/api/records")["records"]), 74)

    def test_csv_export_matches_filtered_numeric_order_and_origin(self):
        params = {"year": 2024, "group": "terminal", "sort": "waste_m3", "order": "desc",
                  "q": "cemovsko"}
        source = self.get("/api/records", **params)["records"]
        response = self.client.get("/api/export", query_string=params)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertTrue(response.data.startswith(b"\xef\xbb\xbf"))
        self.assertIn("attachment", response.headers["Content-Disposition"])
        rows = list(csv.DictReader(io.StringIO(response.data.decode("utf-8-sig"))))
        self.assertEqual([row["id"] for row in rows], [record["id"] for record in source])
        self.assertEqual(len(rows), 4)
        self.assertEqual(sum(Decimal(row["trosak_eur"]) for row in rows), Decimal("50019.00"))
        self.assertTrue(all(row["izvor_url"].endswith("#page=10") for row in rows))
        empty = self.client.get("/api/export?q=xxyyzz").data.decode("utf-8-sig")
        self.assertEqual(len(empty.splitlines()), 1)

    def test_stats_comparison_and_ratio_of_sums(self):
        stats = self.get("/api/stats", start=2022, end=2023, compare_start=2024, compare_end=2025,
                         metric="cost_per_m3", sort="cost_eur")
        self.assertEqual(stats["years"], [2022, 2023])
        self.assertEqual(stats["comparison"]["years"], [2024, 2025])
        self.assertAlmostEqual(stats["totals"]["cost_per_m3"], 228746.95 / 16900)
        self.assertAlmostEqual(stats["comparison"]["totals"]["cost_per_m3"], 189775.65 / 11230)
        self.assertEqual(stats["comparison"]["totals"]["record_count"], 38)
        rank = [row["cost_eur"] for row in stats["ranking"]]
        self.assertEqual(rank, sorted(rank, reverse=True))

    def test_every_reference_hotspot(self):
        api = self.get("/api/hotspots")
        entries = {entry["id"]: entry for entry in api["groups"]}
        self.assertEqual(len(entries), 32)
        self.assertEqual(api["normalization"], {"max_waste_m3": 4530, "max_cost_eur": 68585.30,
                                                "available_years": 4})
        translations = {"visoki": "high", "srednji": "medium", "niži": "low",
                        "neodređeno": "unidentified"}
        for expected in read_csv("referentni_rezultati_zarista.csv"):
            entry = entries[expected["grupa_id"]]
            with self.subTest(group=entry["id"]):
                self.assertEqual(entry["category"], translations[expected["prioritet"]])
                self.assertEqual(entry["record_count"], int(expected["zapisi"]))
                self.assertEqual(entry["years_count"], int(expected["godine_evidentirane"]))
                self.assertEqual(entry["waste_m3"], int(expected["otpad_m3"]))
                self.assertEqual(Decimal(str(entry["cost_eur"])), Decimal(expected["trosak_eur"]))
                self.assertEqual(entry["record_ids"], expected["ids"].split(";"))
                if expected["rezultat"]:
                    self.assertLessEqual(abs(Decimal(str(entry["score"])) -
                                             Decimal(expected["rezultat"])), Decimal("0.00005"))
                    self.assertAlmostEqual(sum(entry["components"].values()), entry["score"])
                    self.assertGreater(entry["rank"], 0)
                else:
                    self.assertIsNone(entry["score"])
                    self.assertIsNone(entry["rank"])

    def test_thresholds_apply_before_rounding(self):
        for value, label in [(Fraction("69.9999"), "medium"), (Fraction(70), "high"),
                             (Fraction("39.9999"), "low"), (Fraction(40), "medium"),
                             (None, "unidentified")]:
            self.assertEqual(category(value), label)

    def test_filter_does_not_change_index_and_ranking_without_coordinates(self):
        all_rows = self.get("/api/hotspots")
        result = self.get("/api/hotspots", category="medium", q="Kakaricka")
        self.assertEqual(result["normalization"], all_rows["normalization"])
        self.assertEqual(result["groups"], [row for row in all_rows["groups"] if row["id"] == "kakaricka"])
        no_reference = [row for row in all_rows["groups"] if not row["reference"] and row["rank"]]
        self.assertEqual(len(no_reference), 10)
        self.assertEqual(self.get("/api/hotspots", q="nema-takvog-teksta")["groups"], [])

    def test_year_choice_and_stable_secondary_sort(self):
        api = self.get("/api/hotspots", start=2025, end=2025, sort="years_count")
        entries = [row for row in api["groups"] if row["rank"]]
        self.assertEqual(api["normalization"]["available_years"], 1)
        self.assertTrue(all(not row["recurring"] and row["years_count"] == 1 for row in entries))
        self.assertEqual([row["id"] for row in entries], sorted(row["id"] for row in entries))
        full = self.get("/api/hotspots")["groups"]
        self.assertEqual([row["id"] for row in full], [row["id"] for row in
                         sorted(full, key=lambda row: (row["score"] is None, -(row["score"] or 0), row["id"]))])

    def test_all_group_totals_equal_stats(self):
        entries = self.get("/api/hotspots")["groups"]
        totals = self.get("/api/stats")["totals"]
        self.assertEqual(sum(entry["record_count"] for entry in entries), totals["record_count"])
        self.assertEqual(sum(entry["waste_m3"] for entry in entries), totals["waste_m3"])
        self.assertEqual(sum(Decimal(str(entry["cost_eur"])) for entry in entries),
                         Decimal(str(totals["cost_eur"])))

    def test_map_reference_provenance_and_no_duplicates(self):
        result = self.get("/api/map")
        self.assertEqual(result["coverage"], {"total_records": 74, "mapped_records": 50,
            "unmapped_records": 24, "coordinate_pairs": 22, "mapped_groups": 20, "ranked_groups": 30})
        refs = {row["id"]: (float(row["lat"]), float(row["lon"]))
                for row in read_csv("orijentiri.csv")}
        actual = {}
        for point in result["points"]:
            for record in point["records"]:
                self.assertNotIn(record["id"], actual)
                actual[record["id"]] = point["lat"], point["lon"]
        self.assertEqual(actual, refs)
        hotspots = {}
        for point in result["hotspot_points"]:
            for entry in point["groups"]:
                self.assertNotIn(entry["id"], hotspots)
                self.assertEqual((point["lat"], point["lon"]), refs[entry["reference_record_id"]])
                self.assertNotEqual(entry["category"], "unidentified")
                hotspots[entry["id"]] = entry
        self.assertEqual(hotspots["kakaricka"]["reference_count"], 2)
        self.assertEqual(hotspots["kakaricka"]["reference_record_id"], "2022-09")
        terminal = next(point for point in result["points"] if point["lat"] == 42.41437)
        self.assertEqual(len(terminal["records"]), 6)

    def test_map_period_matches_same_ranking(self):
        for year in [2022, 2023, 2024, 2025]:
            params = {"start": year, "end": year}
            map_response = self.get("/api/map", **params)
            hotspot_response = self.get("/api/hotspots", **params)
            spots = [entry for point in map_response["hotspot_points"] for entry in point["groups"]]
            self.assertEqual(sorted(spots + map_response["unmapped_groups"], key=lambda row: row["id"]),
                             sorted(hotspot_response["groups"], key=lambda row: row["id"]))
            self.assertTrue(all(record["year"] == year for point in map_response["points"]
                                for record in point["records"]))

    def test_two_groups_sharing_representative_coordinates(self):
        # Izolovani test: dva postojeća zapisa koriste isti orijentir u privremenoj kopiji.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "overlap.sqlite3"
            shutil.copyfile(self.database, path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("""
                    UPDATE geographic_references
                    SET (lat, lon) = (SELECT lat, lon FROM geographic_references WHERE record_id='2022-01')
                    WHERE record_id='2022-03'
                """)
            result = create_app(path).test_client().get("/api/map?start=2022&end=2022").get_json()
            collision = next(point for point in result["hotspot_points"] if len(point["groups"]) > 1)
            self.assertEqual({entry["id"] for entry in collision["groups"]}, {"dekar", "medun"})
            self.assertEqual(sum(entry["record_count"] for entry in collision["groups"]), 3)

    def test_empty_metrics_and_representative_tie(self):
        self.assertEqual(rank_groups([], [])["normalization"],
                         {"max_waste_m3": 0, "max_cost_eur": 0, "available_years": 0})
        self.assertEqual(map_data([], [2025])["points"], [])
        groups = {(42, 19): [{"id": "2025-01", "status": "podrucje"}],
                  (43, 19): [{"id": "2025-07", "status": "orijentir"}]}
        self.assertEqual(representative(groups)["id"], "2025-07")

    def test_input_validation(self):
        paths = [
            "/api/years?x=1", "/api/sources?year=2025", "/api/map?start=2021",
            "/api/map?start=2025&end=2022", "/api/map?start=2024&start=2024",
            "/api/map?end=2025%20", "/api/records?group=unknown", "/api/records?year=2026",
            "/api/records?year=2025&start=2024", "/api/records?sort=unknown",
            "/api/records?order=unknown", "/api/records?q=" + "a" * 121,
            "/api/hotspots?category=unknown", "/api/hotspots?sort=record_count",
            "/api/stats?metric=unknown", "/api/stats?compare_start=2022",
            "/api/export?sort=DROP", "/health?unknown=1",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()["error"]["code"], "invalid_query")
                self.assertNotIn("Traceback", response.get_data(as_text=True))
        self.assertEqual(self.client.get("/mapa?end=nesto").status_code, 400)
        self.assertEqual(self.client.get("/zarista/nepoznata-grupa").status_code, 404)
        self.assertEqual(self.client.get("/api/missing").is_json, True)

    def test_all_pages_and_accessible_empty_state(self):
        for path in ("/", "/mapa", "/zarista", "/zarista/terminal", "/statistika", "/podaci", "/izvori",
                     "/o-projektu"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn('lang="cnr-Latn"', response.get_data(as_text=True))
        self.assertIn("Nema zapisa", self.client.get("/podaci?q=nema_nema").get_data(as_text=True))
        self.assertIn("Poređenje unutar jedne godine",
                      self.client.get("/zarista?start=2025").get_data(as_text=True))
