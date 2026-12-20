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
    x0, y0 = 100, H - 560
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 320], 28, fill=PANEL)
    d.rectangle([x0, y0 + 40, x0 + 10, y0 + 280], fill=GOLD)
    d.text((x0 + 60, y0 + 30), o["value"], font=fv, fill=GOLD)
    d.text((x0 + 60, y0 + 225), o["label"], font=fl, fill=WHITE)
    return img


def lower_third(o):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(52)
    w = text_w(d, o["text"], f) + 100
    y0 = H - 360
    d.rounded_rectangle([80, y0, 80 + w, y0 + 110], 18, fill=PANEL)
    d.rectangle([80, y0, 92, y0 + 110], fill=GOLD)
    d.text((130, y0 + 24), o["text"], font=f, fill=WHITE)
    return img


def chips(o):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(50); gap = 36; pad = 50
    widths = [text_w(d, t, f) + pad * 2 for t in o["items"]]
    x = (W - (sum(widths) + gap * (len(widths) - 1))) // 2
    y0 = H - 360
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
    x0, x1, y0, y1 = 220, W - 220, 300, H - 320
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
        f = fit(d, ln, 78 if i == 0 else 96, W - 240)
        d.text(((W - text_w(d, ln, f)) // 2, y), ln, font=f, fill=WHITE if i == 0 else GOLD)
        y += 170
    if o.get("note"):
        d.text(((W - text_w(d, o["note"], font(34))) // 2, H - 300), "※ " + o["note"], font=font(34), fill=MUTED)
    return img


def fit(d, text, size, max_w, floor=28):
    """Largest font size <= size whose text fits max_w."""
    while size > floor and text_w(d, text, font(size)) > max_w:
        size -= 2
    return font(size)


def summary(o):
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((240, 180), o["title"], font=font(80), fill=GOLD)
    many = len(o["items"]) > 3  # keep the last item clear of the subtitle band
    y, step = (320, 135) if many else (360, 170)
    f = min((fit(d, it, 68, W - 380 - 120) for it in o["items"]), key=lambda x: x.size)
    for i, item in enumerate(o["items"], 1):
        d.ellipse([240, y + 4, 330, y + 94], fill=GOLD)
        n = str(i)
        d.text((285 - text_w(d, n, font(56)) / 2, y + 12), n, font=font(56), fill=NAVY)
        d.text((380, y + 10 + (68 - f.size) // 2), item, font=f, fill=WHITE)
        y += step
    return img


def table(o):
    """Full-frame comparison table: title, header row, body rows. Fonts shrink to fit cells."""
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((140, 90), o["title"], font=font(64), fill=GOLD)
    cols, rows = o["columns"], o["rows"]
    x0, x1, y0 = 140, W - 140, 230
    n = len(cols)
    first = 0.26 if n > 2 else 0.3  # first column (row label) narrower
    widths = [(x1 - x0) * first] + [(x1 - x0) * (1 - first) / (n - 1)] * (n - 1)
    rh = min(150, (H - 300 - y0 - 90) // max(1, len(rows)))
    body = min((fit(d, c, 48, w - 60) for r in rows for c, w in zip(r, widths)), key=lambda f: f.size)
    head = min((fit(d, c, 46, w - 60) for c, w in zip(cols, widths) if c), key=lambda f: f.size, default=font(46))
    # header
    d.rounded_rectangle([x0, y0, x1, y0 + 90], 16, fill=NAVY_2 + (255,))
    x = x0
    for c, w in zip(cols, widths):
        d.text((x + 30, y0 + 45 - head.size // 2 - 6), c, font=head, fill=GOLD)
        x += w
    y = y0 + 90
    for i, r in enumerate(rows):
        if i % 2 == 0:
            d.rectangle([x0, y, x1, y + rh], fill=(28, 43, 76, 255))
        x = x0
        for j, (c, w) in enumerate(zip(r, widths)):
            d.text((x + 30, y + rh // 2 - body.size // 2 - 6), c, font=body, fill=MUTED if j == 0 else WHITE)
            x += w
        d.line([(x0, y + rh), (x1, y + rh)], fill=(70, 86, 122, 255), width=2)
        y += rh
    if o.get("note"):
        d.text((x0, y + 30), "※ " + o["note"], font=font(34), fill=MUTED)
    return img


def bars(o):
    """Full-frame before/after bars, e.g. budget 2026 vs 2027."""
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((140, 90), o["title"], font=font(64), fill=WHITE)
    d.text((140, 175), "단위: " + o.get("unit", ""), font=font(36), fill=MUTED)
    items = o["items"]
    hi = max(it["value"] for it in items) * 1.15
    base, top_y = H - 330, 300
    bw, gap = (300, 220) if len(items) <= 3 else (230, 90)
    x = (W - (len(items) * bw + (len(items) - 1) * gap)) // 2
    for i, it in enumerate(items):
        last = i == len(items) - 1
        h = (base - top_y) * it["value"] / hi
        d.rounded_rectangle([x, base - h, x + bw, base], 14, fill=GOLD if last else (120, 136, 170))
        lab = it.get("text", f'{it["value"]:g}')
        f = font(72 if last else 56)
        d.text((x + (bw - text_w(d, lab, f)) / 2, base - h - f.size - 24), lab, font=f, fill=GOLD if last else WHITE)
        d.text((x + (bw - text_w(d, it["label"], font(44))) / 2, base + 24), it["label"], font=font(44), fill=MUTED)
        x += bw + gap
    d.line([(300, base), (W - 300, base)], fill=MUTED, width=3)
    if o.get("note"):  # beside the title, clear of the subtitle band
        d.text((W - 140 - text_w(d, o["note"], font(54)), 100), o["note"], font=font(54), fill=GOLD)
    return img


def flow(o):
    """Decision flow: a question on top, branches below; `show` reveals the first N branches."""
    img = blank(opaque=True); d = ImageDraw.Draw(img)
    d.text((140, 80), o["title"], font=font(60), fill=GOLD)
    q = o["question"]
    fq = font(54)
    qw = text_w(d, q, fq) + 120
    qx, qy = (W - qw) // 2, 190
    d.rounded_rectangle([qx, qy, qx + qw, qy + 110], 55, fill=GOLD)
    d.text((qx + 60, qy + 22), q, font=fq, fill=NAVY)
    br = o["branches"]
    show = o.get("show", len(br))
    colw = (W - 280 - 80 * (len(br) - 1)) // len(br)
    for k, b in enumerate(br):
        cx0 = 140 + k * (colw + 80)
        cx = cx0 + colw // 2
        dim = k >= show
        line_c = (60, 76, 112, 255) if dim else (190, 200, 220, 255)
        d.line([(W // 2, qy + 110), (W // 2, qy + 150), (cx, qy + 150), (cx, qy + 190)], fill=line_c, width=4)
        fl = font(48)
        d.text((cx - text_w(d, b["label"], fl) / 2, qy + 200), b["label"], font=fl, fill=(70, 86, 122) if dim else WHITE)
        y = qy + 270
        for sit, prod in b["items"]:
            if dim:
                d.rounded_rectangle([cx0, y, cx0 + colw, y + 112], 18, outline=(60, 76, 112), width=3)
            else:
                d.rounded_rectangle([cx0, y, cx0 + colw, y + 112], 18, fill=PANEL, outline=GOLD, width=3)
                fs = fit(d, sit, 36, colw - 60)
                fp = fit(d, "→ " + prod, 44, colw - 60)
                d.text((cx0 + 30, y + 8), sit, font=fs, fill=MUTED)
                d.text((cx0 + 30, y + 54), "→ " + prod, font=fp, fill=WHITE)
            y += 126
    return img


def subscribe(o, project: Project):
    img = blank(); d = ImageDraw.Draw(img)
    f = font(56)
    t = "구독 · 알림 설정"
    w = text_w(d, t, f) + 140
    x0, y0 = (W - w) // 2, H - 420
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
             "calc": calc, "summary": summary, "table": table, "bars": bars, "flow": flow}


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
