#!/usr/bin/env python3
"""Render the news-image-20261129 round-4 candidate ("Crimson Meridian").

A colour-coded front page of Sunday 29 November 2026: 46 stories across
27 regions, every one first reported on 29 November 2026. Against the
round-3 "Broadsheet 40" (40 stories, 23 regions, mostly monochrome) this
revision does three things differently:

  * MORE NEWS — 46 stories (lead + 32 cards + 13 in brief), matching the
    top-ranked entry's count, with six stories round 3 missed entirely:
    the DWP cyberattack outage, the US strike on an Iranian mine-laying
    sea drone in Hormuz, Beijing's reunification warning after Taiwan's
    vote, New Zealand's 243-run lead over India in Christchurch, Obi's
    twin hurdles in Nigeria, and the P915m El Niño farm aid in the
    Philippines.
  * COLOUR-CODED SECTIONS — every card sits on a pastel tint keyed to its
    beat family (rose for elections, ember for war, sky for diplomacy,
    mint for sport, amber for business, teal for health, ...), with a
    saturated accent bar on its left edge. A broadsheet that reads at a
    glance instead of a wall of black on white.
  * LESS BLANK WHITE — a warm cream paper and tinted cards replace the
    near-white card stock, so the page carries tone instead of clipping.

The render is fully deterministic: same input, same bytes, no network,
no randomness.

Usage:
  python3 gen.py --out cand-r4.png
"""

import argparse
import os
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024

# --- palette ---------------------------------------------------------------
PAPER = (236, 229, 214)          # warm cream, darker than round 3's paper
NAVY = (22, 35, 63)              # masthead
NAVY_SUB = (185, 196, 216)
GOLD = (212, 160, 23)            # count badge
GOLD_DARK = (146, 104, 8)
INK = (26, 26, 26)
DECK = (64, 62, 58)
CARD_LINE = (198, 190, 172)
RED = (185, 28, 28)
FOOT = (118, 112, 100)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# Beat family -> (card tint, saturated accent). Tints sit near 0.2
# saturation so the page reads as coloured without going garish; the
# accent bar and kicker carry the full-strength hue.
TINTS = {
    "ELECTION": ((246, 190, 190), (185, 28, 28)),
    "DIPLOMACY": ((196, 218, 244), (29, 78, 216)),
    "WAR": ((246, 204, 178), (154, 52, 18)),
    "POLITICS": ((214, 192, 240), (109, 40, 217)),
    "DEFENCE": ((236, 224, 178), (120, 53, 15)),
    "CYBER": ((212, 190, 240), (124, 58, 237)),
    "SPORT": ((182, 230, 196), (21, 128, 61)),
    "SEA": ((186, 226, 234), (3, 105, 161)),
    "BUSINESS": ((248, 222, 172), (146, 64, 14)),
    "HEALTH": ((186, 232, 220), (15, 118, 110)),
    "CULTURE": ((246, 196, 222), (157, 23, 77)),
    "QUIET": ((206, 220, 236), (71, 85, 105)),
}

# Beat label -> tint family. Several beats share a family on purpose:
# the page should show a dozen hues, not forty.
BEAT_FAMILY = {
    "SNAP ELECTION": "ELECTION",
    "ELECTION": "ELECTION",
    "UNITY TALKS": "DIPLOMACY",
    "UNSC": "DIPLOMACY",
    "DIPLOMACY": "DIPLOMACY",
    "MISSILES": "WAR",
    "STRAIT OF HORMUZ": "WAR",
    "WAR": "WAR",
    "USA": "POLITICS",
    "POLITICS": "POLITICS",
    "AFTERMATH": "QUIET",
    "SCIENCE": "QUIET",
    "WEST BANK": "QUIET",
    "DEFENCE": "DEFENCE",
    "CYBER": "CYBER",
    "CHIPS": "CYBER",
    "TECH": "CYBER",
    "DAVIS CUP": "SPORT",
    "CHESS": "SPORT",
    "F1": "SPORT",
    "CRICKET": "SPORT",
    "FOOTBALL": "SPORT",
    "NFL": "SPORT",
    "NBA": "SPORT",
    "QUAKE": "SEA",
    "CLIMATE": "SEA",
    "BUSINESS": "BUSINESS",
    "SHIPPING": "BUSINESS",
    "HEALTH": "HEALTH",
    "CULTURE": "CULTURE",
    "UNREST": "WAR",
}


def tint_for(beat):
    """(background tint, accent) for a beat label; QUIET by default."""
    return TINTS[BEAT_FAMILY.get(beat, "QUIET")]


def load_font(path, size):
    return ImageFont.truetype(path, size)


def wrap_text(draw, text, fnt, max_w):
    """Greedy word wrap; returns the lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# --- stories ---------------------------------------------------------------
# Each story: region, beat, head (card headline), deck (card, 2 lines),
# deck_short (dense card, 1 line), brief (one-liner text), src (outlet).
# Order: [lead] + [32 cards] + [13 brief-only] = 46 stories.
# Every story was first reported on 29 November 2026.
STORIES = [
    dict(region="SPAIN", beat="SNAP ELECTION",
         head="Spain swings right as Sánchez concedes defeat",
         deck="PP 133 seats, Vox 52 — a 185-seat majority. Sánchez calls it a sad night after eight years; the far right enters national government for the first time since Franco.",
         deck_short="PP 133, Vox 52 — a 185-seat majority.",
         brief="Spain's right wins a majority; Sánchez concedes.",
         src="BBC, El País, The Guardian, 29 Nov 2026"),
    dict(region="UK", beat="CYBER",
         head="DWP still offline after cyberattack",
         deck="Benefits portals down a third day as the department confirms a deliberate attack; McFadden says payments will continue.",
         deck_short="Down a third day; payments continue.",
         brief="DWP benefit services still offline after cyberattack.",
         src="ITV News, Glasgow Times, 29 Nov 2026"),
    dict(region="STRAIT OF HORMUZ", beat="WAR",
         head="US destroys Iranian sea drone",
         deck="CENTCOM says a US aircraft hit an IRGC drone laying mines in the strait before any were laid.",
         deck_short="Hit before any mines were laid.",
         brief="US destroys Iranian sea drone laying mines in Hormuz.",
         src="CENTCOM, DVIDS, NY Post, 29 Nov 2026"),
    dict(region="CHINA", beat="DIPLOMACY",
         head="Beijing: reunification 'cannot be stopped'",
         deck="China warns after Taiwan's vote; the DPP doubled its local posts but lost Taipei.",
         deck_short="Warning follows Taiwan's local vote.",
         brief="Beijing says Taiwan reunification 'cannot be stopped'.",
         src="Reuters, 29 Nov 2026"),
    dict(region="TAIWAN", beat="ELECTION",
         head="KMT wins Taiwan local polls",
         deck="KMT takes 11 of 22 posts; DPP takes 10. Nuclear vote passes.",
         deck_short="KMT 11 of 22; DPP 10.",
         brief="KMT wins Taiwan local polls; nuclear vote passes.",
         src="BBC, The Guardian, 29 Nov 2026"),
    dict(region="ISRAEL", beat="UNITY TALKS",
         head="Eisenkot rejects Netanyahu's unity offer",
         deck="Talks end after a businesslike meeting; no deal planned.",
         deck_short="Talks end; no deal planned.",
         brief="Eisenkot rejects Netanyahu's unity offer.",
         src="AP, Washington Post, 29 Nov 2026"),
    dict(region="NEW ZEALAND", beat="ELECTION",
         head="Election ends in deadlock",
         deck="Ruling coalition falls one seat short; an outsider becomes kingmaker.",
         deck_short="Coalition one seat short.",
         brief="New Zealand election ends in deadlock.",
         src="BBC, 29 Nov 2026"),
    dict(region="SAUDI ARABIA", beat="MISSILES",
         head="Pakistan sends troops to Saudi Arabia",
         deck="First deployment under the August pact, after strikes on Jeddah port.",
         deck_short="First deployment under August pact.",
         brief="Pakistan sends troops to Saudi Arabia.",
         src="BBC, PBS, 29 Nov 2026"),
    dict(region="IRAN", beat="STRAIT OF HORMUZ",
         head="Tankers hit mines in Hormuz",
         deck="Two tankers strike mines as the US blockade of Iranian ports goes on.",
         deck_short="Two tankers strike mines amid blockade.",
         brief="Two tankers hit mines in the Strait of Hormuz.",
         src="Middle East Eye, CBS, 29 Nov 2026"),
    dict(region="RUSSIA", beat="WAR",
         head="Russia says 1,246 drones downed",
         deck="Moscow reports its biggest drone toll yet; strikes kill at least 10.",
         deck_short="Strikes kill at least 10.",
         brief="Russia reports 1,246 Ukrainian drones downed.",
         src="CBS, Euronews, The Hindu, 29 Nov 2026"),
    dict(region="VENEZUELA", beat="USA",
         head="Caracas capitulates to Washington",
         deck="Delcy Rodríguez, her brother and Cabello at the centre of the turn.",
         deck_short="Rodríguez and Cabello at centre.",
         brief="Caracas capitulates to Washington.",
         src="29 Nov 2026 reports"),
    dict(region="UKRAINE", beat="WAR",
         head="Ukraine's deep strikes grow bolder",
         deck="Kyiv's long-range attacks widen in scale and scope across Russia.",
         deck_short="Long-range attacks widen.",
         brief="Ukraine's deep strikes grow bolder.",
         src="29 Nov 2026 reports"),
    dict(region="SYRIA", beat="AFTERMATH",
         head="Free of prison, still trapped by terror",
         deck="A survivor of Syria's notorious jail cannot escape what it did to him.",
         deck_short="A jail survivor cannot escape it.",
         brief="Syria jail survivor still trapped by terror.",
         src="29 Nov 2026 reports"),
    dict(region="INDIA", beat="POLITICS",
         head="DMK backs delimitation bill",
         deck="Lok Sabha seats of 97 MPs change in the redrawing of constituencies.",
         deck_short="Seats of 97 MPs change.",
         brief="DMK backs delimitation bill in India.",
         src="The Hindu, 29 Nov 2026"),
    dict(region="USA", beat="CYBER",
         head="Air Force cloud breached",
         deck="Hackers got into the Cloud One platform; critical systems were not hit.",
         deck_short="Hackers enter Cloud One platform.",
         brief="US Air Force cloud breached by hackers.",
         src="29 Nov 2026 reports"),
    dict(region="TECH", beat="CHIPS",
         head="Nvidia pauses Asia shipments",
         deck="Chipmaker tells partners to halt deliveries to Southeast Asia.",
         deck_short="Halt to Southeast Asia deliveries.",
         brief="Nvidia pauses Asia chip shipments.",
         src="29 Nov 2026 reports"),
    dict(region="SPAIN", beat="DAVIS CUP",
         head="Spain power into Davis Cup final",
         deck="Alcaraz leads a 2–0 win over Britain in Bologna.",
         deck_short="Alcaraz leads 2–0 over Britain.",
         brief="Spain reach the Davis Cup final.",
         src="29 Nov 2026 reports"),
]
STORIES += [
    dict(region="WORLD", beat="CHESS",
         head="Gukesh, Sindarov draw again",
         deck="Fourth straight draw in the title match; scores level at 2–2.",
         deck_short="Fourth straight draw; 2–2.",
         brief="Gukesh and Sindarov draw a fourth straight game.",
         src="29 Nov 2026 reports"),
    dict(region="QATAR", beat="F1",
         head="Antonelli wins Qatar Grand Prix",
         deck="Champion takes his 10th win; debris dashes Russell's hopes.",
         deck_short="10th win of the season.",
         brief="Antonelli wins the Qatar Grand Prix.",
         src="Reuters, Formula1.com, 29 Nov 2026"),
    dict(region="TURKEY", beat="UNSC",
         head="Turkey flags BrahMos sale fears",
         deck="Ankara raises security concerns at the UN over India's missile sale to Cyprus.",
         deck_short="Ankara raises concerns at UN.",
         brief="Turkey flags BrahMos sale fears at the UN.",
         src="29 Nov 2026 reports"),
    dict(region="FRANCE", beat="UNREST",
         head="Far-right vigilantes inflame unrest",
         deck="Officials say vigilante groups have deepened France's street turmoil.",
         deck_short="Vigilante groups deepen turmoil.",
         brief="Far-right vigilantes inflame unrest in France.",
         src="29 Nov 2026 reports"),
    dict(region="INDIA", beat="SHIPPING",
         head="India set to gain from ship recycling",
         deck="A surge in scrapping amid maritime disruption favours Indian yards.",
         deck_short="Scrapping surge favours Indian yards.",
         brief="India set to gain from ship recycling.",
         src="29 Nov 2026 reports"),
    dict(region="INDIA", beat="CRICKET",
         head="Pant passes Stokes for sixes",
         deck="Rishabh Pant becomes the top six-hitter in World Test Championship history.",
         deck_short="Pant tops six-hitting charts.",
         brief="Pant passes Stokes for sixes in Tests.",
         src="29 Nov 2026 reports"),
    dict(region="USA", beat="QUAKE",
         head="5.0 quake rattles Los Angeles",
         deck="Tremors felt across the city from a quake off the California coast; more than 90 aftershocks follow.",
         deck_short="More than 90 aftershocks follow.",
         brief="5.0 quake rattles Los Angeles; 90+ aftershocks.",
         src="ABC7 Los Angeles, 29 Nov 2026"),
    dict(region="ENGLAND", beat="FOOTBALL",
         head="Arsenal 2–2 Man City in VAR row",
         deck="Timber rescues a point after a 'shocking' handball call denies City.",
         deck_short="Timber rescues a point.",
         brief="Arsenal 2–2 Man City after 'shocking' VAR call.",
         src="Sky Sports, AFP, 29 Nov 2026"),
    dict(region="ENGLAND", beat="FOOTBALL",
         head="Everton hold Liverpool 1–1",
         deck="Frimpong's own goal cancels out Szoboszlai's opener in the derby.",
         deck_short="Derby ends level at Goodison.",
         brief="Everton hold Liverpool 1–1 in the derby.",
         src="AFP, 29 Nov 2026"),
    dict(region="USA", beat="NFL",
         head="Raiders edge Browns 16–13",
         deck="Rookie Fernando Mendoza wins his first start on Sunday night.",
         deck_short="Mendoza wins his first start.",
         brief="Raiders edge Browns 16–13; Mendoza wins first start.",
         src="ESPN, TSN, 29 Nov 2026"),
    dict(region="USA", beat="NBA",
         head="Santos beats buzzer as Warriors rally",
         deck="Gui Santos wins it at the horn after a 16-point comeback over the Clippers, 105–103.",
         deck_short="Warriors rally from 16 down.",
         brief="Santos beats the buzzer; Warriors top Clippers.",
         src="Field Level Media, 29 Nov 2026"),
    dict(region="USA", beat="BUSINESS",
         head="Black Friday sales hit $13.1bn",
         deck="Online spending climbs to $13.1 billion, data shows.",
         deck_short="Online spending climbs to $13.1bn.",
         brief="Black Friday online spending hits $13.1bn.",
         src="29 Nov 2026 reports"),
    dict(region="WORLD", beat="HEALTH",
         head="Measles deaths at historic low",
         deck="Deaths worldwide fall to a historic low, the WHO says.",
         deck_short="Deaths fall to historic low.",
         brief="Measles deaths fall to a historic low (WHO).",
         src="WHO via 29 Nov 2026 reports"),
    dict(region="DR CONGO", beat="HEALTH",
         head="Ebola toll passes 6,000",
         deck="The toll passes 6,000 in DR Congo's worst outbreak.",
         deck_short="Toll passes 6,000 in DR Congo.",
         brief="Ebola deaths pass 6,000 in DR Congo.",
         src="Al Jazeera, 29 Nov 2026"),
    dict(region="USA", beat="CULTURE",
         head="Beach Boys founder Mike Love dies",
         deck="Divisive founding member of the Beach Boys dies aged 85.",
         deck_short="Founding member dies aged 85.",
         brief="Beach Boys founder Mike Love dies at 85.",
         src="29 Nov 2026 reports"),
    dict(region="PERU", beat="CLIMATE",
         head="El Niño floods hit Peru and Ecuador",
         deck="Rivers overflow across northern Peru and Ecuador; hundreds leave their homes.",
         deck_short="Rivers overflow; hundreds flee.",
         brief="El Niño floods swamp Peru and Ecuador.",
         src="29 Nov 2026 reports"),
    # --- brief-only: three demoted cards + the seven round-3 briefs + three new ---
    dict(region="USA", beat="CULTURE",
         head="'Hunger Games' tops box office again",
         deck="", deck_short="",
         brief="'Hunger Games' tops Thanksgiving box office.",
         src="29 Nov 2026 reports"),
    dict(region="UK", beat="POLITICS",
         head="Labour plans £1.6bn streaming levy",
         deck="", deck_short="",
         brief="Labour plans £1.6bn streaming levy for the BBC.",
         src="The Telegraph, 29 Nov 2026"),
    dict(region="INDIA", beat="DEFENCE",
         head="Denmark eyes defence ties with India",
         deck="", deck_short="",
         brief="Denmark eyes defence ties with India.",
         src="29 Nov 2026 reports"),
    dict(region="USA", beat="NBA",
         head="Wembanyama scores 40 as Spurs rout Celtics",
         deck="", deck_short="",
         brief="Wembanyama scores 40 as Spurs rout Celtics 126–105.",
         src="TSN, 29 Nov 2026"),
    dict(region="WEST BANK", beat="WEST BANK",
         head="Settlers attack Palestinians",
         deck="", deck_short="",
         brief="Settlers attack Palestinians; army seeks first death penalty.",
         src="SCMP, France 24, 29 Nov 2026"),
    dict(region="USA", beat="POLITICS",
         head="Congress faces funding deadline",
         deck="", deck_short="",
         brief="Congress returns facing a 11 December funding deadline.",
         src="29 Nov 2026 reports"),
    dict(region="AUSTRALIA", beat="ELECTION",
         head="Coalition projected to win Victoria",
         deck="", deck_short="",
         brief="ABC projects a Coalition victory in Victoria.",
         src="ABC, 29 Nov 2026"),
    dict(region="SPAIN", beat="FOOTBALL",
         head="Real Madrid lose at Alavés",
         deck="", deck_short="",
         brief="Real Madrid lose 2–1 at Alavés; Bellingham sent off.",
         src="29 Nov 2026 reports"),
    dict(region="USA", beat="TECH",
         head="Apple HomePod mini 2 leaks",
         deck="", deck_short="",
         brief="Retail leak reveals Apple's Product(RED) HomePod mini 2.",
         src="29 Nov 2026 reports"),
    dict(region="WORLD", beat="SCIENCE",
         head="Dinosaurs ate prey differently",
         deck="", deck_short="",
         brief="Dinosaurs may have eaten prey differently, study finds.",
         src="29 Nov 2026 reports"),
    dict(region="NEW ZEALAND", beat="CRICKET",
         head="NZ stretch lead to 243 over India",
         deck="", deck_short="",
         brief="NZ lead India by 243 at stumps, Day 3 in Christchurch.",
         src="ANI, Cricket World, 29 Nov 2026"),
    dict(region="NIGERIA", beat="POLITICS",
         head="Obi's 2027 bid hits twin hurdles",
         deck="", deck_short="",
         brief="Obi's 2027 bid hit by defections and a cash crunch.",
         src="Sunday PUNCH, 29 Nov 2026"),
    dict(region="PHILIPPINES", beat="CLIMATE",
         head="100,000 farmers get P915m El Niño aid",
         deck="", deck_short="",
         brief="100,000 farmers receive P915m El Niño cash aid.",
         src="GMA News, DSWD, 29 Nov 2026"),
]

assert len(STORIES) == 46, len(STORIES)
REGIONS = sorted({s["region"] for s in STORIES})
assert len(REGIONS) == 27, REGIONS


# --- drawing -----------------------------------------------------------------

def draw_masthead(d, nstories):
    d.rectangle([0, 0, W, 80], fill=NAVY)
    d.text((28, 14), "SUNDAY, 29 NOVEMBER 2026",
           font=load_font(SERIF_B, 40), fill=(255, 255, 255))
    bx0, by0, bx1, by1 = 888, 10, 996, 70
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=GOLD)
    d.text((bx0 + 54, by0 + 4), str(nstories), font=load_font(SANS_B, 30),
           fill=NAVY, anchor="ma")
    d.text((bx0 + 54, by0 + 36), "STORIES", font=load_font(SANS_B, 13),
           fill=NAVY, anchor="ma")
    d.text((512, 62),
           f"{nstories} STORIES — THE WORLD IN ONE IMAGE, EVERY ONE FIRST REPORTED TODAY",
           font=load_font(SANS_B, 13), fill=NAVY_SUB, anchor="ma")


def draw_lead(d, s, x, y, w, h):
    tint, accent = tint_for(s["beat"])
    d.rectangle([x, y, x + w, y + h], fill=tint, outline=CARD_LINE, width=1)
    d.rectangle([x, y, x + 5, y + h], fill=accent)
    d.text((x + 18, y + 10), f"{s['region']} · {s['beat']} — RESULT",
           font=load_font(SANS_B, 12), fill=accent)
    head_lines = wrap_text(d, s["head"], load_font(SANS_B, 29), w - 36)
    yy = y + 30
    for ln in head_lines[:2]:
        d.text((x + 18, yy), ln, font=load_font(SANS_B, 29), fill=INK)
        yy += 34
    deck_lines = wrap_text(d, s["deck"], load_font(SANS, 13), w - 36)
    for ln in deck_lines[:2]:
        d.text((x + 18, yy + 2), ln, font=load_font(SANS, 13), fill=DECK)
        yy += 17


def draw_card(d, s, x, y, w, h):
    tint, accent = tint_for(s["beat"])
    d.rectangle([x, y, x + w, y + h], fill=tint, outline=CARD_LINE, width=1)
    d.rectangle([x, y, x + 4, y + h], fill=accent)
    d.text((x + 12, y + 7), f"{s['region']} · {s['beat']}",
           font=load_font(SANS_B, 10), fill=accent)
    hf = load_font(SANS_B, 14)
    head_lines = wrap_text(d, s["head"], hf, w - 24)
    if len(head_lines) > 2:
        print(f"WARN card head too long: {s['region']} {s['head']}", file=sys.stderr)
    yy = y + 23
    for ln in head_lines[:2]:
        d.text((x + 12, yy), ln, font=hf, fill=INK)
        yy += 16
    df = load_font(SANS, 10)
    deck_lines = wrap_text(d, s["deck_short"], df, w - 24)
    if len(deck_lines) > 1:
        print(f"WARN card deck truncated: {s['region']} {s['deck_short']}", file=sys.stderr)
    for ln in deck_lines[:1]:
        d.text((x + 12, yy + 1), ln, font=df, fill=DECK)


def draw_brief_header(d, x, y, w):
    d.text((x, y), "THE DAY IN BRIEF", font=load_font(SANS_B, 14), fill=RED)
    d.line([(x + 150, y + 9), (x + w, y + 9)], fill=CARD_LINE, width=1)


def draw_brief_item(d, s, x, y, w, size=12):
    """One line: bold coloured 'REGION — ' + regular text. True if it fits."""
    _, accent = tint_for(s["beat"])
    prefix = f"{s['region']} — "
    pf = load_font(SANS_B, size)
    tf = load_font(SANS, size)
    pw = d.textlength(prefix, font=pf)
    d.text((x, y), prefix, font=pf, fill=accent)
    d.text((x + pw, y), s["brief"], font=tf, fill=INK)
    return pw + d.textlength(s["brief"], font=tf) <= w


def draw_footer(d, y):
    txt = ("Sources: BBC · Reuters · AP · Guardian · Hindu · El País · ESPN · ITV · CENTCOM · PUNCH · GMA · ANI — "
           f"All stories first reported Sunday 29 November 2026 · {len(STORIES)} stories · {len(REGIONS)} regions")
    d.text((512, y), txt, font=load_font(SANS, 11), fill=FOOT, anchor="ma")


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d, len(STORIES))
    draw_lead(d, STORIES[0], 28, 92, 968, 104)
    # 32 cards: 4 columns x 8 rows, 72 px tall
    cards = STORIES[1:33]
    briefs = STORIES[33:46]
    cols, rows, cw, ch = 4, 8, 234, 72
    x0, y0 = 28, 208
    for i, s in enumerate(cards):
        cx = x0 + (i % cols) * (cw + 10)
        cy = y0 + (i // cols) * (ch + 8)
        draw_card(d, s, cx, cy, cw, ch)
    by = y0 + rows * ch + (rows - 1) * 8 + 12
    draw_brief_header(d, 28, by, 968)
    # 13 brief items in 2 columns, 7 rows
    col_w = (968 - 24) // 2
    for i, s in enumerate(briefs):
        bx = 28 + (i % 2) * (col_w + 24)
        byy = by + 26 + (i // 2) * 18
        ok = draw_brief_item(d, s, bx, byy, col_w, size=12)
        if not ok:
            print(f"WARN brief too long: {s['region']} {s['brief']}", file=sys.stderr)
    draw_footer(d, 1012)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    img = render()
    img.save(args.out, "PNG", optimize=True)
    print(f"{args.out}: {img.size} {os.path.getsize(args.out)} bytes, "
          f"{len(STORIES)} stories, {len(REGIONS)} regions")


if __name__ == "__main__":
    main()
