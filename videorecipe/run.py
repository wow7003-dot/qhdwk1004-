"""VideoRecipe AI PRO — 무료 도구 영상 파이프라인.

사용 예:
  python run.py projects/bok-rate-hike status
  python run.py projects/bok-rate-hike stock              # Pixabay 무료 이미지 받기
  python run.py projects/bok-rate-hike voice-samples      # 목소리 후보 듣고 고르기
  python run.py projects/bok-rate-hike voice              # 기본: 친근한 원고 + friendly 프리셋
  python run.py projects/bok-rate-hike voice --preset calm --voice ko-KR-InJoonNeural
  python run.py projects/bok-rate-hike all --preview
  python run.py projects/bok-rate-hike thumb               # 유튜브 썸네일 1280x720
"""
import argparse

from pipeline import graphics, stock, steps, thumbnail, voice
from pipeline.common import Project


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="프로젝트 폴더 (shots.json이 있는 곳)")
    ap.add_argument("step", choices=["status", "stock", "graphics", "voice", "voice-samples", "clips", "compose", "thumb", "all"])
    ap.add_argument("--preview", action="store_true", help="960x540 빠른 미리보기")
    ap.add_argument("--preset", default="friendly", choices=sorted(voice.PRESETS),
                    help="말투 프리셋: friendly(기본, 부드럽고 친근) / calm(차분) / news(빠른 뉴스체)")
    ap.add_argument("--voice", help="Edge TTS 음성 이름 (voice-samples로 들어 보고 고르기)")
    ap.add_argument("--rate", help="말하기 속도, 예: -4%%")
    ap.add_argument("--pitch", help="음높이, 예: +3Hz")
    ap.add_argument("--script", help="원고 파일 (기본: script_friendly.txt, 없으면 script.txt)")
    ap.add_argument("--allow-placeholders", action="store_true", help="[ ] 항목이 남아 있어도 음성 생성")
    a = ap.parse_args()

    p = Project(a.project)
    if a.step == "status":
        steps.status(p); return
    if a.step == "stock":
        print("[stock]"); stock.fetch(p); return
    if a.step == "thumb":
        print("[thumb]"); thumbnail.render(p)
        ch = thumbnail.chapters(p)
        if ch:
            print("  → chapters.txt\n" + ch)
        return
    if a.step == "voice-samples":
        print("[voice-samples]"); voice.samples(p); return
    if a.step in ("graphics", "all"):
        print("[graphics]"); graphics.render(p)
    if a.step == "voice":
        print("[voice]")
        voice.make_voice(p, a.preset, a.voice, a.rate, a.pitch, a.script, a.allow_placeholders)
    if a.step in ("clips", "all"):
        print("[clips]"); steps.clips(p, a.preview)
    if a.step in ("compose", "all"):
        print("[compose]"); steps.compose(p, a.preview)


if __name__ == "__main__":
    main()
