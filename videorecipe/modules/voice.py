"""scenes.json의 장면별 내레이션을 무료 Edge TTS로 MP3로 만든다.

사용법 (본인 PC에서 실행):
    pip install edge-tts
    python modules/voice.py projects/2026-12-housing            # 전체
    python modules/voice.py projects/2026-12-housing p1-01 p1-02  # 일부만 다시

목소리 바꾸기: scenes.json의 "voice" 값
    ko-KR-InJoonNeural (남성), ko-KR-SunHiNeural (여성), ko-KR-HyunsuMultilingualNeural (남성)
주의: Edge TTS는 비공식 무료 엔드포인트입니다. 상업 이용 전에 약관을 확인하고,
문제가 되면 CapCut 텍스트 음성 변환으로 같은 파일명(assets/voice/<id>.mp3)만 맞춰 넣으면 됩니다.
"""
import asyncio
import json
import sys
from pathlib import Path

import edge_tts

# 발음이 틀리기 쉬운 표기 → 읽는 방식으로 바꿔서 TTS에 넣는다 (자막은 render.py가 원문으로 만든다)
PRONOUNCE = {
    "3.25%": "3.25퍼센트",
    "0.5%": "0.5퍼센트",
    "3.5%": "3.5퍼센트",
    "4%": "4퍼센트",
    "10%": "10퍼센트",
    "20%": "20퍼센트",
    "5%": "5퍼센트",
    "30~40%": "30에서 40퍼센트",
    "3~5곳": "3에서 5곳",
    "'영끌'": "영끌",
    "'갭투자'": "갭투자",
}


def speakable(text: str) -> str:
    for k, v in PRONOUNCE.items():
        text = text.replace(k, v)
    return text


async def synth(scene: dict, voice: str, rate: str, out_dir: Path) -> None:
    comm = edge_tts.Communicate(speakable(scene["narration"]), voice, rate=rate)
    await comm.save(str(out_dir / f"{scene['id']}.mp3"))
    print("voice", scene["id"])


async def main() -> None:
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    only = set(sys.argv[2:])
    data = json.loads((project / "scenes.json").read_text(encoding="utf-8"))
    out_dir = project / "assets" / "voice"
    out_dir.mkdir(parents=True, exist_ok=True)
    for s in data["scenes"]:
        if only and s["id"] not in only:
            continue
        await synth(s, data.get("voice", "ko-KR-InJoonNeural"), data.get("voice_rate", "+0%"), out_dir)


if __name__ == "__main__":
    asyncio.run(main())
