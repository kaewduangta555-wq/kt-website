#!/usr/bin/env python3
"""Generate 1200x630 cover images (JPG + WebP) for Knowledge Center articles.

Reads the "cover" block in each content/knowledge/articles/*.html front matter:
  "cover": {"lines": ["line 1", "line 2"], "sub": "subtitle", "icon": "sprinkler|vesda|hybrid|wireless|addressable|conventional"}
Writes images/knowledge/<slug>.jpg and .webp.

Needs: pip install pillow cairocffi   (Pillow built with libraqm for Thai shaping)
Usage: python3 tools/make_covers.py [slug ...]   (no arguments = all articles)
"""
import json
import math
import re
import sys
from pathlib import Path

import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
OUT = ROOT / "images" / "knowledge"
W, H = 1200, 630
NIGHT, NIGHT2 = (0x15 / 255, 0x1C / 255, 0x25 / 255), (0x1E / 255, 0x28 / 255, 0x33 / 255)
YEL = (0xFE / 255, 0xCC / 255, 0x02 / 255)
RED = (0xE5 / 255, 0x48 / 255, 0x4D / 255)
BLUE = (0x4A / 255, 0xA8 / 255, 0xE8 / 255)
WHITE = (0.91, 0.93, 0.95)
MUTED = (0.66, 0.71, 0.76)
CAT_COLORS = {"fire-alarm": "#D93A3A", "fire-protection": "#C2560C"}
CAT_NAMES = {"fire-alarm": "ระบบแจ้งเหตุเพลิงไหม้", "fire-protection": "ระบบป้องกันอัคคีภัย"}


def rr(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def node(c, x, y, r=16, fill=WHITE, ring=None):
    c.arc(x, y, r, 0, 2 * math.pi)
    c.set_source_rgb(*fill)
    c.fill()
    if ring:
        c.arc(x, y, r + 7, 0, 2 * math.pi)
        c.set_source_rgba(*ring, 0.35)
        c.set_line_width(3)
        c.stroke()


def panel(c, x, y, w, h, screen=True):
    rr(c, x, y, w, h, 14)
    c.set_source_rgb(0.84, 0.18, 0.2)
    c.fill()
    if screen:
        rr(c, x + 18, y + 18, w - 36, h * 0.38, 6)
        c.set_source_rgb(0.08, 0.12, 0.16)
        c.fill()


# ------------------------------------------------------------------ icons (drawn in a 440x440 box at ox, oy)
def icon_sprinkler(c, ox, oy):
    c.set_source_rgb(*MUTED)
    c.rectangle(ox, oy + 40, 440, 26)
    c.fill()
    c.rectangle(ox + 205, oy + 66, 30, 56)
    c.fill()
    c.set_source_rgb(*WHITE)
    c.move_to(ox + 190, oy + 122); c.line_to(ox + 250, oy + 122); c.line_to(ox + 240, oy + 150); c.line_to(ox + 200, oy + 150); c.close_path(); c.fill()
    c.set_line_width(6)
    c.move_to(ox + 205, oy + 150); c.line_to(ox + 212, oy + 210); c.stroke()
    c.move_to(ox + 235, oy + 150); c.line_to(ox + 228, oy + 210); c.stroke()
    rr(c, ox + 211, oy + 156, 18, 44, 9)
    c.set_source_rgb(*RED)
    c.fill()
    c.set_source_rgb(*WHITE)
    c.rectangle(ox + 170, oy + 210, 100, 10)
    c.fill()
    c.set_source_rgba(*BLUE, 0.9)
    c.set_line_width(5)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(-5, 6):
        a = math.radians(90 + i * 13)
        for j, (r0, r1) in enumerate([(40, 70), (95, 125), (150, 180)]):
            sx, sy = ox + 220 + math.cos(a) * r0 * 1.25, oy + 222 + math.sin(a) * r0
            ex, ey = ox + 220 + math.cos(a) * r1 * 1.25, oy + 222 + math.sin(a) * r1
            c.move_to(sx, sy); c.line_to(ex, ey)
    c.stroke()


def icon_vesda(c, ox, oy):
    c.set_source_rgb(*MUTED)
    c.rectangle(ox, oy + 50, 440, 20)
    c.fill()
    c.rectangle(ox + 400, oy + 50, 20, 200)
    c.fill()
    for i in range(6):
        x = ox + 30 + i * 62
        c.set_source_rgb(*NIGHT)
        c.arc(x, oy + 70, 5, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*WHITE, 0.6)
        c.set_line_width(3)
        for k in range(3):
            y = oy + 100 + k * 26
            c.move_to(x - 9, y + 10); c.line_to(x, y); c.line_to(x + 9, y + 10)
        c.stroke()
    rr(c, ox + 290, oy + 250, 150, 170, 16)
    c.set_source_rgb(*WHITE)
    c.fill()
    rr(c, ox + 310, oy + 272, 110, 46, 6)
    c.set_source_rgb(*NIGHT)
    c.fill()
    for k, col in enumerate([(0.2, 0.75, 0.35), YEL, (0.95, 0.55, 0.1), RED]):
        c.set_source_rgb(*col)
        c.arc(ox + 322 + k * 28, oy + 345, 9, 0, 2 * math.pi)
        c.fill()
    c.set_source_rgb(*RED)
    c.set_line_width(4)
    c.move_to(ox + 316, oy + 295); c.line_to(ox + 414, oy + 295); c.stroke()
    c.set_source_rgba(0.5, 0.55, 0.6, 0.5)
    for i, (x, y, r) in enumerate([(120, 330, 40), (175, 290, 30), (90, 260, 26), (210, 350, 22)]):
        c.arc(ox + x, oy + y, r, 0, 2 * math.pi)
        c.fill()


def icon_wireless(c, ox, oy, mesh=True):
    pts = [(220, 200), (80, 110), (360, 100), (70, 320), (370, 330), (220, 400)]
    c.set_source_rgba(*WHITE, 0.45)
    c.set_line_width(3)
    c.set_dash([10, 9])
    links = [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (1, 3), (2, 4), (3, 5), (4, 5), (1, 2)] if mesh else [(0, i) for i in range(1, 6)]
    for a, b in links:
        c.move_to(ox + pts[a][0], oy + pts[a][1]); c.line_to(ox + pts[b][0], oy + pts[b][1])
    c.stroke()
    c.set_dash([])
    rr(c, ox + 180, oy + 160, 80, 80, 14)
    c.set_source_rgb(*YEL)
    c.fill()
    c.set_source_rgb(*NIGHT)
    c.set_line_width(5)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for r in (12, 24):
        c.arc(ox + 220, oy + 214, r, math.radians(220), math.radians(320)); c.stroke()
    c.arc(ox + 220, oy + 214, 4, 0, 2 * math.pi); c.fill()
    for x, y in pts[1:]:
        node(c, ox + x, oy + y, 22, WHITE, BLUE)
        c.set_source_rgb(*RED)
        c.arc(ox + x, oy + y, 6, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*BLUE, 0.8)
    c.set_line_width(4)
    for r in (40, 60, 80):
        c.arc(ox + 360, oy + 100, r, math.radians(250), math.radians(340)); c.stroke()


def icon_hybrid(c, ox, oy):
    panel(c, ox, oy + 150, 120, 150)
    c.set_source_rgb(*WHITE)
    c.set_line_width(6)
    c.move_to(ox + 120, oy + 190); c.line_to(ox + 230, oy + 190); c.line_to(ox + 230, oy + 60); c.line_to(ox + 120, oy + 60); c.line_to(ox + 60, oy + 60); c.line_to(ox + 60, oy + 150)
    c.stroke()
    for x in (150, 200):
        node(c, ox + x, oy + 60, 16)
    node(c, ox + 230, oy + 125, 16)
    rr(c, ox + 205, oy + 260, 54, 54, 10)
    c.set_source_rgb(*YEL)
    c.fill()
    c.set_source_rgb(*WHITE)
    c.move_to(ox + 120, oy + 270); c.line_to(ox + 205, oy + 287); c.stroke()
    c.set_source_rgba(*BLUE, 0.85)
    c.set_line_width(4)
    for r in (40, 62, 84):
        c.arc(ox + 259, oy + 287, r, math.radians(-50), math.radians(50)); c.stroke()
    for x, y in [(370, 200), (400, 300), (360, 395)]:
        node(c, ox + x, oy + y, 22, WHITE, BLUE)
        c.set_source_rgb(*RED); c.arc(ox + x, oy + y, 6, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*WHITE, 0.45); c.set_line_width(3); c.set_dash([9, 8])
    c.move_to(ox + 300, oy + 270); c.line_to(ox + 348, oy + 212); c.move_to(ox + 310, oy + 295); c.line_to(ox + 378, oy + 300); c.move_to(ox + 300, oy + 320); c.line_to(ox + 345, oy + 380)
    c.stroke(); c.set_dash([])


def icon_addressable(c, ox, oy):
    panel(c, ox, oy + 140, 150, 170)
    c.set_source_rgb(*YEL)
    c.set_line_width(4)
    for k in range(3):
        c.move_to(ox + 34, oy + 172 + k * 14); c.line_to(ox + 34 + (90 - k * 22), oy + 172 + k * 14)
    c.stroke()
    c.set_source_rgb(*WHITE)
    c.set_line_width(6)
    c.move_to(ox + 150, oy + 180)
    c.line_to(ox + 410, oy + 180); c.line_to(ox + 410, oy + 400); c.line_to(ox + 190, oy + 400); c.line_to(ox + 190, oy + 280); c.line_to(ox + 150, oy + 280)
    c.stroke()
    for i, (x, y) in enumerate([(230, 180), (320, 180), (410, 260), (410, 340), (320, 400), (230, 400)]):
        node(c, ox + x, oy + y, 22, WHITE)
        if i == 1:  # the device the '202' bubble points at is in alarm
            node(c, ox + x, oy + y, 22, RED, RED)
    c.set_source_rgb(*YEL)
    rr(c, ox + 260, oy + 60, 120, 64, 12)
    c.fill()
    c.set_source_rgb(*YEL)
    c.move_to(ox + 300, oy + 124); c.line_to(ox + 320, oy + 150); c.line_to(ox + 330, oy + 124); c.close_path(); c.fill()
    rr(c, ox + 360, oy + 290, 26, 26, 4)
    c.set_source_rgb(*BLUE); c.fill()


def icon_conventional(c, ox, oy):
    panel(c, ox, oy + 110, 140, 220, screen=False)
    for k, col in enumerate([(0.2, 0.75, 0.35), RED, YEL]):
        c.set_source_rgb(*col)
        c.arc(ox + 40, oy + 150 + k * 34, 10, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(1, 1, 1, 0.7)
        c.rectangle(ox + 60, oy + 145 + k * 34, 56, 10); c.fill()
    for z, y in enumerate([140, 240, 340]):
        c.set_source_rgb(*WHITE)
        c.set_line_width(5)
        c.move_to(ox + 140, oy + y); c.line_to(ox + 370, oy + y); c.stroke()
        for x in (200, 270, 340):
            alarm = (z == 1 and x == 270)
            node(c, ox + x, oy + y, 18, RED if alarm else WHITE, RED if alarm else None)
        c.set_source_rgb(*YEL)
        c.set_line_width(4)
        c.move_to(ox + 370, oy + y)
        for i in range(6):
            c.line_to(ox + 378 + i * 8, oy + y + (-10 if i % 2 == 0 else 10))
        c.line_to(ox + 430, oy + y)
        c.stroke()


ICONS = {"sprinkler": icon_sprinkler, "vesda": icon_vesda, "wireless": icon_wireless, "hybrid": icon_hybrid,
         "addressable": icon_addressable, "conventional": icon_conventional}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render(meta):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    c.set_source_rgb(*NIGHT)
    c.paint()
    c.set_source_rgba(1, 1, 1, 0.035)
    c.set_line_width(1)
    for x in range(0, W, 40):
        c.move_to(x + 0.5, 0); c.line_to(x + 0.5, H)
    for y in range(0, H, 40):
        c.move_to(0, y + 0.5); c.line_to(W, y + 0.5)
    c.stroke()
    g = cairo.RadialGradient(960, 330, 40, 960, 330, 420)
    g.add_color_stop_rgba(0, *NIGHT2, 1)
    g.add_color_stop_rgba(1, *NIGHT, 0)
    c.set_source(g)
    c.paint()
    c.set_source_rgb(*YEL)
    c.rectangle(0, H - 10, W, 10)
    c.fill()
    ICONS[meta["cover"]["icon"]](c, 720, 110)
    surf.flush()
    img = Image.frombuffer("RGBA", (W, H), bytes(surf.get_data()), "raw", "BGRA", 0, 1).convert("RGB")

    d = ImageDraw.Draw(img)
    layout = ImageFont.Layout.RAQM
    f_chip = ImageFont.truetype(str(FONTS / "IBMPlexSansThai-SemiBold.ttf"), 26, layout_engine=layout)
    f_sub = ImageFont.truetype(str(FONTS / "IBMPlexSansThai-SemiBold.ttf"), 30, layout_engine=layout)
    f_brand = ImageFont.truetype(str(FONTS / "BaiJamjuree-Bold.ttf"), 28, layout_engine=layout)
    cat = meta["category"]
    chip = CAT_NAMES[cat]
    tw = d.textlength(chip, font=f_chip)
    d.rounded_rectangle((70, 70, 70 + tw + 40, 70 + 50), radius=25, fill=hex_rgb(CAT_COLORS[cat]))
    d.text((90, 95), chip, font=f_chip, fill=(255, 255, 255), anchor="lm")
    lines = meta["cover"]["lines"]
    size = 84
    f_title = ImageFont.truetype(str(FONTS / "BaiJamjuree-Bold.ttf"), size, layout_engine=layout)
    while max(d.textlength(l, font=f_title) for l in lines) > 640 and size > 50:
        size -= 2
        f_title = ImageFont.truetype(str(FONTS / "BaiJamjuree-Bold.ttf"), size, layout_engine=layout)
    y = 160
    for i, line in enumerate(lines):
        d.text((70, y), line, font=f_title, fill=(255, 255, 255) if i == 0 else (254, 204, 2))
        y += int(size * 1.32)
    sub = meta["cover"].get("sub", "")
    if sub:
        d.text((72, y + 14), sub, font=f_sub, fill=(169, 182, 195))
    d.text((70, H - 66), "เกษรถาวร · ศูนย์ความรู้งานระบบอาคาร", font=f_brand, fill=(232, 237, 242), anchor="ls")
    if meta["cover"]["icon"] == "addressable":  # address number in the speech bubble
        d.text((720 + 320, 110 + 92), "202", font=f_brand, fill=(21, 28, 37), anchor="mm")
    return img


def load_meta(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"---\s*\n(.*?)\n---\s*\n", raw, re.S)
    return json.loads(m.group(1))


def main():
    if not features.check("raqm"):
        sys.exit("Pillow needs libraqm for correct Thai text shaping.")
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = set(sys.argv[1:])
    for p in sorted((ROOT / "content" / "knowledge" / "articles").glob("*.html")):
        meta = load_meta(p)
        if wanted and meta["slug"] not in wanted:
            continue
        img = render(meta)
        img.save(OUT / f"{meta['slug']}.jpg", quality=84, progressive=True)
        img.save(OUT / f"{meta['slug']}.webp", quality=80, method=4)
        print("cover:", meta["slug"])


if __name__ == "__main__":
    main()
