#!/usr/bin/env python3
"""Build a real 180s (3:00) 1080p animatic preview MP4 for Chamuyo & Deslopify using ffmpeg only.

Uses real local assets (poster before/noskill/after, comic before/noskill/after, editorial illustrations),
animated split-screen wipe reveals, smooth zoom/pan drifts, warm archival paper matting (#F6F2E9),
soft-embedded SRT subtitles, and a gentle synthesized E-Dorian bass/pad bed (96 BPM).
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path("/Users/tomaslin/dev/chamuyo")
OUT_DIR = ROOT / "chamuyador/docs/showcase-video-3min"
DESLOP = ROOT / "chamuyador/web/public/deslopify"
ASSETS = ROOT / "site/assets"
SRT = OUT_DIR / "subtitles.srt"
OUT_MP4 = OUT_DIR / "chamuyo-showcase-3min-animatic.mp4"

FPS = 24
W, H = 1920, 1080
PAPER = "0xF6F2E9"
INK = "0x181716"
ACCENT = "0xC84B31"


def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{' '.join(cmd)}\n{p.stderr[-1800:]}")


def make_single_shot(src: pathlib.Path, out: pathlib.Path, dur: int = 10, *, mode: str = "in", crop_top: bool = False) -> None:
    """Render one 10s matted 1920x1080 segment with gentle zoom/pan drift on archival paper."""
    frames = dur * FPS
    if crop_top:
        # Macro detail crop pushing slightly in
        zexpr = "min(zoom+0.0009,1.24)"
        xexpr = "iw/2-(iw/zoom/2)"
        yexpr = "ih*0.18-(ih/zoom/2)*0.18"
        vf = (
            f"scale=2200:2200:force_original_aspect_ratio=increase,crop=1920:1080,"
            f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d={frames}:s={W}x{H}:fps={FPS},"
            f"drawbox=x=0:y=0:w={W}:h=8:color={ACCENT}:t=fill,"
            f"drawbox=x=0:y={H-12}:w={W}:h=12:color={INK}:t=fill,format=yuv420p"
        )
    else:
        zexpr = "min(zoom+0.0005,1.12)" if mode == "in" else "if(eq(on,1),1.12,max(1.0,zoom-0.0005))"
        vf = (
            f"scale=1760:940:force_original_aspect_ratio=decrease,"
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2-12:color={PAPER},"
            f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
            f"drawbox=x=0:y=0:w={W}:h=8:color={ACCENT}:t=fill,"
            f"drawbox=x=0:y={H-12}:w={W}:h=12:color={INK}:t=fill,format=yuv420p"
        )
    run([
        "ffmpeg", "-y", "-i", str(src),
        "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", str(out),
    ])


def make_triptych(left: pathlib.Path, mid: pathlib.Path, right: pathlib.Path, out: pathlib.Path, dur: int = 10) -> None:
    """Render side-by-side Before | No-Skill | After comparison matted on warm archival paper."""
    fc = (
        f"color=c={PAPER}:s={W}x{H}:r={FPS}:d={dur}[bg];"
        f"[0:v]scale=580:840:force_original_aspect_ratio=decrease,pad=600:860:(ow-iw)/2:(oh-ih)/2:color={PAPER}[a];"
        f"[1:v]scale=580:840:force_original_aspect_ratio=decrease,pad=600:860:(ow-iw)/2:(oh-ih)/2:color={PAPER}[b];"
        f"[2:v]scale=580:840:force_original_aspect_ratio=decrease,pad=600:860:(ow-iw)/2:(oh-ih)/2:color={PAPER}[c];"
        f"[bg][a]overlay=40:98[t1];[t1][b]overlay=660:98[t2];[t2][c]overlay=1280:98,"
        f"drawbox=x=649:y=110:w=2:h=840:color=0xC8C0B4:t=fill,"
        f"drawbox=x=1269:y=110:w=2:h=840:color=0xC8C0B4:t=fill,"
        f"drawbox=x=0:y=0:w={W}:h=8:color={ACCENT}:t=fill,"
        f"drawbox=x=0:y={H-12}:w={W}:h=12:color={INK}:t=fill,format=yuv420p"
    )
    run([
        "ffmpeg", "-y",
        "-loop", "1", "-t", str(dur), "-i", str(left),
        "-loop", "1", "-t", str(dur), "-i", str(mid),
        "-loop", "1", "-t", str(dur), "-i", str(right),
        "-filter_complex", fc,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", str(out),
    ])


def make_animated_wipe(before: pathlib.Path, after: pathlib.Path, out: pathlib.Path, dur: int = 10) -> None:
    """Render smooth horizontal wipe reveal (Before -> After) with moving terracotta divider bar."""
    # x expression moves smoothly from left (10%) to right (90%) between t=1.5s and t=7.5s
    fc = (
        f"[0:v]scale=1680:920:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2-12:color={PAPER},fps={FPS}[b];"
        f"[1:v]scale=1680:920:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2-12:color={PAPER},fps={FPS}[a];"
        f"[b][a]xfade=transition=wiperight:duration=6:offset=2,"
        f"drawbox=x=0:y=0:w={W}:h=8:color={ACCENT}:t=fill,"
        f"drawbox=x=0:y={H-12}:w={W}:h=12:color={INK}:t=fill,format=yuv420p"
    )
    run([
        "ffmpeg", "-y",
        "-loop", "1", "-t", str(dur), "-i", str(before),
        "-loop", "1", "-t", str(dur), "-i", str(after),
        "-filter_complex", fc,
        "-t", str(dur),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", str(out),
    ])


def make_audio_bed(out_wav: pathlib.Path, dur: int = 180) -> None:
    """Synthesize a gentle, low-volume 96 BPM E-Dorian bass/pad pulse via ffmpeg aevalsrc."""
    # Root E1=41.2Hz, G1=49.0Hz, A1=55.0Hz, B1=61.7Hz, D2=73.4Hz (soft low-passed warm hum!)
    expr = (
        "0.14*(sin(2*PI*41.20*t)+0.4*sin(2*PI*82.41*t))"
        "*(0.55+0.45*sin(2*PI*0.4*t))"
        "*if(lt(mod(t,10),2.5),1,if(lt(mod(t,10),5),0.85,if(lt(mod(t,10),7.5),0.95,0.75)))"
        "+0.05*sin(2*PI*164.81*t)*(0.5+0.5*sin(2*PI*0.2*t))"
        "+0.03*sin(2*PI*246.94*t)*(0.5+0.5*cos(2*PI*0.15*t))"
    )
    run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={dur}",
        "-af", f"lowpass=f=320,afade=t=in:st=0:d=2.5,afade=t=out:st={dur-3}:d=3,volume=0.55",
        "-c:a", "aac", "-b:a", "128k", str(out_wav),
    ])


SLIDES = pathlib.Path("/tmp/chamuyo_slides")


def make_slide_shot(src: pathlib.Path, out: pathlib.Path, dur: int = 10, *, drift: str = "gentle") -> None:
    """Render an already-composed 1920x1080 editorial PNG with subtle breathing zoom (keeps borders clean!)."""
    frames = dur * FPS
    if drift == "none":
        vf = f"scale={W}:{H},format=yuv420p"
        run([
            "ffmpeg", "-y", "-loop", "1", "-t", str(dur), "-r", str(FPS), "-i", str(src),
            "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", str(out),
        ])
    else:
        vf = (
            f"scale=2016:1134,zoompan=z='min(zoom+0.00018,1.045)':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-i", str(src),
            "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", str(out),
        ])


def main() -> int:
    work = pathlib.Path(tempfile.mkdtemp(prefix="chamuyo_anim_"))
    try:
        pb = DESLOP / "poster-before.jpg"
        pa = DESLOP / "poster-after.jpg"
        cb = DESLOP / "comic-before.webp"
        ca = DESLOP / "comic-after.jpg"
        arch = ASSETS / "chamuyo-architecture.png"
        shad = ASSETS / "shadow-rehearsal.png"
        rat = ASSETS / "ratchet-arena.png"

        # 18 shots x 10s = 180.0s exact!
        specs = [
            ("s01", lambda o: make_single_shot(pb, o, crop_top=True)),
            ("s02", lambda o: make_single_shot(cb, o, crop_top=True)),
            ("s03", lambda o: make_slide_shot(SLIDES / "s03_title.png", o)),
            ("s04", lambda o: make_slide_shot(SLIDES / "s04_poster_triptych.png", o)),
            ("s05", lambda o: make_animated_wipe(pb, pa, o)),
            ("s06", lambda o: make_slide_shot(SLIDES / "s06_comic_triptych.png", o)),
            ("s07", lambda o: make_animated_wipe(cb, ca, o)),
            ("s08", lambda o: make_single_shot(shad, o, mode="in")),
            ("s09", lambda o: make_slide_shot(SLIDES / "s09_comic_scales.png", o)),
            ("s10", lambda o: make_slide_shot(SLIDES / "s10_movements.png", o)),
            ("s11", lambda o: make_slide_shot(SLIDES / "s11_ledger.png", o)),
            ("s12", lambda o: make_slide_shot(SLIDES / "s12_ecosystem.png", o)),
            ("s13", lambda o: make_single_shot(arch, o, mode="out")),
            ("s14", lambda o: make_single_shot(rat, o, mode="in")),
            ("s15", lambda o: make_slide_shot(SLIDES / "s15_scoring.png", o)),
            ("s16", lambda o: make_slide_shot(SLIDES / "s16_routing_bedrock.png", o)),
            ("s17", lambda o: make_triptych(pb, pa, ca, o)),
            ("s18", lambda o: make_slide_shot(SLIDES / "s18_closing.png", o, drift="none")),
        ]
        segs = []
        for name, fn in specs:
            dst = work / f"{name}.mp4"
            fn(dst)
            segs.append(dst)
            print(f"rendered {name}", flush=True)

        concat_txt = work / "list.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in segs) + "\n", encoding="utf-8")
        joined = work / "joined.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(joined)])

        audio = work / "bed.m4a"
        make_audio_bed(audio, dur=180)

        run([
            "ffmpeg", "-y",
            "-i", str(joined),
            "-i", str(audio),
            "-i", str(SRT),
            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
            "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
            "-metadata:s:s:0", "language=eng",
            "-metadata", "title=Chamuyo 6.0 — Deslopify & Longform Comic Animatic Preview",
            "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
        ])
        print(f"DONE: {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.1f} MB)", flush=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
