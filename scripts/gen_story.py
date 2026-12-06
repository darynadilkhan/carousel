"""Instagram stories (1080x1920) + highlight covers in the light grid style.

Usage: python3 gen_story.py stories.json out_dir
spec = {"handle", "name", "avatar", "scale": source-coords multiplier,
        "stories": [{"src", "crop": [x0,y0,x1,y1], "kicker", "title", "body", "blur": [[x0,y0,x1,y1],...]}],
        "covers": [{"label", "glyph"}]}
"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_light as L

SW, SH = 1080, 1920
M = 90


def grid(im):
    d = ImageDraw.Draw(im)
    for gx in range(0, im.width, 60):
        d.line((gx, 0, gx, im.height), fill=L.GRID, width=2)
    for gy in range(0, im.height, 60):
        d.line((0, gy, im.width, gy), fill=L.GRID, width=2)
    return d


def footer(im, spec, y):
    d = ImageDraw.Draw(im)
    av = L.resolve(spec.get("avatar"))
    S = 4
    a = Image.open(av).convert("RGB").resize((84 * S, 84 * S), Image.LANCZOS)
    mk = Image.new("L", a.size, 0)
    ImageDraw.Draw(mk).ellipse((0, 0, 84 * S - 1, 84 * S - 1), fill=255)
    im.paste(a.resize((84, 84), Image.LANCZOS), (M, y), mk.resize((84, 84), Image.LANCZOS))
    d.ellipse((M - 1, y - 1, M + 85, y + 85), outline=L.WHITE, width=3)
    d.text((M + 108, y + 8), spec["handle"], font=L.font("Inter-SemiBold.otf", 30), fill=L.DARK)
    d.text((M + 108, y + 48), spec["name"], font=L.font("Inter-Medium.otf", 26), fill=L.GREY)


def story(spec, s, path):
    im = Image.new("RGB", (SW, SH), L.BG)
    d = grid(im)
    maxw = SW - 2 * M
    y = L.pill(d, M, 230, s.get("kicker", "КЕЙС")) + 50
    y = L.cond_block(im, M, y, s["title"], 130, L.DARK, maxw, 2, maxh=280) + 16
    if s.get("body"):
        y = L.block(d, M, y, s["body"], L.font("Inter-Medium.otf", 38), L.GREY, maxw) + 6
    k = spec.get("scale", 1.0)
    src = Image.open(s["src"]).convert("RGB")
    c = [int(v * k) for v in s.get("crop", [0, 0, 1, 1])]
    for b in s.get("blur", []):
        bb = tuple(int(v * k) for v in b)
        src.paste(src.crop(bb).filter(ImageFilter.GaussianBlur(14)), bb[:2])
    tmp = path + ".src.png"
    if s.get("crops"):  # several clean pieces stacked vertically (drops busy backgrounds)
        parts = [src.crop([int(v * k) for v in r]) for r in s["crops"]]
        gap = 24
        w = max(p.width for p in parts)
        canvas = Image.new("RGB", (w, sum(p.height for p in parts) + gap * (len(parts) - 1)), (255, 255, 255))
        yy = 0
        for p in parts:
            canvas.paste(p, ((w - p.width) // 2, yy))
            yy += p.height + gap
        canvas.save(tmp)
    else:
        src.crop(c).save(tmp)
    L.shot(im, tmp, y + 30, SH - 300, maxw)
    os.remove(tmp)
    footer(im, spec, SH - 250)
    im.save(path)


def cover(c, path):
    im = Image.new("RGB", (SW, SH), L.BG)
    grid(im)
    d = ImageDraw.Draw(im)
    r = 330
    cx, cy = SW // 2, SH // 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=L.BLUE)
    text = c["label"].upper()
    f = L.font("Inter-Black.otf", 150)
    while d.textlength(text, font=f) * L.SX > 2 * r - 120:
        f = L.font("Inter-Black.otf", f.size - 6)
    w = d.textlength(text, font=f) * L.SX
    L.cond_line(im, int(cx - w / 2), int(cy - f.size * 0.62), text, f, L.WHITE)
    im.save(path)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for i, s in enumerate(spec["stories"], 1):
        p = os.path.join(out, f"story_{i:02d}.png")
        story(spec, s, p)
        print(p)
    for i, c in enumerate(spec.get("covers", []), 1):
        p = os.path.join(out, f"cover_{i:02d}.png")
        cover(c, p)
        print(p)
