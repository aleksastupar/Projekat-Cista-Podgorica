"""Flask rute za stranice, read-only API i izvoz."""
import csv
import io
from pathlib import Path
import sqlite3

from flask import Flask, Response, g, render_template, request, url_for
from werkzeug.exceptions import HTTPException, NotFound

from . import analysis as report
from .database import DATABASE, build_database, open_database


PERIOD = {"start", "end"}
RECORD_SORTS = {"record": "Godina i redni broj", "waste_m3": "Količina (m³)", "cost_eur": "Trošak (€)"}


def number(value, precision=0):
    if value is None:
        return "—"
    return f"{value:,.{precision}f}".translate(str.maketrans(",.", ".,"))


def period_label(years):
    return str(years[0]) if len(years) == 1 else f"{years[0]}–{years[-1]}"


def create_app(database=None):
    app = Flask(__name__)
    app.config["DATABASE"] = Path(database or DATABASE).resolve()
    if not app.config["DATABASE"].exists():
        build_database(app.config["DATABASE"])

    def get_db():
        if "db" not in g:
            g.db = open_database(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def available_years():
        return [row[0] for row in get_db().execute("SELECT year FROM sources ORDER BY year")]

    def period(extra=()):
        report.check_params(request.args, PERIOD.union(extra))
        return report.period_filter(request.args, available_years())

    def year_rows(years):
        return report.load_records(get_db(), years)

    @app.context_processor
    def template_values():
        return {"category_labels": report.CATEGORIES, "metric_labels": report.METRICS,
                "rank_sorts": report.RANK_SORTS, "record_sorts": RECORD_SORTS,
                "period_args": lambda years: {"start": years[0], "end": years[-1]},
                "page_endpoint": request.endpoint}

    app.add_template_filter(number)
    app.add_template_filter(period_label)

    def api_request():
        return request.path.startswith("/api/") or request.path == "/health"

    @app.errorhandler(report.InvalidQuery)
    def bad_query(error):
        if api_request():
            return {"error": {"code": "invalid_query", "message": str(error)}}, 400
        return render_template("error.html", code=400, message=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        messages = {404: "Tražena stranica nije pronađena.", 405: "Ova metoda nije podržana.",
                    500: "Došlo je do greške pri obradi zahtjeva."}
        message = messages.get(error.code, "Zahtjev nije mogao biti obrađen.")
        if api_request():
            return {"error": {"code": error.name.lower().replace(" ", "_"), "message": message}}, error.code
        return render_template("error.html", code=error.code, message=message), error.code

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.get("/")
    def home():
        years = available_years()
        rows = year_rows(years)
        annual = report.period_summary(rows, years)
        hotspots = report.rank_groups(rows, years)["groups"]
        return render_template("home.html", years=years, stats=annual, top=hotspots[:3])

    def map_results():
        years = period()
        return report.map_data(year_rows(years), years)

    @app.get("/mapa")
    def map_page():
        return render_template("map.html", payload=map_results(), available=available_years())

    @app.get("/api/map")
    def api_map():
        return map_results()

    def hotspot_results():
        years = period({"sort", "category", "q"})
        sort = report.choice(request.args, "sort", report.RANK_SORTS, "score")
        priority = report.choice(request.args, "category", {"", *report.CATEGORIES})
        query = report.text_filter(request.args)
        return report.rank_groups(year_rows(years), years, sort, priority, query), sort, priority, query

    @app.get("/zarista")
    def hotspots():
        data, sort, priority, query = hotspot_results()
        return render_template("hotspots.html", payload=data, available=available_years(),
                               sort=sort, priority=priority, query=query)

    @app.get("/zarista/<group_id>")
    def group_detail(group_id):
        years = period()
        rows = year_rows(years)
        data = report.rank_groups(rows, years)
        entry = next((entry for entry in data["groups"] if entry["id"] == group_id), None)
        if entry is None:
            raise NotFound()
        records = [report.as_record(row) for row in rows if row["group_id"] == group_id]
        return render_template("group.html", entry=entry, payload=data, records=records)

    @app.get("/api/hotspots")
    def api_hotspots():
        return hotspot_results()[0]

    def stats_results():
        years = period({"compare_start", "compare_end", "metric", "sort"})
        args = request.args
        metric = report.choice(args, "metric", report.METRICS, "waste_m3")
        sort = report.choice(args, "sort", report.RANK_SORTS, "waste_m3")
        rows = year_rows(years)
        result = report.period_summary(rows, years)
        result["metric"] = metric
        result["sort"] = sort
        result["ranking"] = [entry for entry in report.rank_groups(rows, years, sort)["groups"]
                             if entry["rank"] is not None]
        compare = None
        if args.get("compare_start") or args.get("compare_end"):
            if not args.get("compare_start") or not args.get("compare_end"):
                raise report.InvalidQuery("Za poređenje izaberite početnu i završnu godinu drugog perioda.")
            comparison_years = report.period_filter(args, available_years(), "compare_")
            compare = report.period_summary(year_rows(comparison_years), comparison_years)
        result["comparison"] = compare
        return result

    @app.get("/statistika")
    def stats_page():
        return render_template("stats.html", payload=stats_results(), available=available_years())

    @app.get("/api/stats")
    def api_stats():
        return stats_results()

    def record_results():
        years = period({"year", "group", "q", "sort", "order"})
        args = request.args
        year = args.get("year", "")
        if year:
            if PERIOD.intersection(args):
                raise report.InvalidQuery("Zadajte pojedinačnu godinu ili raspon godina.")
            years = [report.parse_year(year, years, "year")]
        group_options = report.groups(get_db())
        group = report.choice(args, "group", {"", *(row["id"] for row in group_options)})
        sort = report.choice(args, "sort", RECORD_SORTS, "record")
        order = report.choice(args, "order", {"asc", "desc"}, "asc")
        query = report.text_filter(args)
        rows = report.load_records(get_db(), years, group, query)
        fields = {"record": "id", "waste_m3": "waste_m3", "cost_eur": "cost_cents"}
        sorted_rows = sorted(rows, key=lambda row: row[fields[sort]], reverse=order == "desc")
        return {"years": years, "records": [report.as_record(row) for row in sorted_rows],
                "totals": report.totals(rows)}, {
                    "year": year, "group": group, "q": query, "sort": sort, "order": order
                }, group_options

    @app.get("/podaci")
    def records_page():
        data, filters, group_options = record_results()
        export_filters = {key: value for key, value in request.args.items()}
        return render_template("records.html", payload=data, available=available_years(),
                               filters=filters, group_options=group_options,
                               download=url_for("export", **export_filters))

    @app.get("/api/records")
    def api_records():
        return record_results()[0]

    @app.get("/api/export")
    def export():
        data, _, _ = record_results()
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(["id", "godina", "redni_broj", "lokacija", "grupa_id", "grupa",
                         "otpad_m3", "trosak_eur", "strana", "pdf_strana", "izvor_url"])
        for record in data["records"]:
            source = record["source"]
            writer.writerow([record["id"], record["year"], record["row_number"], record["description"],
                             record["group_id"], record["group"], record["waste_m3"],
                             f"{record['cost_eur']:.2f}", source["printed_page"], source["pdf_page"],
                             source["url"]])
        return Response("\ufeff" + buffer.getvalue(), content_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="cista-podgorica.csv"'})

    @app.get("/izvori")
    def sources_page():
        return render_template("sources.html", sources=report.sources(get_db()))

    @app.get("/o-projektu")
    def about():
        return render_template("about.html")

    @app.get("/api/sources")
    def api_sources():
        report.check_params(request.args, ())
        return {"sources": report.sources(get_db())}

    @app.get("/api/years")
    def api_years():
        report.check_params(request.args, ())
        return {"years": available_years()}

    @app.get("/health")
    def health():
        report.check_params(request.args, ())
        try:
            count = get_db().execute("SELECT COUNT(*) FROM cleanup_records").fetchone()[0]
        except sqlite3.Error:
            return {"status": "unavailable"}, 503
        return {"status": "ok" if count else "unavailable"}, 200 if count else 503

    return app
