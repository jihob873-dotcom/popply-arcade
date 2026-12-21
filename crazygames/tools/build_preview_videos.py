#!/usr/bin/env python3
"""Cut, compose and encode the two Core Breaker preview videos.

Sources
  videos/_capture/land_main    home -> Start -> stage 1 -> 3 stars -> stage 2   (60 fps, 1920x1080)
  videos/_capture/land_dense   stage 14 mid-campaign play                        (60 fps, 1920x1080)
  covers/cover-1920x1080.png   title card for the landscape video
  covers/cover-800x1200.png    title card for the portrait video
  videos/_frames/portrait_backdrop.png   designed 2:3 backdrop (title + stars)

Output
  videos/core-breaker-preview-1920x1080.mp4
  videos/core-breaker-preview-1080x1620.mp4
Silent H.264, 60 fps, faststart.
"""
import json
import os
import pathlib
import subprocess
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]          # crazygames/
CAP = ROOT / "videos" / "_capture"
WORK = ROOT / "videos" / "_frames"
OUT = ROOT / "videos"
WORK.mkdir(parents=True, exist_ok=True)

FPS = 60
INTRO_FRAMES = 84           # 1.40 s title card, cut straight into gameplay (no dissolve:
                            # a dissolve double-exposes the cover title over the home screen)

# ---- edit decision list (frame ranges are inclusive-exclusive) ----
MAIN = CAP / "land_main"
DENSE = CAP / "land_dense"
CUTS = [
    (MAIN, 0, 500),         # home -> Start -> launch -> stage 1 clear screen
    (MAIN, 556, 835),       # rest of the clear screen -> Next stage -> stage 2 play
    (DENSE, 140, 390),      # mid-campaign stage 14
]


def seq_dir(name, cuts):
    d = WORK / name
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.jpg"):
        f.unlink()
    n = 0
    for base, a, b in cuts:
        for i in range(a, b):
            src = base / f"f{i:05d}.jpg"
            dst = d / f"f{n:05d}.jpg"
            if dst.exists():
                dst.unlink()
            try:
                os.link(src, dst)
            except OSError:
                dst.write_bytes(src.read_bytes())
            n += 1
    return d, n


def title_card(src, w, h, name, zoom=1.05):
    """Render the cover as a still with a slow push-in (float crops, no jitter)."""
    d = WORK / name
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.png"):
        f.unlink()
    img = Image.open(src).convert("RGB")
    # work from a 2x source so the crop always downsamples (crisp, no shimmer)
    big = img.resize((img.width * 3, img.height * 3), Image.LANCZOS)
    for i in range(INTRO_FRAMES):
        t = i / max(1, INTRO_FRAMES - 1)
        z = 1.0 + (zoom - 1.0) * t
        cw, ch = big.width / z, big.height / z
        left = (big.width - cw) / 2
        top = (big.height - ch) / 2
        frame = big.resize((w, h), Image.LANCZOS, box=(left, top, left + cw, top + ch))
        frame.save(d / f"f{i:05d}.png")
    return d


def run(cmd):
    print(" ".join(str(c) for c in cmd)[:400], flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def encode_land(out_path):
    game, n = seq_dir("land_game", CUTS)
    intro = title_card(ROOT / "covers" / "cover-1920x1080.png", 1920, 1080, "land_intro")
    duration = (INTRO_FRAMES + n) / FPS
    fc = (
        f"[0:v]scale=in_range=full:out_range=tv,format=yuv420p,fps={FPS}[a];"
        f"[1:v]scale=1920:1080:flags=lanczos:in_range=full:out_range=tv,format=yuv420p,fps={FPS}[b];"
        f"[a][b]concat=n=2:v=1:a=0[v]"
    )
    run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", intro / "f%05d.png",
         "-framerate", str(FPS), "-i", game / "f%05d.jpg",
         "-filter_complex", fc, "-map", "[v]", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
         "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-r", str(FPS), "-movflags", "+faststart", out_path])
    return n, duration


def encode_port(out_path):
    game, n = seq_dir("port_game", CUTS)
    intro = title_card(ROOT / "covers" / "cover-800x1200.png", 1080, 1620, "port_intro")
    backdrop = WORK / "portrait_backdrop.png"
    duration = (INTRO_FRAMES + n) / FPS
    fc = (
        f"[1:v]scale=1080:608:flags=lanczos:in_range=full:out_range=tv,setsar=1[g];"
        f"[0:v][g]overlay=0:600:shortest=1,format=yuv420p,fps={FPS}[b];"
        f"[2:v]scale=in_range=full:out_range=tv,format=yuv420p,fps={FPS}[a];"
        f"[a][b]concat=n=2:v=1:a=0[v]"
    )
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", backdrop,
         "-framerate", str(FPS), "-i", game / "f%05d.jpg",
         "-framerate", str(FPS), "-i", intro / "f%05d.png",
         "-filter_complex", fc, "-map", "[v]", "-an",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
         "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-r", str(FPS), "-movflags", "+faststart", out_path])
    return n, duration


def main():
    land = OUT / "core-breaker-preview-1920x1080.mp4"
    port = OUT / "core-breaker-preview-1080x1620.mp4"
    n1, d1 = encode_land(land)
    print(f"landscape: {n1} gameplay frames, {d1:.2f}s -> {land} ({land.stat().st_size/1e6:.1f} MB)")
    n2, d2 = encode_port(port)
    print(f"portrait:  {n2} gameplay frames, {d2:.2f}s -> {port} ({port.stat().st_size/1e6:.1f} MB)")

asyncio_note = None
if __name__ == "__main__":
    main()
