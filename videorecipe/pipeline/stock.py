"""Free images per shot from Pixabay (commercial use allowed, no attribution required).

Uses each shot's `stock_query`. Key: PIXABAY_API_KEY. Credits go to img/credits.json.
"""
import io
import json
import os
import urllib.parse
import urllib.request

from PIL import Image

from .common import Project

API = "https://pixabay.com/api/"
UA = {"User-Agent": "VideoRecipe/1.0"}  # Pixabay refuses the default Python agent


def _get(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120)


def _search(key: str, q: str, kind: str):
    qs = urllib.parse.urlencode({"key": key, "q": q, "image_type": kind, "orientation": "horizontal",
                                 "min_width": 1280, "safesearch": "true", "per_page": 20})
    with _get(f"{API}?{qs}") as r:
        return json.load(r).get("hits", [])


def fetch(project: Project, kind: str = "photo", force: bool = False):
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        raise SystemExit("PIXABAY_API_KEY 환경 변수가 필요합니다 (pixabay.com/api/docs 무료 키).")
    credits_file = project.path("img", "credits.json")
    credits = json.loads(credits_file.read_text(encoding="utf-8")) if credits_file.exists() else {}
    used = {c["pixabay_id"] for c in credits.values()}
    got, missing = [], []
    for s in project.shots:
        sid, q = s["id"], s.get("stock_query")
        if not q:
            continue
        existing = [p for p in project.path("img").glob(f"{sid}.*")
                    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
        if existing and not force:
            continue
        hits = [h for h in _search(key, q, kind) if h["id"] not in used]
        if not hits:
            missing.append(sid); print(f"  {sid} ✘ '{q}' 결과 없음"); continue
        out = project.path("img", f"{sid}.jpg")
        h = None
        for cand in hits:
            with _get(cand["largeImageURL"]) as r:
                img = Image.open(io.BytesIO(r.read()))
            # transparent cut-outs break in video (hidden pixels show as stripes): skip them
            if img.mode in ("RGBA", "LA", "P") and img.convert("RGBA").getextrema()[3][0] < 255:
                print(f"  {sid} · 투명 배경 이미지 건너뜀 ({cand['pageURL']})")
                continue
            img.convert("RGB").save(out, "JPEG", quality=92)  # always a real JPEG
            h = cand
            break
        if h is None:
            missing.append(sid); print(f"  {sid} ✘ '{q}' 쓸 수 있는 이미지 없음"); continue
        used.add(h["id"])
        credits[sid] = {"pixabay_id": h["id"], "page": h["pageURL"], "user": h["user"], "query": q}
        got.append(sid); print(f"  {sid} ✔ {q} → {h['pageURL']}")
    credits_file.write_text(json.dumps(credits, ensure_ascii=False, indent=2), encoding="utf-8")
    project.mark("stock", kind=kind, got=got, missing=missing)
