"""Narration: Edge TTS per paragraph, natural pauses, warm post-processing, merged subtitles.

Why per paragraph: one long TTS call reads everything at one even pace with almost no breath
between ideas, which sounds stiff. Splitting lets us insert pauses (short between paragraphs,
longer at '---' section breaks) the way a person would speak.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

from .common import Project, probe_duration, run

SR = 24000  # Edge TTS outputs 24 kHz mono

# rate / pitch / pause between paragraphs / pause at '---' sections
PRESETS = {
    "friendly": {"voice": "ko-KR-SunHiNeural", "rate": "-4%", "pitch": "+3Hz", "pause": 0.55, "section": 1.1},
    "calm":     {"voice": "ko-KR-SunHiNeural", "rate": "-8%", "pitch": "+0Hz", "pause": 0.7,  "section": 1.3},
    "news":     {"voice": "ko-KR-SunHiNeural", "rate": "+5%", "pitch": "+0Hz", "pause": 0.3,  "section": 0.7},
}

# warmth: cut rumble, a little low-mid body, soften harsh 'ㅅ/ㅊ' highs, gentle compression, YouTube loudness
WARM_CHAIN = ("highpass=f=80,"
              "equalizer=f=220:t=q:w=1.0:g=2.5,"
              "equalizer=f=6500:t=q:w=1.5:g=-3,"
              "acompressor=threshold=-20dB:ratio=2:attack=15:release=250,"
              "loudnorm=I=-16:TP=-1.5:LRA=11")

SAMPLE_TEXT = ("안녕하세요, 오늘의뉴스예요. 한국은행이 기준금리를 연 3.25%로 올렸어요. "
               "내 대출 이자는 얼마나 늘어날까요? 같이 차근차근 볼게요.")


# ---- script parsing ------------------------------------------------------------

def parse_script(text: str):
    """→ list of (paragraph, pause_after_kind) where kind is 'pause' or 'section'."""
    blocks, items = re.split(r"\n\s*\n", text.strip()), []
    for b in blocks:
        b = b.strip()
        if not b:
            continue
        if b == "---":
            if items:
                items[-1] = (items[-1][0], "section")
            continue
        items.append((" ".join(b.split()), "pause"))
    return items


# ---- subtitles -----------------------------------------------------------------

_TS = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)")


def _sec(ts: str) -> float:
    h, m, s, ms = _TS.match(ts.strip()).groups()
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000


def _ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def read_srt(path: Path):
    cues = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        arrow = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if arrow is None:
            continue
        a, b = lines[arrow].split("-->")
        cues.append((_sec(a), _sec(b.split()[0]), " ".join(lines[arrow + 1:])))
    return cues


MAX_CHARS = 28  # one comfortable line of Korean on a 16:9 frame


def _chunks(text: str, limit: int = MAX_CHARS):
    """Break at commas/sentence ends first, then at spaces, keeping each piece <= limit."""
    out, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and len(trial) > limit:
            out.append(cur); cur = word
        else:
            cur = trial
        if cur.endswith((",", ".", "?", "!")) and len(cur) >= limit * 0.5:
            out.append(cur); cur = ""
    if cur:
        out.append(cur)
    return out


def split_long(cues, limit: int = MAX_CHARS):
    """Split long cues into short ones; time is shared in proportion to characters."""
    res = []
    for a, b, text in cues:
        text = text.strip().strip('"').replace('", "', ' "').strip()
        parts = _chunks(text, limit) if len(text) > limit else [text]
        total = sum(len(x) for x in parts) or 1
        t = a
        for x in parts:
            d = (b - a) * len(x) / total
            res.append((t, t + d, x)); t += d
    # TTS cue times can overlap by a few ms; overlapping cues get stacked on screen
    return [(a, min(b, res[i + 1][0]) if i + 1 < len(res) else b, x) for i, (a, b, x) in enumerate(res)]


def write_srt(path: Path, cues):
    path.write_text("".join(f"{i}\n{_ts(a)} --> {_ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(cues, 1)),
                    encoding="utf-8")


# ---- audio helpers -------------------------------------------------------------

def _proxy_args():
    # edge-tts (aiohttp) ignores HTTPS_PROXY unless passed explicitly
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    return ["--proxy", px] if px else []


def tts(text: str, mp3: Path, srt: Path, voice: str, rate: str, pitch: str):
    subprocess.run(["edge-tts", *_proxy_args(), "--voice", voice, f"--rate={rate}", f"--pitch={pitch}", "--text", text,
                    "--write-media", str(mp3), "--write-subtitles", str(srt)], check=True)


def _to_wav(src: Path, dst: Path):
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ar", SR, "-ac", 1, dst])


def _silence(dst: Path, sec: float):
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono",
         "-t", f"{sec}", dst])


def _need_edge_tts():
    if not shutil.which("edge-tts"):
        raise SystemExit("edge-tts가 없습니다: pip install edge-tts")


# ---- steps ---------------------------------------------------------------------

def pick_script(project: Project, name: str | None) -> Path:
    if name:
        return project.path(name)
    friendly = project.path("script_friendly.txt")
    return friendly if friendly.exists() else project.path("script.txt")


def make_voice(project: Project, preset: str, voice: str | None, rate: str | None, pitch: str | None,
               script: str | None, allow_placeholders: bool, tts_fn=tts):
    cfg = dict(PRESETS[preset])
    cfg.update({k: v for k, v in (("voice", voice), ("rate", rate), ("pitch", pitch)) if v})
    src = pick_script(project, script)
    text = src.read_text(encoding="utf-8")
    if "[" in text and not allow_placeholders:
        raise SystemExit(f"{src.name}에 아직 [ ] 확인 항목이 남아 있습니다. 채운 뒤 다시 실행하세요 "
                         "(시험용이면 --allow-placeholders).")
    if tts_fn is tts:
        _need_edge_tts()
    items = parse_script(text)
    print(f"  원고 {src.name} · 문단 {len(items)}개 · {cfg['voice']} rate {cfg['rate']} pitch {cfg['pitch']}")

    parts = project.path("voice", "parts"); parts.mkdir(parents=True, exist_ok=True)
    wavs, cues, t = [], [], 0.0
    sections, para_starts = [0.0], []
    for i, (para, kind) in enumerate(items, 1):
        para_starts.append(round(t, 3))
        mp3, srt, wav = parts / f"p{i:02d}.mp3", parts / f"p{i:02d}.srt", parts / f"p{i:02d}.wav"
        tts_fn(para, mp3, srt, cfg["voice"], cfg["rate"], cfg["pitch"])
        _to_wav(mp3, wav)
        cues += [(a + t, b + t, txt) for a, b, txt in read_srt(srt)] if srt.exists() else []
        t += probe_duration(wav)
        wavs.append(wav)
        if i < len(items):
            gap = cfg["section"] if kind == "section" else cfg["pause"]
            sil = parts / f"s{i:02d}.wav"
            _silence(sil, gap)
            wavs.append(sil)
            t += gap
            if kind == "section":
                sections.append(round(t, 3))

    lst = parts / "concat.txt"
    lst.write_text("".join(f"file '{w.name}'\n" for w in wavs), encoding="utf-8")
    raw = parts / "raw.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", raw])
    out = project.path("voice", "voice.mp3")
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", WARM_CHAIN, "-ar", 44100, "-b:a", "192k", out])
    cues = split_long(cues)
    write_srt(project.path("voice", "subs.srt"), cues)
    total = probe_duration(out)
    print(f"  → voice.mp3 {total:.1f}초, 자막 {len(cues)}줄")
    project.mark("voice", preset=preset, script=src.name, seconds=round(total, 1), sections=sections,
                 paragraphs=para_starts, **cfg)


def samples(project: Project, tts_fn=tts):
    """Same two sentences in every Korean voice × preset, to pick by ear."""
    if tts_fn is tts:
        _need_edge_tts()
        listing = subprocess.run(["edge-tts", *_proxy_args(), "--list-voices"], capture_output=True, text=True, check=True).stdout
        voices = sorted(set(re.findall(r"ko-KR-\w+Neural", listing))) or [PRESETS["friendly"]["voice"]]
    else:
        voices = [PRESETS["friendly"]["voice"]]
    d = project.path("voice", "samples"); d.mkdir(parents=True, exist_ok=True)
    for v in voices:
        for name in ("friendly", "calm", "news"):
            p = PRESETS[name]
            mp3, srt = d / f"_{v}_{name}.mp3", d / f"_{v}_{name}.srt"
            tts_fn(SAMPLE_TEXT, mp3, srt, v, p["rate"], p["pitch"])
            run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af", WARM_CHAIN, "-ar", 44100, d / f"{v}_{name}.mp3"])
            mp3.unlink(missing_ok=True); srt.unlink(missing_ok=True)
    print(f"  → {d} 에 {len(voices) * 3}개 샘플 (음성 {', '.join(voices)})")
