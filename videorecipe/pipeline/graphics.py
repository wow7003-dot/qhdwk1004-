"""2D graphics: overlay PNGs (transparent) and full-frame cards, drawn with Pillow."""
import json
from PIL import Image, ImageDraw, ImageFont

from .common import H, W, Project, font_path

NAVY = (20, 33, 61)
NAVY_2 = (33, 52, 92)
GOLD = (224, 176, 74)
WHITE = (255, 255, 255)
MUTED = (190, 200, 220)
PANEL = (14, 24, 46, 225)

_fonts: dict = {}


def font(size: int) -> ImageFont.FreeTypeFont:
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(font_path(), size)
    return _fonts[size]


def text_w(draw, text, f):
    l, t, r, b = draw.textbbox((0, 0), text, font=f)
    return r - l


def wrap(draw, text, f, max_w):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if text_w(draw, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def blank(opaque=False):
    if opaque:
        img = Image.new("RGBA", (W, H), NAVY + (255,))
        d = ImageDraw.Draw(img)
        for y in range(H):  # soft vertical gradient
            k = y / H
            c = tuple(int(NAVY[i] * (1 - k) + NAVY_2[i] * k) for i in range(3))
            d.line([(0, y), (W, y)], fill=c + (255,))
        return img
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


# ---- overlay types ----------------------------------------------------------

def card(o):
    img = blank(); d = ImageDraw.Draw(img)
    fv, fl = font(150), font(46)
    w = max(text_w(d, o["value"], fv), text_w(d, o["label"], fl)) + 120
    x0, y0 = 100, H - 420
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 320], 28, fill=PANEL)
    d.rectangle([x0, y0 + 40, x0 + 10, y0 + 280], fill=GOLD)
    d.text((x0 + 60, y0 + 30), o["value"], font=fv, fill=GOLD)
    d.text((x0 + 60, y0 + 225), o["label"], font=fl, fill=WHITE)
    return img


def lower_third(o):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(52)
    w = text_w(d, o["text"], f) + 100
    y0 = H - 230
    d.rounded_rectangle([80, y0, 80 + w, y0 + 110], 18, fill=PANEL)
    d.rectangle([80, y0, 92, y0 + 110], fill=GOLD)
    d.text((130, y0 + 24), o["text"], font=f, fill=WHITE)
    return img


def chips(o):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(50); gap = 36; pad = 50
    widths = [text_w(d, t, f) + pad * 2 for t in o["items"]]
    x = (W - (sum(widths) + gap * (len(widths) - 1))) // 2
    y0 = H - 240
    for t, w in zip(o["items"], widths):
        d.rounded_rectangle([x, y0, x + w, y0 + 100], 50, fill=PANEL, outline=GOLD, width=4)
        d.text((x + pad, y0 + 20), t, font=f, fill=WHITE)
        x += w + gap
    return img


def quote(o):
    img = blank(); d = ImageDraw.Draw(img)
    f, fb = font(60), font(40)
    lines = wrap(d, "“" + o["text"] + "”", f, 1400)
    h = 90 * len(lines) + 160
    y0 = (H - h) // 2
    d.rounded_rectangle([200, y0, W - 200, y0 + h], 28, fill=PANEL)
    y = y0 + 50
    for ln in lines:
        d.text(((W - text_w(d, ln, f)) // 2, y), ln, font=f, fill=WHITE); y += 90
    d.text(((W - text_w(d, o["by"], fb)) // 2, y + 10), "— " + o["by"], font=fb, fill=GOLD)
    return img


def chart(o, project: Project):
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    data = json.loads(project.path(o["source"]).read_text(encoding="utf-8"))
    pts = data["points"]
    d.text((140, 90), o["title"], font=font(64), fill=WHITE)
    d.text((140, 175), "단위: " + data.get("unit", ""), font=font(36), fill=MUTED)
    if len(pts) < 2:
        msg = "데이터 입력 필요: data/rate_history.json에 2개 이상의 값을 넣으세요"
        d.text(((W - text_w(d, msg, font(44))) // 2, H // 2), msg, font=font(44), fill=GOLD)
        return img
    x0, x1, y0, y1 = 220, W - 220, 300, H - 200
    vals = [p["value"] for p in pts]
    lo, hi = min(vals), max(vals)
    pad = max((hi - lo) * 0.2, 0.25)
    lo, hi = lo - pad, hi + pad
    X = lambda i: x0 + (x1 - x0) * i / (len(pts) - 1)
    Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
    d.line([(x0, y1), (x1, y1)], fill=MUTED, width=2)
    xy = [(X(i), Y(p["value"])) for i, p in enumerate(pts)]
    d.line(xy, fill=GOLD, width=8, joint="curve")
    for i, (p, (x, y)) in enumerate(zip(pts, xy)):
        last = i == len(pts) - 1
        r = 16 if last else 9
        d.ellipse([x - r, y - r, x + r, y + r], fill=GOLD if last else WHITE)
        lab = f'{p["value"]:.2f}%'
        d.text((x - text_w(d, lab, font(40)) / 2, y - 80), lab, font=font(48 if last else 36), fill=GOLD if last else WHITE)
        d.text((x - text_w(d, p["label"], font(32)) / 2, y1 + 24), p["label"], font=font(32), fill=MUTED)
    return img


def calc(o):
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    y = 300
    for i, ln in enumerate(o["lines"]):
        f = font(78 if i == 0 else 96)
        d.text(((W - text_w(d, ln, f)) // 2, y), ln, font=f, fill=WHITE if i == 0 else GOLD)
        y += 170
    if o.get("note"):
        d.text(((W - text_w(d, o["note"], font(34))) // 2, H - 140), "※ " + o["note"], font=font(34), fill=MUTED)
    return img


def summary(o):
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((240, 180), o["title"], font=font(80), fill=GOLD)
    y = 360
    for i, item in enumerate(o["items"], 1):
        d.ellipse([240, y + 4, 330, y + 94], fill=GOLD)
        n = str(i)
        d.text((285 - text_w(d, n, font(56)) / 2, y + 12), n, font=font(56), fill=NAVY)
        d.text((380, y + 10), item, font=font(68), fill=WHITE)
        y += 170
    return img


def subscribe(o, project: Project):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(56)
    t = "구독 · 알림 설정"
    w = text_w(d, t, f) + 140
    x0, y0 = (W - w) // 2, H - 300
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 120], 60, fill=(204, 0, 0, 240))
    d.text((x0 + 70, y0 + 26), t, font=f, fill=WHITE)
    ch = project.shots_doc.get("channel", "")
    d.text(((W - text_w(d, ch, font(44))) // 2, y0 + 150), ch, font=font(44), fill=WHITE)
    return img


def placeholder(shot):
    """Stand-in background until the real AI image is dropped into img/."""
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((120, 110), f'{shot["id"]} · 이미지 자리', font=font(64), fill=GOLD)
    y = 240
    for ln in wrap(d, shot["image_prompt"], font(40), W - 240):
        d.text((120, y), ln, font=font(40), fill=MUTED); y += 58
    return img.convert("RGB")


RENDERERS = {"card": card, "lower_third": lower_third, "chips": chips, "quote": quote,
             "calc": calc, "summary": summary}


def render(project: Project):
    made, placeholders = 0, 0
    for s in project.shots:
        o = s.get("overlay")
        stale = project.path("overlay", f'{s["id"]}.png')
        if not o and stale.exists():
            stale.unlink()  # overlay removed from shots.json
        if o:
            t = o["type"]
            if t == "chart":
                img = chart(o, project)
            elif t == "subscribe":
                img = subscribe(o, project)
            else:
                img = RENDERERS[t](o)
            img.save(project.path("overlay", f'{s["id"]}.png'))
            made += 1
        if s.get("image_prompt"):
            real = [p for p in project.path("img").glob(f'{s["id"]}.*') if not p.stem.endswith("_placeholder")]
            if not real:
                placeholder(s).save(project.path("img", f'{s["id"]}_placeholder.png'))
                placeholders += 1
    print(f"  overlays {made}, placeholders {placeholders}")
    project.mark("graphics", overlays=made, placeholders=placeholders)
