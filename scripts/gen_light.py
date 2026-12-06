"""Light grid style carousel renderer (1080x1350 PNGs).

Usage: python3 gen_light.py spec.json out_dir
spec = {"handle": "@daryn.adilkhannn", "name": "Дарын Әділхан | Таргетолог",
        "slides": [{"type": "cover"|"point"|"cta", "kicker", "accent", "title", "body", "keyword"}]}
"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
BG = (243, 243, 245)
GRID = (229, 229, 233)
BLUE = (70, 112, 232)
DARK = (38, 38, 42)
GREY = (120, 120, 130)
WHITE = (255, 255, 255)
F = "/usr/share/fonts/opentype/inter/"
SX = 0.74  # horizontal squeeze for condensed display titles
M = 90


def font(name, size):
    return ImageFont.truetype(F + name, size)


def wrap(draw, text, fnt, maxw, sx=1.0):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=fnt) * sx <= maxw:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def cond_line(im, x, y, text, fnt, fill, sx=SX):
    d = ImageDraw.Draw(im)
    w = int(d.textlength(text, font=fnt)) + 20
    h = int(fnt.size * 1.35)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((0, int(fnt.size * 0.1)), text, font=fnt, fill=255)
    mask = mask.resize((max(1, int(w * sx)), h), Image.LANCZOS)
    im.paste(Image.new("RGB", mask.size, fill), (x, y - int(fnt.size * 0.1)), mask)


def cond_block(im, x, y, text, size, fill, maxw, maxlines, gap=1.06, minsize=60, maxh=None):
    d = ImageDraw.Draw(im)
    text = text.upper()
    s = size
    while True:
        f = font("Inter-Black.otf", s)
        lines = wrap(d, text, f, maxw, SX)
        widest = max(d.textlength(l, font=f) * SX for l in lines)
        ok = len(lines) <= maxlines and widest <= maxw and (maxh is None or len(lines) * s * gap <= maxh)
        if ok or s <= minsize:
            break
        s -= 4
    for ln in lines:
        cond_line(im, x, y, ln, f, fill)
        y += int(s * gap)
    return y


def block(d, x, y, text, fnt, fill, maxw, gap=1.35):
    for ln in wrap(d, text, fnt, maxw):
        d.text((x, y), ln, font=fnt, fill=fill)
        y += int(fnt.size * gap)
    return y


def pill(d, x, y, text, size=34, fill=BLUE):
    f = font("Inter-Bold.otf", size)
    tw = d.textlength(text, font=f)
    h = int(size * 2)
    d.rounded_rectangle((x, y, x + tw + 64, y + h), h // 2, fill=fill)
    d.text((x + 32, y + (h - size) // 2 - 4), text, font=f, fill=WHITE)
    return y + h


def base(spec, i, n):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    step = 60
    for gx in range(0, W, step):
        d.line((gx, 0, gx, H), fill=GRID, width=2)
    for gy in range(0, H, step):
        d.line((0, gy, W, gy), fill=GRID, width=2)
    # footer: avatar circle + handle + name, page counter
    fy = H - 170
    av = spec.get("avatar")
    if av and not os.path.isabs(av):
        av = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", av)
    if av and os.path.exists(av):
        S = 4
        a = Image.open(av).convert("RGB").resize((84 * S, 84 * S), Image.LANCZOS)
        mk = Image.new("L", a.size, 0)
        ImageDraw.Draw(mk).ellipse((0, 0, 84 * S - 1, 84 * S - 1), fill=255)
        a = a.resize((84, 84), Image.LANCZOS)
        mk = mk.resize((84, 84), Image.LANCZOS)
        im.paste(a, (M, fy), mk)
        d.ellipse((M - 1, fy - 1, M + 85, fy + 85), outline=WHITE, width=3)
    else:
        d.ellipse((M, fy, M + 84, fy + 84), fill=DARK)
        lf = font("Inter-Black.otf", 44)
        letter = spec.get("handle", "@D").lstrip("@")[:1].upper()
        lw = d.textlength(letter, font=lf)
        d.text((M + 42 - lw / 2, fy + 14), letter, font=lf, fill=WHITE)
    d.text((M + 108, fy + 8), spec.get("handle", ""), font=font("Inter-SemiBold.otf", 30), fill=DARK)
    d.text((M + 108, fy + 48), spec.get("name", ""), font=font("Inter-Medium.otf", 26), fill=GREY)
    a, b = f"{i:02d}", f" / {n:02d}"
    af, bf = font("Inter-Bold.otf", 34), font("Inter-Medium.otf", 34)
    bw = d.textlength(b, font=bf)
    aw = d.textlength(a, font=af)
    d.text((W - M - bw, fy + 22), b, font=bf, fill=(170, 170, 180))
    d.text((W - M - bw - aw, fy + 22), a, font=af, fill=DARK)
    return im, d


def resolve(path):
    if path and not os.path.isabs(path):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", path)
    return path


def shot(im, path, top, bottom, maxw):
    """Paste a screenshot centered in the box [top, bottom], rounded corners + border."""
    src = Image.open(resolve(path)).convert("RGB")
    bh = bottom - top
    sc = min(maxw / src.width, bh / src.height)
    w, h = int(src.width * sc), int(src.height * sc)
    src = src.resize((w, h), Image.LANCZOS)
    x, y = (W - w) // 2, top + (bh - h) // 2
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 4, y - 4, x + w + 4, y + h + 4), 30, fill=GRID)
    mk = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mk).rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=255)
    im.paste(src, (x, y), mk)


def render(spec, out):
    os.makedirs(out, exist_ok=True)
    slides = spec["slides"]
    n = spec.get("total", len(slides))  # total can include a video slide added later
    maxw = W - 2 * M
    paths = []
    for i, s in enumerate(slides, 1):
        im, d = base(spec, i, n)
        t = s.get("type", "point")
        if t == "cover":
            y = pill(d, M, 120, s.get("kicker", "ТАРГЕТ")) + 80
            if s.get("accent"):
                y = cond_block(im, M, y, s["accent"], 200, BLUE, maxw, 1) + 30
            lim = 640 if s.get("image") else 1020
            y = cond_block(im, M, y, s["title"], 140, DARK, maxw, 4, maxh=lim - y - (110 if s.get("body") else 0)) + 36
            if s.get("body"):
                y = block(d, M, y, s["body"], font("Inter-Medium.otf", 38), GREY, maxw)
            if s.get("image"):
                shot(im, s["image"], y + 30, H - 320, maxw)
            hint = "Жылжытыңыз  →"
            if s.get("image"):
                hint = ""
            hf = font("Inter-Bold.otf", 34)
            d.text((W - M - d.textlength(hint, font=hf), H - 290), hint, font=hf, fill=BLUE)
        elif t == "point":
            y = pill(d, M, 120, s.get("kicker", "")) + 70
            y = cond_block(im, M, y, s["title"], 140, DARK, maxw, 3, maxh=440) + 40
            bf = font("Inter-Medium.otf", 42)
            lines = wrap(d, s.get("body", ""), bf, maxw - 100)
            ch = len(lines) * int(42 * 1.4) + 100
            d.rounded_rectangle((M, y, W - M, y + ch), 36, fill=WHITE, outline=GRID, width=2)
            d.rounded_rectangle((M, y, M + 12, y + ch), 6, fill=BLUE)
            block(d, M + 56, y + 50, s.get("body", ""), bf, DARK, maxw - 100, gap=1.4)
        elif t == "image":
            y = pill(d, M, 120, s.get("kicker", "")) + 60
            y = cond_block(im, M, y, s["title"], 120, DARK, maxw, 2, maxh=260) + 20
            if s.get("body"):
                y = block(d, M, y, s["body"], font("Inter-Medium.otf", 36), GREY, maxw) + 10
            shot(im, s["image"], y + 20, H - 210, maxw)
        else:  # cta
            y = pill(d, M, 120, s.get("kicker", "ТЕГІН")) + 70
            y = cond_block(im, M, y, s["title"], 130, DARK, maxw, 4, maxh=500) + 40
            kf = font("Inter-Black.otf", 110)
            kw = d.textlength(s.get("keyword", ""), font=kf) * SX
            d.rounded_rectangle((M, y, M + kw + 110, y + 170), 36, fill=BLUE)
            cond_line(im, M + 55, y + 26, s.get("keyword", ""), kf, WHITE)
            y += 210
            block(d, M, y, s.get("body", ""), font("Inter-Medium.otf", 36), GREY, maxw)
        p = os.path.join(out, f"slide_{i:02d}.png")
        im.save(p)
        paths.append(p)
        print(p)
    return paths


if __name__ == "__main__":
    render(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
