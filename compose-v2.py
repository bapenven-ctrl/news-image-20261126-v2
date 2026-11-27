#!/usr/bin/env python3
"""compose-v2.py — membangun entry V2 news-image-20261126 (1024x1024, <=1 MiB).

Ditulis di sesi build V2 27 Nov 2026 (kode BARU, bukan salinan compose.py V1;
struktur halaman mengikuti konsep A terpilih: paket penuh seperti A2 V1,
tetapi SEMUA ilustrasi digambar ulang sebagai ADEGAN SPESIFIK dengan suhu
warna berbeda per kartu — jawaban atas vonis kritikus QA V1).
Sumber: isi-v2.md (fakta dari isi.md V1, 39 cerita terverifikasi 26 Nov 2026
UTC), teks-v2.md, arah-v2.md, layout-v2.md. Peta dari Natural Earth 1:110m
(domain publik). Font: Noto Serif / Noto Sans (OFL) yang terpasang di sistem.

Fit-check: setiap teks diukur dengan font sebenarnya sebelum digambar;
teks yang tidak muat dalam anggarannya menggagalkan build (sys.exit 1).
Render deterministik: dua kali jalan menghasilkan byte identik.
Ilustrasi digambar di lapis sendiri lalu ditempel (clip ke kotak gambar).
"""
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- konstanta
W, H = 1024, 1024
MARGIN = 20
CW = W - 2 * MARGIN  # 984

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

# palet halaman (arah-v2.md)
PAPER = (247, 243, 234)
INK = (27, 26, 23)
NAVY = (27, 42, 74)
MUTED = (90, 85, 75)
CHARCOAL = (35, 39, 46)
WHITE = (255, 255, 255)
LINE = (150, 145, 135)

# warna wilayah (selisih rona antar pasangan >= 30 derajat)
REGION = {
    "NA": (37, 99, 235),
    "SA": (5, 150, 105),
    "EU": (124, 58, 237),
    "ME": (220, 38, 38),
    "AF": (217, 119, 6),
    "AS": (101, 163, 13),
    "OC": (219, 39, 119),
}
REGION_NAME = {"NA": "NORTH AMERICA", "SA": "SOUTH AMERICA", "EU": "EUROPE",
               "ME": "MIDDLE EAST", "AF": "AFRICA", "AS": "ASIA", "OC": "OCEANIA"}
REGION_COUNT = {"NA": 6, "SA": 2, "EU": 13, "ME": 5, "AF": 6, "AS": 5, "OC": 2}

# palet ilustrasi bersama (terpisah dari warna wilayah)
ILL_INK = (32, 36, 42)
ILL_CREAM = (247, 243, 234)
ILL_BLUE = (107, 140, 174)   # dusty blue
ILL_OCHRE = (217, 164, 65)
ILL_RUST = (180, 85, 45)
ILL_SAGE = (122, 139, 111)
ILL_NAVY = (46, 64, 87)      # slate navy (latar malam)
ILL_FIRE = (224, 120, 64)
ILL_GOLD = (201, 162, 39)
ILL_SKY = (201, 208, 214)    # langit badai kelabu
ILL_SEA = (110, 150, 175)    # laut siang
ILL_SMOKE = (96, 94, 90)

# ---------------------------------------------------------------- data teks
MASTHEAD_DATE = "THURSDAY 26 NOVEMBER 2026"
COUNT_LINE = "39 STORIES  ·  7 REGIONS  ·  EVERY STORY DATED 26 NOVEMBER 2026 (UTC)"
STATS = [("800,000+", "WITHOUT POWER IN U.S. STORM"),
         ("87", "MISSILES AND DRONES DOWNED"),
         ("€45BN", "EU LOAN FOR UKRAINE BLOCKED"),
         ("31", "KILLED IN CAIRO TANKER FIRE")]
UTC_ITEMS = [("OVERNIGHT", "Missiles hit a Kyiv mall"),
             ("08:37", "India asks Netflix to drop series"),
             ("17:13", "Guinea-Bissau delays vote to 2028"),
             ("21:27", "EU leaders split on budget")]
DATECHECK = ("DATE CHECK — Every story above happened or was first reported on Thursday "
             "26 November 2026 (UTC). Left out as earlier news: U.S. tariff proposal "
             "(25 November), Huawei verdict (24 November), FCC approval of SpaceX's "
             "satellite plan (25 November), Solomon–Australia pact (25 November). "
             "Not yet: Spain's election (29 November); the Macy's parade (28 November).")
FOOTER = ("All 39 stories sourced — Reuters · AP · BBC · Al Jazeera · France 24 · Euronews · "
          "The Guardian · CBC · NPR · CNBC. Illustrations drawn for this page. "
          "One image, one day: Thursday 26 November 2026 (UTC).")

# cerita bergambar: (nomor, kicker, status, judul, dek, sumber, hook, region)
HEROES = [
    (1, "KUWAIT CITY · MIDDLE EAST", "REPORTED",
     "Drone strike in Kuwait kills two Italian technicians",
     "Italy and Kuwait blame Iran; Tehran denies it and offers a joint inquiry.",
     "Reuters", "DRONES OVER THE GULF", "ME"),
    (2, "U.S. EAST COAST · WEATHER", "CONFIRMED",
     "Thanksgiving storm knocks out power to 800,000+",
     "The 100th Macy's parade is postponed for the first time ever, to Saturday.",
     "USA Today / AP", "STORM SHUTS THE EAST COAST", "NA"),
    (3, "KYIV · UKRAINE", "CONFIRMED",
     "Russia and Ukraine trade overnight strikes",
     "87 missiles and drones downed; at least three killed as Trump urges Putin to pull back.",
     "Reuters", "MISSILES OVER KYIV", "EU"),
]
CARDS = [
    (4, "JAZAN · SAUDI ARABIA", "REPORTED",
     "Houthi strike kills one at Jazan refinery",
     "Fire shuts part of the plant.", "Al Jazeera", "REFINERY FIRE", "ME"),
    (5, "BRUSSELS · EUROPE", "CONFIRMED",
     "EU split over budget and €45bn loan",
     "Germany threatens a veto.", "AP", "BUDGET DEADLOCK", "EU"),
    (6, "BRUSSELS · EUROPE", "CONFIRMED",
     "Spain's Hernández de Cos to lead ECB",
     "First Spaniard to lead ECB.", "France 24", "NEW ECB CHIEF", "EU"),
    (7, "PYONGYANG", "REPORTED",
     "Kim calls for wider nuclear deployment",
     "Seoul responds the same day.", "Reuters / KCNA", "NUCLEAR WARNING", "AS"),
    (8, "DEIR AL-BALAH · GAZA", "REPORTED",
     "Strikes kill nine in Gaza despite ceasefire",
     "Strikes go on a third night.", "France 24 / BBC", "STRIKES IN GAZA", "ME"),
    (10, "CAIRO · EGYPT", "CONFIRMED",
     "Cairo tanker fire death toll rises to 31",
     "Driver, 21, detained.", "AP", "TANKER FIRE", "AF"),
    (11, "BANGKOK · THAILAND", "CONFIRMED",
     "Blast at Bangchak refinery injures nine",
     "Three critically hurt.", "BBC", "REFINERY BLAST", "AS"),
    (12, "IBIZA · SPAIN", "CONFIRMED",
     "Tanker capsizes off Ibiza; one dies",
     "17 rescued; coast at risk.", "BBC / DW", "TANKER CAPSIZES", "EU"),
    (13, "ITURI · DR CONGO", "CONFIRMED",
     "Ebola passes 12,000 cases",
     "Second-largest outbreak ever.", "CBC / UPI", "EBOLA SURGE", "AF"),
    (15, "GUINEA-BISSAU", "CONFIRMED",
     "Guinea-Bissau vote delayed until 2028",
     "December vote moves to 2028.", "Reuters", "VOTE DELAYED", "AF"),
]
# daftar: (nomor, tempat, judul fitted, sumber, region)
LIST_ROWS = [
    (9, "JERUSALEM", "Bribery charge in doubt", "Euronews", "ME"),
    (14, "AFRICA", "Lenacapavir reaches Africa", "BBC", "AF"),
    (16, "MOMBASA", "Mackenzie guilty of terrorism", "Reuters", "AF"),
    (17, "GAZIPUR", "Garment workers clash over pay", "Reuters", "AS"),
    (18, "LONDON", "UK net migration falls to 77,000", "Guardian", "EU"),
    (19, "OSLO", "Norse Atlantic halts all flights", "BBC", "EU"),
    (20, "SEOUL", "South Korea raises rates to 3.25%", "CNBC", "AS"),
    (21, "WALSALL", "Poundland fails; 11,000 jobs at risk", "BBC", "EU"),
    (22, "NEW DELHI", "India asks Netflix to drop show", "Reuters", "AS"),
    (23, "ERBIL", "Iraq shuts two Kurdistan crossings", "Reuters", "ME"),
    (24, "CARACAS", "Bans on opponents lifted", "La Nación", "SA"),
    (25, "BRASÍLIA", "Brazil recalls Argentina envoy", "MercoPress", "SA"),
    (26, "WASHINGTON", "Shanghai falls 2.01% on tariffs", "BBC", "NA"),
    (27, "WASHINGTON", "Judge voids birthright curb", "Al Jazeera", "NA"),
    (28, "MADRID", "Abrego Garcia arrives in Madrid", "PBS", "EU"),
    (29, "ZURICH", "FIFA hit by cyberattack", "Ars Technica", "EU"),
    (30, "DAKAR", "CAS restores Africa Cup to Senegal", "NPR", "AF"),
    (31, "MELBOURNE", "Sinner out of Aussie Open", "Guardian", "OC"),
    (32, "SAN JUAN", "Puerto Rico wins Miss Universe", "Euronews", "NA"),
    (33, "BIRMINGHAM", "Duran Duran guitarist dies at 65", "BBC", "EU"),
    (34, "LAUSANNE", "IOC pioneer DeFrantz dies at 74", "Reuters", "EU"),
    (35, "DETROIT", "Bears stun Lions 39–35", "Guardian", "NA"),
    (36, "LILLE", "Lille ends Bayern's unbeaten run", "BBC Sport", "EU"),
    (37, "SPACE", "Hera images Dimorphos crater", "Euronews", "EU"),
    (38, "U.S.", "Pig-kidney patient a year off dialysis", "CBC", "NA"),
    (39, "FLINDERS ISLAND", "Island fire burns 10%", "Guardian", "OC"),
]
# pin peta: (nomor, lon, lat, region) — semua cerita dengan satu titik jelas.
# Tanpa pin: 26 (multi-kota), 37 (asteroid Dimorphos), 38 (AS umum).
PINS = [
    (1, 47.98, 29.38, "ME"), (2, -74.00, 40.70, "NA"), (3, 30.52, 50.45, "EU"),
    (4, 42.55, 16.89, "ME"), (5, 4.35, 50.85, "EU"), (6, 4.35, 50.85, "EU"),
    (7, 125.75, 39.03, "AS"), (8, 34.45, 31.42, "ME"), (9, 35.21, 31.77, "ME"),
    (10, 31.24, 30.06, "AF"), (11, 100.50, 13.76, "AS"), (12, 1.43, 38.98, "EU"),
    (13, 30.25, 1.57, "AF"), (14, 28.05, -26.20, "AF"), (15, -15.60, 11.86, "AF"),
    (16, 39.66, -4.05, "AF"), (17, 90.42, 24.00, "AS"), (18, -0.13, 51.50, "EU"),
    (19, 10.75, 59.91, "EU"), (20, 126.98, 37.57, "AS"), (21, -1.98, 52.59, "EU"),
    (22, 77.21, 28.61, "AS"), (23, 44.01, 36.19, "ME"), (24, -66.90, 10.48, "SA"),
    (25, -47.88, -15.79, "SA"), (27, -77.04, 38.90, "NA"), (28, -3.70, 40.42, "EU"),
    (29, 8.54, 47.38, "EU"), (30, -17.47, 14.72, "AF"), (31, 144.96, -37.81, "OC"),
    (32, -66.06, 18.47, "NA"), (33, -1.89, 52.48, "EU"), (34, 6.63, 46.52, "EU"),
    (35, -83.05, 42.33, "NA"), (36, 3.06, 50.63, "EU"), (39, 148.00, -40.00, "OC"),
]

# ---------------------------------------------------------------- helper teks
def font(path, size):
    return ImageFont.truetype(path, size)

class FitFail(Exception):
    pass

def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def fit(draw, tag, text, fnt, width, max_lines):
    lines = wrap(draw, text, fnt, width)
    if len(lines) > max_lines:
        raise FitFail(f"{tag}: {len(lines)} baris > {max_lines} ({text!r})")
    return lines

def draw_lines(draw, x, y, lines, fnt, fill=INK, lh=None, align="left", width=None):
    if lh is None:
        lh = fnt.size + 4
    for i, ln in enumerate(lines):
        if align == "center" and width is not None:
            tw = draw.textlength(ln, font=fnt)
            draw.text((x + (width - tw) / 2, y + i * lh), ln, font=fnt, fill=fill)
        else:
            draw.text((x, y + i * lh), ln, font=fnt, fill=fill)
    return y + len(lines) * lh

# ---------------------------------------------------------------- ilustrasi
# Setiap fungsi menggambar SATU ADEGAN SPESIFIK (isi-v2.md) di kotak (x, y, w, h).
# Pita hook menutupi ~25 px bawah (hero) / ~22 px (kartu): subjek utama
# dijaga di atas pita itu, dan sudut kiri atas / kanan atas dibiarkan tenang.
# Maks. 3 warna isi per kartu di luar tinta dan latar; tanpa wajah, tanpa huruf.

def ill_kuwait(d, x, y, w, h):
    """1 Kuwait — drone menukik ke fasilitas Teluk malam hari; ledakan oranye."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_NAVY)
    for sx, sy in ((0.08, 0.14), (0.22, 0.08), (0.55, 0.10), (0.78, 0.16),
                   (0.90, 0.07), (0.42, 0.18)):
        d.ellipse([x + sx * w - 1, y + sy * h - 1, x + sx * w + 1, y + sy * h + 1],
                  fill=ILL_CREAM)
    # fasilitas: deret gedung gelap di bawah
    gy = y + h - 46
    for bx, bw, bh in ((0.00, 0.30, 20), (0.30, 0.22, 26), (0.52, 0.26, 18), (0.78, 0.22, 24)):
        d.rectangle([x + bx * w, gy + (26 - bh), x + (bx + bw) * w - 1, gy + 26],
                    fill=ILL_INK)
        for wx in range(3):
            d.rectangle([x + bx * w + 6 + wx * 14, gy + (26 - bh) + 5,
                         x + bx * w + 10 + wx * 14, gy + (26 - bh) + 9], fill=ILL_OCHRE)
    # ledakan: lidah api bergerigi (bukan matahari) di tengah-kiri, di depan
    # gedung — gedung gelap menutupi dasar ledakan supaya terbaca sebagai
    # ledakan di fasilitas, bukan matahari terbit
    ex, ey = x + 0.36 * w, y + 0.40 * h
    outer = []
    for k in range(14):
        a = math.radians(k * (360 / 14) + 8)
        r = 26 if k % 2 == 0 else 13
        outer.append((ex + r * math.cos(a), ey + r * 0.72 * math.sin(a)))
    d.polygon(outer, fill=ILL_FIRE)
    inner = []
    for k in range(10):
        a = math.radians(k * 36 + 20)
        r = 13 if k % 2 == 0 else 6
        inner.append((ex + r * math.cos(a), ey + r * 0.72 * math.sin(a)))
    d.polygon(inner, fill=ILL_GOLD)
    # gedung gelap di depan dasar ledakan
    d.rectangle([x + 0.24 * w, gy + 8, x + 0.48 * w, gy + 26], fill=ILL_INK)
    # drone menukik di kanan atas + garis gerak
    dx, dy = x + 0.74 * w, y + 0.20 * h
    d.line([(dx - 34, dy + 12), (dx - 6, dy + 2)], fill=ILL_CREAM, width=2)
    d.line([(dx - 26, dy + 18), (dx - 2, dy + 8)], fill=ILL_CREAM, width=1)
    d.ellipse([dx - 9, dy - 4, dx + 9, dy + 4], fill=ILL_INK, outline=ILL_CREAM, width=1)
    d.line([(dx - 14, dy - 6), (dx + 14, dy - 6)], fill=ILL_CREAM, width=2)
    d.line([(dx - 14, dy + 6), (dx + 14, dy + 6)], fill=ILL_CREAM, width=2)
    # puing beterbangan
    for px, py in ((0.50, 0.30), (0.58, 0.55), (0.28, 0.60), (0.47, 0.22)):
        d.rectangle([x + px * w - 2, y + py * h - 2, x + px * w + 2, y + py * h + 2],
                    fill=ILL_GOLD)

def ill_storm(d, x, y, w, h):
    """2 Badai AS — SIANG hari yang kelabu-terang (bukan malam): langit kertas
    pucat, awan putih, skyline abu-biru sedang; balon parade TERGELETAK di tanah.
    Sengaja dibedakan dari dua hero malam (Kuwait api-oranye, Kyiv biru-malam)
    supaya ketiga pita atas tidak terbaca identik di ukuran tampil juri."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(238, 234, 224))
    # awan badai: gumpalan putih berbingkai abu-biru di atas
    for cx, cy, r in ((0.18, 0.16, 26), (0.30, 0.10, 32), (0.55, 0.14, 28),
                      (0.72, 0.09, 30), (0.88, 0.16, 22)):
        d.ellipse([x + cx * w - r, y + cy * h - r * 0.6, x + cx * w + r, y + cy * h + r * 0.6],
                  fill=WHITE, outline=ILL_BLUE, width=1)
    # skyline abu-biru SEDANG (bukan navy gelap) di sepertiga bawah
    SKYLINE = (96, 108, 128)
    gy = y + h - 44
    for bx, bw, bh in ((0.00, 0.14, 22), (0.14, 0.10, 30), (0.24, 0.12, 18),
                       (0.60, 0.12, 26), (0.72, 0.13, 20), (0.85, 0.15, 28)):
        d.rectangle([x + bx * w, gy + (30 - bh), x + (bx + bw) * w - 1, gy + 30],
                    fill=SKYLINE)
    for wx, wy in ((0.16, 0.30), (0.26, 0.22), (0.63, 0.26)):
        d.rectangle([x + wx * w, gy + wy * 30, x + wx * w + 3, gy + wy * 30 + 4],
                    fill=ILL_OCHRE)
    # hujan diagonal
    for rx in range(0, int(w), 26):
        d.line([(x + rx, y + 8), (x + rx - 10, y + 34)], fill=ILL_INK, width=1)
        d.line([(x + rx + 12, y + 40), (x + rx + 2, y + 62)], fill=ILL_INK, width=1)
    # balon TERGELETAK di tanah: elips sangat gepeng di garis tanah (tepat di
    # atas pita hook), keranjang di tanah di sampingnya, tali kendur
    gy2 = y + h - 26  # garis tanah = tepi atas pita hook
    d.rectangle([x, gy2 - 2, x + w - 1, gy2], fill=ILL_INK)
    bx, by = x + 0.38 * w, gy2 - 10
    d.ellipse([bx - 36, by - 10, bx + 36, by + 10], fill=ILL_RUST, outline=ILL_INK, width=2)
    d.ellipse([bx - 36, by - 10, bx + 36, by - 2], fill=ILL_FIRE)
    d.rectangle([bx + 42, gy2 - 10, bx + 56, gy2 - 1], fill=ILL_OCHRE,
                outline=ILL_INK, width=1)
    d.line([(bx + 34, by + 2), (bx + 44, gy2 - 6)], fill=ILL_INK, width=1)
    d.line([(bx - 24, by + 8), (bx - 38, gy2 - 2)], fill=ILL_INK, width=1)
    # genangan di bawah balon
    d.ellipse([bx - 42, gy2 - 3, bx + 60, gy2 + 1], fill=ILL_BLUE)

def ill_kyiv(d, x, y, w, h):
    """3 Kyiv — rudal naik dengan jejak cahaya; busur intersepsi memotongnya."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=NAVY)
    for sx, sy in ((0.06, 0.10), (0.16, 0.20), (0.30, 0.07), (0.48, 0.14),
                   (0.62, 0.06), (0.82, 0.12), (0.94, 0.20)):
        d.ellipse([x + sx * w - 1, y + sy * h - 1, x + sx * w + 1, y + sy * h + 1],
                  fill=ILL_CREAM)
    # atap kota di bawah
    gy = y + h - 44
    for bx, bw, bh in ((0.00, 0.20, 18), (0.20, 0.16, 24), (0.36, 0.18, 16),
                       (0.54, 0.16, 22), (0.70, 0.14, 18), (0.84, 0.16, 24)):
        d.rectangle([x + bx * w, gy + (24 - bh), x + (bx + bw) * w - 1, gy + 24],
                    fill=ILL_INK)
        d.rectangle([x + bx * w + 5, gy + (24 - bh) + 4, x + bx * w + 8, gy + (24 - bh) + 7],
                    fill=ILL_OCHRE)
    # rudal naik: jejak cahaya diagonal kiri-bawah -> kanan-atas
    d.line([(x + 0.30 * w, y + 0.78 * h), (x + 0.58 * w, y + 0.16 * h)],
           fill=ILL_GOLD, width=3)
    mx, my = x + 0.58 * w, y + 0.16 * h
    d.polygon([(mx, my - 12), (mx - 5, my + 2), (mx + 5, my + 2)], fill=ILL_CREAM)
    d.polygon([(mx - 5, my + 2), (mx - 9, my + 8), (mx + 9, my + 8), (mx + 5, my + 2)],
              fill=ILL_FIRE)
    # busur intersepsi: busur sage TEBAL memotong jejak + ledakan kecil di
    # titik potongnya
    d.arc([x + 0.42 * w, y - 0.10 * h, x + 0.98 * w, y + 0.62 * h],
          start=200, end=340, fill=ILL_SAGE, width=4)
    for ax, ay in ((0.66, 0.30), (0.76, 0.22), (0.86, 0.16)):
        d.ellipse([x + ax * w - 2, y + ay * h - 2, x + ax * w + 2, y + ay * h + 2],
                  fill=ILL_SAGE)
    ix, iy = x + 0.66 * w, y + 0.30 * h
    d.polygon([(ix, iy - 8), (ix - 3, iy - 2), (ix - 8, iy), (ix - 3, iy + 2),
               (ix, iy + 8), (ix + 3, iy + 2), (ix + 8, iy), (ix + 3, iy - 2)],
              fill=ILL_GOLD)

def ill_jazan(d, x, y, w, h):
    """4 Jazan — menara kilang dengan lidah api; SATU-SATUNYA kolom asap di halaman."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    d.rectangle([x, y + h - 30, x + w - 1, y + h - 26], fill=ILL_INK)
    # menara kilang
    tx = x + 0.30 * w
    d.rectangle([tx, y + 0.30 * h, tx + 0.22 * w, y + h - 30], fill=ILL_RUST,
                outline=ILL_INK, width=2)
    for py in (0.42, 0.56, 0.70):
        d.line([(tx, y + py * h), (tx + 0.22 * w, y + py * h)], fill=ILL_INK, width=1)
    d.rectangle([tx - 0.06 * w, y + 0.22 * h, tx + 0.28 * w, y + 0.30 * h],
                fill=ILL_INK)
    # lidah api di puncak menara
    fx, fy = tx + 0.11 * w, y + 0.22 * h
    d.polygon([(fx - 12, fy), (fx - 4, fy - 16), (fx, fy - 6), (fx + 4, fy - 18),
               (fx + 12, fy)], fill=ILL_FIRE)
    d.polygon([(fx - 5, fy), (fx, fy - 9), (fx + 5, fy)], fill=ILL_GOLD)
    # SATU kolom asap: tiga gumpalan naik dan hanyut ke kanan
    for sx, sy, r in ((0.48, 0.16, 9), (0.56, 0.10, 12), (0.66, 0.06, 14)):
        d.ellipse([x + sx * w - r, y + sy * h - r * 0.7, x + sx * w + r, y + sy * h + r * 0.7],
                  fill=ILL_SMOKE)
    # api kecil di dasar menara
    d.polygon([(tx + 4, y + h - 30), (tx + 10, y + h - 42), (tx + 16, y + h - 30)],
              fill=ILL_FIRE)

def ill_eu(d, x, y, w, h):
    """5 UE — meja KTT panjang; satu kursi kosong dengan kartu nama kosong."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    # cincin bintang (12 titik) di atas meja
    cx, cy = x + 0.50 * w, y + 0.24 * h
    for k in range(12):
        a = math.radians(k * 30)
        px, py = cx + 26 * math.cos(a), cy + 18 * math.sin(a)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=ILL_OCHRE)
    # meja panjang
    ty = y + 0.52 * h
    d.rectangle([x + 0.06 * w, ty, x + 0.94 * w, ty + 10], fill=NAVY)
    d.rectangle([x + 0.10 * w, ty + 10, x + 0.14 * w, y + h - 28], fill=NAVY)
    d.rectangle([x + 0.86 * w, ty + 10, x + 0.90 * w, y + h - 28], fill=NAVY)
    # tumpukan dokumen di atas meja
    for dx in (0.16, 0.34, 0.58):
        d.rectangle([x + dx * w, ty - 12, x + (dx + 0.14) * w, ty - 1],
                    fill=WHITE, outline=ILL_INK, width=1)
        d.line([(x + dx * w + 3, ty - 8), (x + (dx + 0.14) * w - 3, ty - 8)],
               fill=ILL_INK, width=1)
    # kursi kosong di ujung kanan + kartu nama kosong
    d.rectangle([x + 0.76 * w, ty - 22, x + 0.90 * w, ty - 18], fill=ILL_OCHRE,
                outline=ILL_INK, width=1)
    d.line([(x + 0.77 * w, ty - 18), (x + 0.77 * w, ty - 2)], fill=ILL_INK, width=2)
    d.line([(x + 0.89 * w, ty - 18), (x + 0.89 * w, ty - 2)], fill=ILL_INK, width=2)

def ill_ecb(d, x, y, w, h):
    """6 ECB — gedung bank klasik; kunci besar bersandar di tangga."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    # gedung bank: pedimen + 3 kolom
    bx, by = x + 0.12 * w, y + 0.18 * h
    d.polygon([(bx, by + 14), (bx + 0.34 * w, by), (bx + 0.68 * w, by + 14)],
              fill=ILL_SAGE, outline=ILL_INK, width=2)
    for cx in (0.16, 0.38, 0.60):
        d.rectangle([x + cx * w, by + 16, x + (cx + 0.08) * w, by + 44],
                    fill=ILL_SAGE, outline=ILL_INK, width=1)
    d.rectangle([x + 0.08 * w, by + 46, x + 0.76 * w, by + 52], fill=ILL_SAGE,
                outline=ILL_INK, width=1)
    d.rectangle([x + 0.04 * w, by + 54, x + 0.80 * w, by + 60], fill=ILL_SAGE,
                outline=ILL_INK, width=1)
    # kunci besar bersandar miring di tangga
    kx, ky = x + 0.72 * w, y + 0.30 * h
    d.line([(kx, ky), (kx + 26, ky + 30)], fill=ILL_GOLD, width=5)
    d.ellipse([kx - 9, ky - 9, kx + 9, ky + 9], outline=ILL_GOLD, width=4)
    d.line([(kx + 22, ky + 24), (kx + 30, ky + 20)], fill=ILL_GOLD, width=4)
    d.line([(kx + 26, ky + 30), (kx + 34, ky + 26)], fill=ILL_GOLD, width=4)
    # panah naik di kanan atas
    d.line([(x + 0.88 * w, y + 0.28 * h), (x + 0.88 * w, y + 0.10 * h)],
           fill=ILL_RUST, width=3)
    d.polygon([(x + 0.88 * w - 6, y + 0.16 * h), (x + 0.88 * w, y + 0.06 * h),
               (x + 0.88 * w + 6, y + 0.16 * h)], fill=ILL_RUST)

def ill_kim(d, x, y, w, h):
    """7 Kim — rudal di atas peluncur bergerak; simbol atom di layar."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_NAVY)
    for sx, sy in ((0.10, 0.12), (0.30, 0.08), (0.55, 0.10), (0.80, 0.14)):
        d.ellipse([x + sx * w - 1, y + sy * h - 1, x + sx * w + 1, y + sy * h + 1],
                  fill=ILL_CREAM)
    # tanah + peluncur bergerak (truk + rudal miring)
    gy = y + h - 34
    d.rectangle([x, gy, x + w - 1, gy + 3], fill=ILL_INK)
    d.rectangle([x + 0.08 * w, gy - 12, x + 0.52 * w, gy], fill=ILL_INK)
    for wx in (0.16, 0.30, 0.44):
        d.ellipse([x + wx * w - 5, gy - 2, x + wx * w + 5, gy + 6],
                  fill=ILL_INK, outline=ILL_CREAM, width=1)
    # rudal miring di atas peluncur: badan sebagai poligon (persegi panjang
    # yang diputar) + kerucut hidung + sirip — bukan garis tipis
    bx0, by0 = x + 0.14 * w, gy - 12   # pangkal di peluncur
    bx1, by1 = x + 0.44 * w, gy - 50   # ujung atas
    dx, dy = bx1 - bx0, by1 - by0
    ln = math.hypot(dx, dy)
    px, py = -dy / ln * 4, dx / ln * 4  # tegak lurus, setengah lebar badan
    d.polygon([(bx0 + px, by0 + py), (bx1 + px, by1 + py),
               (bx1 - px, by1 - py), (bx0 - px, by0 - py)],
              fill=ILL_CREAM, outline=ILL_INK, width=1)
    nx, ny = bx1 + dx / ln * 10, by1 + dy / ln * 10
    d.polygon([(bx1 + px, by1 + py), (nx, ny), (bx1 - px, by1 - py)],
              fill=ILL_FIRE)
    d.polygon([(bx0 + px, by0 + py), (bx0 + px - 6, by0 + py + 8),
               (bx0 - px, by0 - py)], fill=ILL_CREAM, outline=ILL_INK, width=1)
    # layar dengan simbol atom di kanan
    sx, sy = x + 0.68 * w, y + 0.30 * h
    d.rectangle([sx, sy, sx + 0.24 * w, sy + 0.34 * h], fill=ILL_BLUE,
                outline=ILL_CREAM, width=1)
    acx, acy = sx + 0.12 * w, sy + 0.17 * h
    for ang in (0, 60, 120):
        a = math.radians(ang)
        d.ellipse([acx - 12, acy - 5, acx + 12, acy + 5], outline=ILL_GOLD, width=2)
    d.ellipse([acx - 2, acy - 2, acx + 2, acy + 2], fill=ILL_GOLD)

def ill_gaza(d, x, y, w, h):
    """8 Gaza — gedung bertingkat miring/runtuh sebagian; debu di dasar."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    d.rectangle([x, y, x + w - 1, y + 0.22 * h], fill=ILL_BLUE)
    # gedung miring (poligon), tepi atas bergerigi (runtuh)
    gx, gy = x + 0.22 * w, y + 0.30 * h
    d.polygon([(gx, gy + 44), (gx + 8, gy), (gx + 26, gy + 6), (gx + 40, gy - 2),
               (gx + 56, gy + 8), (gx + 62, gy + 44)],
              fill=ILL_RUST, outline=ILL_INK, width=2)
    for wx, wy in ((0.28, 0.42), (0.40, 0.38), (0.52, 0.44), (0.34, 0.56), (0.48, 0.54)):
        d.rectangle([x + wx * w, y + wy * h, x + wx * w + 7, y + wy * h + 9],
                    fill=ILL_INK)
    # gedung kedua yang masih tegak di kanan
    d.rectangle([x + 0.68 * w, y + 0.42 * h, x + 0.90 * w, y + h - 32],
                fill=ILL_SAGE, outline=ILL_INK, width=2)
    for wy in (0.50, 0.62):
        d.rectangle([x + 0.72 * w, y + wy * h, x + 0.76 * w, y + wy * h + 8],
                    fill=ILL_CREAM)
    # debu di dasar + reruntuhan
    for px, py, r in ((0.30, 0.82, 10), (0.44, 0.86, 12), (0.60, 0.84, 9)):
        d.ellipse([x + px * w - r, y + py * h - r * 0.6, x + px * w + r, y + py * h + r * 0.6],
                  fill=ILL_SMOKE)
    d.polygon([(x + 0.14 * w, y + h - 28), (x + 0.22 * w, y + h - 40),
               (x + 0.30 * w, y + h - 28)], fill=ILL_INK)

def ill_cairo(d, x, y, w, h):
    """10 Kairo — truk tangki terguling di jalan layang; api di bawahnya."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    # jalan layang: slab + pilar
    ry = y + 0.52 * h
    d.rectangle([x, ry, x + w - 1, ry + 8], fill=ILL_NAVY)
    for px in (0.14, 0.50, 0.86):
        d.rectangle([x + px * w - 3, ry + 8, x + px * w + 3, y + h - 26], fill=ILL_NAVY)
    # truk tangki terguling: silinder MENEMPEL di jalan (bukan melayang) +
    # kabin miring di ujung + api besar di bawahnya + tumpahan di jalan
    tx, ty = x + 0.38 * w, ry - 8
    d.ellipse([tx - 26, ty - 10, tx + 26, ty + 10], fill=ILL_RUST, outline=ILL_INK, width=2)
    d.ellipse([tx - 26, ty - 10, tx + 26, ty - 2], fill=ILL_FIRE)
    d.line([(tx - 26, ty), (tx + 26, ty)], fill=ILL_INK, width=1)
    d.polygon([(tx + 24, ty - 8), (tx + 42, ty - 2), (tx + 42, ty + 8), (tx + 24, ty + 8)],
              fill=ILL_OCHRE, outline=ILL_INK, width=1)
    # api besar di bawah tangki
    d.polygon([(tx - 14, ry), (tx - 6, ry - 14), (tx, ry - 5), (tx + 6, ry - 15),
               (tx + 16, ry)], fill=ILL_FIRE)
    d.polygon([(tx - 5, ry), (tx, ry - 7), (tx + 5, ry)], fill=ILL_GOLD)
    # mobil berhenti di belakang
    for cx in (0.10, 0.80):
        d.rectangle([x + cx * w, ry - 10, x + (cx + 0.12) * w, ry - 2],
                    fill=ILL_INK)
    # debu kecil (bukan asap)
    d.ellipse([x + 0.62 * w, ry - 16, x + 0.70 * w, ry - 8], fill=ILL_SMOKE)

def ill_bangkok(d, x, y, w, h):
    """11 Bangkok — menara kilang meledak; bola api; puing beterbangan."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    d.rectangle([x, y + h - 30, x + w - 1, y + h - 26], fill=ILL_INK)
    # menara kilang
    tx = x + 0.36 * w
    d.rectangle([tx, y + 0.34 * h, tx + 0.18 * w, y + h - 30], fill=ILL_RUST,
                outline=ILL_INK, width=2)
    d.line([(tx, y + 0.50 * h), (tx + 0.18 * w, y + 0.34 * h)], fill=ILL_INK, width=1)
    d.line([(tx, y + 0.34 * h), (tx + 0.18 * w, y + 0.50 * h)], fill=ILL_INK, width=1)
    # bola api di puncak
    fx, fy = tx + 0.09 * w, y + 0.26 * h
    d.ellipse([fx - 18, fy - 15, fx + 18, fy + 15], fill=ILL_FIRE)
    d.ellipse([fx - 9, fy - 7, fx + 9, fy + 7], fill=ILL_GOLD)
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        px, py = fx + 26 * math.cos(a), fy + 20 * math.sin(a)
        d.polygon([(fx, fy), (px - 2, py - 2), (px + 2, py + 2)], fill=ILL_GOLD)
    # puing
    for px, py in ((0.62, 0.30), (0.70, 0.55), (0.16, 0.42)):
        d.rectangle([x + px * w - 2, y + py * h - 2, x + px * w + 2, y + py * h + 2],
                    fill=ILL_INK)
    # lampu peringatan
    d.ellipse([x + 0.84 * w - 3, y + 0.16 * h - 3, x + 0.84 * w + 3, y + 0.16 * h + 3],
              fill=ILL_OCHRE)

def ill_ibiza(d, x, y, w, h):
    """12 Ibiza — lambung tanker terbalik di ombak; tumpahan minyak mengkilap."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_SEA)
    # ombak: busur putih
    for wy in (0.30, 0.55, 0.78):
        d.arc([x + 0.05 * w, y + wy * h - 8, x + 0.45 * w, y + wy * h + 8],
              start=180, end=360, fill=WHITE, width=2)
        d.arc([x + 0.55 * w, y + wy * h - 8, x + 0.95 * w, y + wy * h + 8],
              start=180, end=360, fill=WHITE, width=2)
    # lambung terbalik: setengah elips gelap + garis lunas rust di tepi atas
    # + haluan terangkat di kiri + tiang miring yang mencuat dari air
    hx, hy = x + 0.42 * w, y + 0.52 * h
    d.pieslice([hx - 40, hy - 22, hx + 40, hy + 22], start=180, end=360,
               fill=ILL_INK)
    d.rectangle([hx - 40, hy - 2, hx + 40, hy + 2], fill=ILL_INK)
    d.line([(hx - 40, hy - 2), (hx + 40, hy - 2)], fill=ILL_RUST, width=2)
    d.polygon([(hx - 40, hy - 2), (hx - 52, hy - 12), (hx - 40, hy - 10)],
              fill=ILL_INK)
    d.line([(hx - 10, hy - 18), (hx - 26, hy - 34)], fill=ILL_INK, width=3)
    d.polygon([(hx - 26, hy - 34), (hx - 14, hy - 30), (hx - 24, hy - 26)],
              fill=ILL_RUST)
    # tumpahan minyak: elips gelap mengkilap dengan tepi ochre
    ox, oy = x + 0.68 * w, y + 0.74 * h
    d.ellipse([ox - 26, oy - 6, ox + 26, oy + 6], fill=ILL_INK, outline=ILL_OCHRE, width=1)
    d.ellipse([ox - 12, oy - 3, ox + 2, oy + 1], fill=ILL_BLUE)

def ill_ebola(d, x, y, w, h):
    """13 Ebola — mikroskop membidik virus berduri; grafik kasus menanjak."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    # grafik menanjak di belakang kanan
    gx, gy = x + 0.58 * w, y + 0.22 * h
    d.line([(gx, gy + 30), (gx + 0.34 * w, gy + 30)], fill=ILL_INK, width=1)
    d.line([(gx, gy + 30), (gx, gy)], fill=ILL_INK, width=1)
    pts = [(gx + 2, gy + 26), (gx + 12, gy + 22), (gx + 22, gy + 14), (gx + 32, gy + 4)]
    d.line(pts, fill=ILL_RUST, width=3)
    for px, py in pts:
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=ILL_RUST)
    # virus berduri besar di kiri
    vx, vy = x + 0.30 * w, y + 0.46 * h
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        d.line([(vx + 12 * math.cos(a), vy + 10 * math.sin(a)),
                (vx + 19 * math.cos(a), vy + 16 * math.sin(a))], fill=ILL_RUST, width=2)
    d.ellipse([vx - 13, vy - 11, vx + 13, vy + 11], fill=ILL_RUST, outline=ILL_INK, width=1)
    # mikroskop: tabung + lengan + lensa
    mx, my = x + 0.60 * w, y + 0.44 * h
    d.rectangle([mx, my - 16, mx + 8, my + 14], fill=ILL_SAGE, outline=ILL_INK, width=1)
    d.rectangle([mx - 16, my + 10, mx + 24, my + 16], fill=ILL_SAGE, outline=ILL_INK, width=1)
    d.ellipse([mx - 2, my + 16, mx + 10, my + 24], outline=ILL_INK, width=2)
    d.line([(mx + 4, my - 16), (mx + 4, my - 24)], fill=ILL_INK, width=2)

def ill_guinea(d, x, y, w, h):
    """15 Guinea-Bissau — kotak suara + kalender 2028 + panah ke kotak 'nanti'."""
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_CREAM)
    # kotak suara navy BESAR dengan celah + surat suara masuk separuh
    bx, by = x + 0.10 * w, y + 0.40 * h
    d.rectangle([bx, by, bx + 0.38 * w, by + 0.36 * h], fill=NAVY, outline=ILL_INK, width=2)
    d.rectangle([bx + 0.11 * w, by - 4, bx + 0.27 * w, by + 2], fill=ILL_INK)
    # surat suara masuk separuh
    d.polygon([(bx + 0.13 * w, by - 24), (bx + 0.25 * w, by - 24),
               (bx + 0.25 * w, by - 2), (bx + 0.13 * w, by - 2)],
              fill=WHITE, outline=ILL_INK, width=1)
    # kalender miring di atas kotak: grid 3x3 + SATU sel dilingkari merah
    cx, cy = x + 0.46 * w, y + 0.14 * h
    d.polygon([(cx, cy), (cx + 0.32 * w, cy - 8), (cx + 0.32 * w, cy + 0.32 * h),
               (cx, cy + 0.32 * h + 8)], fill=WHITE, outline=ILL_INK, width=2)
    for k in range(1, 3):
        d.line([(cx + k * 0.107 * w, cy + 2), (cx + k * 0.107 * w, cy + 0.32 * h + 6)],
               fill=ILL_INK, width=1)
    d.line([(cx, cy + 0.12 * h), (cx + 0.32 * w, cy + 0.12 * h - 8)], fill=ILL_INK, width=1)
    d.line([(cx, cy + 0.22 * h), (cx + 0.32 * w, cy + 0.22 * h - 8)], fill=ILL_INK, width=1)
    ccx, ccy = cx + 0.21 * w, cy + 0.17 * h
    d.ellipse([ccx - 8, ccy - 7, ccx + 8, ccy + 7], outline=ILL_RUST, width=2)
    # panah rust TEBAL melengkung ke kotak kosong 'nanti'
    d.arc([x + 0.54 * w, y + 0.44 * h, x + 0.94 * w, y + 0.82 * h],
          start=270, end=20, fill=ILL_RUST, width=4)
    d.polygon([(x + 0.90 * w, y + 0.52 * h), (x + 0.97 * w, y + 0.59 * h),
               (x + 0.86 * w, y + 0.61 * h)], fill=ILL_RUST)
    d.rectangle([x + 0.78 * w, y + 0.62 * h, x + 0.94 * w, y + 0.78 * h],
                outline=ILL_RUST, width=2)

ILLUSTRATIONS = {1: ill_kuwait, 2: ill_storm, 3: ill_kyiv, 4: ill_jazan,
                 5: ill_eu, 6: ill_ecb, 7: ill_kim, 8: ill_gaza, 10: ill_cairo,
                 11: ill_bangkok, 12: ill_ibiza, 13: ill_ebola, 15: ill_guinea}

# ---------------------------------------------------------------- peta
MAP_LON0, MAP_LON1 = -125.0, 155.0
MAP_LAT0, MAP_LAT1 = -50.0, 75.0
SEA = (198, 214, 228)
LAND = (208, 192, 158)
LAND_LINE = (150, 138, 110)

def load_land():
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "peta-ne110m.json"),
                 os.path.expanduser("~/workspace/custom-skills/alat/peta-ne110m.json")):
        if os.path.exists(cand):
            with open(cand, encoding="utf-8") as f:
                return json.load(f)["benua"]
    raise FileNotFoundError("peta-ne110m.json tidak ditemukan")

def clip_polygon(pts, x0, y0, x1, y1):
    """Potong poligon ke persegi panel (Sutherland-Hodgman)."""
    def clip_edge(pts, inside, intersect):
        if not pts:
            return []
        out = []
        prev, prev_in = pts[-1], inside(pts[-1])
        for cur in pts:
            cur_in = inside(cur)
            if cur_in:
                if not prev_in:
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif prev_in:
                out.append(intersect(prev, cur))
            prev, prev_in = cur, cur_in
        return out
    pts = clip_edge(pts, lambda p: p[0] >= x0,
                    lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / ((b[0] - a[0]) or 1e-9)))
    pts = clip_edge(pts, lambda p: p[0] <= x1,
                    lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / ((b[0] - a[0]) or 1e-9)))
    pts = clip_edge(pts, lambda p: p[1] >= y0,
                    lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / ((b[1] - a[1]) or 1e-9), y0))
    pts = clip_edge(pts, lambda p: p[1] <= y1,
                    lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / ((b[1] - a[1]) or 1e-9), y1))
    return pts

def project(lon, lat, x, y, w, h):
    px = x + (lon - MAP_LON0) / (MAP_LON1 - MAP_LON0) * w
    py = y + (MAP_LAT1 - lat) / (MAP_LAT1 - MAP_LAT0) * h
    return px, py

def place_pins(true_pts, min_dist, bounds, obstacles=()):
    """Tempatkan pin satu per satu; bila bertumpuk, geser sepanjang spiral
    sampai bebas (deterministik)."""
    x0, y0, x1, y1 = bounds
    placed = []
    for tp in true_pts:
        pos = None
        for radius in range(0, 61, 4):
            for ang in range(0, 360, 45):
                cx = tp[0] + radius * math.cos(math.radians(ang))
                cy = tp[1] + radius * math.sin(math.radians(ang))
                if not (x0 + 7 <= cx <= x1 - 7 and y0 + 7 <= cy <= y1 - 7):
                    continue
                if all(math.hypot(cx - px, cy - py) >= min_dist for px, py in placed):
                    if all(math.hypot(cx - ox, cy - oy) >= 10 for ox, oy in obstacles):
                        pos = (cx, cy)
                        break
            if pos:
                break
        if pos is None:
            pos = tp
        placed.append(pos)
    return placed

def draw_map(d, x, y, w, h, land):
    """Panel peta: judul + peta dunia + legenda 3 baris. Kembalikan y akhir."""
    NUMBERED = {1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 15}
    title_f = font(SANS_B, 12)
    d.text((x, y), "WHERE IT HAPPENED — 36 PLACES · 39 STORIES", font=title_f, fill=INK)
    my = y + 18
    mh = h - 18 - 39  # sisa untuk peta (legenda 3 baris x 13 px)
    d.rectangle([x, my, x + w - 1, my + mh - 1], fill=SEA, outline=LINE, width=1)
    for poly in land:
        pts = [project(lon, lat, x + 1, my + 1, w - 2, mh - 2)
               for lon, lat in poly["poligon"]]
        pts = clip_polygon(pts, x + 1, my + 1, x + w - 2, my + mh - 2)
        if len(pts) >= 3:
            d.polygon(pts, fill=LAND, outline=LAND_LINE)
    true_pts = [project(lon, lat, x + 1, my + 1, w - 2, mh - 2)
                for _, lon, lat, _ in PINS]
    for (num, _, _, reg), tp in zip(PINS, true_pts):
        if num in NUMBERED:
            continue
        d.ellipse([tp[0] - 3, tp[1] - 3, tp[0] + 3, tp[1] + 3],
                  fill=REGION[reg], outline=WHITE, width=1)
    num_idx = [i for i, (num, _, _, _) in enumerate(PINS) if num in NUMBERED]
    dot_pts = [true_pts[i] for i, (num, _, _, _) in enumerate(PINS)
               if num not in NUMBERED]
    disp = place_pins([true_pts[i] for i in num_idx], 13,
                      (x + 1, my + 1, x + w - 2, my + mh - 2), obstacles=dot_pts)
    pin_f = font(SANS_B, 9)
    for k, i in enumerate(num_idx):
        num, _, _, reg = PINS[i]
        tp, dp = true_pts[i], disp[k]
        if math.hypot(dp[0] - tp[0], dp[1] - tp[1]) > 3:
            d.line([tp, dp], fill=ILL_INK, width=1)
            d.ellipse([tp[0] - 2, tp[1] - 2, tp[0] + 2, tp[1] + 2], fill=ILL_INK)
        r = 6
        d.ellipse([dp[0] - r, dp[1] - r, dp[0] + r, dp[1] + r],
                  fill=REGION[reg], outline=WHITE, width=1)
        t = str(num)
        tw = d.textlength(t, font=pin_f)
        d.text((dp[0] - tw / 2, dp[1] - 5), t, font=pin_f, fill=WHITE)
    leg_f = font(SANS, 10)
    # Nama wilayah diwarnai wilayahnya: legenda sekaligus kunci warna untuk
    # angka berwarna di daftar.
    def leg_line(y0, segments):
        xx = x
        for text, color in segments:
            d.text((xx, y0), text, font=leg_f, fill=color)
            xx += d.textlength(text, font=leg_f)
    leg_line(my + mh + 4, [("NORTH AMERICA", REGION["NA"]), (" 6 · ", INK),
                           ("SOUTH AMERICA", REGION["SA"]), (" 2 · ", INK),
                           ("EUROPE", REGION["EU"]), (" 13", INK)])
    leg_line(my + mh + 17, [("MIDDLE EAST", REGION["ME"]), (" 5 · ", INK),
                            ("AFRICA", REGION["AF"]), (" 6 · ", INK),
                            ("ASIA", REGION["AS"]), (" 5 · ", INK),
                            ("OCEANIA", REGION["OC"]), (" 2", INK)])
    d.text((x, my + mh + 30), "Stories per region. Numbered pins mark the pictured stories.",
           font=leg_f, fill=MUTED)
    return y + h

# ---------------------------------------------------------------- layout
def status_pill(d, x, y, width, status, fsize=10):
    """Pil status netral di ujung kanan baris kicker; kembalikan lebar pil."""
    sf = font(SANS_B, fsize)
    pw = d.textlength(status, font=sf) + 14
    ph = 16
    d.rounded_rectangle([x + width - pw, y, x + width - 1, y + ph - 1], radius=8,
                        outline=INK, width=1, fill=WHITE)
    tw = d.textlength(status, font=sf)
    d.text((x + width - pw + (pw - tw) / 2, y + 3), status, font=sf, fill=INK)
    return pw

def draw_story_image(img, d, x, y, w, h, num, hook, hook_size):
    """Kotak gambar: ilustrasi (lapis sendiri, clip ke kotak) + pita hook."""
    layer = Image.new("RGB", (int(w), int(h)), PAPER)
    dl = ImageDraw.Draw(layer)
    ILLUSTRATIONS[num](dl, 0, 0, int(w), int(h))
    img.paste(layer, (int(x), int(y)))
    d.rectangle([x, y, x + w - 1, y + h - 1], outline=LINE, width=1)
    hh = hook_size + 10
    d.rectangle([x, y + h - hh, x + w - 1, y + h - 1], fill=CHARCOAL)
    hf = font(SANS_B, hook_size)
    ht = hook
    while d.textlength(ht, font=hf) > w - 20 and len(ht) > 3:
        ht = ht[:-1]
    if ht != hook:
        raise FitFail(f"hook terlalu panjang: {hook!r}")
    d.text((x + 10, y + h - hh + 5), ht, font=hf, fill=WHITE)

def draw_hero(img, d, x, y, w, story, g):
    num, kicker, status, title, dek, src, hook, reg = story
    img_h = g["hero_img"]
    draw_story_image(img, d, x, y, w, img_h, num, hook, 15)
    yy = y + img_h + 6
    pw = status_pill(d, x, yy, w, status, 10)
    kf = font(SANS_B, 12)
    klines = fit(d, f"kicker hero {num}", kicker, kf, w - pw - 8, 1)
    yy = draw_lines(d, x, yy + 1, klines, kf, lh=15)
    yy += 4
    tf = font(SERIF_B, g["hero_title"])
    tlines = fit(d, f"judul hero {num}", title, tf, w, 2)
    yy = draw_lines(d, x, yy, tlines, tf, lh=g["hero_title"] + 3)
    yy += 4
    df = font(SANS, 13)
    dlines = fit(d, f"dek hero {num}", dek, df, w, 2)
    yy = draw_lines(d, x, yy, dlines, df, lh=16)
    yy += 3
    sf = font(SANS, 10)
    d.text((x, yy), "Source: " + src, font=sf, fill=MUTED)
    return yy + 12

def draw_card(img, d, x, y, w, story, g):
    num, kicker, status, title, dek, src, hook, reg = story
    img_h = g["card_img"]
    draw_story_image(img, d, x, y, w, img_h, num, hook, 12)
    yy = y + img_h + 5
    pw = status_pill(d, x, yy, w, status, 9)
    kf = font(SANS_B, 10)
    klines = fit(d, f"kicker kartu {num}", kicker, kf, w - pw - 8, 1)
    yy = draw_lines(d, x, yy + 1, klines, kf, lh=13)
    yy += 3
    tf = font(SERIF_B, g["card_title"])
    tlines = fit(d, f"judul kartu {num}", title, tf, w, 2)
    yy = draw_lines(d, x, yy, tlines, tf, lh=g["card_title"] + 3)
    yy += 3
    df = font(SANS, 12)
    dlines = fit(d, f"dek kartu {num}", dek, df, w, 1)
    yy = draw_lines(d, x, yy, dlines, df, lh=15)
    yy += 2
    sf = font(SANS, 9)
    d.text((x, yy), "Source: " + src, font=sf, fill=MUTED)
    return yy + 11

def draw_top(d, y, g):
    """Nameplate, tanggal, hitungan, strip angka, pita UTC. Kembalikan y akhir."""
    nf = font(SANS_B, g["nameplate"])
    t = "T H E   W O R L D   I N   O N E   D A Y"
    tw = d.textlength(t, font=nf)
    d.text(((W - tw) / 2, y), t, font=nf, fill=INK)
    y += g["nameplate"] + 6
    d.rectangle([MARGIN, y, W - MARGIN - 1, y + 1], fill=NAVY)
    y += 5
    mf = font(SERIF_B, g["date_size"])
    tw = d.textlength(MASTHEAD_DATE, font=mf)
    fit(d, "masthead", MASTHEAD_DATE, mf, CW, 1)
    d.text(((W - tw) / 2, y), MASTHEAD_DATE, font=mf, fill=INK)
    y += g["date_size"] + 7
    cf = font(SANS_B, 12)
    tw = d.textlength(COUNT_LINE, font=cf)
    d.text(((W - tw) / 2, y), COUNT_LINE, font=cf, fill=INK)
    y += 17
    # strip angka: satu baris (angka + label sebaris per sel, kotak berbingkai)
    cw = (CW - 3 * 8) / 4
    sh = g["strip_h"]
    for i, (num, lab) in enumerate(STATS):
        cx = MARGIN + i * (cw + 8)
        d.rectangle([cx, y, cx + cw - 1, y + sh - 1], outline=LINE, width=1)
        nf2 = font(SERIF_B, 16)
        d.text((cx + 8, y + 3), num, font=nf2, fill=NAVY)
        lf = font(SANS_B, 9)
        lab_lines = fit(d, f"strip {num}", lab, lf, cw - 16 - d.textlength(num, font=nf2) - 6, 1)
        d.text((cx + 8 + d.textlength(num, font=nf2) + 6, y + 7), lab_lines[0],
               font=lf, fill=INK)
    y += sh + 5
    # pita UTC
    uh = g["utc_h"]
    d.rectangle([MARGIN, y, W - MARGIN - 1, y + uh - 1], fill=NAVY)
    uf = font(SANS, 11)
    ub = font(SANS_B, 11)
    xx = MARGIN + 10
    parts = [("THE DAY IN UTC", ub)]
    for tm, ev in UTC_ITEMS:
        parts.append((tm, ub))
        parts.append((ev, uf))
    total = 20 + sum(d.textlength(t, font=f) for t, f in parts) + 16 * (len(UTC_ITEMS) + 1)
    if total > CW:
        raise FitFail(f"pita UTC {total:.0f} > {CW}")
    for i, (t, f) in enumerate(parts):
        d.text((xx, y + (uh - 11) // 2 - 1), t, font=f, fill=WHITE)
        xx += d.textlength(t, font=f) + (16 if i % 2 == 0 else 18)
    return y + uh + 4

def draw_list(d, x, y, width, rows, pitch, header=True):
    if header:
        hf = font(SANS_B, 12)
        d.text((x, y), "MORE STORIES", font=hf, fill=INK)
    y += 17
    nf = font(SANS_B, 11)
    pf = font(SANS_B, 11)
    tf = font(SANS, 11)
    for num, place, title, src, reg in rows:
        d.text((x, y), str(num), font=nf, fill=REGION[reg])
        xx = x + 18
        seg_place = place + " — "
        seg_title = title + " · "
        w_place = d.textlength(seg_place, font=pf)
        w_title = d.textlength(seg_title, font=tf)
        w_src = d.textlength(src, font=tf)
        if w_place + w_title + w_src > width - 18:
            raise FitFail(f"daftar {num}: {w_place + w_title + w_src:.0f} > {width - 18}")
        d.text((xx, y), seg_place, font=pf, fill=INK)
        xx += w_place
        d.text((xx, y), seg_title, font=tf, fill=INK)
        xx += w_title
        d.text((xx, y), src, font=tf, fill=MUTED)
        y += pitch
    return y

def draw_datecheck(d, y):
    f = font(SANS, 11.5)
    lines = fit(d, "datecheck", DATECHECK, f, CW - 24, 3)
    h = len(lines) * 15 + 14
    d.rectangle([MARGIN, y, W - MARGIN - 1, y + h - 1], outline=NAVY, width=2)
    yy = y + 7
    for ln in lines:
        d.text((MARGIN + 12, yy), ln, font=f, fill=INK)
        yy += 15
    return y + h

def draw_footer(d, y):
    f = font(SANS, 10)
    lines = fit(d, "footer", FOOTER, f, CW, 2)
    return draw_lines(d, MARGIN, y, lines, f, fill=MUTED, lh=13, align="center", width=CW)

# geometri susunan A terpilih (angka dari wireframe-v2-A yang lolos anggaran)
GEOM_A = {"nameplate": 14, "date_size": 46, "strip_h": 24, "utc_h": 28,
          "hero_img": 94, "hero_title": 19, "card_img": 85, "card_title": 15,
          "gap_top_hero": 0, "gap_hero_cards": 4, "gap_card_row": 4,
          "gap_cards_bottom": 4, "gap_bottom_dc": 3, "gap_dc_footer": 2,
          "list_pitch": 11.8}

def render(land, out_path):
    """Render susunan A ke out_path. Kembalikan (path, y_akhir)."""
    g = GEOM_A
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = MARGIN
    y = draw_top(d, y, g)
    y += g["gap_top_hero"]
    # hero
    colw = (CW - 2 * 10) / 3
    y_hero_end = y
    for i, st in enumerate(HEROES):
        ye = draw_hero(img, d, MARGIN + i * (colw + 10), y, colw, st, g)
        y_hero_end = max(y_hero_end, ye)
    y = y_hero_end + g["gap_hero_cards"]
    # kartu
    colw5 = (CW - 4 * 10) / 5
    rows = [CARDS[i:i + 5] for i in range(0, len(CARDS), 5)]
    for ri, row in enumerate(rows):
        y_row_end = y
        for i, st in enumerate(row):
            ye = draw_card(img, d, MARGIN + i * (colw5 + 10), y, colw5, st, g)
            y_row_end = max(y_row_end, ye)
        y = y_row_end
        if ri < len(rows) - 1:
            y += g["gap_card_row"]
    y += g["gap_cards_bottom"]
    # bawah: daftar + peta
    half = (len(LIST_ROWS) + 1) // 2
    col1, col2 = LIST_ROWS[:half], LIST_ROWS[half:]
    y1 = draw_list(d, MARGIN, y, 315, col1, g["list_pitch"], header=True)
    y2 = draw_list(d, MARGIN + 325, y, 315, col2, g["list_pitch"], header=False)
    map_x = MARGIN + 640 + 12
    map_w = W - MARGIN - map_x
    y3 = draw_map(d, map_x, y, map_w, max(y1, y2) - y, land)
    y = max(y1, y2, y3)
    y += g["gap_bottom_dc"]
    y = draw_datecheck(d, y)
    y += g["gap_dc_footer"]
    y = draw_footer(d, y)
    if y > H - MARGIN:
        raise FitFail(f"halaman meluber: y akhir {y} > {H - MARGIN}")
    img.save(out_path, optimize=True)
    return out_path, y

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "entry-v2.png"
    land = load_land()
    path, yend = render(land, out)
    size = os.path.getsize(path)
    print(f"{path}: akhir-y={yend} ukuran={size} byte")
    if size > 1048576:
        raise SystemExit(f"GAGAL: ukuran {size} > 1 MiB")
    print("OK")

if __name__ == "__main__":
    main()
