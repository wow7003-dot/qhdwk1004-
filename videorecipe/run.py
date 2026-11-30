"""VideoRecipe AI PRO — 무료 도구 영상 파이프라인.

사용 예:
  python run.py projects/bok-rate-hike status
  python run.py projects/bok-rate-hike graphics
  python run.py projects/bok-rate-hike voice
  python run.py projects/bok-rate-hike all --preview
"""
import argparse

from pipeline import graphics, steps
from pipeline.common import Project


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="프로젝트 폴더 (shots.json이 있는 곳)")
    ap.add_argument("step", choices=["status", "graphics", "voice", "clips", "compose", "all"])
    ap.add_argument("--preview", action="store_true", help="960x540 빠른 미리보기")
    ap.add_argument("--voice", default="ko-KR-SunHiNeural", help="Edge TTS 음성 (예: ko-KR-InJoonNeural)")
    ap.add_argument("--rate", default="+5%", help="말하기 속도 (예: +0%, +10%)")
    ap.add_argument("--allow-placeholders", action="store_true", help="[ ] 항목이 남아 있어도 음성 생성")
    a = ap.parse_args()

    p = Project(a.project)
    if a.step == "status":
        steps.status(p); return
    if a.step in ("graphics", "all"):
        print("[graphics]"); graphics.render(p)
    if a.step == "voice":
        print("[voice]"); steps.voice(p, a.voice, a.rate, a.allow_placeholders)
    if a.step in ("clips", "all"):
        print("[clips]"); steps.clips(p, a.preview)
    if a.step in ("compose", "all"):
        print("[compose]"); steps.compose(p, a.preview)


if __name__ == "__main__":
    main()
