"""meta.json + output/chapters.txt 로 업로드용 메타데이터를 만든다.

사용법:
    python modules/publish.py projects/2026-12-housing

결과:
    output/meta/description.txt  YouTube 설명란에 그대로 붙여넣기
    output/meta/tags.txt         태그 칸에 붙여넣기 (쉼표 구분, 500자 제한 확인)
    output/meta/metadata.md      제목 후보·고정 댓글·체크 항목 정리

chapters.txt는 render.py가 만든다. 음성을 넣고 render.py를 다시 돌린 뒤 이 스크립트도 다시 실행하세요.
"""
import json
import sys
from pathlib import Path

TAG_LIMIT = 500


def main():
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    meta = json.loads((project / "meta.json").read_text(encoding="utf-8"))
    out = project / "output" / "meta"
    out.mkdir(parents=True, exist_ok=True)
    chapters_file = project / "output" / "chapters.txt"
    chapters = chapters_file.read_text(encoding="utf-8").strip() if chapters_file.exists() else "00:00 시작"

    desc = [*meta["summary"], "",
            "📌 지금 할 수 있는 5가지",
            *[f"{i}. {a}" for i, a in enumerate(meta["actions"], 1)], "",
            "⏱ 목차", chapters, "",
            "📚 출처",
            *[f"- {name}: {url}" for name, url in meta["sources"]], "",
            f"※ {meta['disclaimer']}", "",
            " ".join(meta["hashtags"])]
    description = "\n".join(desc)
    (out / "description.txt").write_text(description, encoding="utf-8")

    # 태그는 앞에서부터 500자 안에 들어가는 만큼만
    tags, used = [], 0
    for t in meta["tags"]:
        add = len(t) + (2 if tags else 0)
        if used + add > TAG_LIMIT:
            break
        tags.append(t)
        used += add
    (out / "tags.txt").write_text(", ".join(tags), encoding="utf-8")

    rec = meta["recommended"]
    md = ["# 업로드 메타데이터", "",
          "## 제목 후보 (★ 추천)", "",
          *[f"{i + 1}. {'★ ' if i == rec else ''}{t}  ({len(t)}자)" for i, t in enumerate(meta["titles"])], "",
          "## 썸네일", "",
          "- `thumbnail-A.png` 금리 숫자 강조 (제목 1번과 짝)",
          "- `thumbnail-B.png` 매매↓ 전세↑ 대비 (제목 2번과 짝)",
          "- `thumbnail-C.png` 손실 공포형 (제목 3번과 짝)",
          "- YouTube \"테스트 및 비교\"로 A·B·C를 함께 올리면 클릭률이 높은 안이 자동 선택됩니다.",
          f"- 배경 이미지(선택): 아래 프롬프트로 만든 뒤 `assets/images/thumb-bg.png`로 저장하고 `node modules/thumbnail.js` 재실행", "",
          "```text", meta["thumbnail_bg_prompt"], "```", "",
          "## 설명란", "", "```text", description, "```", "",
          f"## 태그 ({used}/{TAG_LIMIT}자)", "", "```text", ", ".join(tags), "```", "",
          "## 고정 댓글", "", meta["pinned_comment"], "",
          "## 업로드 전 확인", "",
          "- [ ] 음성을 넣고 render.py 재실행 → 목차 시간 갱신 후 이 스크립트 재실행",
          "- [ ] 한국부동산원 원문으로 \"강남 16주 연속 하락\" 최종 확인",
          "- [ ] 3부 \"예시 계산\" 배지 노출 확인",
          "- [ ] 자막: output/subtitles.srt 를 YouTube 자막으로 업로드 (자동 자막보다 정확)",
          "- [ ] 공개 설정 전 \"변경된 콘텐츠 또는 합성 콘텐츠\" 항목: AI 이미지·AI 음성 사용 시 \"예\""]
    (out / "metadata.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"description {len(description)}자, tags {len(tags)}개 {used}자")


if __name__ == "__main__":
    main()
