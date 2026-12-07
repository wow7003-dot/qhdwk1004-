"""Shared helpers: project loading, fonts, ffprobe, state file."""
import json
import os
import subprocess
from pathlib import Path

W, H = 1920, 1080

FONT_CANDIDATES = [
    os.environ.get("VR_FONT", ""),
    "C:/Windows/Fonts/malgunbd.ttf",
    "C:/Windows/Fonts/malgun.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]


def font_path() -> str:
    for p in FONT_CANDIDATES:
        if p and Path(p).exists():
            return p
    raise SystemExit("한글 폰트를 찾지 못했습니다. VR_FONT 환경 변수에 .ttf/.ttc 경로를 지정하세요.")


def font_family_name() -> str:
    """Family name for libass subtitle styling."""
    p = font_path().lower()
    if "malgun" in p:
        return "Malgun Gothic"
    if "applesd" in p:
        return "Apple SD Gothic Neo"
    if "nanum" in p:
        return "NanumGothic"
    if "notosanscjk" in p:
        return "Noto Sans CJK KR"
    return "WenQuanYi Zen Hei"


class Project:
    def __init__(self, root: str):
        self.root = Path(root).resolve()
        self.shots_doc = json.loads((self.root / "shots.json").read_text(encoding="utf-8"))
        self.shots = self.shots_doc["shots"]
        for d in ("img", "overlay", "clip", "voice", "out"):
            (self.root / d).mkdir(exist_ok=True)

    def path(self, *parts) -> Path:
        return self.root.joinpath(*parts)

    # ---- state (project.json) -------------------------------------------
    @property
    def state_file(self) -> Path:
        return self.root / "project.json"

    def state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        return {"steps": {}}

    def mark(self, step: str, **info):
        st = self.state()
        st["steps"][step] = {"done": True, **info}
        self.state_file.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- timing -----------------------------------------------------------
    def durations(self) -> list[float]:
        """Shot durations, stretched to the narration length when voice.mp3 exists."""
        base = [float(s["duration_sec"]) for s in self.shots]
        voice = self.path("voice", "voice.mp3")
        if not voice.exists():
            return base
        total = probe_duration(voice)
        paras = self.state()["steps"].get("voice", {}).get("paragraphs", [])
        if paras and all("para" in s for s in self.shots):
            return self._para_durations(base, paras, total)
        names = []
        for s in self.shots:
            if not names or names[-1] != s["section"]:
                names.append(s["section"])
        starts = self.state()["steps"].get("voice", {}).get("sections", [])
        if len(starts) != len(names):
            scale = total / sum(base)  # no section map: stretch evenly
            return [round(d * scale, 3) for d in base]
        bounds = starts + [total]
        out = []
        for i, name in enumerate(names):
            idx = [k for k, s in enumerate(self.shots) if s["section"] == name]
            span = bounds[i + 1] - bounds[i]
            sub = sum(base[k] for k in idx)
            out += [base[k] * span / sub for k in idx]
        return [round(d, 3) for d in out]

    def _para_durations(self, base, paras, total):
        """Each shot starts when its paragraph (`para`, 1-based) is spoken; shots sharing a
        paragraph split the time until the next shot's paragraph by their duration_sec weights."""
        groups = []  # [(para, [shot indexes])]
        for k, s in enumerate(self.shots):
            p = int(s["para"])
            if groups and groups[-1][0] == p:
                groups[-1][1].append(k)
            else:
                if groups and p < groups[-1][0]:
                    raise SystemExit(f'{s["id"]}: para {p}가 앞 장면보다 작습니다 (순서대로 적어 주세요).')
                groups.append((p, [k]))
        if groups[-1][0] > len(paras):
            raise SystemExit(f"shots.json의 para가 원고 문단 수({len(paras)})보다 큽니다.")
        start = lambda p: 0.0 if p == groups[0][0] else paras[p - 1]
        out = [0.0] * len(self.shots)
        for g, (p, idx) in enumerate(groups):
            end = start(groups[g + 1][0]) if g + 1 < len(groups) else total
            span, sub = end - start(p), sum(base[k] for k in idx)
            for k in idx:
                out[k] = base[k] * span / sub
        return [round(d, 3) for d in out]


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def run(cmd: list[str]):
    if os.environ.get("VR_VERBOSE"):
        print("  $", " ".join(str(c) for c in cmd[:6]), "..." if len(cmd) > 6 else "")
    subprocess.run([str(c) for c in cmd], check=True)
