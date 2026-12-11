"""Provjera stvarne aplikacije u Chromiumu i snimanje interfejsa."""
import argparse
import csv
from pathlib import Path
import tempfile
from threading import Thread

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import WSGIRequestHandler, make_server

from portal.app import create_app


class QuietRequests(WSGIRequestHandler):
    def log_request(self, code="-", size="-"):
        pass


def watch(page):
    issues = []
    tiles = []
    page.on("pageerror", lambda error: issues.append(str(error)))
    def read_console(message):
        expected = ("400" in message.text and
                    "/api/map?start=2025&end=2024" in message.location.get("url", ""))
        if message.type == "error" and not expected:
            issues.append(message.text)

    page.on("console", read_console)

    def read_tile(response):
        if response.url.startswith("https://tile.openstreetmap.org/"):
            tiles.append((response.status, response.headers.get("x-blocked"),
                          response.headers.get("content-type", "")))

    page.on("response", read_tile)
    return issues, tiles


def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), page.url


def snapshot(page, output, name, full=False):
    if output:
        page.evaluate("document.fonts.ready")
        page.screenshot(path=output / (name + ".png"), full_page=full, timeout=15000)


def live_tiles(page, tiles):
    expect(page.locator(".leaflet-tile-loaded").first).to_be_visible(timeout=15000)
    assert any(code in (200, 304) and not blocked and "image/" in content
               for code, blocked, content in tiles), tiles
    assert not any(blocked for _, blocked, _ in tiles), tiles
    expect(page.locator("#tile-status")).to_be_hidden()


def desktop(browser, base, output):
    page = browser.new_page(viewport={"width": 1440, "height": 1100}, accept_downloads=True)
    issues, tiles = watch(page)
    page.goto(base)
    expect(page.get_by_role("heading", level=1)).to_contain_text("Podgorica")
    expect(page.locator(".metric").first).to_contain_text("74")
    assert page.locator(".hero img").evaluate("(image) => image.complete && image.naturalWidth > 0")
    no_overflow(page)
    snapshot(page, output, "01-pocetna", full=True)
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Preskoči na sadržaj")).to_be_focused()

    page.get_by_role("link", name="Istraži mapu").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Mapa sanacija")
    live_tiles(page, tiles)
    expect(page.locator(".record-marker")).to_have_count(22)
    expect(page.locator(".hotspot-marker")).to_have_count(20)
    map_area = page.locator("#leaflet-map")
    map_area.focus()
    pane_offset = map_area.locator(".leaflet-map-pane").evaluate("(element) => element.style.transform")
    page.keyboard.press("ArrowRight")
    page.wait_for_function(
        "(offset) => document.querySelector('.leaflet-map-pane').style.transform !== offset", arg=pane_offset
    )
    page.get_by_role("button", name="Prikaži sve tačke").click()
    for key, width, label in [("high", "64px", "Visoki"), ("medium", "48px", "Srednji"),
                              ("low", "32px", "Niži")]:
        ring = map_area.locator(f".hotspot-marker.{key} .hotspot-ring").first
        assert ring.evaluate("(element) => getComputedStyle(element).width") == width
        expect(page.locator(".legend-list")).to_contain_text(label)
    ring = map_area.locator(".hotspot-ring").first
    assert ring.evaluate("(element) => getComputedStyle(element).animationName") == "map-wave"

    page.get_by_label("Žarišta", exact=True).uncheck()
    expect(page.locator(".hotspot-ring")).to_have_count(0)
    expect(page.locator(".record-marker")).to_have_count(22)
    page.get_by_label("Sanacije", exact=True).uncheck()
    expect(page.locator(".record-marker")).to_have_count(0)
    page.get_by_label("Žarišta", exact=True).check()
    expect(page.locator(".hotspot-marker")).to_have_count(20)
    page.get_by_label("Sanacije", exact=True).check()
    page.get_by_label("Zaustavi talase").check()
    assert ring.evaluate("(element) => getComputedStyle(element).animationName") == "none"
    expect(page.locator(".hotspot-marker").first.locator(".hotspot-ring")).to_have_count(3)
    snapshot(page, output, "02-mapa-zarista")

    terminal = page.get_by_role("button", name="Žarište · Carinski terminal i prilaz · Visoki", exact=True)
    center = terminal.locator(".hotspot-center")
    blue_center = page.get_by_role("button", name="Sanacije · Carinski terminal Zetatrans · Zapisi: 6",
                                   exact=True).locator(".record-dot")
    box1, box2 = center.bounding_box(), blue_center.bounding_box()
    assert abs(box1["x"] + box1["width"] / 2 - box2["x"] - box2["width"] / 2) < 1
    assert abs(box1["y"] + box1["height"] / 2 - box2["y"] - box2["height"] / 2) < 1
    terminal.focus()
    expect(terminal).to_be_focused()
    page.keyboard.press("Space")
    popup = page.locator(".leaflet-popup").last
    expect(popup).to_be_visible()
    expect(popup).to_contain_text("92,50")
    expect(popup).to_contain_text("4.530 m³")
    expect(popup).to_contain_text("68.585,30 €")
    expect(popup).to_contain_text("Orijentir:")
    expect(popup).to_contain_text("Sanacije na istom orijentiru")
    assert popup.get_by_role("link", name="2024", exact=True).get_attribute("href").endswith("#page=10")
    assert "/zarista/terminal?" in popup.get_by_role("link", name="Detalji grupe").get_attribute("href")
    snapshot(page, output, "03-detalji-zarista")
    popup.get_by_role("button", name="Close popup").click()
    map_area.get_by_role("button", name="Zoom in").click()
    point_list = page.get_by_label("Otvori tačku iz liste")
    point_list.select_option("record:42.41437,19.26254")
    expect(popup).to_contain_text("2024-04")
    expect(popup).to_contain_text("6 zapisa")
    popup.get_by_role("button", name="Close popup").click()

    page.locator("#start").select_option("2024")
    page.locator("#end").select_option("2024")
    page.get_by_role("button", name="Primijeni period").click()
    expect(page.locator("#map-filter-status")).to_contain_text("2024.")
    payload = page.request.get(base + "/api/map?start=2024&end=2024").json()
    expect(page.locator(".record-marker")).to_have_count(len(payload["points"]))
    expect(page.locator(".hotspot-marker")).to_have_count(len(payload["hotspot_points"]))
    terminal = page.get_by_role("button", name="Žarište · Carinski terminal i prilaz · Visoki", exact=True)
    terminal.click()
    expect(popup).to_contain_text("100,00")
    expect(popup).to_contain_text("50.019,00 €")
    expect(popup).not_to_contain_text("2025")
    popup.get_by_role("button", name="Close popup").click()
    page.get_by_text("Zapisi bez orijentira", exact=True).last.click()
    expect(page.locator("#unmapped-records tr")).to_have_count(payload["coverage"]["unmapped_records"])
    page.get_by_text("Grupe bez talasa na mapi", exact=True).click()
    expect(page.locator("#unmapped-groups li").first).to_be_visible()
    page.get_by_label("Zaustavi talase").uncheck()
    assert ring.evaluate("(element) => getComputedStyle(element).animationName") == "map-wave"
    page.locator("#start").select_option("2025")
    page.get_by_role("button", name="Primijeni period").click()
    expect(page.locator("#map-filter-status")).to_contain_text("Početna godina")
    expect(page.locator(".hotspot-marker")).to_have_count(len(payload["hotspot_points"]))
    no_overflow(page)

    page.get_by_role("navigation").get_by_role("link", name="Žarišta", exact=True).click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Istorijska žarišta")
    expect(page.get_by_role("table").locator("tbody tr")).to_have_count(32)
    snapshot(page, output, "04-rangiranje")
    page.locator("#category").select_option("unidentified")
    page.get_by_role("button", name="Primijeni", exact=True).click()
    expect(page.get_by_role("table").locator("tbody tr")).to_have_count(2)
    page.get_by_role("link", name="Kontrolni toranj – neodređeno").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("Kontrolni toranj – neodređeno")

    page.get_by_role("navigation").get_by_role("link", name="Statistika", exact=True).click()
    page.locator("#compare_start").select_option("2022")
    page.locator("#compare_end").select_option("2023")
    page.locator("#start").select_option("2024")
    page.locator("#metric").select_option("cost_per_m3")
    page.get_by_role("button", name="Primijeni", exact=True).click()
    expect(page.get_by_role("heading", name="Poređenje perioda")).to_be_visible()
    expect(page.locator(".chart-row")).to_have_count(2)
    expect(page.locator(".chart-row").first).to_contain_text("2024")
    expect(page.get_by_role("region", name="Godišnji zbirovi")).to_contain_text("6.310")
    no_overflow(page)
    snapshot(page, output, "05-statistika")

    page.get_by_role("navigation").get_by_role("link", name="Podaci", exact=True).click()
    page.get_by_label("Pretraga").fill("Cemovsko")
    page.locator("#year").select_option("2024")
    page.get_by_role("button", name="Primijeni", exact=True).click()
    expect(page.get_by_role("table").locator("tbody tr")).to_have_count(6)
    snapshot(page, output, "06-filtrirani-podaci")
    with page.expect_download() as downloaded:
        page.get_by_role("link", name="Preuzmi CSV").click()
    with downloaded.value.path().open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6 and all(row["godina"] == "2024" for row in rows), rows
    page.get_by_label("Pretraga").fill("qqqqqqqq")
    page.get_by_role("button", name="Primijeni", exact=True).click()
    expect(page.get_by_text("Nema zapisa koji odgovaraju", exact=False)).to_be_visible()

    page.get_by_role("navigation").get_by_role("link", name="Izvori", exact=True).click()
    expect(page.get_by_role("link", name="Otvori tabelu izvještaja")).to_have_count(4)
    page.locator(".about-nav").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("O projektu")
    assert not issues, issues
    useful = sum(code in (200, 304) and not blocked and "image/" in content
                 for code, blocked, content in tiles)
    print(f"Desktop Chrome 1440×1100: navigacija, slojevi, 3 talasa, fokus, popup, period, "
          f"statistika, CSV, konzola bez grešaka; stvarni OSM raster odgovori: {useful}.")
    page.close()


def mobile(browser, base, output):
    page = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                            device_scale_factor=1, has_touch=True, reduced_motion="reduce")
    issues, tiles = watch(page)
    page.goto(base)
    no_overflow(page)
    snapshot(page, output, "07-pocetna-mobilni", full=True)
    page.get_by_role("link", name="Istraži mapu").tap()
    live_tiles(page, tiles)
    expect(page.locator(".hotspot-marker")).to_have_count(20)
    expect(page.get_by_label("Statični talasi")).to_be_disabled()
    expect(page.get_by_label("Statični talasi")).to_be_checked()
    ring = page.locator(".hotspot-marker.high .hotspot-ring").first
    assert ring.evaluate("(element) => getComputedStyle(element).animationName") == "none"
    no_overflow(page)
    snapshot(page, output, "08-mapa-mobilni", full=True)
    page.get_by_label("Otvori tačku iz liste").select_option("hotspot:42.41437,19.26254")
    popup = page.locator(".leaflet-popup")
    expect(popup).to_contain_text("Carinski terminal")
    assert popup.locator(".leaflet-popup-content-wrapper").bounding_box()["width"] <= (
        page.locator("#leaflet-map").bounding_box()["width"]
    )
    page.locator(".leaflet-popup").get_by_role("link", name="Detalji grupe").tap()
    expect(page.get_by_role("heading", level=1)).to_have_text("Carinski terminal i prilaz")
    no_overflow(page)
    for section in ("Žarišta", "Statistika", "Podaci", "Izvori"):
        with page.expect_navigation(wait_until="domcontentloaded"):
            page.get_by_role("navigation").get_by_role("link", name=section, exact=True).tap()
        no_overflow(page)
    assert not issues, issues
    print("Mobilni Chrome 390×844: dodir, navigacija, lista tačaka, detalji, OSM, "
          "statični talasi i bez horizontalnog prelivanja ili grešaka u konzoli.")
    page.close()


def tile_failure(browser, base, output):
    page = browser.new_page(viewport={"width": 1440, "height": 1100})
    issues, _ = watch(page)
    page.route("https://tile.openstreetmap.org/**", lambda route: route.abort("internetdisconnected"))
    page.goto(base + "/mapa")
    expect(page.locator("#tile-status")).to_be_visible()
    expect(page.locator(".leaflet-tile-loaded")).to_have_count(0)
    expect(page.locator(".hotspot-marker")).to_have_count(20)
    page.get_by_label("Zaustavi talase").check()
    snapshot(page, output, "09-mapa-bez-podloge")
    page.get_by_label("Otvori tačku iz liste").select_option("hotspot:42.41437,19.26254")
    expect(page.locator(".leaflet-popup")).to_contain_text("92,50")
    assert all("ERR_INTERNET_DISCONNECTED" in issue for issue in issues), issues
    print("Blokiranje OSM zahtjeva: prikazana mrežna poruka, dostupni markeri i popup. "
          "Zabilježene su samo očekivane mrežne greške zahtjeva pločica.")
    page.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", choices=["chrome", "msedge"], help="Postojeći lokalni browser")
    parser.add_argument("--snimci", type=Path, help="Direktorijum za stvarne PNG snimke")
    args = parser.parse_args()
    if args.snimci:
        args.snimci.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        server = make_server("127.0.0.1", 0, create_app(Path(directory) / "browser.sqlite3"),
                             threaded=True, request_handler=QuietRequests)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel=args.channel, headless=True)
                print("Browser:", browser.version)
                base = f"http://127.0.0.1:{server.server_port}"
                desktop(browser, base, args.snimci)
                mobile(browser, base, args.snimci)
                tile_failure(browser, base, args.snimci)
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    main()
