"""scenes.json + 소재 파일로 초벌 영상(output/draft.mp4)과 자막(output/subtitles.srt)을 조립한다.

사용법:
    python modules/render.py projects/2026-12-housing

장면별로 쓰는 파일 (없으면 대신 쓰는 것):
    음성   assets/voice/<id>.mp3            → 없으면 글자 수로 길이를 추정한 무음
    이미지 assets/images/<id>.png|jpg|webp  → 없으면 assets/images/_placeholder/<id>.png
    차트   assets/charts/<id>.mp4           → 마지막 프레임을 음성 길이만큼 늘림
    BGM    assets/bgm/ 안의 첫 mp3          → 없으면 생략
필요: ffmpeg, ffprobe
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

W, H, FPS = 1920, 1080, 30
CHARS_PER_SEC = 6.5   # 음성이 없을 때 길이 추정용 (한국어 뉴스 낭독, 공백 포함)
TAIL = 0.35           # 장면 끝 여백(초)
BGM_VOLUME = 0.10


def run(cmd):
    subprocess.run(cmd, check=True)


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def find_image(project: Path, sid: str):
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = project / "assets" / "images" / f"{sid}.{ext}"
        if p.exists():
            return p, True
    return project / "assets" / "images" / "_placeholder" / f"{sid}.png", False


def sentences(text: str):
    parts = re.split(r"(?<=[.?!])\s+", text.strip())
    return [p for p in parts if p]


def ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def build_segment(project: Path, scene: dict, seg_dir: Path) -> tuple:
    sid = scene["id"]
    voice = project / "assets" / "voice" / f"{sid}.mp3"
    has_voice = voice.exists()
    speech = duration(voice) if has_voice else len(scene["narration"]) / CHARS_PER_SEC
    dur = speech + TAIL
    out = seg_dir / f"{sid}.mp4"

    audio_in = ["-i", str(voice)] if has_voice else ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]

    if scene["visual"] == "chart":
        src = project / "assets" / "charts" / f"{sid}.mp4"
        vin = ["-i", str(src)]
        vf = f"tpad=stop_mode=clone:stop_duration={dur:.3f},trim=duration={dur:.3f},setpts=PTS-STARTPTS,fps={FPS},scale={W}:{H},format=yuv420p"
    else:
        img, real = find_image(project, sid)
        vin = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(img)]
        frames = int(dur * FPS)
        # 켄번스 효과: 천천히 확대 (자리표시 화면은 고정)
        zoom = f"zoompan=z='min(1+0.0006*on,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}," if real else ""
        vf = f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},{zoom}scale={W}:{H},format=yuv420p"

    run(["ffmpeg", "-y", "-loglevel", "error", *vin, *audio_in, "-filter:v", vf,
         "-map", "0:v", "-map", "1:a", "-af", f"apad,atrim=duration={dur:.3f}",
         "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out)])
    return dur, speech


def main():
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    data = json.loads((project / "scenes.json").read_text(encoding="utf-8"))
    out_dir = project / "output"
    seg_dir = out_dir / "segments"
    if seg_dir.exists():
        shutil.rmtree(seg_dir)
    seg_dir.mkdir(parents=True)

    srt, chapters, t, n = [], [], 0.0, 1
    last_part = None
    for s in data["scenes"]:
        dur, speech = build_segment(project, s, seg_dir)
        if s["part"] != last_part:
            chapters.append((t, s["part"]))
            last_part = s["part"]
        # 문장별 자막: 음성 길이를 글자 수 비율로 나눈다
        sents = sentences(s["narration"])
        total = sum(len(x) for x in sents)
        cur = t
        for x in sents:
            d = speech * len(x) / total
            srt.append(f"{n}\n{ts(cur)} --> {ts(cur + d)}\n{x}\n")
            cur += d
            n += 1
        t += dur
        print(f"segment {s['id']}  {dur:5.1f}s")

    (out_dir / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")
    (seg_dir / "list.txt").write_text("".join(f"file '{s['id']}.mp4'\n" for s in data["scenes"]), encoding="utf-8")
    joined = out_dir / "joined.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(seg_dir / "list.txt"), "-c", "copy", str(joined)])

    bgm = sorted((project / "assets" / "bgm").glob("*.mp3"))
    mixed = joined
    if bgm:
        mixed = out_dir / "mixed.mp4"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-stream_loop", "-1", "-i", str(bgm[0]),
             "-filter_complex", f"[1:a]volume={BGM_VOLUME}[b];[0:a][b]amix=inputs=2:duration=first:normalize=0[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(mixed)])

    # 자막을 입힌 초벌 (YouTube 업로드 시에는 자막 없는 mixed/joined + subtitles.srt 업로드도 가능)
    style = "FontName=Noto Sans KR,FontSize=13,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=14"
    fonts = Path(__file__).resolve().parent.parent / "templates" / "charts" / "fonts"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mixed),
         "-vf", f"subtitles={out_dir / 'subtitles.srt'}:fontsdir={fonts}:force_style='{style}'",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "copy", str(out_dir / "draft.mp4")])

    names = {1: "지금 집 사면 위험할까", 2: "집값↓ 전셋값↑ 이유", 3: "숫자로 보는 손실", 4: "지금 할 수 있는 5가지"}
    lines = [f"{int(c // 60):02}:{int(c % 60):02} {names.get(p, f'파트 {p}')}" for c, p in chapters]
    (out_dir / "chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"draft.mp4  {t / 60:.1f}분  자막 {n - 1}줄")


if __name__ == "__main__":
    main()
