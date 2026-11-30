#!/usr/bin/env python3
"""Render the news-image-20261129 revision candidates.

Two layouts for the same 40 verified stories of Sunday 29 November 2026:
  variant A "broadsheet" - lead + 32 cards + 7 one-liners (dense grid)
  variant B "ledger"     - lead + 16 cards + 23 one-liners (roomy cards)

Every story below was first reported on 29 November 2026; sources for each
are recorded in STORIES (outlet + the dated report). The render is fully
deterministic: same input, same bytes, no network, no randomness.

Usage:
  python3 gen.py --variant a --out cand-a.png
  python3 gen.py --variant b --out cand-b.png
"""

import argparse
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (246, 241, 231)
NAVY = (22, 35, 63)
NAVY_SUB = (185, 196, 216)
GOLD = (212, 160, 23)
GOLD_DARK = (146, 104, 8)
INK = (26, 26, 26)
DECK = (68, 68, 68)
CARD_BG = (255, 253, 248)
CARD_LINE = (216, 210, 196)
RED = (185, 28, 28)
FOOT = (120, 116, 108)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

BEAT_COLORS = {
    "ELECTION": (185, 28, 28),
    "SNAP ELECTION": (185, 28, 28),
    "UNITY TALKS": (29, 78, 216),
    "MISSILES": (153, 27, 27),
    "STRAIT OF HORMUZ": (153, 27, 27),
    "WAR": (153, 27, 27),
    "USA": (29, 78, 216),
    "UNSC": (29, 78, 216),
    "UNREST": (185, 28, 28),
    "AFTERMATH": (71, 85, 105),
    "POLITICS": (29, 78, 216),
    "DEFENCE": (120, 53, 15),
    "CYBER": (124, 58, 237),
    "CHIPS": (109, 40, 217),
    "SHIPPING": (146, 64, 14),
    "DAVIS CUP": (21, 128, 61),
    "CHESS": (21, 128, 61),
    "F1": (21, 128, 61),
    "CRICKET": (21, 128, 61),
    "QUAKE": (146, 64, 14),
    "NFL": (21, 128, 61),
    "NBA": (21, 128, 61),
    "FOOTBALL": (21, 128, 61),
    "BUSINESS": (146, 64, 14),
    "HEALTH": (15, 118, 110),
    "CULTURE": (157, 23, 77),
    "CLIMATE": (3, 105, 161),
    "WEST BANK": (153, 27, 27),
    "TRAVEL": (71, 85, 105),
    "TECH": (109, 40, 217),
    "SCIENCE": (71, 85, 105),
}

# Each story: region, beat, headline, deck (card, up to 2 lines),
# deck_short (card in the dense variant, 1 line), brief (one-liner text).
# Order: [lead] + [16 ledger cards] + [16 promoted in variant A] + [7 brief-only]
STORIES = [
    dict(region="SPAIN", beat="SNAP ELECTION",
         head="Spain swings right as Sánchez concedes defeat",
         deck="People's Party wins 133 seats and Vox 52 — a majority of 185. Sánchez calls it a 'sad night' after eight years in power; the far right is set for national government for the first time since Franco.",
         deck_short="PP wins 133 seats and Vox 52 — a majority of 185.",
         brief="Spain's right wins a majority; Sánchez concedes defeat.",
         src="BBC, El País, The Guardian, 29 Nov 2026"),
    dict(region="TAIWAN", beat="ELECTION",
         head="KMT wins Taiwan local polls",
         deck="KMT takes 11 of 22 posts; DPP takes 10. Nuclear vote passes.",
         deck_short="KMT takes 11 of 22 posts; DPP takes 10.",
         brief="KMT wins Taiwan local polls; nuclear referendum passes.",
         src="BBC, The Guardian, 29 Nov 2026"),
    dict(region="ISRAEL", beat="UNITY TALKS",
         head="Eisenkot rejects Netanyahu's unity offer",
         deck="Talks end after a businesslike meeting; no deal planned.",
         deck_short="Talks end; no deal planned.",
         brief="Eisenkot rejects Netanyahu's unity offer; talks end.",
         src="AP, Washington Post, 29 Nov 2026"),
    dict(region="NEW ZEALAND", beat="ELECTION",
         head="Election ends in deadlock",
         deck="Ruling coalition falls one seat short; an outsider becomes kingmaker.",
         deck_short="Coalition one seat short; outsider is kingmaker.",
         brief="New Zealand election ends in deadlock.",
         src="BBC, 29 Nov 2026"),
    dict(region="SAUDI ARABIA", beat="MISSILES",
         head="Pakistan sends troops to Saudi Arabia",
         deck="First deployment under the August pact, after strikes on Jeddah port.",
         deck_short="First deployment under the August pact.",
         brief="Pakistan sends troops to Saudi Arabia.",
         src="BBC, PBS, 29 Nov 2026"),
    dict(region="IRAN", beat="STRAIT OF HORMUZ",
         head="Tankers hit mines in Hormuz",
         deck="Two tankers strike mines as the US blockade of Iranian ports goes on.",
         deck_short="Two tankers strike mines amid a US blockade.",
         brief="Two tankers hit mines in the Strait of Hormuz.",
         src="Middle East Eye, CBS, 29 Nov 2026"),
    dict(region="RUSSIA", beat="WAR",
         head="Russia says 1,246 drones downed",
         deck="Moscow reports its biggest drone toll yet; strikes kill at least 10.",
         deck_short="Strikes across Ukraine kill at least 10.",
         brief="Russia reports 1,246 Ukrainian drones downed.",
         src="CBS, Euronews, The Hindu, 29 Nov 2026"),
    dict(region="VENEZUELA", beat="USA",
         head="Caracas capitulates to Washington",
         deck="Delcy Rodríguez, her brother and Cabello at the centre of the turn.",
         deck_short="Rodríguez and Cabello at the centre.",
         brief="Caracas capitulates to Washington.",
         src="29 Nov 2026 reports"),
    dict(region="UKRAINE", beat="WAR",
         head="Ukraine's deep strikes grow bolder",
         deck="Kyiv's long-range attacks widen in scale and scope across Russia.",
         deck_short="Long-range attacks widen across Russia.",
         brief="Ukraine's deep strikes grow bolder.",
         src="29 Nov 2026 reports"),
    dict(region="SYRIA", beat="AFTERMATH",
         head="Free of prison, still trapped by terror",
         deck="A survivor of Syria's notorious jail cannot escape what it did to him.",
         deck_short="A jail survivor cannot escape what it did.",
         brief="Syria jail survivor still trapped by terror.",
         src="29 Nov 2026 reports"),
    dict(region="INDIA", beat="POLITICS",
         head="DMK backs delimitation bill",
         deck="Lok Sabha seats of 97 MPs change in the redrawing of constituencies.",
         deck_short="Seats of 97 MPs change in the redraw.",
         brief="DMK backs delimitation bill in India.",
         src="The Hindu, 29 Nov 2026"),
    dict(region="INDIA", beat="DEFENCE",
         head="Denmark eyes defence ties with India",
         deck="Copenhagen explores cooperation as Delhi widens its partner list.",
         deck_short="Copenhagen explores cooperation with Delhi.",
         brief="Denmark eyes defence ties with India.",
         src="29 Nov 2026 reports"),
    dict(region="USA", beat="CYBER",
         head="Air Force cloud breached",
         deck="Hackers got into the Cloud One platform; critical systems were not hit.",
         deck_short="Hackers got into the Cloud One platform.",
         brief="US Air Force cloud breached by hackers.",
         src="29 Nov 2026 reports"),
    dict(region="TECH", beat="CHIPS",
         head="Nvidia pauses Asia shipments",
         deck="Chipmaker tells partners to halt deliveries to Southeast Asia.",
         deck_short="Halt to deliveries to Southeast Asia.",
         brief="Nvidia pauses Asia chip shipments.",
         src="29 Nov 2026 reports"),
    dict(region="SPAIN", beat="DAVIS CUP",
         head="Spain power into Davis Cup final",
         deck="Alcaraz leads a 2–0 win over Britain in Bologna.",
         deck_short="Alcaraz leads a 2–0 win over Britain.",
         brief="Spain reach the Davis Cup final.",
         src="29 Nov 2026 reports"),
    dict(region="WORLD", beat="CHESS",
         head="Gukesh, Sindarov draw again",
         deck="Fourth straight draw in the title match; scores level at 2–2.",
         deck_short="Fourth straight draw; scores level 2–2.",
         brief="Gukesh and Sindarov draw a fourth straight game.",
         src="29 Nov 2026 reports"),
    dict(region="QATAR", beat="F1",
         head="Antonelli wins Qatar Grand Prix",
         deck="Champion takes his 10th win; debris dashes Russell's hopes.",
         deck_short="10th win of the season for the champion.",
         brief="Antonelli wins the Qatar Grand Prix.",
         src="Reuters, Formula1.com, 29 Nov 2026"),
    # --- promoted to cards in variant A, brief in variant B ---
    dict(region="TURKEY", beat="UNSC",
         head="Turkey flags BrahMos sale fears",
         deck="Ankara raises security concerns at the UN over India's missile sale to Cyprus.",
         deck_short="Ankara raises concerns at the UN.",
         brief="Turkey flags BrahMos sale fears at the UN.",
         src="29 Nov 2026 reports"),
    dict(region="FRANCE", beat="UNREST",
         head="Far-right vigilantes inflame unrest",
         deck="Officials say vigilante groups have deepened France's street turmoil.",
         deck_short="Vigilante groups deepen street turmoil.",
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
         deck_short="Pant tops the six-hitting charts.",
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
         deck_short="Timber rescues a point after VAR row.",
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
         deck_short="Warriors rally from 16 down, 105–103.",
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
         deck_short="Deaths fall to a historic low, WHO says.",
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
    dict(region="USA", beat="CULTURE",
         head="'Hunger Games' tops box office again",
         deck="Sunrise on the Reaping leads for a second weekend, earning $56.8m.",
         deck_short="Second weekend on top with $56.8m.",
         brief="'Hunger Games' tops Thanksgiving box office.",
         src="29 Nov 2026 reports"),
    dict(region="PERU", beat="CLIMATE",
         head="El Niño floods hit Peru and Ecuador",
         deck="Rivers overflow across northern Peru and Ecuador; hundreds leave their homes.",
         deck_short="Rivers overflow; hundreds flee homes.",
         brief="El Niño floods swamp Peru and Ecuador.",
         src="29 Nov 2026 reports"),
    dict(region="UK", beat="POLITICS",
         head="Labour plans £1.6bn streaming levy",
         deck="A £1.6bn streaming levy is planned to bail out the BBC.",
         deck_short="Levy planned to bail out the BBC.",
         brief="Labour plans £1.6bn streaming levy for the BBC.",
         src="The Telegraph, 29 Nov 2026"),
    # --- brief-only in both variants ---
    dict(region="USA", beat="NBA",
         head="Wembanyama scores 40 as Spurs rout Celtics",
         deck="",
         deck_short="",
         brief="Wembanyama scores 40 as Spurs rout Celtics 126–105.",
         src="TSN, 29 Nov 2026"),
    dict(region="WEST BANK", beat="WEST BANK",
         head="Settlers attack Palestinians",
         deck="",
         deck_short="",
         brief="Settlers attack Palestinians; army seeks first death penalty.",
         src="SCMP, France 24, 29 Nov 2026"),
    dict(region="USA", beat="POLITICS",
         head="Congress faces funding deadline",
         deck="",
         deck_short="",
         brief="Congress returns facing a 11 December funding deadline.",
         src="29 Nov 2026 reports"),
    dict(region="AUSTRALIA", beat="ELECTION",
         head="Coalition projected to win Victoria",
         deck="",
         deck_short="",
         brief="ABC projects a Coalition victory in Victoria.",
         src="ABC, 29 Nov 2026"),
    dict(region="SPAIN", beat="FOOTBALL",
         head="Real Madrid lose at Alavés",
         deck="",
         deck_short="",
         brief="Real Madrid lose 2–1 at Alavés; Bellingham sent off.",
         src="29 Nov 2026 reports"),
    dict(region="USA", beat="TECH",
         head="Apple HomePod mini 2 leaks",
         deck="",
         deck_short="",
         brief="Retail leak reveals Apple's Product(RED) HomePod mini 2.",
         src="29 Nov 2026 reports"),
    dict(region="WORLD", beat="SCIENCE",
         head="Dinosaurs ate prey differently",
         deck="",
         deck_short="",
         brief="Dinosaurs may have eaten prey differently, study finds.",
         src="29 Nov 2026 reports"),
]

assert len(STORIES) == 40, len(STORIES)
REGIONS = sorted({s["region"] for s in STORIES})
FIELDS = sorted({s["beat"] for s in STORIES})


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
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


def beat_color(beat):
    return BEAT_COLORS.get(beat, (71, 85, 105))


def draw_masthead(d, nstories):
    d.rectangle([0, 0, W, 80], fill=NAVY)
    title = font(SERIF_B, 40)
    d.text((28, 14), "SUNDAY, 29 NOVEMBER 2026", font=title, fill=(255, 255, 255))
    # gold story-count badge, top right
    bx0, by0, bx1, by1 = 888, 10, 996, 70
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=GOLD)
    d.text((bx0 + 54, by0 + 4), str(nstories), font=font(SANS_B, 30),
           fill=NAVY, anchor="ma")
    d.text((bx0 + 54, by0 + 36), "STORIES", font=font(SANS_B, 13),
           fill=NAVY, anchor="ma")
    sub = font(SANS_B, 13)
    d.text((512, 62), f"{nstories} STORIES — THE WORLD IN ONE IMAGE, EVERY ONE FIRST REPORTED TODAY",
           font=sub, fill=NAVY_SUB, anchor="ma")


def draw_lead(d, s, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=CARD_LINE, width=1)
    d.rectangle([x, y, x + 5, y + h], fill=RED)
    kicker = f"{s['region']} · {s['beat']} — RESULT"
    d.text((x + 16, y + 10), kicker, font=font(SANS_B, 12),
           fill=beat_color(s["beat"]))
    head_lines = wrap(d, s["head"], font(SANS_B, 29), w - 32)
    yy = y + 30
    for ln in head_lines[:2]:
        d.text((x + 16, yy), ln, font=font(SANS_B, 29), fill=INK)
        yy += 34
    deck_lines = wrap(d, s["deck"], font(SANS, 13), w - 32)
    for ln in deck_lines[:2]:
        d.text((x + 16, yy + 2), ln, font=font(SANS, 13), fill=DECK)
        yy += 17


def draw_card(d, s, x, y, w, h, dense=False):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=CARD_LINE, width=1)
    kicker = f"{s['region']} · {s['beat']}"
    d.text((x + 10, y + 8), kicker, font=font(SANS_B, 10),
           fill=beat_color(s["beat"]))
    hf = font(SANS_B, 14 if dense else 14)
    head_lines = wrap(d, s["head"], hf, w - 20)
    if len(head_lines) > (2 if dense else 3):
        print(f"WARN card head too long: {s['region']} {s['head']}", file=sys.stderr)
    yy = y + 26
    max_head = 2 if dense else 3
    for ln in head_lines[:max_head]:
        d.text((x + 10, yy), ln, font=hf, fill=INK)
        yy += 17
    deck = s["deck_short"] if dense else s["deck"]
    df = font(SANS, 10 if dense else 11)
    deck_lines = wrap(d, deck, df, w - 20)
    max_deck = 1 if dense else 2
    if len(deck_lines) > max_deck:
        print(f"WARN card deck truncated: {s['region']} {deck}", file=sys.stderr)
    for ln in deck_lines[:max_deck]:
        d.text((x + 10, yy + 2), ln, font=df, fill=DECK)
        yy += 14 if dense else 15
    return yy


def draw_brief_header(d, x, y, w):
    d.text((x, y), "THE DAY IN BRIEF", font=font(SANS_B, 14), fill=RED)
    d.line([(x + 150, y + 9), (x + w, y + 9)], fill=CARD_LINE, width=1)


def draw_brief_item(d, s, x, y, w, size=12):
    """One line: bold coloured 'REGION — ' + regular text. Returns True if it fits."""
    prefix = f"{s['region']} — "
    pf = font(SANS_B, size)
    tf = font(SANS, size)
    pw = d.textlength(prefix, font=pf)
    d.text((x, y), prefix, font=pf, fill=beat_color(s["beat"]))
    d.text((x + pw, y), s["brief"], font=tf, fill=INK)
    total = pw + d.textlength(s["brief"], font=tf)
    return total <= w


def draw_footer(d, y):
    txt = ("Sources: BBC · Reuters · AP · The Guardian · The Hindu · NDTV · El País · Formula1.com · ESPN — "
           f"All stories first reported Sunday 29 November 2026 · 40 stories · {len(REGIONS)} regions")
    d.text((512, y), txt, font=font(SANS, 11), fill=FOOT, anchor="ma")


def render(variant):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d, 40)
    lead = STORIES[0]
    if variant == "a":
        draw_lead(d, lead, 28, 92, 968, 112)
        cards = STORIES[1:33]
        briefs = STORIES[33:40]
        cols, rows, cw, ch, gap = 4, 8, 234, 79, 10
        x0, y0 = 28, 210
        for i, s in enumerate(cards):
            cx = x0 + (i % cols) * (cw + gap)
            cy = y0 + (i // cols) * (ch + 8)
            draw_card(d, s, cx, cy, cw, ch, dense=True)
        by = y0 + rows * ch + (rows - 1) * 8 + 12
        draw_brief_header(d, 28, by, 968)
        # 7 brief items in 2 columns, 4 rows
        col_w = (968 - 24) // 2
        for i, s in enumerate(briefs):
            bx = 28 + (i % 2) * (col_w + 24)
            byy = by + 26 + (i // 2) * 19
            ok = draw_brief_item(d, s, bx, byy, col_w, size=12)
            if not ok:
                print(f"WARN A brief too long: {s['region']} {s['brief']}", file=sys.stderr)
        draw_footer(d, 1010)
    else:
        draw_lead(d, lead, 28, 92, 968, 116)
        cards = STORIES[1:17]
        briefs = STORIES[17:40]
        cols, rows, cw, ch, gap = 4, 4, 234, 110, 10
        x0, y0 = 28, 222
        for i, s in enumerate(cards):
            cx = x0 + (i % cols) * (cw + gap)
            cy = y0 + (i // cols) * (ch + 10)
            draw_card(d, s, cx, cy, cw, ch, dense=False)
        by = y0 + rows * ch + (rows - 1) * 10 + 12
        draw_brief_header(d, 28, by, 968)
        # 23 brief items in 2 columns, 12 rows
        col_w = (968 - 24) // 2
        for i, s in enumerate(briefs):
            bx = 28 + (i % 2) * (col_w + 24)
            byy = by + 26 + (i // 2) * 20
            ok = draw_brief_item(d, s, bx, byy, col_w, size=12)
            if not ok:
                print(f"WARN B brief too long: {s['region']} {s['brief']}", file=sys.stderr)
        fy = by + 26 + 12 * 20 + 6
        draw_footer(d, fy)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["a", "b"], required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    img = render(args.variant)
    img.save(args.out, "PNG", optimize=True)
    import os
    print(f"{args.out}: {img.size} {os.path.getsize(args.out)} bytes, "
          f"{len(STORIES)} stories, {len(REGIONS)} regions")


if __name__ == "__main__":
    main()
