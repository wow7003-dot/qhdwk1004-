"""YouTube thumbnails (1280x720) from shots.json "thumbnails": photo background + big text."""
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from .common import Project
from .graphics import GOLD, NAVY, WHITE, font, text_w

TW, TH = 1280, 720


def _cover(img: Image.Image) -> Image.Image:
    s = max(TW / img.width, TH / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x, y = (img.width - TW) // 2, (img.height - TH) // 2
    return img.crop((x, y, x + TW, y + TH))


def _fit(d, text, size, max_w):
    while size > 40 and text_w(d, text, font(size)) > max_w:
        size -= 4
    return font(size)


def _outlined(d, xy, text, f, fill):
    d.text(xy, text, font=f, fill=fill, stroke_width=max(4, f.size // 14), stroke_fill=(0, 0, 0))


def make(project: Project, t: dict) -> Image.Image:
    bg = Image.open(project.path("img", t["bg"])).convert("RGB")
    bg = ImageEnhance.Brightness(_cover(bg).filter(ImageFilter.GaussianBlur(2))).enhance(0.45)
    img = bg.convert("RGBA")
    shade = Image.new("RGBA", (TW, TH))
    sd = ImageDraw.Draw(shade)
    for x in range(TW):  # darker on the left where the text sits
        sd.line([(x, 0), (x, TH)], fill=NAVY + (int(200 * (1 - x / TW)),))
    img = Image.alpha_composite(img, shade)
    d = ImageDraw.Draw(img)
    pad, maxw = 64, TW - 128

    # small tag at top
    ft = font(40)
    w = text_w(d, t["tag"], ft) + 48
    d.rounded_rectangle([pad, 52, pad + w, 52 + 66], 12, fill=(204, 0, 0))
    d.text((pad + 24, 60), t["tag"], font=ft, fill=WHITE)

    y = 150
    for line in t["lines"]:  # [text, "gold"|"white"]
        txt, color = line
        f = _fit(d, txt, 150 if color == "gold" else 96, maxw)
        _outlined(d, (pad, y), txt, f, GOLD if color == "gold" else WHITE)
        y += int(f.size * 1.18)

    if t.get("arrow"):  # rising arrow on the right
        x0, y0 = TW - 250, TH - 120
        d.line([(x0, y0), (x0 + 150, y0 - 300)], fill=GOLD, width=34)
        d.polygon([(x0 + 150, y0 - 370), (x0 + 205, y0 - 260), (x0 + 85, y0 - 285)], fill=GOLD)
    return img.convert("RGB")


def render(project: Project):
    items = project.shots_doc.get("thumbnails", [])
    if not items:
        raise SystemExit('shots.json에 "thumbnails" 항목이 없습니다.')
    for t in items:
        out = project.path("out", f"thumbnail_{t['name']}.jpg")
        make(project, t).save(out, "JPEG", quality=92)
        print(f"  → {out.name}")
    project.mark("thumb", count=len(items))


def chapters(project: Project) -> str:
    """YouTube chapter list from the section start times recorded by the voice step."""
    starts = project.state()["steps"].get("voice", {}).get("sections", [])
    names = []
    for s in project.shots:
        if not names or names[-1] != s["section"]:
            names.append(s["section"])
    if len(starts) != len(names):
        return ""
    fmt = lambda t: f"{int(t) // 60:02d}:{int(t) % 60:02d}"
    lines = [f"{fmt(t)} {n.split('. ', 1)[-1]}" for t, n in zip(starts, names)]
    text = "\n".join(lines) + "\n"
    project.path("out", "chapters.txt").write_text(text, encoding="utf-8")
    return text
