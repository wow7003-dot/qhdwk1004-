"""Pipeline steps: voice (Edge TTS), clips (FFmpeg Ken Burns), compose (FFmpeg)."""
import shutil
import subprocess

from .common import H, W, Project, font_family_name, run

FPS = 30


# ---- voice -------------------------------------------------------------------

def voice(project: Project, voice_name: str, rate: str, allow_placeholders: bool):
    text_file = project.path("script.txt")
    text = text_file.read_text(encoding="utf-8")
    if "[" in text and not allow_placeholders:
        raise SystemExit("script.txt에 아직 [ ] 확인 항목이 남아 있습니다. 채운 뒤 다시 실행하세요 "
                         "(시험용이면 --allow-placeholders).")
    if not shutil.which("edge-tts"):
        raise SystemExit("edge-tts가 없습니다: pip install edge-tts")
    run(["edge-tts", "--voice", voice_name, f"--rate={rate}", "-f", text_file,
         "--write-media", project.path("voice", "voice.mp3"),
         "--write-subtitles", project.path("voice", "subs.srt")])
    project.mark("voice", voice=voice_name, rate=rate)


# ---- clips -------------------------------------------------------------------

def _motion(kind: str, n: int):
    z_in, z_out = f"1+0.12*on/{n}", f"1.12-0.12*on/{n}"
    cx, cy = "(iw-iw/zoom)/2", "(ih-ih/zoom)/2"
    return {
        "zoom_in": (z_in, cx, cy),
        "zoom_out": (z_out, cx, cy),
        "pan_right": ("1.12", f"(iw-iw/zoom)*on/{n}", cy),
        "pan_left": ("1.12", f"(iw-iw/zoom)*(1-on/{n})", cy),
    }.get(kind, (z_in, cx, cy))


def _source_image(project: Project, sid: str):
    for p in sorted(project.path("img").glob(f"{sid}.*")):
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return p
    ph = project.path("img", f"{sid}_placeholder.png")
    return ph if ph.exists() else None


def clips(project: Project, preview: bool):
    w, h = (960, 540) if preview else (W, H)
    preset = "veryfast" if preview else "medium"
    durs = project.durations()
    for s, dur in zip(project.shots, durs):
        sid, n = s["id"], max(1, round(dur * FPS))
        out = project.path("clip", f"{sid}.mp4")
        ov = project.path("overlay", f"{sid}.png")
        enc = ["-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-preset", preset,
               "-pix_fmt", "yuv420p", "-an", out]
        if not s.get("image_prompt"):
            # full-frame 2D card: overlay PNG is the whole picture
            run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", ov,
                 "-vf", f"scale={w}:{h},fade=in:st=0:d=0.4", *enc])
            continue
        img = _source_image(project, sid)
        if img is None:
            raise SystemExit(f"{sid}: img/ 에 이미지가 없습니다. graphics 단계를 먼저 실행하세요.")
        z, x, y = _motion(s.get("motion", "zoom_in"), n)
        bg = (f"[0]scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
              f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={w}x{h}:fps={FPS}[bg]")
        if ov.exists():
            fc = (bg + f";[1]scale={w}:{h},format=rgba,fade=in:st=0.5:d=0.6:alpha=1[ov];"
                  "[bg][ov]overlay=0:0:shortest=1[v]")
            run(["ffmpeg", "-y", "-v", "error", "-i", img, "-loop", "1", "-framerate", str(FPS), "-i", ov,
                 "-filter_complex", fc, "-map", "[v]", *enc])
        else:
            run(["ffmpeg", "-y", "-v", "error", "-i", img, "-filter_complex", bg, "-map", "[bg]", *enc])
    project.mark("clips", preview=preview, total_sec=round(sum(durs), 2))


# ---- compose -----------------------------------------------------------------

def compose(project: Project, preview: bool):
    lst = project.path("clip", "list.txt")
    lst.write_text("".join(f"file '{s['id']}.mp4'\n" for s in project.shots), encoding="utf-8")
    name = "preview.mp4" if preview else "final_1080p.mp4"
    out = project.path("out", name)
    voice_mp3 = project.path("voice", "voice.mp3")
    subs = project.path("voice", "subs.srt")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst]
    if voice_mp3.exists():
        cmd += ["-i", voice_mp3]
    vf = []
    if subs.exists():
        style = f"FontName={font_family_name()},FontSize=22,Outline=2,MarginV=40"
        vf = ["-vf", f"subtitles='{subs.as_posix()}':force_style='{style}'"]
    if vf:
        cmd += vf + ["-c:v", "libx264", "-preset", "veryfast" if preview else "medium", "-pix_fmt", "yuv420p"]
    else:
        cmd += ["-c:v", "copy"]
    if voice_mp3.exists():
        cmd += ["-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", out]
    run(cmd)
    project.mark("compose", output=str(out.relative_to(project.root)),
                 voice=voice_mp3.exists(), subtitles=subs.exists())
    print(f"  → {out}")


def status(project: Project):
    st = project.state()["steps"]
    for step in ("graphics", "voice", "clips", "compose"):
        print(f"  {'✔' if step in st else '·'} {step}  {st.get(step, '')}")
    real = sum(1 for s in project.shots if s.get("image_prompt")
               and any(not p.stem.endswith("_placeholder") for p in project.path("img").glob(f"{s['id']}.*")))
    need = sum(1 for s in project.shots if s.get("image_prompt"))
    print(f"  이미지 {real}/{need}장 준비됨")
