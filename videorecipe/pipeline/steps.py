"""Pipeline steps: clips (FFmpeg Ken Burns) and compose (FFmpeg). Voice lives in voice.py."""
import os
from concurrent.futures import ThreadPoolExecutor

from .common import H, W, Project, font_family_name, probe_duration, run

FPS = 30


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
    # zoompan is single-threaded, so render several shots at once (VR_JOBS to override)
    jobs = int(os.environ.get("VR_JOBS") or os.cpu_count() or 2)
    only = set(filter(None, os.environ.get("VR_ONLY", "").split(",")))  # e.g. VR_ONLY=s04,s10
    todo = [(s, d) for s, d in zip(project.shots, durs) if not only or s["id"] in only]
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        list(ex.map(lambda sd: _clip(project, sd[0], sd[1], w, h, preset), todo))
    project.mark("clips", preview=preview, total_sec=round(sum(durs), 2))


def _clip(project: Project, s: dict, dur: float, w: int, h: int, preset: str):
    sid, n = s["id"], max(1, round(dur * FPS))
    out = project.path("clip", f"{sid}.mp4")
    ov = project.path("overlay", f"{sid}.png")
    enc = ["-t", f"{dur}", "-r", str(FPS), "-c:v", "libx264", "-preset", preset,
           "-pix_fmt", "yuv420p", "-threads", "2", "-an", out]
    if not s.get("image_prompt"):
        # full-frame 2D card: overlay PNG is the whole picture
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", ov,
             "-vf", f"scale={w}:{h},fade=in:st=0:d=0.4", *enc])
        return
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


# ---- compose -----------------------------------------------------------------

def compose(project: Project, preview: bool):
    lst = project.path("clip", "list.txt")
    lst.write_text("".join(f"file '{s['id']}.mp4'\n" for s in project.shots), encoding="utf-8")
    name = "preview.mp4" if preview else "final_1080p.mp4"
    out = project.path("out", name)
    voice_mp3 = project.path("voice", "voice.mp3")
    subs = project.path("voice", "subs.srt")
    bgm = next((p for p in sorted(project.path("audio").glob("bgm.*")) if p.suffix.lower() in
                (".mp3", ".wav", ".m4a", ".ogg")), None) if project.path("audio").exists() else None
    has_voice = voice_mp3.exists()
    use_bgm = bool(bgm and has_voice)

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst]
    if has_voice:
        cmd += ["-i", voice_mp3]
    if use_bgm:
        cmd += ["-stream_loop", "-1", "-i", bgm]

    graph, vmap, amap = [], "0:v", "1:a" if has_voice else None
    if subs.exists():
        style = (f"FontName={font_family_name()},FontSize=20,BorderStyle=3,Outline=8,Shadow=0,"
                 "BackColour=&H70000000,OutlineColour=&H70000000,MarginV=28")
        graph.append(f"[0:v]subtitles='{subs.as_posix()}':force_style='{style}'[v]")
        vmap = "[v]"
    if use_bgm:
        # soft bed under the narration: quiet, ducks further while she speaks, fades at the end
        end = probe_duration(voice_mp3)
        graph.append("[1:a]asplit[n1][n2];"
                     "[2:a]volume=0.22[b];"
                     "[b][n2]sidechaincompress=threshold=0.02:ratio=10:attack=30:release=600[bd];"
                     f"[n1][bd]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={max(0, end - 3):.2f}:d=3[a]")
        amap = "[a]"
    if graph:
        cmd += ["-filter_complex", ";".join(graph)]
    cmd += ["-map", vmap]
    if subs.exists():
        cmd += ["-c:v", "libx264", "-preset", "veryfast" if preview else "medium", "-pix_fmt", "yuv420p"]
    else:
        cmd += ["-c:v", "copy"]
    if amap:
        cmd += ["-map", amap, "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", out]
    run(cmd)
    project.mark("compose", output=str(out.relative_to(project.root)),
                 voice=has_voice, subtitles=subs.exists(), bgm=bgm.name if use_bgm else None)
    print(f"  → {out}")


def status(project: Project):
    st = project.state()["steps"]
    for step in ("graphics", "voice", "clips", "compose"):
        print(f"  {'✔' if step in st else '·'} {step}  {st.get(step, '')}")
    real = sum(1 for s in project.shots if s.get("image_prompt")
               and any(not p.stem.endswith("_placeholder") for p in project.path("img").glob(f"{s['id']}.*")))
    need = sum(1 for s in project.shots if s.get("image_prompt"))
    print(f"  이미지 {real}/{need}장 준비됨")
