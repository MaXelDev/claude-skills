# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["yt-dlp[default,curl-cffi]", "faster-whisper", "av<19"]  # av 19 casse faster-whisper
# ///
"""Télécharge un TikTok et en extrait tout ce que Claude peut lire.

Usage : uv run extraire.py <lien> [dossier_de_sortie]
        uv run extraire.py --test
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

IMAGES_MAX = 64  # 8 planches de 8 images


def lien_valide(url):
    p = urlparse(url)
    hote = p.hostname or ""
    return p.scheme == "https" and (hote == "tiktok.com" or hote.endswith(".tiktok.com"))


def pas_images(duree):
    """Secondes entre deux images : 0,5 s au plus fin, élargi pour les vidéos longues."""
    return max(0.5, duree / IMAGES_MAX)


def taux(n, vues):
    return round(100 * n / vues, 2) if n is not None and vues else None


def ff(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg a échoué :\n{r.stderr[-1500:]}")
    return r.stderr


def telecharger(url, base):
    import yt_dlp

    # Le ffmpeg de Fedora ne décode pas le HEVC : préférer la version H.264.
    opts = {"format_sort": ["vcodec:h264"], "outtmpl": str(base / "%(id)s/travail/video.%(ext)s"), "noplaylist": True, "quiet": True, "noprogress": True}
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            info = y.extract_info(url)
            if info.get("_type") == "playlist":
                sys.exit("Ce lien mène à un profil ou une liste, pas à une vidéo.")
            return info, Path(info["requested_downloads"][0]["filepath"])
    except yt_dlp.utils.DownloadError as e:
        sys.exit(f"Téléchargement impossible : {e}")


def transcrire(video):
    from faster_whisper import WhisperModel

    modele = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=8)
    segments, info = modele.transcribe(str(video), vad_filter=True)
    lignes = [{"debut": round(s.start, 1), "fin": round(s.end, 1), "texte": s.text.strip()} for s in segments]
    return {"langue": info.language, "confiance_langue": round(info.language_probability, 2), "segments": lignes}


def main(url, base):
    if not lien_valide(url):
        sys.exit("Ce n'est pas un lien https://…tiktok.com")
    info, video = telecharger(url, base)
    travail = video.parent

    sonde = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video)],
        capture_output=True, text=True, check=True).stdout)
    flux = {s["codec_type"]: s for s in sonde["streams"]}
    duree = float(sonde["format"]["duration"])
    image, son = flux.get("video"), flux.get("audio")

    coupes, planches, pas = [], [], None
    if image:
        log = ff("-i", str(video), "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-")
        coupes = [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", log)]
        pas = pas_images(duree)
        ff("-i", str(video), "-an", "-vf",
           f"fps=1/{pas}:round=up:start_time=0,scale=400:-2,"
           "drawtext=text='%{pts\\:hms}':x=6:y=6:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7,"
           "tile=4x2:padding=4", "-fps_mode", "vfr", str(travail / "planche_%02d.png"))
        planches = [str(p) for p in sorted(travail.glob("planche_*.png"))]

    volume = None
    if son:
        log = ff("-i", str(video), "-vn", "-af", "volumedetect", "-f", "null", "-")
        volume = dict(re.findall(r"(mean_volume|max_volume): (-?[\d.]+ dB)", log))

    vues = info.get("view_count")
    date = info.get("timestamp")
    donnees = {
        "lien": info.get("webpage_url"),
        "auteur": info.get("uploader"),
        "nom_affiche": info.get("channel") or info.get("creator"),
        "publie_le_utc": datetime.fromtimestamp(date, timezone.utc).isoformat() if date else None,
        "analyse_le_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "description": info.get("description"),
        "hashtags": re.findall(r"#(\w+)", info.get("description") or ""),
        "musique": {"titre": info.get("track"), "artistes": info.get("artists")},
        "stats": {
            "vues": vues, "likes": info.get("like_count"), "commentaires": info.get("comment_count"),
            "partages": info.get("repost_count"), "enregistrements": info.get("save_count"),
        },
        "taux_pour_100_vues": {
            "likes": taux(info.get("like_count"), vues), "commentaires": taux(info.get("comment_count"), vues),
            "partages": taux(info.get("repost_count"), vues), "enregistrements": taux(info.get("save_count"), vues),
        },
        "technique": {
            "duree_s": round(duree, 1),
            "resolution": f"{image['width']}x{image['height']}" if image else None,
            "images_par_s": image["avg_frame_rate"] if image else None,
            "volume": volume,
        },
        "montage": {
            "coupes_detectees": len(coupes), "instants_s": coupes,
            "duree_moyenne_plan_s": round(duree / (len(coupes) + 1), 2) if image else None,
        },
        "transcription": transcrire(video) if son else None,
        "planches": planches, "pas_entre_images_s": pas,
    }
    sortie = travail.parent / "donnees.json"
    sortie.write_text(json.dumps(donnees, ensure_ascii=False, indent=2))
    print(sortie)


def test():
    assert lien_valide("https://vm.tiktok.com/ZM123/") and lien_valide("https://www.tiktok.com/@a/video/1")
    assert not lien_valide("https://tiktok.com.pirate.fr/x") and not lien_valide("file:///etc/passwd")
    assert not lien_valide("--exec=ls")
    assert pas_images(10) == 0.5 and pas_images(640) == 10
    assert taux(5, 200) == 2.5 and taux(None, 200) is None and taux(5, 0) is None
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    elif len(sys.argv) in (2, 3):
        main(sys.argv[1], Path(sys.argv[2] if len(sys.argv) == 3 else "analyses").resolve())
    else:
        sys.exit(__doc__)
