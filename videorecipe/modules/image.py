"""이미지 장면의 프롬프트를 ChatGPT·Gemini에 붙여넣기 좋은 목록(image_prompts.md)으로 만든다.

사용법:
    python modules/image.py projects/2026-12-housing

생성한 이미지는 assets/images/<장면id>.png 로 저장하면 render.py가 자동으로 씁니다.
무료 한도를 아끼려면 목록 위쪽 절반은 ChatGPT, 아래쪽 절반은 Gemini로 나눠 만드세요.
"""
import json
import sys
from pathlib import Path


def main():
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    data = json.loads((project / "scenes.json").read_text(encoding="utf-8"))
    suffix = data["style_suffix"]
    imgs = [s for s in data["scenes"] if s["visual"] == "image"]
    half = (len(imgs) + 1) // 2
    out = [f"# 이미지 프롬프트 ({len(imgs)}장)", "",
           "각 프롬프트를 그대로 붙여넣고, 결과를 `assets/images/<장면id>.png`로 저장하세요.",
           "첫 장을 만든 뒤 \"앞 이미지와 같은 화풍으로\"를 덧붙이면 톤이 맞춰집니다.", ""]
    for i, s in enumerate(imgs):
        tool = "ChatGPT" if i < half else "Gemini"
        exists = any((project / "assets" / "images" / f"{s['id']}.{e}").exists() for e in ("png", "jpg", "jpeg", "webp"))
        out += [f"## {'[x]' if exists else '[ ]'} {s['id']} · {tool}", "",
                f"> {s['narration'][:60]}…", "",
                "```text", f"{s['image_prompt']}, {suffix}", "```", ""]
    (project / "image_prompts.md").write_text("\n".join(out), encoding="utf-8")
    print(f"image_prompts.md  {len(imgs)}장")


if __name__ == "__main__":
    main()
