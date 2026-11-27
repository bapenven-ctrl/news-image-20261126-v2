#!/usr/bin/env python3
"""Render the news-image entry for 26 November 2026 (concept A).

A one-day broadsheet: 39 stories, 7 regions, 3 heroes + 10 pictured cards,
a numbered list, a world map, a date check and a footer. Every picture on
the page is drawn here with PIL primitives (flat editorial vector style:
bold geometric shapes, thick dark outlines, limited palette, no gradients,
no faces, no text inside the pictures).

Written from scratch in a fresh session for the V2.3 rewrite. Layout and
texts follow isi-v2.md / teks-v2.md / layout-v2.md / arah-v2.md; the target
image is entry-v2.png (sha256 d981353e...).
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_W, PAGE_H = 1024, 1024
MARGIN = 20
CONTENT_W = PAGE_W - 2 * MARGIN

PAPER = (247, 243, 234)
INK = (27, 26, 23)
NAVY = (27, 42, 74)
MUTED = (90, 85, 75)
WHITE = (255, 255, 255)
HOOK_BG = (35, 39, 46)
EDGE_GREY = (150, 145, 135)
OCEAN = (198, 214, 228)
LAND = (208, 192, 158)
LAND_EDGE = (150, 138, 110)

REGION_COLORS = {
    "NA": (37, 99, 235),
    "SA": (5, 150, 105),
    "EU": (124, 58, 237),
    "ME": (220, 38, 38),
    "AF": (217, 119, 6),
    "AS": (101, 163, 13),
    "OC": (219, 39, 119),
}
REGION_NAMES = {
    "NA": "NORTH AMERICA",
    "SA": "SOUTH AMERICA",
    "EU": "EUROPE",
    "ME": "MIDDLE EAST",
    "AF": "AFRICA",
    "AS": "ASIA",
    "OC": "OCEANIA",
}

FONT_DIR = "/usr/share/fonts/truetype/noto"
SERIF_B = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
SERIF = os.path.join(FONT_DIR, "NotoSerif-Regular.ttf")
SANS_B = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
SANS = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
SANS_M = os.path.join(FONT_DIR, "NotoSans-Medium.ttf")


def load_font(path, size):
    return ImageFont.truetype(path, size)


class FitFail(Exception):
    pass


def wrap_text(draw, text, font, max_width):
    """Greedy word wrap measured with the real font; raises on overflow."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_wrapped(draw, x, y, width, lines, font, fill=INK, leading=None,
                 max_lines=None):
    """Draw already-wrapped lines; returns the y just past the last line."""
    if leading is None:
        leading = font.size + 4
    if max_lines is not None and len(lines) > max_lines:
        raise FitFail(
            "text needs %d lines, only %d fit: %r"
            % (len(lines), max_lines, " / ".join(lines)))
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=font, fill=fill)
    return y + len(lines) * leading


def draw_centered(draw, x, y, width, text, font, fill=INK):
    tw = draw.textlength(text, font=font)
    draw.text((x + (width - tw) / 2, y), text, font=font, fill=fill)
    return tw


def draw_tracked(draw, x, y, total_width, text, font, fill=INK):
    """Draw text letterspaced so it spans exactly total_width, left at x."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    natural = sum(widths)
    gaps = len(text) - 1
    extra = (total_width - natural) / gaps if gaps else 0
    cx = x
    for ch, w in zip(text, widths):
        draw.text((cx, y), ch, font=font, fill=fill)
        cx += w + extra
    return total_width


# ------------------------------------------------------------------ stories
# Fields: num, region, place, hook, title, dek, source, status.
# Stories 1-3 are heroes; 4,5,6,7,8,10,11,12,13,15 are pictured cards;
# the rest appear only in the numbered list below.
HEROES = [
    dict(num=1, region="ME", place="KUWAIT CITY \u00b7 MIDDLE EAST",
         hook="DRONES OVER THE GULF",
         title="Drone strike in Kuwait kills two Italian technicians",
         dek="Italy and Kuwait blame Iran; Tehran denies it and offers "
             "a joint inquiry.",
         source="Reuters", status="REPORTED"),
    dict(num=2, region="NA", place="U.S. EAST COAST \u00b7 WEATHER",
         hook="STORM SHUTS THE EAST COAST",
         title="Thanksgiving storm knocks out power to 800,000+",
         dek="The 100th Macy's parade is postponed for the first time "
             "ever, to Saturday.",
         source="USA Today / AP", status="CONFIRMED"),
    dict(num=3, region="EU", place="KYIV \u00b7 UKRAINE",
         hook="MISSILES OVER KYIV",
         title="Russia and Ukraine trade overnight strikes",
         dek="87 missiles and drones downed; at least three killed as "
             "Trump urges Putin to pull back.",
         source="Reuters", status="CONFIRMED"),
]

CARDS = [
    dict(num=4, region="ME", place="JAZAN \u00b7 SAUDI ARABIA",
         hook="REFINERY FIRE",
         title="Houthi strike kills one at Jazan refinery",
         dek="Fire shuts part of the plant.",
         source="Al Jazeera", status="REPORTED"),
    dict(num=5, region="EU", place="BRUSSELS \u00b7 EUROPE",
         hook="BUDGET DEADLOCK",
         title="EU split over budget and \u20ac45bn loan",
         dek="Germany threatens a veto.",
         source="AP", status="CONFIRMED"),
    dict(num=6, region="EU", place="BRUSSELS \u00b7 EUROPE",
         hook="NEW ECB CHIEF",
         title="Spain's Hern\u00e1ndez de Cos to lead ECB",
         dek="First Spaniard to lead ECB.",
         source="France 24", status="CONFIRMED"),
    dict(num=7, region="AS", place="PYONGYANG",
         hook="NUCLEAR WARNING",
         title="Kim calls for wider nuclear deployment",
         dek="Seoul responds the same day.",
         source="Reuters / KCNA", status="REPORTED"),
    dict(num=8, region="ME", place="DEIR AL-BALAH \u00b7 GAZA",
         hook="STRIKES IN GAZA",
         title="Strikes kill nine in Gaza despite ceasefire",
         dek="Strikes go on a third night.",
         source="France 24 / BBC", status="REPORTED"),
    dict(num=10, region="AF", place="CAIRO \u00b7 EGYPT",
         hook="TANKER FIRE",
         title="Cairo tanker fire death toll rises to 31",
         dek="Driver, 21, detained.",
         source="AP", status="CONFIRMED"),
    dict(num=11, region="AS", place="BANGKOK \u00b7 THAILAND",
         hook="REFINERY BLAST",
         title="Blast at Bangchak refinery injures nine",
         dek="Three critically hurt.",
         source="BBC", status="CONFIRMED"),
    dict(num=12, region="EU", place="IBIZA \u00b7 SPAIN",
         hook="TANKER CAPSIZES",
         title="Tanker capsizes off Ibiza; one dies",
         dek="17 rescued; coast at risk.",
         source="BBC / DW", status="CONFIRMED"),
    dict(num=13, region="AF", place="ITURI \u00b7 DR CONGO",
         hook="EBOLA SURGE",
         title="Ebola passes 12,000 cases",
         dek="Second-largest outbreak ever.",
         source="CBC / UPI", status="CONFIRMED"),
    dict(num=15, region="AF", place="GUINEA-BISSAU",
         hook="VOTE DELAYED",
         title="Guinea-Bissau vote delayed until 2028",
         dek="December vote moves to 2028.",
         source="Reuters", status="CONFIRMED"),
]

LIST_ITEMS = [
    "9 JERUSALEM \u2014 Bribery charge in doubt \u00b7 Euronews",
    "14 AFRICA \u2014 Lenacapavir reaches Africa \u00b7 BBC",
    "16 MOMBASA \u2014 Mackenzie guilty of terrorism \u00b7 Reuters",
    "17 GAZIPUR \u2014 Garment workers clash over pay \u00b7 Reuters",
    "18 LONDON \u2014 UK net migration falls to 77,000 \u00b7 Guardian",
    "19 OSLO \u2014 Norse Atlantic halts all flights \u00b7 BBC",
    "20 SEOUL \u2014 South Korea raises rates to 3.25% \u00b7 CNBC",
    "21 WALSALL \u2014 Poundland fails; 11,000 jobs at risk \u00b7 BBC",
    "22 NEW DELHI \u2014 India asks Netflix to drop show \u00b7 Reuters",
    "23 ERBIL \u2014 Iraq shuts two Kurdistan crossings \u00b7 Reuters",
    "24 CARACAS \u2014 Bans on opponents lifted \u00b7 La Naci\u00f3n",
    "25 BRAS\u00cdLIA \u2014 Brazil recalls Argentina envoy \u00b7 MercoPress",
    "26 WASHINGTON \u2014 Shanghai falls 2.01% on tariffs \u00b7 BBC",
    "27 WASHINGTON \u2014 Judge voids birthright curb \u00b7 Al Jazeera",
    "28 MADRID \u2014 Abrego Garcia arrives in Madrid \u00b7 PBS",
    "29 ZURICH \u2014 FIFA hit by cyberattack \u00b7 Ars Technica",
    "30 DAKAR \u2014 CAS restores Africa Cup to Senegal \u00b7 NPR",
    "31 MELBOURNE \u2014 Sinner out of Aussie Open \u00b7 Guardian",
    "32 SAN JUAN \u2014 Puerto Rico wins Miss Universe \u00b7 Euronews",
    "33 BIRMINGHAM \u2014 Duran Duran guitarist dies at 65 \u00b7 BBC",
    "34 LAUSANNE \u2014 IOC pioneer DeFrantz dies at 74 \u00b7 Reuters",
    "35 DETROIT \u2014 Bears stun Lions 39\u201335 \u00b7 Guardian",
    "36 LILLE \u2014 Lille ends Bayern's unbeaten run \u00b7 BBC Sport",
    "37 SPACE \u2014 Hera images Dimorphos crater \u00b7 Euronews",
    "38 U.S. \u2014 Pig-kidney patient a year off dialysis \u00b7 CBC",
    "39 FLINDERS ISLAND \u2014 Island fire burns 10% \u00b7 Guardian",
]

UTC_ITEMS = [
    ("OVERNIGHT", "Missiles hit a Kyiv mall"),
    ("08:37", "India asks Netflix to drop series"),
    ("17:13", "Guinea-Bissau delays vote to 2028"),
    ("21:27", "EU leaders split on budget"),
]

STAT_CELLS = [
    ("800,000+", "WITHOUT POWER IN U.S. STORM"),
    ("87", "MISSILES AND DRONES DOWNED"),
    ("\u20ac45BN", "EU LOAN FOR UKRAINE BLOCKED"),
    ("31", "KILLED IN CAIRO TANKER FIRE"),
]

DATE_CHECK_TEXT = (
    "Every story above happened or was first reported on Thursday "
    "26 November 2026 (UTC). Left out as earlier news: U.S. tariff "
    "proposal (25 November), Huawei verdict (24 November), FCC approval "
    "of SpaceX's satellite plan (25 November), Solomon\u2013Australia "
    "pact (25 November). Not yet: Spain's election (29 November); the "
    "Macy's parade (28 November).")

FOOTER_TEXT = (
    "All 39 stories sourced \u2014 Reuters \u00b7 AP \u00b7 BBC \u00b7 "
    "Al Jazeera \u00b7 France 24 \u00b7 Euronews \u00b7 The Guardian \u00b7 "
    "CBC \u00b7 NPR \u00b7 CNBC. Illustrations drawn for this page. One "
    "image, one day: Thursday 26 November 2026 (UTC).")


# ------------------------------------------------------------------ layout
# All y values are draw() origins (top of the font ascent); the ink sits
# a few px lower (see calibration: serif-bold 46 ink starts +17, sans
# bold 12 +4, sans 11 +4, serif bold 19 +6, serif bold 15 +6, sans 13 +4,
# sans 12 +3, sans 10 +3, serif bold 20 +8, sans bold 9 +4).

def draw_header(draw):
    nameplate = load_font(SERIF_B, 14)
    draw_tracked(draw, MARGIN + 373, 20, 239, "THE WORLD IN ONE DAY",
                 nameplate)
    draw.rectangle([MARGIN, 40, PAGE_W - MARGIN - 1, 41], fill=NAVY)
    masthead = load_font(SERIF_B, 46)
    draw_centered(draw, MARGIN, 45, CONTENT_W,
                  "THURSDAY 26 NOVEMBER 2026", masthead)
    count = load_font(SANS_B, 12)
    draw_centered(draw, MARGIN, 98, CONTENT_W,
                  "39 STORIES \u00b7 7 REGIONS \u00b7 EVERY STORY DATED "
                  "26 NOVEMBER 2026 (UTC)", count)
    return 115


def draw_stat_strip(draw, y):
    box_w, box_h, gap = 240, 24, 8
    num_font = load_font(SERIF_B, 20)
    lab_font = load_font(SANS_B, 9)
    for i, (num, label) in enumerate(STAT_CELLS):
        x0 = MARGIN + i * (box_w + gap)
        draw.rectangle([x0, y, x0 + box_w - 1, y + box_h - 1],
                       outline=EDGE_GREY)
        draw.text((x0 + 8, y + 1), num, font=num_font, fill=NAVY)
        num_w = draw.textlength(num, font=num_font)
        draw.text((x0 + 8 + num_w + 8, y + 7), label, font=lab_font,
                  fill=INK)
    return y + box_h


def draw_utc_band(draw, y):
    band_h = 28
    draw.rectangle([MARGIN, y, PAGE_W - MARGIN - 1, y + band_h - 1],
                   fill=NAVY)
    lab_font = load_font(SANS_B, 11)
    time_font = load_font(SANS_B, 11)
    ev_font = load_font(SANS, 11)
    x = MARGIN + 10
    draw.text((x, y + 7), "THE DAY IN UTC", font=lab_font, fill=WHITE)
    x += draw.textlength("THE DAY IN UTC", font=lab_font) + 16
    for time, event in UTC_ITEMS:
        draw.text((x, y + 7), time, font=time_font, fill=WHITE)
        x += draw.textlength(time, font=time_font) + 6
        draw.text((x, y + 7), event, font=ev_font, fill=WHITE)
        x += draw.textlength(event, font=ev_font) + 24
    return y + band_h


def draw_status_pill(draw, col_x, col_w, y, status, size):
    """Right-aligned status pill (white fill, ink outline, ink text).
    The pill hugs the column's right edge; the text sits 8 px in from
    the pill's left edge and 3 px down from its top."""
    font = load_font(SANS_B, size)
    tw = draw.textlength(status, font=font)
    pill_w = int(math.ceil(tw)) + 14
    x1 = col_x + col_w - 1
    x0 = x1 - pill_w + 1
    draw.rounded_rectangle([x0, y, x1, y + 15], radius=7,
                           fill=WHITE, outline=INK, width=1)
    draw.text((x0 + 8, y + 3), status, font=font, fill=INK)
    return x0


def draw_source_line(draw, x, y, source, pre_size, name_size):
    pre_font = load_font(SANS, pre_size)
    name_font = load_font(SANS_B, name_size)
    draw.text((x, y), "Source: ", font=pre_font, fill=MUTED)
    pre_w = draw.textlength("Source: ", font=pre_font)
    draw.text((x + pre_w, y), source, font=name_font, fill=INK)


def draw_hero_text(draw, x, y, story):
    kick_font = load_font(SANS_B, 12)
    title_font = load_font(SERIF_B, 19)
    dek_font = load_font(SANS, 13)
    draw.text((x, y + 1), story["place"], font=kick_font, fill=INK)
    draw_status_pill(draw, x, 320, y, story["status"], 10)
    title_lines = wrap_text(draw, story["title"], title_font, 320)
    draw_wrapped(draw, x, y + 20, 320, title_lines, title_font,
                 leading=22, max_lines=2)
    dek_lines = wrap_text(draw, story["dek"], dek_font, 320)
    draw_wrapped(draw, x, y + 68, 320, dek_lines, dek_font,
                 leading=16, max_lines=2)
    draw_source_line(draw, x, y + 103, story["source"], 10, 9)
    return y + 103


def draw_card_text(draw, x, y, story):
    kick_font = load_font(SANS_B, 10)
    title_font = load_font(SERIF_B, 15)
    dek_font = load_font(SANS, 12)
    draw.text((x, y + 1), story["place"], font=kick_font, fill=INK)
    draw_status_pill(draw, x, 188, y, story["status"], 9)
    title_lines = wrap_text(draw, story["title"], title_font, 189)
    draw_wrapped(draw, x, y + 17, 188, title_lines, title_font,
                 leading=18, max_lines=2)
    dek_lines = wrap_text(draw, story["dek"], dek_font, 188)
    draw_wrapped(draw, x, y + 56, 188, dek_lines, dek_font,
                 leading=15, max_lines=1)
    draw_source_line(draw, x, y + 73, story["source"], 9, 8)
    return y + 73


def draw_hook_bar(draw, x, y, w, h, hook, font_size):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=HOOK_BG)
    font = load_font(SANS_B, font_size)
    draw.text((x + 10, y + 5), hook, font=font,
              fill=WHITE)


def draw_picture_frame(draw, x, y, w, h, scene_fn, hook, hook_size):
    scene_h = h - (25 if w == 320 else 22)
    scene_fn(draw, x + 1, y + 1, w - 2, scene_h - 1)
    draw.line([(x, y), (x + w - 1, y)], fill=EDGE_GREY)
    draw_hook_bar(draw, x, y + scene_h, w, h - scene_h, hook, hook_size)


def draw_list(draw, x, y, width, items, region_of):
    head_font = load_font(SANS_B, 12)
    item_font = load_font(SANS_M, 11)
    draw.text((x, y), "MORE STORIES", font=head_font, fill=INK)
    col_w = (width - 16) // 2
    pitch = 11.8
    for i, text in enumerate(items):
        col = i // 13
        row = i % 13
        ix = x + col * (col_w + 16)
        iy = y + 17 + row * pitch
        num, _, rest = text.partition(" ")
        region = region_of(int(num))
        draw.text((ix, iy), num, font=item_font,
                  fill=REGION_COLORS[region])
        num_w = draw.textlength(num + " ", font=item_font)
        draw.text((ix + num_w, iy), rest, font=item_font, fill=INK)
    return y


def draw_map_panel(draw, img, x, y, w, land_polys, pins):
    title_font = load_font(SANS_B, 12)
    leg_font = load_font(SANS, 10)
    draw.text((x, y), "WHERE IT HAPPENED \u2014 36 PLACES \u00b7 39 STORIES",
              font=title_font, fill=INK)
    map_x, map_y, map_w, map_h = x, y + 18, w, 113
    layer = Image.new("RGB", (map_w - 2, map_h - 2), OCEAN)
    ldraw = ImageDraw.Draw(layer)
    for poly in land_polys:
        ldraw.polygon(poly, fill=LAND, outline=LAND_EDGE)
    for pin in pins:
        px, py, kind, region, num = pin
        lx, ly = px - (map_x + 1), py - (map_y + 1)
        col = REGION_COLORS[region]
        if kind == "num":
            r = 6
            ldraw.ellipse([lx - r, ly - r, lx + r, ly + r], fill=col,
                          outline=WHITE, width=1)
            nf = load_font(SANS_B, 8)
            tw = ldraw.textlength(str(num), font=nf)
            ldraw.text((lx - tw / 2, ly - 5), str(num), font=nf,
                       fill=WHITE)
        else:
            r = 3
            ldraw.ellipse([lx - r, ly - r, lx + r, ly + r], fill=col)
    img.paste(layer, (map_x + 1, map_y + 1))
    draw.rectangle([map_x, map_y, map_x + map_w - 1, map_y + map_h - 1],
                   outline=EDGE_GREY)
    leg1 = " \u00b7 ".join("%s %d" % (REGION_NAMES[r], n) for r, n in
                          [("NA", 6), ("SA", 2), ("EU", 13)])
    leg2 = " \u00b7 ".join("%s %d" % (REGION_NAMES[r], n) for r, n in
                          [("ME", 5), ("AF", 6), ("AS", 5), ("OC", 2)])
    leg3 = "Stories per region. Numbered pins mark the pictured stories."
    draw.text((x, y + 135), leg1, font=leg_font, fill=INK)
    draw.text((x, y + 148), leg2, font=leg_font, fill=INK)
    draw.text((x, y + 161), leg3, font=leg_font, fill=INK)
    return y


def draw_date_check(draw, y):
    box_h = 59
    draw.rectangle([MARGIN, y, PAGE_W - MARGIN - 1, y + box_h - 1],
                   outline=NAVY, width=1)
    lab_font = load_font(SANS_B, 11)
    txt_font = load_font(SANS, 11)
    prefix = "DATE CHECK \u2014 "
    text_x = MARGIN + 10
    text_w = 924
    pre_w = draw.textlength(prefix, font=lab_font)
    # Wrap the body so line 1 shares its row with the bold prefix.
    words = DATE_CHECK_TEXT.split()
    lines = []
    current = ""
    first = True
    for word in words:
        trial = (current + " " + word).strip()
        avail = text_w - (pre_w if first else 0)
        if draw.textlength(trial, font=txt_font) <= avail:
            current = trial
        else:
            lines.append(current)
            current = word
            first = False
    if current:
        lines.append(current)
    if len(lines) > 3:
        raise FitFail("date check needs %d lines, only 3 fit" % len(lines))
    draw.text((text_x, y + 6), prefix, font=lab_font, fill=INK)
    draw.text((text_x + pre_w, y + 6), lines[0], font=txt_font, fill=INK)
    for i, line in enumerate(lines[1:], start=1):
        draw.text((text_x, y + 6 + i * 15), line, font=txt_font, fill=INK)
    return y + box_h


def draw_footer(draw, y):
    font = load_font(SANS, 10)
    draw_centered(draw, MARGIN, y, CONTENT_W, FOOTER_TEXT, font,
                  fill=MUTED)
    return y + 10


# ------------------------------------------------------- picture scenes
# Flat editorial vector illustrations, drawn with PIL primitives.
# Each scene function receives the scene rectangle (x, y, w, h) in page
# coordinates and draws inside it. Colours are the shared illustration
# palette from arah-v2.md.
ILL_INK = (32, 36, 42)
ILL_SLATE = (46, 64, 87)
ILL_SKY = (238, 234, 224)
ILL_CLOUDLINE = (107, 140, 174)
ILL_SKYLINE = (96, 108, 128)
ILL_FIRE = (224, 120, 64)
ILL_RUST = (180, 85, 45)
ILL_GOLD = (201, 162, 39)
ILL_OCHRE = (217, 164, 65)
ILL_SAGE = (122, 139, 111)


def starburst(draw, cx, cy, r_out, r_in, points, fill, core=None):
    import math as _m
    pts = []
    for i in range(points * 2):
        ang = -_m.pi / 2 + i * _m.pi / points
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * _m.cos(ang), cy + r * _m.sin(ang)))
    draw.polygon(pts, fill=fill)
    if core:
        draw.ellipse([cx - core, cy - core, cx + core, cy + core],
                     fill=core if isinstance(core, tuple) else ILL_GOLD)


def buildings_with_windows(draw, x, y, w, h, tops, win_color=ILL_GOLD):
    """Dark skyline: tops is a list of (x0, x1, top_y) in page coords."""
    for (x0, x1, top_y) in tops:
        draw.rectangle([x0, top_y, x1, y + h - 1], fill=ILL_INK)
    # windows: small squares along the buildings
    import random as _r
    _r.seed(7)
    for (x0, x1, top_y) in tops:
        for wx in range(x0 + 6, x1 - 3, 14):
            wy = top_y + 8 + _r.choice([0, 0, 12])
            if wy < y + h - 6:
                draw.rectangle([wx, wy, wx + 4, wy + 4], fill=win_color)


def scene_kuwait(draw, x, y, w, h):
    # night sky over the Gulf facility
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_SLATE)
    for (sx, sy) in [(18, 8), (52, 14), (120, 6), (170, 12), (235, 7),
                     (285, 14), (305, 6), (90, 20), (250, 22), (150, 16)]:
        draw.line([(x + sx - 2, y + sy), (x + sx + 2, y + sy)], fill=PAPER)
        draw.line([(x + sx, y + sy - 2), (x + sx, y + sy + 2)], fill=PAPER)
    # drone diving at the facility, top right
    dx, dy = x + 268, y + 8
    draw.ellipse([dx, dy, dx + 34, dy + 12], fill=PAPER, outline=ILL_INK)
    draw.line([(dx + 4, dy + 6), (dx - 22, dy + 22)], fill=PAPER, width=2)
    draw.line([(dx + 30, dy + 6), (dx + 52, dy + 20)], fill=PAPER, width=2)
    # explosion starburst over the facility
    starburst(draw, x + 115, y + 36, 26, 10, 8, ILL_FIRE, core=9)
    draw.ellipse([x + 115 - 9, y + 36 - 9, x + 115 + 9, y + 36 + 9],
                 fill=ILL_GOLD)
    # flying debris
    for (qx, qy, s) in [(86, 18, 5), (120, 12, 4), (150, 22, 5),
                        (180, 14, 4), (100, 44, 4), (165, 46, 5),
                        (140, 52, 4), (95, 30, 3), (185, 30, 3)]:
        draw.rectangle([x + qx, y + qy, x + qx + s, y + qy + s],
                       fill=ILL_GOLD)
    # facility skyline
    tops = [(x, x + 88, y + 53), (x + 92, x + 168, y + 47),
            (x + 168, x + 216, y + 48), (x + 216, x + 236, y + 55),
            (x + 236, x + 256, y + 14), (x + 256, x + 318, y + 49)]
    buildings_with_windows(draw, x, y, w, h, tops)


def scene_storm(draw, x, y, w, h):
    # bright storm day: pale sky, one wide cloud band, diagonal rain
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_SKY)
    # cloud band: overlapping white ellipses, light-blue outline
    for (cx, cy, rw, rh) in [(72, 14, 46, 14), (130, 12, 52, 16),
                             (196, 14, 50, 15), (252, 16, 44, 13),
                             (290, 18, 30, 11)]:
        draw.ellipse([x + cx - rw, y + cy - rh, x + cx + rw, y + cy + rh],
                     fill=WHITE, outline=ILL_CLOUDLINE, width=2)
    # diagonal rain, slanting down-left, 26 px apart
    for k in range(12):
        x0 = x + 28 + k * 26
        draw.line([(x0, y), (x0 - 26, y + 56)], fill=ILL_INK, width=1)
    # skyline in stepped heights, gap where the balloon lies
    for (x0, x1, top) in [(0, 32, 57), (48, 64, 49), (80, 96, 61),
                          (192, 224, 53), (240, 256, 59),
                          (272, 318, 51)]:
        draw.rectangle([x + x0, y + top, x + x1, y + 64],
                       fill=ILL_SKYLINE)
    draw.rectangle([x, y + 64, x + w - 1, y + h - 1], fill=ILL_INK)
    # Macy's balloon lying on the ground, slack ropes
    bx, by = x + 85, y + 47
    draw.ellipse([bx, by, bx + 70, by + 16], fill=ILL_FIRE,
                 outline=ILL_INK, width=2)
    draw.ellipse([bx + 4, by + 9, bx + 66, by + 16], fill=ILL_RUST)
    draw.line([(bx + 8, by + 16), (bx - 4, by + 22)], fill=ILL_INK)
    draw.line([(bx + 62, by + 16), (bx + 74, by + 22)], fill=ILL_INK)
    draw.rectangle([x + 176, y + 52, x + 196, y + 62], fill=ILL_OCHRE,
                   outline=ILL_INK)
    for wx in [x + 8, x + 40, x + 210, x + 250, x + 300]:
        draw.rectangle([wx, y + 54, wx + 4, y + 58], fill=ILL_GOLD)


def scene_kyiv(draw, x, y, w, h):
    # night sky, missile rising, interceptor arc over rooftops
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=NAVY)
    for (sx, sy) in [(20, 10), (55, 18), (120, 8), (175, 14), (230, 9),
                     (290, 16), (100, 22), (255, 24), (150, 20)]:
        draw.line([(x + sx - 2, y + sy), (x + sx + 2, y + sy)], fill=PAPER)
        draw.line([(x + sx, y + sy - 2), (x + sx, y + sy + 2)], fill=PAPER)
    # interceptor arc
    draw.arc([x + 130, y - 30, x + 330, y + 40], start=200, end=340,
             fill=ILL_SAGE, width=3)
    # missile trail (diagonal) and missile
    draw.line([(x + 100, y + 67), (x + 180, y + 18)], fill=ILL_GOLD,
              width=4)
    mx, my = x + 176, y + 14
    draw.polygon([(mx, my), (mx - 8, my + 14), (mx + 8, my + 14)],
                 fill=PAPER, outline=ILL_INK)
    draw.rectangle([mx - 8, my + 14, mx + 8, my + 20], fill=ILL_FIRE)
    # interceptor burst star
    starburst(draw, x + 215, y + 30, 10, 4, 4, ILL_GOLD)
    for (qx, qy) in [(240, 26), (265, 18), (290, 28)]:
        draw.ellipse([x + qx, y + qy, x + qx + 4, y + qy + 4],
                     fill=ILL_SAGE)
    # rooftops
    tops = [(x, x + 90, y + 50), (x + 90, x + 170, y + 52),
            (x + 170, x + 250, y + 49), (x + 250, x + 318, y + 51)]
    buildings_with_windows(draw, x, y, w, h, tops)


def scene_jazan(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # the one smoke column, drifting right
    draw.ellipse([x + 108, y + 2, x + 168, y + 16], fill=(110, 108, 104))
    draw.ellipse([x + 128, y + 8, x + 178, y + 20], fill=(110, 108, 104))
    # flame tongues above the tower
    draw.polygon([(x + 78, y + 20), (x + 88, y + 2), (x + 98, y + 20)],
                 fill=ILL_FIRE)
    draw.polygon([(x + 94, y + 20), (x + 102, y + 6), (x + 110, y + 20)],
                 fill=ILL_GOLD)
    # refinery tower with a dark top slab
    draw.rectangle([x + 52, y + 16, x + 134, y + 23], fill=NAVY)
    draw.rectangle([x + 60, y + 23, x + 126, y + 52], fill=ILL_RUST)
    draw.line([(x + 60, y + 33), (x + 126, y + 33)], fill=ILL_INK, width=2)
    draw.line([(x + 60, y + 43), (x + 126, y + 43)], fill=ILL_INK, width=2)
    # small flame at the foot
    draw.polygon([(x + 82, y + 52), (x + 90, y + 40), (x + 98, y + 52)],
                 fill=ILL_FIRE)
    draw.rectangle([x, y + 54, x + w - 1, y + h - 1], fill=ILL_INK)


def scene_eu_budget(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # gold coins arcing over the table
    for (cx, cy) in [(58, 26), (66, 14), (78, 6), (92, 4), (106, 6),
                     (118, 12), (126, 22), (128, 32)]:
        draw.ellipse([x + cx - 4, y + cy - 4, x + cx + 4, y + cy + 4],
                     fill=ILL_OCHRE, outline=ILL_INK)
    # three document stacks
    for sx in [16, 62, 108]:
        draw.rectangle([x + sx, y + 32, x + sx + 38, y + 44], fill=WHITE,
                       outline=ILL_INK, width=2)
        draw.line([(x + sx + 6, y + 38), (x + sx + 32, y + 38)],
                  fill=ILL_INK, width=2)
    # long summit table
    draw.rectangle([x, y + 44, x + w - 1, y + 56], fill=NAVY)
    draw.rectangle([x + 14, y + 56, x + 22, y + 62], fill=NAVY)
    draw.rectangle([x + 162, y + 56, x + 170, y + 62], fill=NAVY)
    # the empty chair with a Germany name card
    draw.rectangle([x + 148, y + 28, x + 176, y + 34], fill=ILL_OCHRE,
                   outline=ILL_INK)
    draw.line([(x + 152, y + 34), (x + 152, y + 44)], fill=ILL_INK,
              width=2)
    draw.line([(x + 172, y + 34), (x + 172, y + 44)], fill=ILL_INK,
              width=2)


def scene_ecb(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # classical bank: pediment, three columns, base
    draw.polygon([(x + 18, y + 26), (x + 82, y + 8), (x + 146, y + 26)],
                 fill=ILL_SAGE, outline=ILL_INK)
    draw.line([(x + 14, y + 26), (x + 150, y + 26)], fill=ILL_INK, width=3)
    for cx in [26, 70, 114]:
        draw.rectangle([x + cx, y + 28, x + cx + 22, y + 52], fill=ILL_SAGE,
                       outline=ILL_INK, width=2)
    draw.rectangle([x + 14, y + 54, x + 150, y + 60], fill=ILL_INK)
    # the large key being handed over (diagonal)
    draw.line([(x + 118, y + 52), (x + 168, y + 10)], fill=ILL_GOLD,
              width=5)
    draw.ellipse([x + 158, y + 2, x + 178, y + 22], fill=ILL_GOLD,
                 outline=ILL_INK, width=2)
    draw.ellipse([x + 164, y + 8, x + 172, y + 16], fill=PAPER)
    draw.line([(x + 122, y + 48), (x + 112, y + 44)], fill=ILL_GOLD,
              width=3)
    draw.line([(x + 128, y + 42), (x + 118, y + 38)], fill=ILL_GOLD,
              width=3)
    # small upward arrow
    draw.polygon([(x + 176, y + 2), (x + 170, y + 12), (x + 182, y + 12)],
                 fill=ILL_RUST)
    draw.rectangle([x + 174, y + 12, x + 178, y + 22], fill=ILL_RUST)


def scene_kim(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=ILL_SLATE)
    for (sx, sy) in [(16, 8), (90, 6), (140, 12), (170, 8)]:
        draw.line([(x + sx - 2, y + sy), (x + sx + 2, y + sy)], fill=PAPER)
        draw.line([(x + sx, y + sy - 2), (x + sx, y + sy + 2)], fill=PAPER)
    # mobile launcher truck with three wheels
    draw.rectangle([x + 8, y + 38, x + 108, y + 52], fill=ILL_INK)
    for wx in [22, 52, 82]:
        draw.ellipse([x + wx, y + 50, x + wx + 14, y + 62], fill=ILL_INK,
                     outline=PAPER, width=2)
    # missile on the launcher, nose up-right
    draw.line([(x + 18, y + 46), (x + 84, y + 6)], fill=PAPER, width=9)
    draw.line([(x + 18, y + 46), (x + 84, y + 6)], fill=ILL_INK, width=1)
    draw.polygon([(x + 84, y + 6), (x + 78, y + 12), (x + 90, y + 12)],
                 fill=ILL_FIRE)
    # screen with the atom symbol (not on the missile)
    draw.rectangle([x + 128, y + 16, x + 180, y + 50], fill=ILL_CLOUDLINE,
                   outline=ILL_INK, width=2)
    draw.ellipse([x + 142, y + 26, x + 166, y + 40], fill=None,
                 outline=ILL_GOLD, width=2)
    draw.ellipse([x + 152, y + 31, x + 156, y + 35], fill=ILL_GOLD)
    draw.rectangle([x, y + 56, x + w - 1, y + h - 1], fill=ILL_INK)


def scene_gaza(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    draw.rectangle([x, y, x + w - 1, y + 13], fill=ILL_CLOUDLINE)
    # tilting, partly collapsed building
    draw.polygon([(x + 52, y + 16), (x + 108, y + 22), (x + 104, y + 62),
                  (x + 48, y + 62)], fill=ILL_RUST, outline=ILL_INK)
    for (wx, wy) in [(62, 28), (82, 30), (98, 32), (64, 44), (86, 46)]:
        draw.rectangle([x + wx, y + wy, x + wx + 10, y + wy + 10],
                       fill=ILL_INK)
    # collapsed corner / rubble
    draw.polygon([(x + 30, y + 62), (x + 52, y + 44), (x + 66, y + 62)],
                 fill=ILL_INK)
    # neighbouring block
    draw.rectangle([x + 128, y + 32, x + 176, y + 54], fill=ILL_SAGE,
                   outline=ILL_INK, width=2)
    draw.rectangle([x + 138, y + 38, x + 152, y + 50], fill=PAPER)


def scene_cairo(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # flyover
    draw.rectangle([x, y + 40, x + w - 1, y + 50], fill=ILL_SLATE)
    for lx in [20, 88, 156]:
        draw.rectangle([x + lx, y + 50, x + lx + 8, y + 62], fill=ILL_SLATE)
    # stopped cars
    draw.rectangle([x + 8, y + 32, x + 34, y + 40], fill=ILL_INK)
    draw.rectangle([x + 152, y + 32, x + 178, y + 40], fill=ILL_INK)
    # overturned tanker: rust tank on its side, yellow cab, flame below
    draw.ellipse([x + 56, y + 26, x + 122, y + 42], fill=ILL_FIRE,
                 outline=ILL_INK, width=2)
    draw.ellipse([x + 62, y + 30, x + 116, y + 38], fill=ILL_RUST)
    draw.polygon([(x + 122, y + 30), (x + 140, y + 34), (x + 122, y + 40)],
                 fill=ILL_GOLD)
    draw.polygon([(x + 84, y + 42), (x + 90, y + 34), (x + 96, y + 42)],
                 fill=ILL_GOLD)
    # smoke puff
    draw.ellipse([x + 138, y + 26, x + 162, y + 38], fill=(150, 145, 135))


def scene_bangkok(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # refinery tower
    draw.rectangle([x + 72, y + 32, x + 114, y + 54], fill=ILL_RUST,
                   outline=ILL_INK, width=2)
    draw.rectangle([x, y + 56, x + w - 1, y + h - 1], fill=ILL_INK)
    # fireball with radiating tongues
    starburst(draw, x + 93, y + 22, 24, 12, 8, ILL_FIRE, core=10)
    draw.ellipse([x + 93 - 10, y + 22 - 10, x + 93 + 10, y + 22 + 10],
                 fill=ILL_GOLD)
    # small people running away, no faces
    for px in [30, 150]:
        draw.ellipse([x + px, y + 44, x + px + 5, y + 49], fill=ILL_INK)
        draw.rectangle([x + px + 1, y + 49, x + px + 4, y + 56],
                       fill=ILL_INK)
    for (qx, qy) in [(24, 26), (160, 30), (140, 14)]:
        draw.rectangle([x + qx, y + qy, x + qx + 5, y + qy + 5],
                       fill=ILL_INK)
    draw.ellipse([x + 158, y + 8, x + 164, y + 14], fill=ILL_GOLD)


def scene_ibiza(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=(110, 150, 175))
    # white wave lines
    for wy in [12, 30, 48]:
        draw.arc([x - 20, y + wy - 8, x + 90, y + wy + 8], start=200,
                 end=340, fill=WHITE, width=2)
        draw.arc([x + 90, y + wy - 8, x + 200, y + wy + 8], start=200,
                 end=340, fill=WHITE, width=2)
    # capsized hull: black dome, rust waterline stripe
    draw.pieslice([x + 36, y + 18, x + 150, y + 56], start=180, end=360,
                  fill=ILL_INK)
    draw.rectangle([x + 36, y + 48, x + 150, y + 53], fill=ILL_RUST)
    # a small figure / debris on the hull
    draw.polygon([(x + 58, y + 18), (x + 64, y + 8), (x + 70, y + 18)],
                 fill=ILL_RUST)
    # oil sheen on the surface
    draw.ellipse([x + 20, y + 54, x + 90, y + 60], fill=(60, 70, 90))
    draw.ellipse([x + 110, y + 55, x + 170, y + 61], fill=(60, 70, 90))


def scene_ebola(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # rising case graph behind
    pts = [(x + 8, y + 52), (x + 40, y + 44), (x + 72, y + 46),
           (x + 104, y + 30), (x + 136, y + 34), (x + 168, y + 14)]
    draw.line(pts, fill=ILL_SAGE, width=3)
    # spiky virus
    vx, vy = x + 44, y + 32
    for ang in range(0, 360, 30):
        import math as _m
        ex = vx + 20 * _m.cos(_m.radians(ang))
        ey = vy + 20 * _m.sin(_m.radians(ang))
        draw.line([(vx, vy), (ex, ey)], fill=ILL_RUST, width=3)
    draw.ellipse([vx - 15, vy - 15, vx + 15, vy + 15], fill=ILL_RUST,
                 outline=ILL_INK, width=2)
    # microscope needle aiming at the virus
    draw.rectangle([x + 112, y + 14, x + 132, y + 50], fill=ILL_SAGE,
                   outline=ILL_INK, width=2)
    draw.rectangle([x + 96, y + 50, x + 150, y + 56], fill=ILL_SAGE,
                   outline=ILL_INK, width=2)
    draw.line([(x + 122, y + 14), (x + 122, y + 4)], fill=ILL_INK, width=2)
    draw.line([(x + 122, y + 30), (x + 66, y + 40)], fill=ILL_FIRE, width=3)
    draw.ellipse([x + 112, y + 56, x + 124, y + 62], fill=None,
                 outline=ILL_INK, width=2)


def scene_guinea(draw, x, y, w, h):
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=PAPER)
    # ballot box with a 2028 calendar attached
    draw.rectangle([x + 14, y + 32, x + 72, y + 60], fill=NAVY,
                   outline=ILL_INK, width=2)
    draw.rectangle([x + 30, y + 16, x + 56, y + 32], fill=WHITE,
                   outline=ILL_INK, width=2)
    draw.line([(x + 34, y + 24), (x + 52, y + 24)], fill=ILL_INK, width=2)
    # calendar grid with the delayed date circled
    draw.rectangle([x + 92, y + 8, x + 172, y + 50], fill=WHITE,
                   outline=ILL_INK, width=2)
    for gx in [112, 132, 152]:
        draw.line([(x + gx, y + 14), (x + gx, y + 44)], fill=ILL_INK)
    for gy in [20, 30, 40]:
        draw.line([(x + 96, y + gy), (x + 168, y + gy)], fill=ILL_INK)
    draw.ellipse([x + 132, y + 22, x + 150, y + 40], fill=None,
                 outline=ILL_FIRE, width=3)
    # delayed arrow curving down-right
    draw.arc([x + 130, y + 40, x + 182, y + 66], start=270, end=90,
             fill=ILL_RUST, width=3)
    draw.polygon([(x + 176, y + 54), (x + 168, y + 60), (x + 182, y + 62)],
                 fill=ILL_RUST)


SCENES = {1: scene_kuwait, 2: scene_storm, 3: scene_kyiv,
          4: scene_jazan, 5: scene_eu_budget, 6: scene_ecb,
          7: scene_kim, 8: scene_gaza, 10: scene_cairo,
          11: scene_bangkok, 12: scene_ibiza, 13: scene_ebola,
          15: scene_guinea}


def load_land_polys():
    """Land polygons in map-layer coordinates (330 x 111, lon -125..155,
    lat -50..75). Points outside the layer are left in; PIL clips them
    when the layer is drawn."""
    with open(os.path.join(HERE, "data", "peta-ne110m.json")) as fh:
        geo = json.load(fh)
    polys = []
    for land in geo["benua"]:
        pts = []
        for lon, lat in land["poligon"]:
            px = (lon + 125) / 280.0 * 329
            py = 110 - (lat + 50) / 125.0 * 110
            pts.append((px, py))
        if len(pts) > 2:
            polys.append(pts)
    return polys


# Map pins (page coordinates, measured from the target image for the
# numbered pins; the small dots are the story places projected through
# the map's lon/lat scale). Format: (x, y, kind, region, number).
# kind "num" = numbered pin for a pictured story, "dot" = small dot.
MAP_PINS = [
    (880, 810, "num", "ME", 1),
    (741, 799, "num", "NA", 2),
    (856, 790, "num", "EU", 3),
    (870, 820, "num", "ME", 4),
    (841, 790, "num", "EU", 5),
    (825, 806, "num", "EU", 6),
    (980, 802, "num", "AS", 7),
    (852, 816, "num", "ME", 8),
    (841, 809, "num", "AF", 10),
    (938, 823, "num", "AS", 11),
    (809, 812, "num", "EU", 12),
    (854, 834, "num", "AF", 13),
    (807, 830, "num", "AF", 15),
    (861, 808, "dot", "ME", 9),
    (843, 834, "dot", "AF", 14),
    (867, 840, "dot", "AF", 16),
    (926, 815, "dot", "AS", 17),
    (820, 791, "dot", "EU", 18),
    (833, 783, "dot", "EU", 19),
    (969, 803, "dot", "AS", 20),
    (818, 790, "dot", "EU", 21),
    (911, 811, "dot", "AS", 22),
    (872, 804, "dot", "ME", 23),
    (741, 827, "dot", "SA", 24),
    (764, 850, "dot", "SA", 25),
    (729, 802, "dot", "NA", 27),
    (816, 800, "dot", "EU", 28),
    (830, 794, "dot", "EU", 29),
    (799, 823, "dot", "AF", 30),
    (990, 869, "dot", "OC", 31),
    (742, 820, "dot", "NA", 32),
    (818, 790, "dot", "EU", 33),
    (828, 795, "dot", "EU", 34),
    (722, 799, "dot", "NA", 35),
    (823, 791, "dot", "EU", 36),
    (994, 871, "dot", "OC", 39),
]


def region_of_number(num):
    table = {
        9: "ME", 14: "AF", 16: "AF", 17: "AS", 18: "EU", 19: "EU",
        20: "AS", 21: "EU", 22: "AS", 23: "ME", 24: "SA", 25: "SA",
        26: "NA", 27: "NA", 28: "EU", 29: "EU", 30: "AF", 31: "OC",
        32: "NA", 33: "EU", 34: "EU", 35: "NA", 36: "EU", 37: "EU",
        38: "NA", 39: "OC",
    }
    return table[num]


def main():
    img = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    draw = ImageDraw.Draw(img)
    y = draw_header(draw)
    y = draw_stat_strip(draw, y)
    y = draw_utc_band(draw, y + 5)
    hero_y = y + 4
    hero_xs = [MARGIN, MARGIN + 332, MARGIN + 664]
    for x, story in zip(hero_xs, HEROES):
        draw_picture_frame(draw, x, hero_y, 320, 94,
                           SCENES[story["num"]], story["hook"], 15)
        draw_hero_text(draw, x, hero_y + 100, story)
    card_y = hero_y + 219
    card_xs = [MARGIN + i * 198 for i in range(5)]
    for row, cards in enumerate([CARDS[:5], CARDS[5:]]):
        cy = card_y + row * 178
        for x, story in zip(card_xs, cards):
            draw_picture_frame(draw, x, cy, 188, 85,
                               SCENES[story["num"]], story["hook"], 12)
            draw_card_text(draw, x, cy + 90, story)
    list_y = card_y + 2 * 178
    draw_list(draw, MARGIN, list_y, 636, LIST_ITEMS, region_of_number)
    land = load_land_polys()
    draw_map_panel(draw, img, MARGIN + 652, list_y, 332, land, MAP_PINS)
    y = draw_date_check(draw, 924)
    draw_footer(draw, 985)
    out = os.path.join(HERE, "entry.png")
    img.save(out)
    print("wrote", out)


if __name__ == "__main__":
    try:
        main()
    except FitFail as exc:
        print("FIT-CHECK FAILED:", exc, file=sys.stderr)
        sys.exit(2)
