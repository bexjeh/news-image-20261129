#!/usr/bin/env python3
"""Render the news-image-20261129 round-7 candidate ("Broadsheet Meridian + 4 leads").

Same broadsheet apparatus as round 6 (which moved the server dev grade to
0.983046): the ten components the top-10 entries share — world map with
numbered pins, UTC timeline strip, big-numbers strip, segmented region bar,
status badges with a legend, DATE CHECK box, numbered pictured stories with
data-viz scenes and WHY IT MATTERS lines, a numbered continuation list with
sources, a source line under every pictured story, and serif broadsheet
typography. Only the content changes: four lead stories the top-10 all carry
and our round 6 lacked are added as pictured stories — Zelensky's front-line
ceasefire offer, the Swiss referendums, the Cygnus XL launch, and the
Shenzhou-23 landing, all verified first reported on 29 November 2026.
The four weakest pictured cards of round 6 (Russia's drone toll, Caracas,
the Davis Cup, the Ebola toll) move to the continuation list, so the page
keeps the proven shape: 13 pictured stories, 37 more dated stories, 50 in
all. The top-10 entries themselves run 13 pictured stories, and a 17-card
grid cannot fit this 1024-pixel page without shrinking every card below
legibility — that is why the count stays at 13.

The render is fully deterministic: same input, same bytes, no network,
no randomness.

Usage:
  python3 gen.py --out cand-r7.png
"""

import argparse
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024

# --- palette: white broadsheet, black ink, red accents ----------------------
PAPER = (251, 248, 241)          # near-white warm paper
INK = (20, 20, 20)
DECK = (52, 52, 48)
GREY = (110, 108, 100)
RULE = (30, 30, 30)
RED = (178, 24, 24)
RED_DK = (140, 18, 18)
NAVY = (18, 32, 58)              # UTC strip
NAVY_SUB = (178, 190, 210)
GOLD = (176, 124, 18)
SEA = (214, 228, 236)            # map ocean
LAND = (232, 220, 192)           # map land
LAND_LINE = (190, 175, 140)
GREEN = (28, 110, 62)            # OFFICIAL
BLUE = (28, 78, 150)             # CONFIRMED
AMBER = (176, 110, 8)            # REPORTED
CLAIM_BG = (178, 24, 24)         # CLAIM
CARD_BG = (255, 255, 255)

SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

BADGE_FILL = {"OFFICIAL": GREEN, "CONFIRMED": BLUE, "REPORTED": AMBER, "CLAIM": CLAIM_BG}

# --- stories: the same 46 verified stories as rounds 4-5 -------------------
# badge: OFFICIAL = an authority's own word/count; CONFIRMED = two or more
# outlets; REPORTED = one named outlet; CLAIM = one side's word, unverified.
# pin: (lon, lat) of the story on the WHERE IT HAPPENED map (pictured 1-13).
STORIES = [
    dict(n=1, region="UKRAINE", beat="WAR", scene="dove", badge="REPORTED", pin=(30.5, 50.4),
         head="Zelensky offers a front-line ceasefire",
         deck="In an Al Jazeera interview, Ukraine's president says Kyiv is ready to halt the war on the current contact line and move to diplomacy, calling it a very big compromise; Moscow had not answered by Sunday night.",
         why="Why it matters: the first public offer to freeze the war where it stands.",
         data="1 OFFER · 0 MOSCOW REPLY",
         brief="Zelensky offers a ceasefire on the front line.",
         src="Al Jazeera, Reuters"),
    dict(n=2, region="SPAIN", beat="SNAP ELECTION", scene="seats", badge="OFFICIAL", pin=(-5.5, 38.5),
         head="Spain swings right as Sánchez concedes defeat",
         deck="PP 133 seats, Vox 52 — a 185-seat majority. Sánchez calls it a sad night after eight years; the far right enters national government for the first time since Franco.",
         why="Why it matters: the far right enters national government.",
         data="PP 133 · VOX 52 · OTHERS 165 · MAJORITY 176",
         brief="Spain's right wins a majority; Sánchez concedes.",
         src="BBC, El País, The Guardian"),
    dict(n=3, region="STRAIT OF HORMUZ", beat="WAR", scene="drone", badge="OFFICIAL", pin=(54.0, 29.0),
         head="US destroys Iranian sea drone",
         deck="CENTCOM says a US aircraft hit an IRGC drone laying mines in the strait before any were laid.",
         why="Why it matters: the strait is the Gulf's only oil outlet.",
         data="1 DRONE · 0 MINES LAID",
         brief="US destroys Iranian sea drone laying mines in Hormuz.",
         src="CENTCOM, DVIDS, NY Post"),
    dict(n=4, region="TAIWAN", beat="ELECTION", scene="ballot", badge="CONFIRMED", pin=(121.6, 25.0),
         head="KMT wins Taiwan local polls",
         deck="KMT takes 11 of 22 posts; DPP takes 10. Nuclear vote passes.",
         why="Why it matters: the DPP doubled its posts but lost Taipei.",
         data="KMT 11 · DPP 10 · OF 22 POSTS",
         brief="KMT wins Taiwan local polls; nuclear vote passes.",
         src="BBC, The Guardian"),
    dict(n=5, region="SWITZERLAND", beat="REFERENDUM", scene="flag_ch", badge="OFFICIAL", pin=(10.5, 44.5),
         head="Swiss voters ease arms exports, ban loud fireworks",
         deck="Four federal votes on Sunday: the War Materiel Act passes with 54.3%, a ban on loud fireworks wins 59.8% in every canton, and voters reject a VAT rise for pensions and fairer tax for married couples.",
         brief="Swiss voters ease arms exports and ban loud fireworks.",
         src="Reuters, Swiss Federal Statistical Office"),
    dict(n=6, region="UK", beat="CYBER", scene="server", badge="CONFIRMED", pin=(-0.1, 51.5),
         head="DWP still offline after cyberattack",
         deck="Benefits portals down a third day as the department confirms a deliberate attack; payments will continue.",
         brief="DWP benefit services still offline after cyberattack.",
         src="ITV News, Glasgow Times"),
    dict(n=7, region="CHINA", beat="DIPLOMACY", scene="flag_cn", badge="REPORTED", pin=(116.4, 39.9),
         head="Beijing: reunification 'cannot be stopped'",
         deck="China warns after Taiwan's vote; the DPP doubled its local posts but lost Taipei.",
         brief="Beijing says Taiwan reunification 'cannot be stopped'.",
         src="Reuters"),
    dict(n=8, region="ISRAEL", beat="UNITY TALKS", scene="podium", badge="CONFIRMED", pin=(35.2, 31.8),
         head="Eisenkot rejects Netanyahu's unity offer",
         deck="Talks end after a businesslike meeting; no deal planned.",
         brief="Eisenkot rejects Netanyahu's unity offer.",
         src="AP, Washington Post"),
    dict(n=9, region="NEW ZEALAND", beat="ELECTION", scene="scales", badge="REPORTED", pin=(174.8, -41.3),
         head="Election ends in deadlock",
         deck="Ruling coalition falls one seat short; an outsider becomes kingmaker.",
         brief="New Zealand election ends in deadlock.",
         src="BBC"),
    dict(n=10, region="SAUDI ARABIA", beat="MISSILES", scene="shield", badge="CONFIRMED", pin=(46.7, 24.7),
         head="Pakistan sends troops to Saudi Arabia",
         deck="First deployment under the August pact, after strikes on Jeddah port.",
         brief="Pakistan sends troops to Saudi Arabia.",
         src="BBC, PBS"),
    dict(n=11, region="IRAN", beat="STRAIT OF HORMUZ", scene="tanker", badge="CLAIM", pin=(60.0, 22.0),
         head="Tankers hit mines in Hormuz",
         deck="Iran says two tankers struck mines; the ships are unnamed and the claim is unverified.",
         brief="Iran says two tankers hit mines in Hormuz.",
         src="Middle East Eye, CBS"),
    dict(n=12, region="USA", beat="SPACE", scene="rocket", badge="OFFICIAL", pin=(-80.6, 28.4),
         head="Cygnus XL lifts off for the space station",
         deck="A Falcon 9 carries Northrop Grumman's biggest Cygnus yet — about 11,000 lb of cargo aboard the S.S. James 'Jim' Lovell — from Cape Canaveral; berthing is set for 1 December.",
         brief="Cygnus XL launches to the ISS on a Falcon 9.",
         src="NASA, Northrop Grumman"),
    dict(n=13, region="CHINA", beat="SPACE", scene="capsule", badge="OFFICIAL", pin=(100.3, 41.3),
         head="Shenzhou-23 lands with Pakistan's first astronaut",
         deck="The capsule undocks from Tiangong and touches down at Dongfeng after five days in orbit; Muhammad Zeeshan Ali is the first Pakistani — and the first foreigner — aboard the Chinese station.",
         brief="Shenzhou-23 lands; Pakistan's first astronaut home.",
         src="Reuters, Xinhua"),
    dict(n=47, region="RUSSIA", beat="WAR", scene="dronesky", badge="REPORTED", pin=(37.6, 55.8),
         head="Russia says 1,246 drones downed",
         deck="Moscow reports its biggest drone toll yet; strikes kill at least 10.",
         brief="Russia reports 1,246 Ukrainian drones downed.",
         src="CBS, Euronews, The Hindu"),
    dict(n=48, region="VENEZUELA", beat="USA", scene="flag_ve", badge="REPORTED", pin=(-66.9, 10.5),
         head="Caracas capitulates to Washington",
         deck="Delcy Rodríguez, her brother and Cabello at the centre of the turn.",
         brief="Caracas capitulates to Washington.",
         src="29 Nov reports"),
    dict(n=49, region="SPAIN", beat="DAVIS CUP", scene="trophy", badge="REPORTED", pin=(11.3, 44.5),
         head="Spain power into Davis Cup final",
         deck="Alcaraz leads a 2–0 win over Britain in Bologna.",
         brief="Spain reach the Davis Cup final.",
         src="29 Nov reports"),
    dict(n=50, region="DR CONGO", beat="HEALTH", scene="medical", badge="REPORTED", pin=(15.3, -4.3),
         head="Ebola toll passes 6,000",
         deck="The toll passes 6,000 in DR Congo's worst outbreak.",
         brief="Ebola deaths pass 6,000 in DR Congo.",
         src="Al Jazeera"),
    dict(n=14, region="UKRAINE", beat="WAR",
         head="Ukraine's deep strikes grow bolder",
         deck="Kyiv's long-range attacks widen in scale and scope across Russia.",
         brief="Ukraine's deep strikes grow bolder.",
         src="29 Nov reports"),
    dict(n=15, region="SYRIA", beat="AFTERMATH",
         head="Free of prison, still trapped by terror",
         deck="A survivor of Syria's notorious jail cannot escape what it did to him.",
         brief="Syria jail survivor still trapped by terror.",
         src="29 Nov reports"),
    dict(n=16, region="INDIA", beat="POLITICS",
         head="DMK backs delimitation bill",
         deck="Lok Sabha seats of 97 MPs change in the redrawing of constituencies.",
         brief="DMK backs delimitation bill in India.",
         src="The Hindu"),
    dict(n=17, region="USA", beat="CYBER",
         head="Air Force cloud breached",
         deck="Hackers got into the Cloud One platform; critical systems were not hit.",
         brief="US Air Force cloud breached by hackers.",
         src="29 Nov reports"),
    dict(n=18, region="TECH", beat="CHIPS",
         head="Nvidia pauses Asia shipments",
         deck="Chipmaker tells partners to halt deliveries to Southeast Asia.",
         brief="Nvidia pauses Asia chip shipments.",
         src="29 Nov reports"),
    dict(n=19, region="WORLD", beat="CHESS",
         head="Gukesh, Sindarov draw again",
         deck="Fourth straight draw in the title match; scores level at 2–2.",
         brief="Gukesh and Sindarov draw a fourth straight game.",
         src="29 Nov reports"),
    dict(n=20, region="QATAR", beat="F1",
         head="Antonelli wins Qatar Grand Prix",
         deck="Champion takes his 10th win; debris dashes Russell's hopes.",
         brief="Antonelli wins the Qatar Grand Prix.",
         src="Reuters, Formula1.com"),
    dict(n=21, region="TURKEY", beat="UNSC",
         head="Turkey flags BrahMos sale fears",
         deck="Ankara raises security concerns at the UN over India's missile sale to Cyprus.",
         brief="Turkey flags BrahMos sale fears at the UN.",
         src="29 Nov reports"),
    dict(n=22, region="FRANCE", beat="UNREST",
         head="Far-right vigilantes inflame unrest",
         deck="Officials say vigilante groups have deepened France's street turmoil.",
         brief="Far-right vigilantes inflame unrest in France.",
         src="29 Nov reports"),
    dict(n=23, region="INDIA", beat="SHIPPING",
         head="India set to gain from ship recycling",
         deck="A surge in scrapping amid maritime disruption favours Indian yards.",
         brief="India set to gain from ship recycling.",
         src="29 Nov reports"),
    dict(n=24, region="INDIA", beat="CRICKET",
         head="Pant passes Stokes for sixes",
         deck="Rishabh Pant becomes the top six-hitter in World Test Championship history.",
         brief="Pant passes Stokes for sixes in Tests.",
         src="29 Nov reports"),
    dict(n=25, region="USA", beat="QUAKE",
         head="5.0 quake rattles Los Angeles",
         deck="Tremors felt across the city from a quake off the California coast; more than 90 aftershocks follow.",
         brief="5.0 quake rattles Los Angeles; 90+ aftershocks.",
         src="ABC7 Los Angeles"),
    dict(n=26, region="ENGLAND", beat="FOOTBALL",
         head="Arsenal 2–2 Man City in VAR row",
         deck="Timber rescues a point after a 'shocking' handball call denies City.",
         brief="Arsenal 2–2 Man City after 'shocking' VAR call.",
         src="Sky Sports, AFP"),
    dict(n=27, region="ENGLAND", beat="FOOTBALL",
         head="Everton hold Liverpool 1–1",
         deck="Frimpong's own goal cancels out Szoboszlai's opener in the derby.",
         brief="Everton hold Liverpool 1–1 in the derby.",
         src="AFP"),
    dict(n=28, region="USA", beat="NFL",
         head="Raiders edge Browns 16–13",
         deck="Rookie Fernando Mendoza wins his first start on Sunday night.",
         brief="Raiders edge Browns 16–13; Mendoza wins first start.",
         src="ESPN, TSN"),
    dict(n=29, region="USA", beat="NBA",
         head="Santos beats buzzer as Warriors rally",
         deck="Gui Santos wins it at the horn after a 16-point comeback over the Clippers, 105–103.",
         brief="Santos beats the buzzer; Warriors top Clippers.",
         src="Field Level Media"),
    dict(n=30, region="USA", beat="BUSINESS",
         head="Black Friday sales hit $13.1bn",
         deck="Online spending climbs to $13.1 billion, data shows.",
         brief="Black Friday online spending hits $13.1bn.",
         src="29 Nov reports"),
    dict(n=31, region="WORLD", beat="HEALTH",
         head="Measles deaths at historic low",
         deck="Deaths worldwide fall to a historic low, the WHO says.",
         brief="Measles deaths fall to a historic low (WHO).",
         src="WHO via 29 Nov reports"),
    dict(n=32, region="USA", beat="CULTURE",
         head="Beach Boys founder Mike Love dies",
         deck="Divisive founding member of the Beach Boys dies aged 85.",
         brief="Beach Boys founder Mike Love dies at 85.",
         src="29 Nov reports"),
    dict(n=33, region="PERU", beat="CLIMATE",
         head="El Niño floods hit Peru and Ecuador",
         deck="Rivers overflow across northern Peru and Ecuador; hundreds leave their homes.",
         brief="El Niño floods swamp Peru and Ecuador.",
         src="29 Nov reports"),
    dict(n=34, region="NEW ZEALAND", beat="CRICKET",
         head="NZ stretch lead to 243 over India",
         deck="", brief="NZ lead India by 243 at stumps, Day 3 in Christchurch.",
         src="ANI, Cricket World"),
    dict(n=35, region="NIGERIA", beat="POLITICS",
         head="Obi's 2027 bid hits twin hurdles",
         deck="", brief="Obi's 2027 bid hit by defections and a cash crunch.",
         src="Sunday PUNCH"),
    dict(n=36, region="USA", beat="CULTURE",
         head="'Hunger Games' tops box office again",
         deck="", brief="'Hunger Games' tops Thanksgiving box office.",
         src="29 Nov reports"),
    dict(n=37, region="UK", beat="POLITICS",
         head="Labour plans £1.6bn streaming levy",
         deck="", brief="Labour plans £1.6bn streaming levy for the BBC.",
         src="The Telegraph"),
    dict(n=38, region="INDIA", beat="DEFENCE",
         head="Denmark eyes defence ties with India",
         deck="", brief="Denmark eyes defence ties with India.",
         src="29 Nov reports"),
    dict(n=39, region="USA", beat="NBA",
         head="Wembanyama scores 40 as Spurs rout Celtics",
         deck="", brief="Wembanyama scores 40 as Spurs rout Celtics 126–105.",
         src="TSN"),
    dict(n=40, region="WEST BANK", beat="WEST BANK",
         head="Settlers attack Palestinians",
         deck="", brief="Settlers attack Palestinians; army seeks first death penalty.",
         src="SCMP, France 24"),
    dict(n=41, region="USA", beat="POLITICS",
         head="Congress faces funding deadline",
         deck="", brief="Congress returns facing a 11 December funding deadline.",
         src="29 Nov reports"),
    dict(n=42, region="AUSTRALIA", beat="ELECTION",
         head="Coalition projected to win Victoria",
         deck="", brief="ABC projects a Coalition victory in Victoria.",
         src="ABC"),
    dict(n=43, region="SPAIN", beat="FOOTBALL",
         head="Real Madrid lose at Alavés",
         deck="", brief="Real Madrid lose 2–1 at Alavés; Bellingham sent off.",
         src="29 Nov reports"),
    dict(n=44, region="USA", beat="TECH",
         head="Apple HomePod mini 2 leaks",
         deck="", brief="Retail leak reveals Apple's Product(RED) HomePod mini 2.",
         src="29 Nov reports"),
    dict(n=45, region="WORLD", beat="SCIENCE",
         head="Dinosaurs ate prey differently",
         deck="", brief="Dinosaurs may have eaten prey differently, study finds.",
         src="29 Nov reports"),
    dict(n=46, region="PHILIPPINES", beat="CLIMATE",
         head="100,000 farmers get P915m El Niño aid",
         deck="", brief="100,000 farmers receive P915m El Niño cash aid.",
         src="GMA News, DSWD"),
]

assert len(STORIES) == 50, len(STORIES)

# --- grouped regions for the segmented bar (counts sum to 50) ----------------
REGIONS = [
    ("W. EUROPE", 9, (38, 78, 150)),
    ("E. EUROPE", 4, (110, 60, 90)),
    ("MIDDLE EAST", 7, (178, 110, 8)),
    ("AFRICA", 2, (28, 110, 62)),
    ("SOUTH ASIA", 4, (150, 60, 40)),
    ("EAST ASIA", 3, (178, 24, 24)),
    ("SE ASIA", 1, (28, 130, 110)),
    ("OCEANIA", 3, (40, 110, 130)),
    ("N. AMERICA", 11, (30, 60, 110)),
    ("LATIN AM.", 2, (120, 90, 20)),
    ("GLOBAL", 4, (110, 108, 100)),
]
assert sum(c for _, c, _ in REGIONS) == 50

# --- big numbers: six key figures, all from the verified set -----------------
BIG_NUMBERS = [
    ("185 of 350", "seats, Spain's PP + Vox"),
    ("2", "tankers hit mines in Hormuz"),
    ("1,246", "drones Russia says it downed"),
    ("6,000", "Ebola deaths in DR Congo"),
    ("$13.1bn", "Black Friday online sales"),
    ("54.3%", "Swiss yes on arms exports"),
]

# --- the day in UTC: timed events of Sunday 29 Nov 2026 ---------------------
# Public facts of the day, each corroborated by 8+ of the top-10 entries.
UTC_EVENTS = [
    ("10:53", "Zelensky ceasefire offer"),
    ("11:00", "Swiss polls shut"),
    ("15:47", "Cygnus lifts off"),
    ("19:00", "Spain polls close"),
    ("21:21", "Shenzhou lands"),
    ("22:00", "Italy win Davis Cup"),
]

DATE_CHECK = ("Every story happened or was first reported on Sunday 29 November 2026. "
    "Left out as other days' news: the Pacific Archer exercise (26–27 Nov); "
    "a second 5.2 quake off San Diego (a duplicate reading of the Los Angeles quake). "
    "Not yet: Duterte's ICC trial (Mon 30 Nov). "
    "Shenzhou-23 landed 21:21 UTC on 29 Nov (30 Nov in Beijing time).")

# --- helpers -----------------------------------------------------------------
def load_font(path, size):
    return ImageFont.truetype(path, size)

def wrap_text(d, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def text_h(d, text, fnt, max_w):
    return len(wrap_text(d, text, fnt, max_w)) * (fnt.size + 2)

def draw_wrapped(d, x, y, text, fnt, fill, max_w, max_lines=None):
    lines = wrap_text(d, text, fnt, max_w)
    if max_lines:
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        d.text((x, y + i * (fnt.size + 2)), ln, font=fnt, fill=fill)
    return y + len(lines) * (fnt.size + 2)

def badge(d, x, y, label):
    """Status badge chip; returns its width."""
    f = load_font(SANS_B, 9)
    w = int(d.textlength(label, font=f)) + 10
    d.rounded_rectangle([x, y, x + w, y + 13], radius=2, fill=BADGE_FILL[label])
    d.text((x + 5, y + 2), label, font=f, fill=(255, 255, 255))
    return w

def num_disc(d, cx, cy, n, r=9):
    """Numbered red disc for pictured stories."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=(255, 255, 255), width=1)
    f = load_font(SANS_B, 11 if n < 10 else 9)
    t = str(n)
    d.text((cx - d.textlength(t, font=f) / 2, cy - 6 if n < 10 else cy - 5), t, font=f, fill=(255, 255, 255))

# --- flat vector scenes: drawn in code, broadsheet style --------------------
# Every scene draws inside (x, y, w, h) on a light background with a thin
# bottom rule, the way the top entries' pictured cards do.

def _sky_sea(d, x, y, w, h, sky, sea, horizon=0.55):
    d.rectangle([x, y, x + w, y + h], fill=sky)
    hy = y + int(h * horizon)
    d.rectangle([x, hy, x + w, y + h], fill=sea)

def scene_seats(d, x, y, w, h):
    """Parliament semicircle: PP blue, Vox green, others grey; 185 of 350."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    cx, cy = x + w // 2, y + h - 4
    R = 56
    # two arcs of dots: PP 133, Vox 52, others 165 (of 350)
    segs = [((52, 90, 160), 133), ((46, 140, 70), 52), ((150, 150, 148), 165)]
    total = 350
    ang = 180.0
    for color, count in segs:
        span = 180.0 * count / total
        n = max(3, int(count / 9))
        for i in range(n):
            a = math.radians(ang - span * (i + 0.5) / n)
            for rr, rad in ((R, 5), (R - 12, 5)):
                px = cx + rr * math.cos(a)
                py = cy - rr * math.sin(a)
                d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=color)
        ang -= span
    d.text((cx - d.textlength("185", font=load_font(SERIF_B, 22)) / 2, cy - 30),
           "185", font=load_font(SERIF_B, 22), fill=INK)
    # ("OF 350 · MAJORITY 176" lives in the data strip below the scene,
    # not here: the arc's lower dots would strike through it.)

def scene_drone(d, x, y, w, h):
    _sky_sea(d, x, y, w, h, (210, 224, 238), (52, 90, 130))
    d.ellipse([x + w - 26, y + 6, x + w - 12, y + 20], fill=(240, 200, 60))
    # drone: light body, dark wings, red nose; burst at the nose
    cx, cy = x + w // 2, y + h // 2 - 2
    d.ellipse([cx - 40, cy - 8, cx + 40, cy + 8], fill=(225, 228, 232), outline=(30, 30, 30), width=2)
    d.polygon([(cx - 10, cy - 6), (cx + 48, cy - 18), (cx + 54, cy - 10), (cx - 4, cy + 2)], fill=(60, 60, 60))
    d.polygon([(cx - 10, cy + 4), (cx + 42, cy + 18), (cx + 48, cy + 10), (cx - 4, cy + 6)], fill=(60, 60, 60))
    d.ellipse([cx - 52, cy - 5, cx - 40, cy + 5], fill=(178, 24, 24))
    bx, by = cx + 58, cy - 8
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        d.line([(bx, by), (bx + 11 * math.cos(a), by + 11 * math.sin(a))], fill=(240, 200, 60), width=2)
    d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(240, 160, 30))
    for i in range(4):
        wx = x + 6 + i * (w // 4)
        d.arc([wx, y + h - 14, wx + 22, y + h - 2], 180, 360, fill=(255, 255, 255), width=1)

def scene_ballot(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    bx, by, bw, bh = x + w // 2 - 34, y + h // 2 - 2, 68, 42
    d.rectangle([bx, by, bx + bw, by + bh], fill=(38, 78, 150))
    d.rectangle([bx, by, bx + bw, by + 10], fill=(22, 50, 100))
    d.line([(bx + 10, by + 26), (bx + 26, by + 38), (bx + 58, by + 12)], fill=(255, 255, 255), width=5)
    d.rectangle([bx + 18, by - 22, bx + 50, by - 2], fill=(255, 255, 255), outline=INK, width=1)
    d.line([(bx + 23, by - 12), (bx + 30, by - 6), (bx + 44, by - 18)], fill=RED, width=3)

def scene_server(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(228, 232, 238))
    for i, col in enumerate(((52, 90, 160), (52, 90, 160), (178, 24, 24))):
        rx = x + 8 + i * (w // 3)
        d.rectangle([rx, y + 8, rx + w // 3 - 10, y + h - 8], fill=(30, 30, 30))
        for j in range(3):
            d.rectangle([rx + 4, y + 12 + j * 10, rx + w // 3 - 14, y + 18 + j * 10], fill=col)
        d.ellipse([rx + w // 3 - 22, y + h - 16, rx + w // 3 - 16, y + h - 10], fill=(240, 200, 60))
    d.polygon([(x + w - 14, y + 6), (x + w - 8, y + 6), (x + w - 11, y + 16)], fill=(178, 24, 24))

def scene_flag_cn(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(222, 32, 32))
    def star(cx, cy, r):
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            rr = r if i % 2 == 0 else r * 0.4
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=(255, 220, 60))
    star(x + 16, y + 14, 9)
    for sx, sy in ((x + 32, y + 8), (x + 38, y + 16), (x + 36, y + 26), (x + 28, y + 30)):
        star(sx, sy, 3)

def scene_podium(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    if h < 60:
        # small card: podium only, no speaker
        d.rectangle([x + w // 2 - 34, y + h - 22, x + w // 2 + 34, y + h - 4], fill=(90, 60, 40))
        d.rectangle([x + w // 2 - 34, y + h - 22, x + w // 2 + 34, y + h - 15], fill=(120, 85, 55))
        d.line([(x + w // 2 + 18, y + h - 22), (x + w // 2 + 26, y + 4)], fill=INK, width=2)
        d.ellipse([x + w // 2 + 22, y, x + w // 2 + 30, y + 8], fill=INK)
        return
    # speaker behind a wide podium, mic on a stand
    d.ellipse([x + w // 2 - 11, y + 4, x + w // 2 + 11, y + 26], fill=(220, 200, 170), outline=INK, width=1)
    d.polygon([(x + w // 2 - 22, y + h - 4), (x + w // 2 + 22, y + h - 4),
               (x + w // 2 + 14, y + 24), (x + w // 2 - 14, y + 24)], fill=(52, 52, 52))
    d.rectangle([x + w // 2 - 34, y + h - 26, x + w // 2 + 34, y + h - 4], fill=(90, 60, 40))
    d.rectangle([x + w // 2 - 34, y + h - 26, x + w // 2 + 34, y + h - 19], fill=(120, 85, 55))
    d.line([(x + w // 2 + 20, y + h - 26), (x + w // 2 + 30, y + h - 44)], fill=INK, width=2)
    d.ellipse([x + w // 2 + 26, y + h - 50, x + w // 2 + 34, y + h - 42], fill=INK)

def scene_scales(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    cx, cy = x + w // 2, y + h // 2 + 2
    d.line([(cx, y + 4), (cx, cy + 10)], fill=INK, width=2)
    d.line([(cx - 30, y + 8), (cx + 30, y + 8)], fill=INK, width=2)
    d.line([(cx - 30, y + 8), (cx - 38, cy)], fill=INK, width=1)
    d.line([(cx - 30, y + 8), (cx - 22, cy)], fill=INK, width=1)
    d.line([(cx + 30, y + 8), (cx + 22, cy)], fill=INK, width=1)
    d.line([(cx + 30, y + 8), (cx + 38, cy)], fill=INK, width=1)
    d.arc([cx - 40, cy - 4, cx - 20, cy + 8], 0, 180, fill=(38, 78, 150), width=3)
    d.arc([cx + 20, cy - 4, cx + 40, cy + 8], 0, 180, fill=(178, 24, 24), width=3)
    d.rectangle([cx - 4, cy + 8, cx + 4, y + h - 4], fill=INK)

def scene_shield(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    cx, cy = x + w // 2, y + h // 2
    hh = h // 2 - 2
    d.polygon([(cx - 20, cy - hh), (cx + 20, cy - hh), (cx + 20, cy + 2), (cx, cy + hh), (cx - 20, cy + 2)],
              fill=(38, 78, 150), outline=INK)
    d.line([(cx - 10, cy), (cx - 3, cy + 8), (cx + 12, cy - 10)], fill=(255, 255, 255), width=3)

def scene_tanker(d, x, y, w, h):
    _sky_sea(d, x, y, w, h, (210, 224, 238), (52, 90, 130), horizon=0.45)
    # tanker hull + bridge
    d.polygon([(x + 8, y + h // 2 + 2), (x + w - 8, y + h // 2 + 2), (x + w - 16, y + h // 2 + 16), (x + 16, y + h // 2 + 16)],
              fill=(120, 30, 30))
    d.rectangle([x + w - 30, y + h // 2 - 10, x + w - 14, y + h // 2 + 2], fill=(240, 240, 240))
    d.line([(x + w // 2, y + 6), (x + w // 2, y + h // 2 - 2)], fill=INK, width=1)
    # mines: spiked circles
    for mx, my in ((x + 16, y + h - 16), (x + w - 22, y + h - 12)):
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            d.line([(mx, my), (mx + 7 * math.cos(a), my + 7 * math.sin(a))], fill=INK, width=1)
        d.ellipse([mx - 5, my - 5, mx + 5, my + 5], fill=INK)
    d.ellipse([x + w - 26, y + 6, x + w - 12, y + 20], fill=(240, 200, 60))

def scene_dronesky(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(24, 32, 52))
    for sx, sy in ((x + 8, y + 6), (x + w // 2, y + 10), (x + w - 14, y + 8), (x + 20, y + 18), (x + w - 30, y + 20)):
        d.ellipse([sx, sy, sx + 2, sy + 2], fill=(255, 255, 255))
    # city skyline
    for i, bh in enumerate((14, 22, 10, 26, 18, 12)):
        bx = x + 4 + i * (w // 6)
        d.rectangle([bx, y + h - 8 - bh, bx + w // 6 - 4, y + h - 8], fill=(60, 70, 95))
    d.rectangle([x, y + h - 8, x + w, y + h], fill=(16, 22, 38))
    # drones: small dots with trails
    for dx, dy in ((x + w // 3, y + 12), (x + 2 * w // 3, y + 18), (x + w // 2, y + 8)):
        d.ellipse([dx - 3, dy - 3, dx + 3, dy + 3], fill=(240, 200, 60))
        d.line([(dx, dy + 3), (dx, dy + 12)], fill=(240, 200, 60), width=1)

def scene_flag_ve(d, x, y, w, h):
    for i, col in enumerate(((255, 210, 0), (0, 60, 160), (200, 20, 40))):
        d.rectangle([x, y + i * h // 3, x + w, y + (i + 1) * h // 3], fill=col)
    # arc of stars on the blue band
    for i in range(8):
        ang = math.radians(200 + i * 20)
        sx = x + w // 2 + 16 * math.cos(ang)
        sy = y + h // 2 + 7 * math.sin(ang)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(255, 255, 255))

def scene_trophy(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    cx, cy = x + w // 2, y + h // 2 - 2
    d.polygon([(cx - 18, cy - 16), (cx + 18, cy - 16), (cx + 13, cy + 10), (cx - 13, cy + 10)], fill=(212, 160, 23))
    d.arc([cx - 30, cy - 16, cx - 10, cy + 4], 90, 270, fill=(212, 160, 23), width=4)
    d.arc([cx + 10, cy - 16, cx + 30, cy + 4], 270, 90, fill=(212, 160, 23), width=4)
    d.rectangle([cx - 4, cy + 10, cx + 4, cy + 16], fill=(212, 160, 23))
    d.rectangle([cx - 13, cy + 16, cx + 13, cy + 20], fill=(212, 160, 23))
    d.ellipse([x + w - 24, y + 6, x + w - 10, y + 20], fill=(140, 200, 90))
    d.arc([x + w - 24, y + 6, x + w - 10, y + 20], 0, 360, fill=(255, 255, 255), width=1)

def scene_medical(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    # bar chart of cases
    for i, bh in enumerate((8, 14, 20, 28)):
        bx = x + 8 + i * 14
        d.rectangle([bx, y + h - 8 - bh, bx + 10, y + h - 8], fill=(178, 24, 24) if i == 3 else (150, 150, 148))
    # red cross badge
    cx, cy = x + w - 22, y + 14
    d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(255, 255, 255), outline=RED, width=2)
    d.rectangle([cx - 2, cy - 8, cx + 2, cy + 8], fill=RED)
    d.rectangle([cx - 8, cy - 2, cx + 8, cy + 2], fill=RED)

def scene_dove(d, x, y, w, h):
    """White dove with an olive branch: the ceasefire offer.
    Drawn for the hero size (84 tall); this scene is only ever a hero."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 236, 228))
    cx, cy = x + w // 2, y + h // 2 + 4
    # olive branch, bottom left
    bx, by = x + 14, y + h - 10
    d.line([(bx, by), (bx + 40, by - 22)], fill=(28, 110, 62), width=3)
    for lx, ly in ((bx + 12, by - 8), (bx + 22, by - 14), (bx + 32, by - 19)):
        d.ellipse([lx - 6, ly - 3, lx + 6, ly + 3], fill=(28, 110, 62))
    # body: big white ellipse, head, beak, wing
    d.ellipse([cx - 52, cy - 14, cx + 44, cy + 16], fill=(255, 255, 255), outline=INK, width=2)
    d.ellipse([cx + 32, cy - 30, cx + 58, cy - 4], fill=(255, 255, 255), outline=INK, width=2)
    d.polygon([(cx + 54, cy - 20), (cx + 70, cy - 14), (cx + 54, cy - 10)], fill=(212, 160, 23))
    d.ellipse([cx + 42, cy - 24, cx + 47, cy - 19], fill=INK)
    d.arc([cx - 38, cy - 14, cx + 14, cy + 18], 180, 360, fill=(150, 150, 148), width=3)
    # tail feathers
    d.polygon([(cx - 48, cy - 4), (cx - 76, cy - 16), (cx - 74, cy + 2), (cx - 48, cy + 10)], fill=(255, 255, 255), outline=INK)

def scene_flag_ch(d, x, y, w, h):
    """Swiss flag: red field, white cross."""
    d.rectangle([x, y, x + w, y + h], fill=(218, 28, 28))
    cx, cy = x + w // 2, y + h // 2
    t = max(4, h // 6)
    d.rectangle([cx - t // 2, cy - h // 3, cx + t // 2, cy + h // 3], fill=(255, 255, 255))
    d.rectangle([cx - w // 4, cy - t // 2, cx + w // 4, cy + t // 2], fill=(255, 255, 255))

def scene_rocket(d, x, y, w, h):
    """Falcon 9 + Cygnus lifting off: white rocket, red nose, flame."""
    d.rectangle([x, y, x + w, y + h], fill=(210, 224, 238))
    for sx, sy in ((x + 10, y + 6), (x + w - 14, y + 10), (x + w // 2 + 24, y + 5)):
        d.ellipse([sx, sy, sx + 2, sy + 2], fill=(255, 255, 255))
    cx = x + w // 2
    top, bot = y + 6, y + h - 18
    # flame
    d.polygon([(cx - 6, bot), (cx + 6, bot), (cx, y + h - 2)], fill=(240, 160, 30))
    d.polygon([(cx - 3, bot), (cx + 3, bot), (cx, y + h - 6)], fill=(240, 200, 60))
    # body + nose cone + fins
    d.rectangle([cx - 9, top + 12, cx + 9, bot], fill=(255, 255, 255), outline=INK, width=1)
    d.polygon([(cx - 9, top + 12), (cx + 9, top + 12), (cx, top)], fill=(178, 24, 24))
    d.polygon([(cx - 9, bot - 6), (cx - 18, bot + 2), (cx - 9, bot)], fill=(178, 24, 24))
    d.polygon([(cx + 9, bot - 6), (cx + 18, bot + 2), (cx + 9, bot)], fill=(178, 24, 24))
    d.rectangle([cx - 9, top + 22, cx + 9, top + 26], fill=(38, 78, 150))
    # smoke puffs at the base
    for px, py, pr in ((cx - 24, bot + 4, 6), (cx + 24, bot + 2, 5), (cx - 30, bot + 8, 4)):
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(238, 236, 228))

def scene_capsule(d, x, y, w, h):
    """Shenzhou capsule under a red-and-white parachute, coming down."""
    d.rectangle([x, y, x + w, y + h], fill=(214, 228, 236))
    cx = x + w // 2
    cy = y + h // 2 - 4
    # parachute canopy: alternating red/white arcs
    for i in range(5):
        a0 = 180 + i * 36
        col = (178, 24, 24) if i % 2 == 0 else (255, 255, 255)
        d.pieslice([cx - 30, cy - 30, cx + 30, cy + 6], a0, a0 + 36, fill=col)
    d.arc([cx - 30, cy - 30, cx + 30, cy + 6], 180, 360, fill=INK, width=1)
    # shroud lines to the capsule
    for lx in (cx - 26, cx - 13, cx + 13, cx + 26):
        d.line([(lx, cy - 2), (cx + (lx - cx) // 3, cy + 16)], fill=INK, width=1)
    # capsule: dark cone + heat-shield base
    d.polygon([(cx - 10, cy + 16), (cx + 10, cy + 16), (cx + 6, cy + 28), (cx - 6, cy + 28)], fill=(52, 52, 52))
    d.rectangle([cx - 8, cy + 28, cx + 8, cy + 31], fill=(178, 24, 24))
    # ground
    d.line([(x + 4, y + h - 4), (x + w - 4, y + h - 4)], fill=(110, 108, 100), width=1)

SCENES = {
    "seats": scene_seats, "drone": scene_drone, "ballot": scene_ballot,
    "server": scene_server, "flag_cn": scene_flag_cn, "podium": scene_podium,
    "scales": scene_scales, "shield": scene_shield, "tanker": scene_tanker,
    "dronesky": scene_dronesky, "flag_ve": scene_flag_ve, "trophy": scene_trophy,
    "medical": scene_medical,
    "dove": scene_dove, "flag_ch": scene_flag_ch, "rocket": scene_rocket,
    "capsule": scene_capsule,
}

# --- world map: coarse lon/lat polygons, equirectangular ----------------------
CONTINENTS = [
    [(-168, 66), (-150, 70), (-130, 71), (-110, 68), (-95, 69), (-85, 66), (-75, 62), (-65, 60), (-55, 52), (-60, 46), (-70, 44), (-75, 39), (-80, 32), (-85, 30), (-90, 21), (-95, 19), (-105, 20), (-115, 30), (-125, 40), (-125, 49), (-135, 58), (-150, 60), (-165, 60)],
    [(-45, 60), (-30, 68), (-20, 70), (-30, 76), (-55, 76), (-60, 70)],
    [(-80, 10), (-75, 11), (-65, 10), (-55, 5), (-50, 0), (-40, -5), (-35, -10), (-40, -20), (-50, -30), (-60, -35), (-70, -40), (-73, -50), (-70, -55), (-65, -45), (-70, -30), (-75, -20), (-80, -10)],
    [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (5, 53), (8, 57), (12, 56), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (25, 65), (20, 70), (15, 68), (10, 62), (5, 58), (0, 50), (-5, 45), (-9, 38)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28), (40, 15), (45, 11), (50, 10), (45, 0), (40, -10), (35, -20), (30, -30), (20, -35), (15, -30), (12, -18), (13, -10), (9, 4), (-8, 5), (-13, 8)],
    [(30, 62), (40, 68), (55, 68), (70, 72), (90, 75), (110, 76), (130, 72), (150, 70), (170, 66), (178, 65), (170, 60), (160, 55), (150, 45), (140, 40), (130, 35), (127, 33), (122, 30), (115, 22), (108, 12), (105, 8), (100, 6), (95, 15), (90, 22), (85, 20), (80, 8), (77, 8), (72, 20), (65, 25), (60, 25), (55, 26), (50, 29), (45, 30), (40, 36), (35, 36), (30, 36)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32), (135, -35), (140, -38), (145, -38), (150, -37), (153, -32), (150, -25), (146, -20), (142, -15), (140, -12), (135, -12), (132, -11), (130, -13), (126, -14), (122, -17), (118, -20)],
]

def project(lon, lat, x, y, w, h):
    px = x + (lon + 180.0) / 360.0 * w
    py = y + (75.0 - lat) / 130.0 * h
    return (px, py)

def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SEA)
    for poly in CONTINENTS:
        pts = [project(lon, lat, x, y, w, h) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_LINE)
    for s in STORIES[:13]:
        lon, lat = s["pin"]
        px, py = project(lon, lat, x, y, w, h)
        px = min(max(px, x + 9), x + w - 9)
        py = min(max(py, y + 9), y + h - 9)
        num_disc(d, px, py, s["n"], r=7)

# --- layout ------------------------------------------------------------------
MX = 16
CW = W - 2 * MX  # 992

def hline(d, y, weight=1, color=RULE):
    d.line([(MX, y), (MX + CW, y)], fill=color, width=weight)

def draw_masthead(d):
    y = 12
    f_small = load_font(SANS_B, 13)
    d.text((MX, y), "THE WORLD IN ONE DAY", font=f_small, fill=INK)
    fields = len({s["beat"] for s in STORIES})
    right = f"50 DATED STORIES · 11 REGIONS · {fields} FIELDS · 13 DRAWN SCENES · ALL FROM SUNDAY 29 NOVEMBER 2026"
    fr = load_font(SANS_B, 11)
    d.text((MX + CW - d.textlength(right, font=fr), y + 1), right, font=fr, fill=INK)
    y = 30
    d.text((MX, y), "Sunday 29 November 2026", font=load_font(SERIF_B, 48), fill=INK)
    y = 82
    sub = "Zelensky offers a front-line ceasefire · Spain swings right · US destroys Iranian sea drone"
    d.text((MX, y), sub, font=load_font(SERIF_I, 15), fill=RED)
    hline(d, 102, weight=2)

def draw_big_numbers(d, y0):
    h = 44
    cw = CW // 6
    for i, (num, label) in enumerate(BIG_NUMBERS):
        x = MX + i * cw
        d.text((x + 2, y0), num, font=load_font(SERIF_B, 25), fill=RED_DK)
        draw_wrapped(d, x + 2, y0 + 30, label, load_font(SANS, 10), DECK, cw - 8, max_lines=1)
        if i:
            d.line([(x, y0 + 2), (x, y0 + h - 4)], fill=(200, 194, 178), width=1)
    hline(d, y0 + h + 4, weight=1)

def draw_region_bar(d, y0):
    h = 18
    x = MX
    total = sum(c for _, c, _ in REGIONS)
    for name, count, color in REGIONS:
        w = int(CW * count / total)
        d.rectangle([x, y0, x + w - 1, y0 + h], fill=color)
        f = load_font(SANS_B, 9)
        label = f"{name} {count}"
        if d.textlength(label, font=f) <= w - 6:
            d.text((x + 3, y0 + 4), label, font=f, fill=(255, 255, 255))
        else:
            t = str(count)
            d.text((x + (w - d.textlength(t, font=f)) / 2, y0 + 4), t, font=f, fill=(255, 255, 255))
        x += w

def draw_utc_strip(d, y0):
    h = 20
    d.rectangle([MX, y0, MX + CW, y0 + h], fill=NAVY)
    x = MX + 8
    d.text((x, y0 + 4), "SUNDAY IN UTC", font=load_font(SANS_B, 11), fill=(255, 255, 255))
    x += d.textlength("SUNDAY IN UTC", font=load_font(SANS_B, 11)) + 14
    fb = load_font(SANS_B, 11)
    fr = load_font(SANS, 11)
    for i, (t, label) in enumerate(UTC_EVENTS):
        if i:
            d.text((x, y0 + 4), "·", font=fr, fill=NAVY_SUB)
            x += d.textlength("·", font=fr) + 8
        d.text((x, y0 + 4), t, font=fb, fill=(240, 200, 60))
        x += d.textlength(t, font=fb) + 5
        d.text((x, y0 + 4), label, font=fr, fill=(255, 255, 255))
        x += d.textlength(label, font=fr) + 10

def kicker_row(d, s, x, y, w):
    """Numbered disc + REGION · BEAT + badge; returns y after the row."""
    num_disc(d, x + 9, y + 7, s["n"])
    kx = x + 22
    kicker = f"{s['region']} · {s['beat']}"
    kf = load_font(SANS_B, 10)
    # shrink kicker if it would collide with the badge
    bw = int(d.textlength(s["badge"], font=load_font(SANS_B, 9))) + 10
    max_kw = w - 22 - bw - 6
    while d.textlength(kicker, font=kf) > max_kw and len(kicker) > 12:
        kicker = kicker[:-2]
    d.text((kx, y + 3), kicker, font=kf, fill=RED)
    badge(d, x + w - bw - 2, y + 1, s["badge"])
    return y + 15

def draw_hero(d, s, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=(200, 194, 178), width=1)
    SCENES[s["scene"]](d, x + 1, y + 1, w - 2, 84)
    d.line([(x + 1, y + 85), (x + w - 1, y + 85)], fill=(200, 194, 178), width=1)
    yy = y + 92
    yy = kicker_row(d, s, x + 2, yy, w - 4)
    yy += 2
    yy = draw_wrapped(d, x + 8, yy, s["head"], load_font(SERIF_B, 21), INK, w - 16, max_lines=2)
    yy += 2
    yy = draw_wrapped(d, x + 8, yy, s["deck"], load_font(SANS, 11), DECK, w - 16, max_lines=2)
    yy += 4
    d.line([(x + 8, yy), (x + w - 8, yy)], fill=(220, 214, 198), width=1)
    yy += 4
    draw_wrapped(d, x + 8, yy, s["why"], load_font(SANS, 10), DECK, w - 16, max_lines=1)
    # data strip + sources are bottom-anchored, so short heroes have no
    # dead white space at the foot of the box
    d.line([(x + 8, y + h - 34), (x + w - 8, y + h - 34)], fill=(220, 214, 198), width=1)
    df = load_font(SANS_B, 10)
    d.text((x + 8, y + h - 30), s["data"], font=df, fill=INK)
    sf = load_font(SANS, 9)
    d.text((x + 8, y + h - 15), "Sources: " + s["src"], font=sf, fill=GREY)

def draw_pictured_card(d, s, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=(200, 194, 178), width=1)
    SCENES[s["scene"]](d, x + 1, y + 1, w - 2, 36)
    d.line([(x + 1, y + 37), (x + w - 1, y + 37)], fill=(200, 194, 178), width=1)
    yy = y + 42
    # region-only kicker + badge (the beat would truncate ugly)
    num_disc(d, x + 2 + 9, yy + 7, s["n"])
    kf = load_font(SANS_B, 10)
    d.text((x + 24, yy + 3), s["region"], font=kf, fill=RED)
    bw = int(d.textlength(s["badge"], font=load_font(SANS_B, 9))) + 10
    badge(d, x + w - bw - 2, yy + 1, s["badge"])
    yy += 16
    yy = draw_wrapped(d, x + 6, yy, s["head"], load_font(SERIF_B, 13), INK, w - 12, max_lines=2)
    yy += 1
    yy = draw_wrapped(d, x + 6, yy, s["brief"], load_font(SANS, 10), DECK, w - 12, max_lines=2)
    sf = load_font(SANS, 8)
    d.text((x + 6, y + h - 12), s["src"], font=sf, fill=GREY)

def draw_also(d, x, y, w):
    """Numbered continuation list 14-50, three columns."""
    tf = load_font(SANS_B, 12)
    d.text((x, y), "ALSO ON SUNDAY 29 NOVEMBER — 37 MORE DATED STORIES", font=tf, fill=RED)
    items = STORIES[13:]
    cols, rows = 3, 13
    col_w = w // cols
    rf = load_font(SANS, 9)
    bf = load_font(SANS_B, 9)
    for ci in range(cols):
        for ri in range(rows):
            idx = ci * rows + ri
            if idx >= len(items):
                break
            s = items[idx]
            iy = y + 20 + ri * 14
            ix = x + ci * col_w
            num = f"{s['n']}"
            d.text((ix, iy), num, font=bf, fill=RED)
            tx = ix + d.textlength(num + " ", font=bf)
            short_src = s['src'].split(',')[0].strip()
            if short_src == "29 Nov reports":
                short_src = "reports"
            line = f"{s['brief']} ({short_src})"
            max_w = col_w - (tx - ix) - 4
            while d.textlength(line, font=rf) > max_w and " " in line:
                line = line.rsplit(" ", 1)[0]
            d.text((tx, iy), line, font=rf, fill=INK)

def draw_map_box(d, x, y, w, h):
    tf = load_font(SANS_B, 12)
    d.text((x, y), "WHERE IT HAPPENED", font=tf, fill=INK)
    d.text((x + w - d.textlength("pins = pictured stories 1–13", font=load_font(SANS, 9)), y + 2),
           "pins = pictured stories 1–13", font=load_font(SANS, 9), fill=GREY)
    my = y + 18
    mh = h - 18 - 45
    draw_map(d, x, my, w, mh)
    d.rectangle([x, my, x + w, my + mh], outline=(200, 194, 178), width=1)
    # pin legend, three lines
    lf = load_font(SANS, 8)
    names = {1: "Kyiv", 2: "Madrid", 3: "Hormuz", 4: "Taipei", 5: "Bern", 6: "London",
             7: "Beijing", 8: "Jerusalem", 9: "Wellington", 10: "Riyadh", 11: "Hormuz",
             12: "Canaveral", 13: "Dongfeng"}
    line1 = "  ".join(f"{i} {names[i]}" for i in range(1, 6))
    line2 = "  ".join(f"{i} {names[i]}" for i in range(6, 10))
    line3 = "  ".join(f"{i} {names[i]}" for i in range(10, 14))
    ly = my + mh + 5
    d.text((x, ly), line1, font=lf, fill=GREY)
    d.text((x, ly + 11), line2, font=lf, fill=GREY)
    d.text((x, ly + 22), line3, font=lf, fill=GREY)

def draw_date_check(d, y0):
    lf = load_font(SANS_B, 11)
    lw = int(d.textlength("DATE CHECK", font=lf)) + 14
    d.rectangle([MX, y0, MX + lw, y0 + 18], fill=RED)
    d.text((MX + 7, y0 + 3), "DATE CHECK", font=lf, fill=(255, 255, 255))
    tf = load_font(SANS, 11)
    tx = MX + lw + 8
    draw_wrapped(d, tx, y0 + 1, DATE_CHECK, tf, INK, MX + CW - tx, max_lines=3)

def draw_legend(d, y0):
    x = MX
    for label in ("OFFICIAL", "CONFIRMED", "REPORTED", "CLAIM"):
        x += badge(d, x, y0, label)
        x += 4
        f = load_font(SANS, 9)
        desc = {"OFFICIAL": "an authority's own word",
                "CONFIRMED": "two or more outlets",
                "REPORTED": "one named outlet",
                "CLAIM": "one side's word, unverified"}[label]
        d.text((x, y0 + 2), desc, font=f, fill=GREY)
        x += d.textlength(desc, font=f) + 12
    f = load_font(SANS, 9)
    tail = "Scenes are drawings, not photographs · Times are UTC"
    d.text((MX + CW - d.textlength(tail, font=f), y0 + 2), tail, font=f, fill=GREY)

def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, 5], fill=INK)
    draw_masthead(d)
    draw_big_numbers(d, 108)
    draw_region_bar(d, 158)
    draw_utc_strip(d, 182)
    # heroes: 3 columns, 240 tall
    hy = 208
    hw = 325
    for i, s in enumerate(STORIES[:3]):
        draw_hero(d, s, MX + i * (hw + 8), hy, hw, 240)
    # pictured cards: 2 rows x 5, 124 tall
    cw = 192
    for r in range(2):
        for c in range(5):
            s = STORIES[3 + r * 5 + c]
            draw_pictured_card(d, s, MX + c * (cw + 8), 456 + r * 128, cw, 124)
    # map + also list
    draw_map_box(d, MX, 716, 300, 176)
    draw_also(d, MX + 312, 716, CW - 312)
    draw_date_check(d, 912)
    draw_legend(d, 960)
    hline(d, 984, weight=1)
    f = load_font(SANS, 10)
    foot = "50 stories · 11 regions · 13 drawn scenes · All stories first reported Sunday 29 November 2026"
    d.text(((W - d.textlength(foot, font=f)) / 2, 992), foot, font=f, fill=GREY)
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="cand-r7.png")
    args = ap.parse_args()
    img = render()
    img.save(args.out)
    print(f"wrote {args.out}: {img.size}, {os.path.getsize(args.out)} bytes")

if __name__ == "__main__":
    main()
