"""Where her paintings were made: a small gazetteer plus the layout of the sketchbook map.

Places are matched by name (English or German spelling). Unknown places are simply left off
the map; Johanna can ask for more to be added.
"""

import math
import unicodedata

# name -> (latitude, longitude)
CITIES = {
    "braunschweig": (52.27, 10.52), "brunswick": (52.27, 10.52), "berlin": (52.52, 13.40),
    "hamburg": (53.55, 9.99), "munich": (48.14, 11.58), "munchen": (48.14, 11.58),
    "cologne": (50.94, 6.96), "koln": (50.94, 6.96), "dresden": (51.05, 13.74),
    "leipzig": (51.34, 12.37), "frankfurt": (50.11, 8.68), "hannover": (52.37, 9.73),
    "hanover": (52.37, 9.73), "goslar": (51.91, 10.43), "wolfenbuttel": (52.16, 10.54),
    "lubeck": (53.87, 10.69), "bremen": (53.08, 8.80), "heidelberg": (49.40, 8.67),
    "nuremberg": (49.45, 11.08), "nurnberg": (49.45, 11.08), "rostock": (54.09, 12.14),
    "prague": (50.08, 14.44), "praha": (50.08, 14.44), "vienna": (48.21, 16.37), "wien": (48.21, 16.37),
    "budapest": (47.50, 19.04), "krakow": (50.06, 19.94), "cracow": (50.06, 19.94),
    "warsaw": (52.23, 21.01), "warszawa": (52.23, 21.01), "gdansk": (54.35, 18.65),
    "wroclaw": (51.11, 17.04), "bratislava": (48.15, 17.11), "ljubljana": (46.06, 14.51),
    "zagreb": (45.81, 15.98), "salzburg": (47.81, 13.05), "innsbruck": (47.27, 11.39),
    "hallstatt": (47.56, 13.65), "zurich": (47.38, 8.54), "lucerne": (47.05, 8.31),
    "luzern": (47.05, 8.31), "geneva": (46.20, 6.14), "bern": (46.95, 7.45),
    "lisbon": (38.72, -9.14), "lissabon": (38.72, -9.14), "porto": (41.15, -8.61),
    "madrid": (40.42, -3.70), "barcelona": (41.39, 2.17), "seville": (37.39, -5.98),
    "sevilla": (37.39, -5.98), "valencia": (39.47, -0.38), "granada": (37.18, -3.60),
    "palma": (39.57, 2.65), "mallorca": (39.62, 2.99), "pollenca": (39.88, 3.02),
    "menorca": (39.95, 4.11), "ibiza": (38.91, 1.43), "malaga": (36.72, -4.42),
    "paris": (48.86, 2.35), "lyon": (45.76, 4.84), "nice": (43.70, 7.27),
    "marseille": (43.30, 5.37), "bordeaux": (44.84, -0.58), "strasbourg": (48.57, 7.75),
    "amsterdam": (52.37, 4.90), "rotterdam": (51.92, 4.48), "brussels": (50.85, 4.35),
    "bruges": (51.21, 3.22), "brugge": (51.21, 3.22), "copenhagen": (55.68, 12.57),
    "kopenhagen": (55.68, 12.57), "stockholm": (59.33, 18.07), "oslo": (59.91, 10.75),
    "bergen": (60.39, 5.32), "helsinki": (60.17, 24.94), "tallinn": (59.44, 24.75),
    "riga": (56.95, 24.11), "vilnius": (54.69, 25.28), "reykjavik": (64.15, -21.94),
    "venice": (45.44, 12.32), "venedig": (45.44, 12.32), "venezia": (45.44, 12.32),
    "florence": (43.77, 11.26), "florenz": (43.77, 11.26), "firenze": (43.77, 11.26),
    "rome": (41.90, 12.50), "rom": (41.90, 12.50), "naples": (40.85, 14.27),
    "milan": (45.46, 9.19), "mailand": (45.46, 9.19), "lake garda": (45.62, 10.70),
    "gardasee": (45.62, 10.70), "garda": (45.58, 10.70), "lake como": (46.00, 9.26),
    "como": (45.81, 9.09), "verona": (45.44, 10.99), "siena": (43.32, 11.33),
    "cinque terre": (44.13, 9.71), "bologna": (44.49, 11.34), "sicily": (37.60, 14.02),
    "palermo": (38.12, 13.36), "dubrovnik": (42.65, 18.09), "split": (43.51, 16.44),
    "athens": (37.98, 23.73), "athen": (37.98, 23.73), "santorini": (36.39, 25.46),
    "istanbul": (41.01, 28.98), "edinburgh": (55.95, -3.19), "london": (51.51, -0.13),
    "dublin": (53.35, -6.26), "oxford": (51.75, -1.26), "cambridge": (52.21, 0.12),
    "marrakech": (31.63, -8.01), "cairo": (30.04, 31.24), "new york": (40.71, -74.01),
    "tokyo": (35.68, 139.69), "kyoto": (35.01, 135.77), "new delhi": (28.61, 77.21),
    "delhi": (28.61, 77.21), "mumbai": (19.08, 72.88), "goa": (15.30, 74.12),
    "jaipur": (26.91, 75.79), "bali": (-8.41, 115.19), "bangkok": (13.76, 100.50),
    "singapore": (1.35, 103.82), "sydney": (-33.87, 151.21), "cape town": (-33.92, 18.42),
}


def _norm(text):
    text = unicodedata.normalize("NFKD", text.lower().strip())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("ß", "ss")


def locate(place):
    """(lat, lon) for a place name such as 'Kraków' or 'Lake Garda, Italy', else None."""
    key = _norm(place)
    if key in CITIES:
        return CITIES[key]
    first = key.split(",")[0].strip()
    if first in CITIES:
        return CITIES[first]
    for name, coords in CITIES.items():  # "Old town of Prague"
        if len(name) > 4 and name in key:
            return coords
    return None


def projector(points, width=1000.0, height=560.0, pad=0.12, min_span=(10.0, 6.0)):
    """A function mapping (lat, lon) onto a width x height sheet so that all points fit.

    The view never zooms in closer than ``min_span`` (degrees of longitude, latitude), so even two
    neighbouring cities show some coastline around them.
    """
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    mid_lat = sum(lats) / len(lats)
    k = math.cos(math.radians(mid_lat))
    dx = max((max(lons) - min(lons)) * k, min_span[0] * k)
    dy = max(max(lats) - min(lats), min_span[1])
    inner_w, inner_h = width * (1 - 2 * pad), height * (1 - 2 * pad)
    scale = min(inner_w / dx, inner_h / dy)
    cx = (max(lons) + min(lons)) / 2
    cy = (max(lats) + min(lats)) / 2

    def project(lat, lon):
        return width / 2 + (lon - cx) * k * scale, height / 2 - (lat - cy) * scale

    return project


def layout(points, width=1000.0, height=560.0, pad=0.12):
    """Place (lat, lon) points on a width x height sheet. Returns a list of (x, y) in the same order."""
    if not points:
        return []
    if len(points) == 1:
        return [(width / 2, height / 2)]
    project = projector(points, width, height, pad)
    return [project(lat, lon) for lat, lon in points]


# Hand-simplified outlines (lat, lon) - a sketchbook map, not an atlas. Land first, then water
# drawn on top of it (the Black Sea), so one big Europe polygon is enough.
LAND = {
    "europe": [
        (36.1, -5.4), (36.0, -5.6), (36.5, -6.3), (37.2, -7.0), (37.0, -7.9), (37.0, -9.0),
        (37.95, -8.87), (38.7, -9.45), (39.36, -9.4), (41.15, -8.7), (42.2, -8.85), (42.9, -9.3),
        (43.37, -8.4), (43.79, -7.69), (43.55, -5.66), (43.46, -3.8), (43.35, -3.0), (43.32, -1.98),
        (43.5, -1.5), (44.65, -1.25), (46.15, -1.2), (47.27, -2.2), (47.8, -4.3), (48.4, -4.8),
        (48.65, -2.0), (49.65, -1.6), (49.5, 0.1), (49.93, 1.08), (50.95, 1.85), (51.05, 2.37),
        (51.23, 2.9), (51.95, 4.1), (52.96, 4.75), (53.45, 6.8), (53.87, 8.7), (55.47, 8.45),
        (57.12, 8.6), (57.73, 10.6), (56.15, 10.25), (55.5, 9.6), (54.8, 9.45), (54.35, 10.15),
        (53.95, 10.85), (54.18, 12.1), (54.6, 13.4), (53.9, 14.25), (54.18, 15.57), (54.77, 17.55),
        (54.4, 18.65), (54.95, 20.5), (55.7, 21.1), (56.5, 21.0), (57.4, 21.55), (57.0, 24.1),
        (58.38, 24.5), (59.45, 24.75), (59.9, 30.2), (60.15, 24.95), (60.45, 22.25), (63.1, 21.6),
        (65.0, 25.4), (65.85, 24.15), (65.6, 22.15), (63.8, 20.3), (62.4, 17.3), (60.7, 17.15),
        (59.3, 18.3), (58.6, 16.8), (56.65, 16.35), (56.15, 15.6), (55.4, 13.8), (55.6, 13.0),
        (56.05, 12.7), (57.7, 11.9), (59.0, 10.9), (59.9, 10.7), (58.15, 8.0), (58.97, 5.7),
        (60.4, 5.3), (62.47, 6.15), (64.0, 10.0), (67.28, 14.4), (69.65, 18.95), (71.1, 25.8),
        (69.7, 30.0), (69.5, 40.0), (66.0, 60.0), (45.0, 60.0), (37.0, 45.0), (36.2, 36.0),
        (36.9, 30.7), (36.8, 28.3), (38.4, 26.8), (40.6, 26.0), (40.6, 22.95), (39.35, 22.95),
        (37.95, 23.7), (37.65, 24.0), (36.45, 22.5), (37.0, 22.1), (36.8, 21.7), (38.25, 21.7),
        (39.5, 20.25), (40.45, 19.45), (41.3, 19.45), (42.1, 19.1), (42.65, 18.1), (43.5, 16.45),
        (44.1, 15.2), (45.3, 14.45), (44.85, 13.85), (45.65, 13.75), (45.43, 12.35), (44.4, 12.3),
        (43.6, 13.5), (42.45, 14.2), (41.9, 16.2), (41.1, 16.9), (40.65, 17.95), (40.1, 18.5),
        (39.8, 18.35), (40.45, 17.2), (39.1, 17.15), (37.95, 16.05), (38.1, 15.65), (39.0, 16.1),
        (40.65, 14.75), (40.8, 14.2), (41.2, 13.55), (41.45, 12.6), (42.1, 11.8), (42.95, 10.5),
        (43.55, 10.3), (44.1, 9.8), (44.4, 8.9), (43.8, 7.8), (43.7, 7.3), (43.1, 5.9),
        (43.3, 5.35), (43.4, 4.6), (43.5, 3.9), (42.7, 3.05), (42.3, 3.3), (41.35, 2.15),
        (41.1, 1.25), (40.7, 0.85), (39.45, -0.3), (38.75, 0.2), (38.35, -0.45), (37.6, -0.95),
        (36.75, -2.15), (36.83, -2.45), (36.7, -4.4),
    ],
    "great-britain": [
        (51.1, 1.35), (51.4, 1.4), (51.95, 1.3), (52.5, 1.75), (52.95, 1.3), (52.85, 0.35),
        (53.6, 0.1), (54.3, -0.4), (55.0, -1.45), (55.8, -2.0), (56.0, -3.0), (57.15, -2.1),
        (57.7, -2.0), (57.6, -4.0), (58.45, -3.1), (58.6, -3.5), (58.62, -5.0), (57.9, -5.2),
        (57.3, -5.8), (56.4, -6.0), (55.3, -5.7), (54.9, -5.0), (54.9, -3.4), (54.1, -3.2),
        (53.4, -3.0), (53.3, -4.5), (52.8, -4.7), (52.4, -4.1), (51.9, -5.3), (51.6, -4.0),
        (51.45, -2.7), (51.0, -4.5), (50.05, -5.7), (50.35, -4.15), (50.55, -2.45),
        (50.8, -1.35), (50.8, -0.15),
    ],
    "ireland": [
        (55.25, -6.2), (54.65, -5.7), (53.35, -6.2), (52.2, -6.35), (51.85, -8.3), (51.45, -9.8),
        (52.15, -10.4), (52.6, -9.7), (53.25, -9.1), (53.95, -10.1), (54.3, -8.6), (55.15, -8.3),
        (55.4, -7.35),
    ],
    "zealand": [(56.1, 12.3), (55.6, 12.6), (55.0, 12.3), (55.2, 11.2), (55.9, 11.4)],
    "corsica": [(43.0, 9.4), (42.7, 9.45), (41.4, 9.2), (41.6, 8.8), (42.2, 8.6), (42.6, 8.8)],
    "sardinia": [(41.25, 9.2), (40.9, 9.7), (39.1, 9.6), (38.9, 8.6), (39.9, 8.4), (40.9, 8.2)],
    "sicily": [(38.25, 15.6), (37.0, 15.3), (36.65, 15.1), (37.6, 12.5), (38.15, 12.7), (38.2, 13.3)],
    "mallorca": [(39.95, 3.15), (39.55, 2.35), (39.3, 3.0), (39.7, 3.45)],
    "crete": [(35.5, 23.6), (35.3, 26.3), (35.0, 26.1), (35.2, 24.0)],
}
WATER = {
    "black-sea": [
        (42.5, 27.5), (43.2, 27.9), (44.2, 28.65), (45.2, 29.7), (46.5, 30.75), (45.3, 32.5),
        (44.6, 33.5), (45.3, 36.4), (44.7, 37.8), (43.6, 39.7), (41.6, 41.6), (41.0, 39.7),
        (41.3, 36.3), (42.0, 35.15), (41.1, 31.0), (41.2, 29.1), (41.8, 28.0),
    ],
}


def outline_paths(project, width=1000.0, height=560.0):
    """SVG path data for the land and water shapes that fall on the sheet: (land, water) lists."""

    def paths(shapes):
        out = []
        for points in shapes.values():
            xy = [project(lat, lon) for lat, lon in points]
            xs, ys = [p[0] for p in xy], [p[1] for p in xy]
            if max(xs) < 0 or min(xs) > width or max(ys) < 0 or min(ys) > height:
                continue
            out.append("M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in xy) + "Z")
        return out

    return paths(LAND), paths(WATER)
