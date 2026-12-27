#!/usr/bin/env python3
"""Contrôle un reel rendu : format, volume, passages figés, planche d'images à regarder.

Usage : python3 controle.py <video.mp4> [images par seconde de la planche, 1.5 par défaut]
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def sortie(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-800:])
    return r.stdout + r.stderr


if len(sys.argv) < 2:
    sys.exit(__doc__)
video, ips = Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "1.5"
infos = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video], capture_output=True, text=True, check=True).stdout)
v = next(s for s in infos["streams"] if s["codec_type"] == "video")
duree = float(infos["format"]["duration"])
analyse = sortie("ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "freezedetect=n=0.0004:d=0.7", "-af", "ebur128=peak=true", "-f", "null", "-")
volume = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", analyse)[-1])
crete = float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", analyse)[-1])
figes = re.findall(r"freeze_start: ([\d.]+)", analyse)
points = [
    ("1080x1920", (v["width"], v["height"]) == (1080, 1920), f'{v["width"]}x{v["height"]}'),
    ("H.264 lisible partout", v["codec_name"] == "h264" and v["pix_fmt"] in ("yuv420p", "yuvj420p"), f'{v["codec_name"]} {v["pix_fmt"]}'),
    ("durée 15 à 90 s", 15 <= duree <= 90, f"{duree:.1f} s"),
    ("volume -14 LUFS (±1,5)", abs(volume + 14) <= 1.5, f"{volume} LUFS"),
    ("pas de saturation", crete <= -0.5, f"{crete} dB"),
    ("aucun passage figé", not figes, ", ".join(figes) or "aucun"),
]
for nom, ok, valeur in points:
    print("ok   " if ok else "RATÉ ", nom, "->", valeur)
for f in video.parent.glob(video.stem + "_planche_*.png"):
    f.unlink()
sortie("ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf",
       f"fps={ips},scale=360:-2,drawtext=text='%{{pts\\:flt}}':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.7,tile=5x2", str(video.parent / f"{video.stem}_planche_%02d.png"))
print("À regarder :", *sorted(str(f) for f in video.parent.glob(video.stem + "_planche_*.png")), sep="\n  ")
sys.exit(not all(p[1] for p in points))
