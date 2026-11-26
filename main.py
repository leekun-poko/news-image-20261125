#!/usr/bin/env python3
"""World News 25 November 2026 in one image.

Pure Python standard library. Builds a 1024x1024 RGB framebuffer,
draws a dense news-atlas layout (number strip, region bands, UTC
timeline, top-3 illustrated cards, 30 numbered small cards, a world
map with numbered pins and an excluded-news verification box) and
writes a deterministic PNG to $MAKEFUN_OUTPUT_DIR/entry.png.
No clock, no randomness, no network, no external files.
"""
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- font
# Hand-coded 5x7 bitmap font. Each glyph is 7 rows of 5 bits.
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "X": (0x11, 0x0A, 0x04, 0x04, 0x04, 0x0A, 0x11),
    "Y": (0x11, 0x0A, 0x04, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x04, 0x08),
    "-": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "%": (0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "*": (0x00, 0x15, 0x0E, 0x15, 0x00, 0x00, 0x00),
}

# ------------------------------------------------------------- colours
BG = (13, 20, 32)
PANEL = (24, 34, 50)
PANEL2 = (30, 43, 62)
WHITE = (240, 244, 248)
GREY = (168, 182, 198)
DARKTXT = (16, 22, 32)
GOLD = (250, 197, 66)
RED = (232, 84, 84)

REGION_COLOURS = {
    "EUROPE": (84, 156, 255),
    "MIDDLE EAST": (255, 166, 66),
    "AFRICA": (96, 199, 120),
    "AMERICAS": (255, 107, 107),
    "ASIA-PACIFIC": (199, 125, 255),
    "SOUTH ASIA": (64, 201, 214),
    "GLOBAL": (240, 226, 120),
}

FB = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        FB[i] = c[0]
        FB[i + 1] = c[1]
        FB[i + 2] = c[2]


def rect(x, y, w, h, c):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(xx, yy, c)


def frame(x, y, w, h, c, t=2):
    rect(x, y, w, t, c)
    rect(x, y + h - t, w, t, c)
    rect(x, y, t, h, c)
    rect(x + w - t, y, t, h, c)


def text(x, y, s, c, scale=1):
    """Draw text; returns the x just past the last glyph."""
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (0x10 >> col):
                    rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale
    return cx


def text_w(s, scale=1):
    return len(s) * 6 * scale - scale


def wrap(s, max_chars):
    words = s.split(" ")
    lines = []
    cur = ""
    for wd in words:
        nxt = wd if not cur else cur + " " + wd
        if len(nxt) <= max_chars:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def disc(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                px(xx, yy, c)


def line(x0, y0, x1, y1, c, t=1):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        x = x0 + (x1 - x0) * i // steps
        y = y0 + (y1 - y0) * i // steps
        rect(x, y, t, t, c)


# ---------------------------------------------------------------- data
# (number, region, headline, source, lon, lat)
STORIES = [
    (1, "AMERICAS", "US PROPOSES TARIFFS ON 14 PARTNERS AT 20-40%", "REUTERS", -98, 39),
    (2, "ASIA-PACIFIC", "CHINA LAUNCHES FIRST FOREIGN ASTRONAUT", "SCMP", 104, 35),
    (3, "MIDDLE EAST", "HOUTHIS HIT RIYADH TOWER AGAIN, 11 INJURED", "AL JAZEERA", 47, 25),
    (4, "MIDDLE EAST", "IRAN: MORE TANKERS ABLAZE AFTER HORMUZ MINES", "AL JAZEERA", 56, 26),
    (5, "MIDDLE EAST", "ISRAELI JUDGES URGE DROPPING NETANYAHU CASE", "DAILY SUMMARY", 35, 32),
    (6, "MIDDLE EAST", "GAZA STRIKES KILL 11, INCL. TWO GIRLS", "AL JAZEERA", 34, 31),
    (7, "MIDDLE EAST", "IRAQ COURT ALLOWS TROOPS AT BORDERS, OIL", "DAILY SUMMARY", 44, 33),
    (8, "AMERICAS", "WALL ST: S&P -2.2%, NASDAQ -3.2% ON AI FEARS", "NEWS BRIEF", -74, 41),
    (9, "AMERICAS", "HUAWEI CONVICTED IN US TRIAL, 10 OF 12 COUNTS", "RUSSELL RECORD", -77, 39),
    (10, "AMERICAS", "US Q3 GROWTH REVISED UP TO 4.3%", "SARDAANA", -98, 39),
    (11, "AMERICAS", "ARMY BLASTS 5 TONS OF LEAD AZIDE IN IOWA", "SCMP", -93, 42),
    (12, "AMERICAS", "COLOMBIA FREES ALL HOSTAGES IN CARTAGENA", "SCMP", -75, 10),
    (13, "AMERICAS", "VENEZUELA UNVEILS $237.5BN DEBT TOTAL", "10 THINGS", -66, 10),
    (14, "AMERICAS", "TRUMP PARDONS 2 TURKEYS FOR THANKSGIVING", "TRIBUNE", -77, 39),
    (15, "AMERICAS", "FEDEX PLANE OVERSHOOTS MIAMI RUNWAY", "SCMP", -80, 26),
    (16, "AMERICAS", "DOJ CHARGES 800+ IN GLOBAL ANTI-SCAM SWEEP", "WEBINDIA", -77, 39),
    (17, "EUROPE", "POLAND TO SET NO-FLY ZONE NEAR UKRAINE", "DAILY SUMMARY", 20, 52),
    (18, "EUROPE", "EU UNVEILS 22ND RUSSIA SANCTIONS PACKAGE", "SARDAANA", 10, 50),
    (19, "EUROPE", "SARKOZY AND BRUNI FACE TAMPERING TRIAL", "10 THINGS", 2, 49),
    (20, "EUROPE", "DENMARK BANS HEADSCARVES FOR PROSECUTORS", "SCMP", 10, 56),
    (21, "EUROPE", "UK MET STILL INSTITUTIONALLY RACIST: REPORT", "SCMP", 0, 51),
    (22, "EUROPE", "TRUMP, RUTTE URGE RUSSIA NOT TO WIDEN WAR", "SARDAANA", 15, 48),
    (23, "AFRICA", "CAIRO FUEL TRUCK FIRE KILLS AT LEAST 30", "DAILY SUMMARY", 31, 30),
    (24, "AFRICA", "RSF DRONES KILL 19 IN SUDAN BLUE NILE", "DAILY SUMMARY", 33, 12),
    (25, "AFRICA", "WHO EVACUATES STAFF FROM DR CONGO HOSPITAL", "TRIBUNE", 23, -3),
    (26, "ASIA-PACIFIC", "SHANGHAI PARTY CHIEF FACES GRAFT PROBE", "10 THINGS", 121, 31),
    (27, "ASIA-PACIFIC", "MALAYSIA TO RETURN REFUGEES TO MYANMAR", "10 THINGS", 102, 20),
    (28, "ASIA-PACIFIC", "AUSTRALIA INFLATION JUMPS TO 4.9%", "SARDAANA", 134, -25),
    (29, "ASIA-PACIFIC", "SOLOMONS SIGN SECURITY PACT WITH AUSTRALIA", "DAILY SUMMARY", 160, -9),
    (30, "SOUTH ASIA", "BANGLADESH RAISES GARMENT WAGE BY 36%", "DAILY SUMMARY", 90, 24),
    (31, "MIDDLE EAST", "8 FRENCH JAILED FOR LIFE IN IRAQ OVER IS", "SCMP", 44, 33),
    (32, "GLOBAL", "LANDMINE DEATHS HIT 5-YEAR HIGH OF 7,000", "SCMP", 20, 40),
    (33, "GLOBAL", "UN: 364,000 DISPLACED IN YEMEN SINCE AUG", "AL JAZEERA", 45, 15),
]
TOP_IDS = (1, 2, 3)

NUMBERS = [
    ("$237.5BN", "VENEZUELA DEBT"),
    ("7,000", "LANDMINE DEATHS"),
    ("800+", "SCAM CHARGES"),
    ("4.3%", "US Q3 GROWTH"),
    ("20-40%", "NEW TARIFFS"),
    ("30", "CAIRO DEATHS"),
]

EXCLUDED = [
    "S KOREA AIR ALERT - INCIDENT WAS 24 NOV",
    "DELL EARNINGS - FIRST REPORTED 24 NOV",
    "NORFOLK BREAK-IN ARRESTS - 24 NOV EVENING",
    "PUTIN REFINERY REMARKS - MEETING WAS 24 NOV",
]

# Coarse world map, 100x38 grid. '#' land, '.' sea.
MAP_ROWS = [
    "..........####......................................................................",
    "......##########......##............................................................",
    "....##############..######..........############################################....",
    "...#######################.........##############################################...",
    "....#####################..........############################################....",
    ".....##################.............######..##################################.....",
    "......################...............####....############################..........",
    ".......##############.................##......#########################............",
    "........############............................######################.............",
    ".........##########..............................####################..............",
    "..........########.................................################................",
    "...........######...................................##############.................",
    "............#####.....................................##########...................",
    "............####.......................................########....................",
    "............###.........................................######.....................",
    "............###..........................................####......................",
    "............##...........................................###.......................",
    "............##...........................................##........................",
    "............#......................................................................",
    "...........##......................................................................",
    "...........#.......................................................................",
    "..........##.......................................................................",
    "..........#........................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
    "....................................................................................",
]


def build_map_rows():
    """Schematic world map on a 100x38 grid, drawn from continent blobs."""
    grid = [["."] * 100 for _ in range(38)]

    def blob(cx, cy, rx, ry):
        for yy in range(len(grid)):
            for xx in range(len(grid[0])):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    grid[yy][xx] = "#"

    blob(17, 6, 11, 5)    # North America
    blob(9, 3, 4, 2)      # Alaska
    blob(24, 20, 4, 4)    # South America (north)
    blob(27, 27, 3, 4)    # South America (south)
    blob(50, 4, 5, 3)     # Europe
    blob(55, 17, 7, 4)    # Africa (north)
    blob(57, 24, 5, 5)    # Africa (south)
    blob(74, 5, 16, 5)    # Asia
    blob(80, 14, 4, 2)    # South-East Asia
    blob(89, 25, 6, 3)    # Australia
    blob(96, 10, 2, 4)    # Japan / Pacific edge
    return ["".join(r) for r in grid]


WORLD = build_map_rows()


# ------------------------------------------------------------- drawing
def draw_header():
    rect(0, 0, W, 56, (178, 32, 42))
    text(16, 8, "WORLD NEWS", WHITE, 4)
    text(16, 40, "WEDNESDAY 25 NOVEMBER 2026", GOLD, 1)
    right = "33 STORIES - 7 REGIONS - ONE PICTURE"
    text(W - 16 - text_w(right, 2), 12, right, WHITE, 2)
    text(W - 16 - text_w("ALL TIMES UTC", 1), 40, "ALL TIMES UTC", WHITE, 1)


def draw_number_strip():
    y = 60
    rect(0, y, W, 40, PANEL)
    cell = W // 6
    for i, (big, small) in enumerate(NUMBERS):
        x = i * cell + 12
        text(x, y + 4, big, GOLD, 3)
        text(x, y + 28, small, GREY, 1)
        if i:
            rect(i * cell, y + 3, 2, 34, PANEL2)


def draw_region_band():
    y = 104
    counts = {}
    for _, region, _, _, _, _ in STORIES:
        counts[region] = counts.get(region, 0) + 1
    x = 0
    total = sum(counts.values())
    for region, colour in REGION_COLOURS.items():
        n = counts.get(region, 0)
        wdt = int(W * n / total)
        if region == "GLOBAL":
            wdt = W - x
        rect(x, y, wdt, 22, colour)
        label = region + " " + str(n)
        if wdt < text_w(label, 1) + 8:
            short = {"SOUTH ASIA": "S.ASIA", "ASIA-PACIFIC": "APAC",
                     "MIDDLE EAST": "M.EAST", "GLOBAL": "GLOB"}
            label = short.get(region, region) + " " + str(n)
        tx = x + max(4, (wdt - text_w(label, 1)) // 2)
        text(tx, y + 8, label, DARKTXT, 1)
        x += wdt


def draw_timeline():
    y = 130
    rect(0, y, W, 20, PANEL)
    text(12, y + 7, "UTC", GOLD, 1)
    x0, x1 = 60, W - 40
    line(x0, y + 10, x1, y + 10, GREY, 2)
    marks = [(0, "00", [4, 6]), (4, "04", [23, 30]), (8, "08", [2, 26]),
             (12, "12", [1, 8, 18]), (16, "16", [12, 3, 13]),
             (20, "20", [5, 9]), (23, "23", [32, 33])]
    for hour, label, ids in marks:
        mx = x0 + (x1 - x0) * hour // 24
        disc(mx, y + 10, 3, GOLD)
        text(mx - 6, y + 1, label, GREY, 1)
        tag = ",".join(str(i) for i in ids)
        text(mx - text_w(tag, 1) // 2, y + 12, tag, WHITE, 1)


def _sky(x, y, w, h, c=(30, 50, 84)):
    rect(x, y, w, h, c)
    disc(x + w - 14, y + 8, 4, (250, 220, 120))


def _smoke(x, y, r):
    disc(x, y, r, (120, 120, 130))
    disc(x - r, y - r, max(2, r - 2), (150, 150, 160))


def draw_chip(x, y, w, h):
    # Scene: headquarters tower, a big screen with a rising chart, crowd below.
    _sky(x, y, w, h, (24, 44, 74))
    tw = w // 6
    rect(x + 6, y + h // 3, tw, h - h // 3 - 8, (52, 66, 88))
    for r in range(2):
        for cidx in range(2):
            rect(x + 10 + cidx * 9, y + h // 3 + 5 + r * 9, 5, 5, (250, 220, 120))
    sx, sy, sw, sh = x + tw + 14, y + 5, w - tw - 24, h - 18
    rect(sx, sy, sw, sh, (10, 26, 18))
    frame(sx, sy, sw, sh, (120, 230, 150), 2)
    pts = [(4, sh - 6), (sw // 4, sh - 12), (sw // 2, sh - 10),
           (3 * sw // 4, sh - 20), (sw - 6, sh - 26)]
    for i in range(len(pts) - 1):
        line(sx + pts[i][0], sy + pts[i][1], sx + pts[i + 1][0], sy + pts[i + 1][1],
             (120, 230, 150), 2)
    rect(x, y + h - 9, w, 9, (30, 34, 40))
    for i in range(max(4, w // 22)):
        cx = x + 8 + i * 22
        if cx < x + w - 6:
            disc(cx, y + h - 6, 3, (200, 170, 140))


def draw_tanker(x, y, w, h):
    # Scene: tankers burning in the strait, coast behind, sea below.
    _sky(x, y, w, h)
    sea_y = y + h - h // 3
    for bx, bw in ((0, w // 4), (w // 4, w // 6), (w - w // 4, w // 4)):
        rect(x + bx, sea_y - 12, bw, 12, (40, 58, 78))
    rect(x, sea_y, w, h // 3, (24, 62, 96))
    rect(x + 6, sea_y - 4, w - 12, 6, (90, 110, 140))
    rect(x + 18, sea_y - 13, w // 3, 9, (140, 160, 190))
    rect(x + w // 2, sea_y - 18, 9, 14, (140, 160, 190))
    for fx in (w // 4, w // 2, 3 * w // 4):
        disc(x + fx, sea_y - 22, 8, (255, 140, 40))
        disc(x + fx, sea_y - 28, 4, (255, 200, 60))
        _smoke(x + fx + 7, y + 6, 4)
    for i in range(max(4, w // 26)):
        line(x + 4 + i * 26, y + h - 4, x + 14 + i * 26, y + h - 7, (70, 140, 200), 2)


def draw_warship(x, y, w, h):
    # Scene: a warship off a port coast, a drone overhead with a dotted trail.
    _sky(x, y, w, h, (28, 48, 80))
    sea_y = y + h - h // 3
    for bx, bh in ((w - 30, 14), (w - 20, 20), (w - 11, 11)):
        rect(x + bx, sea_y - bh, 9, bh, (52, 66, 88))
    rect(x, sea_y, w, h // 3, (24, 62, 96))
    rect(x + 10, sea_y - 6, w - 60, 7, (110, 125, 150))
    rect(x + 34, sea_y - 17, 26, 11, (150, 168, 195))
    rect(x + 52, sea_y - 26, 6, 10, (150, 168, 195))
    line(x + 54, sea_y - 26, x + 78, sea_y - 33, (150, 168, 195), 2)
    disc(x + w - 34, y + 7, 3, RED)
    line(x + w - 42, y + 3, x + w - 26, y + 3, RED, 2)
    for i in range(4):
        px(x + w - 52 - i * 7, y + 10 + i * 2, RED)
        px(x + w - 51 - i * 7, y + 10 + i * 2, RED)
    _smoke(x + 24, sea_y - 24, 6)
    for i in range(max(4, w // 26)):
        line(x + 4 + i * 26, y + h - 4, x + 14 + i * 26, y + h - 7, (70, 140, 200), 2)


def sc_city_strike(x, y, w, h):
    _sky(x, y, w, h, (36, 42, 60))
    base = y + h
    bx = x + 4
    while bx < x + w - 16:
        bh = h - 6 - (bx * 7) % 10
        rect(bx, base - bh, 13, bh, (70, 80, 100))
        bx += 16
    disc(x + w // 2, y + h // 3, 7, (255, 140, 40))
    disc(x + w // 2, y + h // 3, 3, (255, 210, 80))
    _smoke(x + w // 2 + 10, y + 5, 5)
    _smoke(x + w // 4, y + 8, 4)


def sc_un_drone(x, y, w, h):
    _sky(x, y, w, h, (40, 52, 72))
    bx, bw = x + w // 3, w // 3
    rect(bx, y + 8, bw, h - 8, (96, 106, 124))
    rect(bx, y + 8, bw, 6, (80, 170, 230))  # blue band on the building
    for r in range(2):
        for cidx in range(3):
            rect(bx + 5 + cidx * 10, y + 17 + r * 7, 5, 4, (250, 220, 120))
    disc(x + w - 22, y + 6, 3, RED)
    line(x + w - 30, y + 3, x + w - 14, y + 3, RED, 2)
    _smoke(bx + bw + 12, y + 10, 4)


def sc_jets(x, y, w, h):
    _sky(x, y, w, h, (36, 70, 110))
    rect(x, y + h - 6, w, 6, (24, 62, 96))  # sea
    for cx in (w // 4, w // 2):  # island
        line(x + cx - 12, y + h - 6, x + cx, y + h - 12, (80, 130, 90), 2)
        line(x + cx, y + h - 12, x + cx + 12, y + h - 6, (80, 130, 90), 2)
    for jx, jy in ((w // 5, 8), (w // 2, 5), (4 * w // 5, 10)):  # jets
        line(x + jx - 11, y + jy + 5, x + jx + 11, y + jy, (215, 224, 238), 4)
        line(x + jx - 11, y + jy + 5, x + jx - 4, y + jy + 11, (215, 224, 238), 3)
        line(x + jx + 2, y + jy + 3, x + jx + 8, y + jy + 9, (215, 224, 238), 3)


def sc_car(x, y, w, h):
    _sky(x, y, w, h, (44, 54, 66))
    rect(x, y + h - 7, w, 7, (40, 40, 46))  # road
    cx, cy = x + w // 3, y + h - 16
    rect(cx, cy, 52, 10, (210, 90, 80))
    rect(cx + 10, cy - 8, 30, 8, (210, 90, 80))
    rect(cx + 14, cy - 6, 9, 5, (170, 210, 235))
    rect(cx + 26, cy - 6, 9, 5, (170, 210, 235))
    disc(cx + 12, cy + 11, 5, (20, 20, 24))
    disc(cx + 42, cy + 11, 5, (20, 20, 24))
    tx = x + 3 * w // 4  # warning sign
    line(tx, y + h - 14, tx, y + 6, (200, 200, 200), 2)
    for i in range(6):
        line(tx - i, y + 6 + i, tx + i, y + 6 + i, (250, 197, 66), 1)
    text(tx - 2, y + 8, "!", DARKTXT, 1)


def sc_museum(x, y, w, h):
    _sky(x, y, w, h, (52, 74, 104))
    bx, bw = x + w // 4, w // 2
    for i in range(8):  # pediment triangle, doubled for weight
        line(bx + i * 3, y + 11 - i, bx + bw - i * 3, y + 11 - i, (216, 205, 180), 2)
    rect(bx, y + 12, bw, 3, (216, 205, 180))
    for i in range(5):  # columns
        rect(bx + 4 + i * (bw // 5), y + 15, 5, h - 19, (235, 226, 200))
    rect(bx - 4, y + h - 5, bw + 8, 4, (190, 180, 160))


def sc_stadium(x, y, w, h):
    _sky(x, y, w, h, (30, 60, 44))
    for px_ in (x + 10, x + w - 14):  # floodlights
        rect(px_, y + 3, 3, 12, (200, 200, 200))
        disc(px_ + 1, y + 3, 4, (250, 240, 180))
    for i in range(w - 30):  # stand arc
        ax = x + 15 + i
        ay = y + h - 22 + abs(i - (w - 30) // 2) // 12
        px(ax, ay, (220, 190, 150))
        px(ax, ay + 1, (220, 190, 150))
    rect(x + 8, y + h - 14, w - 16, 10, (52, 140, 74))  # pitch
    line(x + w // 2, y + h - 14, x + w // 2, y + h - 4, (200, 230, 200), 1)
    disc(x + w // 2, y + h - 9, 5, WHITE)  # ball
    px(x + w // 2, y + h - 9, DARKTXT)


def sc_mountains(x, y, w, h):
    _sky(x, y, w, h, (40, 64, 96))
    for cx, chh in ((w // 4, h - 8), (w // 2, h - 3), (3 * w // 4, h - 10)):
        for i in range(chh):
            line(x + cx - (chh - i), y + h - i, x + cx + (chh - i), y + h - i,
                 (96, 116, 140), 1)
        disc(x + cx, y + h - chh, 3, WHITE)
    for fx in (w // 3, 2 * w // 3):  # two flag poles
        line(x + fx, y + h - 4, x + fx, y + h - 18, (220, 220, 220), 2)
        rect(x + fx, y + h - 18, 9, 6, (230, 90, 90) if fx < w // 2 else (90, 140, 230))


def sc_hotel_fire(x, y, w, h):
    _sky(x, y, w, h, (46, 44, 62))
    base = y + h
    for bx, bh in ((6, h - 8), (30, h - 4), (56, h - 10)):
        if bx < w - 20:
            rect(x + bx, base - bh, 18, bh, (88, 92, 110))
    for fx in (w // 3, w // 2, 2 * w // 3):
        disc(x + fx, y + 8, 5, (255, 140, 40))
        disc(x + fx, y + 4, 2, (255, 210, 80))
    line(x + w - 16, base, x + w - 16, y + 8, (90, 140, 90), 2)  # palm
    for i in range(5):
        line(x + w - 16, y + 8, x + w - 24 + i * 4, y + 3 + (i % 2) * 3, (90, 170, 90), 2)


def sc_rocket(x, y, w, h):
    # Scene: a rocket lifting off from a coastal pad, station ring above.
    _sky(x, y, w, h, (16, 30, 58))
    rect(x, y + h - 8, w, 8, (24, 62, 96))  # sea
    rect(x + 6, y + h - 12, w // 3, 4, (70, 80, 96))  # pad
    rx = x + w // 2
    for i in range(16):  # body
        rect(rx - 3 + (i % 2), y + 8 + i, 6, 1, (225, 230, 240))
    disc(rx, y + 6, 3, (230, 90, 90))  # nose
    disc(rx, y + h - 14, 6, (255, 160, 50))  # flame
    disc(rx, y + h - 11, 3, (255, 220, 120))
    _smoke(rx - 14, y + h - 12, 5)
    _smoke(rx + 15, y + h - 13, 4)
    for sx in (x + 12, x + w - 20):  # station ring segments
        line(sx, y + 4, sx + 10, y + 4, (170, 200, 235), 2)


def sc_tariff(x, y, w, h):
    # Scene: a port crane over stacked containers, a big percent sign.
    _sky(x, y, w, h, (26, 44, 66))
    rect(x, y + h - 6, w, 6, (24, 62, 96))
    for i, cx in enumerate((8, 30, 52)):  # containers
        if x + cx + 20 < x + w:
            rect(x + cx, y + h - 18, 20, 10, (196, 120, 60) if i % 2 else (90, 140, 190))
    line(x + 10, y + h - 18, x + 10, y + 4, (210, 210, 210), 2)  # crane
    line(x + 10, y + 4, x + w - 30, y + 4, (210, 210, 210), 2)
    line(x + w - 34, y + 4, x + w - 34, y + 12, (210, 210, 210), 1)
    rect(x + w - 42, y + 12, 16, 8, (196, 120, 60))
    text(x + w - 26, y + 22, "%", GOLD, 3)


def sc_market(x, y, w, h):
    # Scene: a trading screen with a falling red chart.
    rect(x, y, w, h, (12, 16, 26))
    frame(x + 2, y + 2, w - 4, h - 4, (90, 100, 120), 1)
    pts = [(6, 8), (w // 4, 12), (w // 2, 10), (3 * w // 4, h - 14), (w - 8, h - 8)]
    for i in range(len(pts) - 1):
        line(x + pts[i][0], y + pts[i][1], x + pts[i + 1][0], y + pts[i + 1][1],
             (240, 90, 90), 2)
    for gx in range(10, w - 6, 14):
        line(x + gx, y + 4, x + gx, y + h - 4, (40, 48, 64), 1)


def sc_factory(x, y, w, h):
    # Scene: a garment factory block with chimneys and rows of windows.
    _sky(x, y, w, h, (44, 50, 62))
    bx, bw = x + w // 5, 3 * w // 5
    rect(bx, y + 10, bw, h - 10, (104, 110, 124))
    for cx in (bx + 6, bx + bw - 12):  # chimneys
        rect(cx, y + 2, 6, 10, (88, 92, 106))
        _smoke(cx + 3, y + 1, 3)
    for r in range(2):
        for cidx in range(5):
            rect(bx + 6 + cidx * 11, y + 15 + r * 8, 6, 5, (250, 220, 120))


MEDIUM_SCENES = {
    4: draw_tanker,
    6: sc_city_strike,
    8: sc_market,
    12: sc_car,
    13: draw_chip,
    17: sc_jets,
    23: sc_hotel_fire,
    24: sc_un_drone,
    30: sc_factory,
}
MEDIUM_IDS = tuple(MEDIUM_SCENES.keys())

# Two-line explainer for every illustrated card: what happened, plus the
# key number or background. Kept to about 100 characters each.
DESCRIPTIONS = {
    1: "WASHINGTON PROPOSES 20-40% DUTIES ON 14 TRADING PARTNERS. A JAN 25 HEARING COMES FIRST.",
    2: "SHENZHOU-24 CARRIES PAKISTAN'S MUHAMMAD ZEESHAN ALI, FIRST FOREIGN CREW ON TIANGONG.",
    3: "A SECOND HOUTHI HIT IN A WEEK ON THE SAUDI PIF TOWER IN RIYADH INJURES 11 PEOPLE.",
    4: "THE IRGC SAYS MORE TANKERS CAUGHT FIRE AFTER HITTING NAVAL MINES IN THE STRAIT.",
    6: "ISRAELI STRIKES KILL AT LEAST 11 PEOPLE IN GAZA SINCE DAWN, INCLUDING TWO GIRLS.",
    8: "AI, INFLATION AND TARIFF FEARS HIT WALL STREET. THE NASDAQ FALLS ABOUT 3.2% AT MIDDAY.",
    12: "POLICE STORM A CARTAGENA SUPERMARKET. ALL HOSTAGES ARE FREED, ONE CAPTOR KILLED.",
    13: "CARACAS DISCLOSES $237.5BN OF PUBLIC DEBT AHEAD OF A HUGE RESTRUCTURING ROUND.",
    17: "WARSAW WILL SET A NO-FLY ZONE BY THE UKRAINE BORDER AFTER RUSSIAN AIR INCURSIONS.",
    23: "A FUEL VEHICLE OVERTURNS AND BURNS ON THE CAIRO RING ROAD. AT LEAST 30 DIE.",
    24: "RSF DRONE STRIKES ON DAMAZIN AND ROSEIRES KILL 19 AND WOUND AT LEAST 20 MORE.",
    30: "THE ENTRY GARMENT WAGE RISES 36% TO 17,000 TAKA AFTER WEEKS OF VIOLENT PROTESTS.",
}



def draw_top_cards():
    y = 154
    by_id = {s[0]: s for s in STORIES}
    art = {1: sc_tariff, 2: sc_rocket, 3: sc_city_strike}
    cw = (W - 32 - 16) // 3
    for idx, sid in enumerate(TOP_IDS):
        _, region, headline, source, _, _ = by_id[sid]
        colour = REGION_COLOURS[region]
        x = 16 + idx * (cw + 8)
        rect(x, y, cw, 162, PANEL2)
        frame(x, y, cw, 162, colour, 3)
        rect(x, y, cw, 20, colour)
        text(x + 8, y + 4, "TOP " + str(sid) + " - " + region, DARKTXT, 1)
        art[sid](x + 10, y + 23, cw - 20, 44)
        lines = wrap(headline, 24)
        ly = y + 73
        for ln in lines[:2]:
            text(x + 10, ly, ln, WHITE, 2)
            ly += 17
        dy = y + 112
        for ln in wrap(DESCRIPTIONS[sid], 50)[:2]:
            text(x + 10, dy, ln, (205, 216, 228), 1)
            dy += 9
        text(x + 10, y + 146, "SOURCE: " + source + " - 25 NOV 2026", GREY, 1)


def draw_medium_cards():
    y0 = 322
    by_id = {s[0]: s for s in STORIES}
    cw = (W - 32 - 16) // 3
    ch = 100
    for idx, sid in enumerate(MEDIUM_IDS):
        num, region, headline, source, _, _ = by_id[sid]
        col = idx % 3
        row = idx // 3
        x = 16 + col * (cw + 8)
        y = y0 + row * (ch + 2)
        colour = REGION_COLOURS[region]
        rect(x, y, cw, ch, PANEL2)
        frame(x, y, cw, ch, colour, 2)
        MEDIUM_SCENES[sid](x + 3, y + 3, cw - 6, 26)
        rect(x + 8, y + 33, 26, 15, colour)
        ns = str(num)
        text(x + 8 + (26 - text_w(ns, 1)) // 2, y + 37, ns, DARKTXT, 1)
        text(x + 40, y + 37, region, colour, 1)
        text(x + cw - 8 - text_w(source, 1), y + 37, source, GREY, 1)
        lines = wrap(headline, 44)
        ly = y + 52
        for ln in lines[:2]:
            text(x + 10, ly, ln, WHITE, 1)
            ly += 10
        dy = y + 74
        for ln in wrap(DESCRIPTIONS[sid], 50)[:2]:
            text(x + 10, dy, ln, (205, 216, 228), 1)
            dy += 9


def draw_small_cards():
    y0 = 632
    small = [s for s in STORIES if s[0] not in TOP_IDS and s[0] not in MEDIUM_IDS]
    cw = (W - 32 - 16) // 3
    ch = 36
    for idx, (num, region, headline, source, _, _) in enumerate(small):
        col = idx % 3
        row = idx // 3
        x = 16 + col * (cw + 8)
        y = y0 + row * (ch + 1)
        colour = REGION_COLOURS[region]
        rect(x, y, cw, ch, PANEL)
        rect(x, y, 4, ch, colour)
        rect(x + 8, y + 4, 26, 13, colour)
        ns = str(num)
        text(x + 8 + (26 - text_w(ns, 1)) // 2, y + 7, ns, DARKTXT, 1)
        text(x + 40, y + 6, region, colour, 1)
        text(x + cw - 8 - text_w(source, 1), y + 6, source, GREY, 1)
        lines = wrap(headline, 44)
        ly = y + 19
        for ln in lines[:2]:
            text(x + 40, ly, ln, WHITE, 1)
            ly += 9


def draw_bottom():
    y = 894
    # world map panel (left)
    mw = 560
    rect(16, y, mw, 92, PANEL)
    frame(16, y, mw, 92, GREY, 1)
    text(24, y + 4, "WORLD MAP - PINS ARE STORY NUMBERS", GOLD, 1)
    cell = 5
    ox, oy = 24, y + 13
    for gy, row in enumerate(WORLD):
        for gx, ch in enumerate(row):
            if ch == "#":
                rect(ox + gx * cell, oy + gy * 2, cell, 2, (70, 110, 90))
    for num, region, _, _, lon, lat in STORIES:
        gx = int((lon + 180) / 360 * 100)
        gy = int((90 - lat) / 180 * 38)
        px_ = ox + gx * cell
        py_ = oy + gy * 2
        disc(px_, py_, 3, REGION_COLOURS[region])
        ns = str(num)
        rect(px_ + 4, py_ - 4, text_w(ns, 1) + 2, 9, BG)
        text(px_ + 5, py_ - 3, ns, WHITE, 1)
    # excluded box (right)
    ex = 16 + mw + 8
    ew = W - 16 - ex
    rect(ex, y, ew, 92, (46, 30, 30))
    frame(ex, y, ew, 92, RED, 2)
    text(ex + 10, y + 5, "EXCLUDED AFTER DATE CHECK", RED, 1)
    ey = y + 19
    for item in EXCLUDED:
        for ln in wrap(item, 66):
            text(ex + 10, ey, ln, WHITE, 1)
            ey += 10
        ey += 3
    text(ex + 10, y + 80, "ONLY 25 NOV 2026 EVENTS ARE IN THE 33", GOLD, 1)
    # footer
    fy = y + 98
    foot = "SOURCES: REUTERS - AL JAZEERA - SCMP - DAILY SUMMARY - 10 THINGS - SARDAANA - RUSSELL RECORD - NEWS BRIEF - TRIBUNE - WEBINDIA"
    text(16, fy, foot, GREY, 1)


def render():
    rect(0, 0, W, H, BG)
    draw_header()
    draw_number_strip()
    draw_region_band()
    draw_timeline()
    draw_top_cards()
    draw_medium_cards()
    draw_small_cards()
    draw_bottom()


# ---------------------------------------------------------------- png
def chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png():
    raw = bytearray()
    stride = W * 3
    for yy in range(H):
        raw.append(0)
        raw += FB[yy * stride:(yy + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(encode_png())
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
