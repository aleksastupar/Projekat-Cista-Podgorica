/* global L */
"use strict";

const byId = (id) => document.getElementById(id);
const formats = [0, 2].map((digits) => new Intl.NumberFormat("de-DE", {
    minimumFractionDigits: digits, maximumFractionDigits: digits
}));
const quantity = (value) => formats[0].format(value);
const decimal = (value) => formats[1].format(value);
const categoryName = {high: "Visoki", medium: "Srednji", low: "Niži", unidentified: "Neodređeno"};
const refStatus = {orijentir: "Orijentir", podrucje: "Šire područje"};
const showRecords = byId("show-records");
const showHotspots = byId("show-hotspots");
const pauseMotion = byId("pause-motion");
const tileStatus = byId("tile-status");
const pointList = byId("point-list");
const form = byId("map-period");
const statusMessage = byId("map-filter-status");
const mapElement = byId("leaflet-map");
let payload = JSON.parse(byId("initial-map-data").textContent);
let entries = [];
let activeRequest = null;

function node(tag, text, className) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
}

function link(text, href) {
    const anchor = node("a", text);
    anchor.href = href;
    return anchor;
}

function periodQuery(years) {
    return new URLSearchParams({start: years[0], end: years.at(-1)});
}

function periodLabel(years) {
    return years.length === 1 ? String(years[0]) : [years[0], years.at(-1)].join("–");
}

function groupLink(group) {
    return link(group.name, "/zarista/" + encodeURIComponent(group.id) + "?" + periodQuery(payload.years));
}

function geographicNote(reference) {
    const paragraph = node("p", refStatus[reference.status] + ": ");
    paragraph.append(link(reference.name, reference.url), " · " + reference.note);
    return paragraph;
}

function addHotspotDetails(container, point) {
    for (const group of point.groups) {
        const card = node("section", undefined, "popup-entry");
        const heading = node("h3", group.name);
        card.append(heading, node("p", categoryName[group.category] + " prioritet · indeks " +
            decimal(group.score) + " / 100", "popup-priority " + group.category));
        card.append(node("p", "Period " + periodLabel(payload.years) + " · " + group.years_count +
            " god. evidencije (" + group.years.join(", ") + ") · Zapisi: " + group.record_count));
        card.append(node("p", quantity(group.waste_m3) + " m³ · " + decimal(group.cost_eur) + " €"));
        card.append(geographicNote(group.reference));
        const sourceLine = node("p", "Izvještaji: ");
        for (const [index, source] of group.sources.entries()) {
            if (index > 0) sourceLine.append(" · ");
            sourceLine.append(link(String(source.year), source.url));
        }
        const details = groupLink(group);
        details.textContent = "Detalji grupe →";
        card.append(sourceLine, details);
        container.append(card);
    }
    container.append(node("p",
        "Talasi označavaju istorijski prioritet i nemaju geografski radijus. Prikaz ne govori o trenutnoj aktivnosti.", "popup-note"));
}

function addRecordDetails(container, point) {
    container.append(node("h3", "Sanacije na istom orijentiru"));
    container.append(node("p", point.record_count + " zapisa · " + quantity(point.waste_m3) + " m³ · " +
        decimal(point.cost_eur) + " €"));
    for (const record of point.records) {
        const recordCard = node("section", undefined, "popup-entry");
        recordCard.append(node("p", record.id + " · Izvještaj " + record.year + ".", "popup-id"),
            node("h4", record.description),
            node("p", quantity(record.waste_m3) + " m³ · " + decimal(record.cost_eur) + " €"),
            geographicNote(record.reference),
            link("Izvještaj · str. " + record.source.printed_page, record.source.url));
        container.append(recordCard);
    }
}

function popupContent(hotspot, point) {
    const body = node("div", undefined, "map-popup");
    if (hotspot) addHotspotDetails(body, hotspot);
    if (point) addRecordDetails(body, point);
    return body;
}

function trackMarker(marker, label, key, layer, location, content) {
    marker.addTo(layer);
    marker.bindPopup(content, {maxWidth: 340, minWidth: 196, maxHeight: 315});
    const element = marker.getElement();
    element.setAttribute("aria-label", label);
    element.addEventListener("keydown", (event) => {
        if (event.key === " " || event.key === "Enter") {
            event.preventDefault();
            event.stopPropagation();
            marker.openPopup();
            const close = marker.getPopup().getElement()?.querySelector(".leaflet-popup-close-button");
            if (close) close.focus({preventScroll: true});
        }
    });
    entries.push({key, label, location, marker});
}

function updatePointList() {
    pointList.replaceChildren(new Option("Izaberite tačku", ""));
    for (const entry of entries) pointList.add(new Option(entry.label, entry.key));
    pointList.disabled = !entries.length;
}

function renderMarkers(recordsLayer, hotspotsLayer, map) {
    map.closePopup();
    recordsLayer.clearLayers();
    hotspotsLayer.clearLayers();
    entries = [];
    const coordinateKey = (point) => point.lat + "," + point.lon;
    const recordsByPoint = new Map(payload.points.map((point) => [coordinateKey(point), point]));
    if (showRecords.checked) {
        const largest = Math.max(1, ...payload.points.map((point) => point.waste_m3));
        for (const point of payload.points) {
            const size = Math.round(11 + 25 * Math.sqrt(point.waste_m3 / largest));
            const icon = L.divIcon({className: "record-marker", iconSize: [32, 32],
                html: '<span class="record-dot" style="--dot-size:' + size + 'px"></span>'});
            const label = "Sanacije · " + point.records[0].reference.name + " · Zapisi: " + point.record_count;
            trackMarker(L.marker([point.lat, point.lon], {icon, title: label}), label,
                "record:" + coordinateKey(point), recordsLayer, [point.lat, point.lon],
                () => popupContent(null, point));
        }
    }
    if (showHotspots.checked) {
        for (const point of payload.hotspot_points) {
            const leading = point.groups[0];
            const location = [point.lat, point.lon];
            const label = "Žarište · " + leading.name + " · " + categoryName[leading.category] +
                (point.groups.length > 1 ? " · Grupe na tački: " + point.groups.length : "");
            const icon = L.divIcon({className: "hotspot-marker " + leading.category, iconSize: [32, 32],
                html: '<span class="hotspot-ring"></span><span class="hotspot-ring"></span>' +
                      '<span class="hotspot-ring"></span><span class="hotspot-center"></span>'});
            trackMarker(L.marker(location, {icon, title: label, zIndexOffset: 1000}), label,
                "hotspot:" + coordinateKey(point), hotspotsLayer, location,
                () => popupContent(point, showRecords.checked ? recordsByPoint.get(coordinateKey(point)) : null));
        }
    }
    updatePointList();
}

function updateCoverage() {
    const coverage = payload.coverage;
    byId("map-period-label").textContent = periodLabel(payload.years);
    byId("map-covered").textContent = coverage.mapped_records;
    byId("map-total").textContent = coverage.total_records;
    byId("map-pairs").textContent = coverage.coordinate_pairs;
    byId("map-ranked").textContent = coverage.mapped_groups + " / " + coverage.ranked_groups;
    byId("map-unmapped").textContent = coverage.unmapped_records;
    byId("map-progress").style.width = (coverage.total_records ? 100 * coverage.mapped_records /
        coverage.total_records : 0) + "%";
    byId("ranking-link").href = "/zarista?" + periodQuery(payload.years);
}

function updateMissing() {
    const records = payload.unmapped_records.map((record) => {
        const row = node("tr");
        const id = node("th", record.id);
        id.scope = "row";
        const source = node("td");
        source.append(link("PDF · str. " + record.source.printed_page, record.source.url));
        row.append(id, node("td", record.description),
            node("td", quantity(record.waste_m3) + " m³", "numeric"),
            node("td", decimal(record.cost_eur) + " €", "numeric"), source);
        return row;
    });
    byId("unmapped-records").replaceChildren(...records);
    byId("unmapped-records-table").hidden = !records.length;
    byId("unmapped-records-empty").hidden = Boolean(records.length);
    const groups = payload.unmapped_groups.map((group) => {
        const entry = node("li");
        const score = group.score === null ? "" : " · " + decimal(group.score);
        entry.append(groupLink(group), node("span", categoryName[group.category] + score));
        return entry;
    });
    byId("unmapped-groups").replaceChildren(...(groups.length ? groups : [
        node("li", "Nema takvih grupa u izabranom periodu.")
    ]));
}

function startMap() {
    if (typeof L === "undefined") {
        tileStatus.hidden = false;
        tileStatus.textContent = "Interaktivna mapa se nije mogla učitati. Podaci su dostupni u tabelama.";
        return;
    }
    const map = L.map(mapElement, {scrollWheelZoom: false, minZoom: 7, maxZoom: 19});
    const tileLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
    });
    let tileFailed = false;
    tileLayer.on("loading", () => { tileFailed = false; });
    tileLayer.on("tileerror", () => { tileFailed = true; tileStatus.hidden = false; });
    tileLayer.on("load", () => { tileStatus.hidden = !tileFailed; });
    tileLayer.addTo(map);
    const recordsLayer = L.layerGroup().addTo(map);
    const hotspotsLayer = L.layerGroup().addTo(map);
    const fit = () => {
        if (entries.length) {
            map.fitBounds(entries.map((entry) => entry.location), {padding: [28, 30], maxZoom: 14, animate: false});
        } else if (payload.points.length) {
            map.fitBounds(payload.points.map((point) => [point.lat, point.lon]), {
                padding: [28, 30], maxZoom: 14, animate: false
            });
        } else if (!map.getZoom()) {
            tileLayer.remove();
            tileStatus.hidden = false;
            tileStatus.textContent = "Nema utvrđenih orijentira za ovaj period.";
        }
    };
    const draw = () => renderMarkers(recordsLayer, hotspotsLayer, map);
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let manuallyPaused = pauseMotion.checked;
    function syncMotion() {
        pauseMotion.disabled = motion.matches;
        pauseMotion.checked = motion.matches || manuallyPaused;
        mapElement.classList.toggle("paused", pauseMotion.checked);
        byId("motion-label").textContent = motion.matches ? "Statični talasi" : "Zaustavi talase";
    }
    pauseMotion.addEventListener("change", () => {
        manuallyPaused = pauseMotion.checked;
        syncMotion();
    });
    motion.addEventListener("change", syncMotion);
    syncMotion();
    byId("fit-map").addEventListener("click", fit);
    showRecords.addEventListener("change", draw);
    showHotspots.addEventListener("change", draw);
    pointList.addEventListener("change", () => {
        const entry = entries.find((item) => item.key === pointList.value);
        if (!entry) return;
        map.setView(entry.location, Math.max(14, map.getZoom()), {animate: false});
        entry.marker.openPopup();
    });
    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        activeRequest?.abort();
        const request = new AbortController();
        activeRequest = request;
        const params = new URLSearchParams(new FormData(form));
        statusMessage.textContent = "Učitavanje perioda…";
        try {
            const response = await fetch(form.dataset.api + "?" + params, {signal: request.signal});
            const result = await response.json();
            if (!response.ok) throw new Error(result.error?.message || "Period se ne može učitati.");
            payload = result;
            draw();
            fit();
            updateCoverage();
            updateMissing();
            history.replaceState(null, "", "?" + params);
            statusMessage.textContent = "Prikazan je period " + periodLabel(payload.years) + ".";
        } catch (error) {
            if (error.name !== "AbortError") {
                statusMessage.textContent = "Prikaz zadržan. " +
                    (error instanceof TypeError ? "Provjerite vezu i pokušajte ponovo." : error.message);
            }
        }
    });

    // Leaflet crta markere tek nakon postavljanja početnog prikaza.
    if (payload.points.length) {
        map.fitBounds(payload.points.map((point) => [point.lat, point.lon]), {
            padding: [28, 30], maxZoom: 14, animate: false
        });
    }
    draw();
    if (!payload.points.length) fit();
    updateCoverage();
}

startMap();
