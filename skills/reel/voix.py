# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["voxcpm==2.0.3", "torch==2.8.0", "torchaudio==2.8.0", "torchcodec==0.7.0", "soundfile", "numpy", "librosa", "faster-whisper", "av<19"]
# [[tool.uv.index]]
# name = "cpu"
# url = "https://download.pytorch.org/whl/cpu"
# explicit = true
# [tool.uv.sources]
# torch = { index = "cpu" }
# torchaudio = { index = "cpu" }
# ///
"""Voix off française naturelle (VoxCPM2, local, Apache-2.0) + instant de chaque mot.

Usage : uv run voix.py <moteur/src/reels/NOM>      lit script.json, écrit voix.json et moteur/public/NOM/voix.wav
        uv run voix.py --test

script.json : {"phrases": [{"id": "accroche", "texte": "Ton vieil iPad n'est pas *mort* !", "dit": "...", "pause": 0.3}]}
*mot* = mot clé mis en valeur ; "dit" (facultatif) = texte lu s'il doit différer du texte affiché ;
"pause" = silence ajouté après la phrase, en secondes. "prises" = essais par passage (2 par défaut, la meilleure est gardée).
"voix" = nom d'une référence du dossier voix-reference (max par défaut).
Voix personnelle : poser "ma-voix.wav" dans le dossier du reel (une prise, phrases dans l'ordre).
Compter 25 s de calcul par seconde de voix et par prise. Les passages déjà calculés sont gardés dans ~/.cache/reel/prises.
"""
import difflib
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ICI, PRISES = Path(__file__).resolve().parent, Path.home() / ".cache/reel/prises"


def norme(m):
    m = unicodedata.normalize("NFD", m.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in m if not unicodedata.combining(c)))


def decouper(texte):
    """Mots affichés ; la ponctuation isolée (« ? », « : ») reste collée au mot d'avant."""
    mots, cle = [], False
    for brut in texte.split():
        debut_cle = brut.startswith("*")
        cle = cle or debut_cle
        fin_cle = "*" in brut[1 if debut_cle else 0:]
        m = brut.replace("*", "")
        if mots and not norme(m):
            mots[-1]["mot"] += "\u00a0" + m
        else:
            mots.append({"mot": m, "cle": cle})
        if fin_cle:
            cle = False
    return mots


def aligner(mots, entendus, duree):
    """Donne un instant à chaque mot. Un mot transcrit autrement prend la place de ce qui a été entendu ; un mot
    non entendu se glisse entre ses voisins."""
    a, b = [norme(m["mot"]) for m in mots], [norme(e[0]) for e in entendus]
    for genre, i, i2, j, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if genre == "equal":
            for m, (_, d, f) in zip(mots[i:i2], entendus[j:j2]):
                m["debut"], m["fin"] = d, f
        elif i < i2:
            t = entendus[j][1] if j < j2 else mots[i - 1]["fin"] if i else 0
            fin = entendus[j2 - 1][2] if j < j2 else entendus[j][1] if j < len(entendus) else duree
            total, large = sum(len(m["mot"]) + 1 for m in mots[i:i2]), max(0, fin - t)
            for m in mots[i:i2]:
                m["debut"], t = t, t + large * (len(m["mot"]) + 1) / total
                m["fin"] = t
    return mots


def passages(phrases, maxi=190):
    """Regroupe les phrases : lues d'une traite, elles s'enchaînent comme à l'oral."""
    blocs = []
    for n, p in enumerate(phrases):
        t = p.get("dit") or p["texte"].replace("*", "")
        if blocs and len(blocs[-1][1]) + len(t) < maxi:
            blocs[-1][0].append(n)
            blocs[-1][1] += " " + t
        else:
            blocs.append([[n], t])
    return blocs


def generer(liste):
    """Processus à part : la mémoire du modèle (6 Go) est rendue avant l'écoute."""
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM

    torch.set_num_threads(8)
    m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)
    for x in json.loads(liste):
        torch.manual_seed(x["graine"])
        son = m.generate(text=x["texte"], prompt_wav_path=x["ref"], prompt_text=x["ref_texte"], reference_wav_path=x["ref"], cfg_value=2.0, inference_timesteps=10)
        sf.write(x["sortie"], son, m.tts_model.sample_rate)
        print(Path(x["sortie"]).name, f"{len(son) / m.tts_model.sample_rate:.1f} s", flush=True)


def ecouteur():
    from faster_whisper import WhisperModel

    w = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=8)
    return lambda wav: [(m.word, m.start, m.end) for s in w.transcribe(str(wav), language="fr", word_timestamps=True, vad_filter=True)[0] for m in s.words]


def noter(wav, texte, entendus):
    """(part du texte bien comprise, mélodie en demi-tons) : on garde la prise juste, puis la plus vivante."""
    import librosa
    import numpy as np

    a, b = "".join(norme(m) for m in texte.split()), "".join(norme(e[0]) for e in entendus)
    y, hz = librosa.load(wav, sr=16000)
    f0, parle, _ = librosa.pyin(y, fmin=65, fmax=450, sr=hz, frame_length=1024)
    st = 12 * np.log2(f0[parle] / np.median(f0[parle]))
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), float(st[abs(st) < 14].std())


def main(dossier):
    import numpy as np
    import soundfile as sf

    script = json.loads((dossier / "script.json").read_text())
    public = dossier.parents[2] / "public" / dossier.name
    public.mkdir(parents=True, exist_ok=True)
    PRISES.mkdir(parents=True, exist_ok=True)
    wav, brut, phrases = public / "voix.wav", PRISES / f"{dossier.name}.wav", script["phrases"]
    mots = [{**m, "phrase": n} for n, p in enumerate(phrases) for m in decouper(p["texte"])]
    perso = dossier / "ma-voix.wav"
    ecoute = None

    if perso.exists():
        son, hz = sf.read(perso, always_2d=True)
        son = son.mean(axis=1)
        ecoute = ecouteur()
    else:
        nom = script.get("voix", "max")
        ref, ref_texte = ICI / f"voix-reference/{nom}.wav", (ICI / f"voix-reference/{nom}.txt").read_text().strip()
        blocs, a_faire = passages(phrases), []
        for b in blocs:
            b.append([])
            for g in range(script.get("prises", 2)):
                cle = hashlib.sha256(f"{b[1]}|{ref_texte}|{g}".encode()).hexdigest()[:16]
                f = PRISES / f"{cle}.wav"
                b[2].append(f)
                if not f.exists():
                    a_faire.append({"texte": b[1], "graine": g + 1, "ref": str(ref), "ref_texte": ref_texte, "sortie": str(f)})
        if a_faire:
            subprocess.run([sys.executable, __file__, "--generer", json.dumps(a_faire)], check=True)
        ecoute, morceaux = ecouteur(), []
        for _, texte, fichiers in blocs:
            notes = {f: noter(f, texte, ecoute(f)) for f in fichiers}
            juste = max(n[0] for n in notes.values())
            f = max((f for f in fichiers if notes[f][0] >= juste - 0.02), key=lambda f: notes[f][1])
            print(f"{f.name}  compris {notes[f][0]:.0%}  mélodie {notes[f][1]:.1f}  | {texte[:60]}…")
            son, hz = sf.read(f)
            fort = np.flatnonzero(np.abs(son) > 0.01 * np.abs(son).max())
            morceaux += [son[max(0, fort[0] - int(0.03 * hz)): fort[-1] + int(0.12 * hz)], np.zeros(int(0.1 * hz))]
        son = np.concatenate(morceaux)

    # Premier calage, puis silences demandés insérés au plus calme entre deux phrases.
    sf.write(brut, son, hz)
    aligner(mots, ecoute(brut), len(son) / hz)
    coupes, avant = [], 0
    for n, p in enumerate(phrases):
        fin = max(m["fin"] for m in mots if m["phrase"] == n)
        suite = min((m["debut"] for m in mots if m["phrase"] == n + 1), default=len(son) / hz)
        a, b = int((min(fin, suite) - 0.06) * hz), int((max(fin, suite) + 0.06) * hz)
        pas = int(0.02 * hz)
        ici = min(range(max(a, avant), max(b, avant + 1), pas), key=lambda i: float(np.sum(son[i: i + pas] ** 2)) + (0 if i + pas <= len(son) else 9e9), default=len(son))
        ici = len(son) if n == len(phrases) - 1 else ici + pas // 2
        coupes += [son[avant:ici], np.zeros(int(hz * p.get("pause", 0)))]
        avant = ici
    son = np.concatenate(coupes)
    sf.write(brut, son, hz)
    # Traitement de voix off : grave inutile coupé, niveau régulier, un peu de présence.
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(brut), "-af",
                    "highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=4dB,equalizer=f=3500:t=q:w=1.2:g=1.5,alimiter=limit=0.9:level=false", "-ar", "48000", str(wav)], check=True)
    duree, entendus = len(son) / hz, ecoute(wav)
    aligner(mots, entendus, duree)
    bornes = [(min(m["debut"] for m in mots if m["phrase"] == n), max(m["fin"] for m in mots if m["phrase"] == n)) for n in range(len(phrases))]
    sortie = {"duree": round(duree, 3), "phrases": [
        {"id": p["id"], "debut": round(bornes[n][0], 3), "fin": round(bornes[n][1], 3),
         "mots": [{"mot": m["mot"], "cle": m["cle"], "debut": round(m["debut"], 3), "fin": round(m["fin"], 3)} for m in mots if m["phrase"] == n]}
        for n, p in enumerate(phrases)]}
    (dossier / "voix.json").write_text(json.dumps(sortie, ensure_ascii=False, indent=1))
    print(f"{duree:.1f} s, {len(mots)} mots, {len(mots) / duree:.1f} mots/s")
    print("Entendu :", "".join(e[0] for e in entendus).strip())


def test():
    m = decouper("Tu joues ? Il passe en *mode jeu*, vite.")
    assert [x["mot"] for x in m] == ["Tu", "joues\u00a0?", "Il", "passe", "en", "mode", "jeu,", "vite."]
    assert [x["mot"] for x in m if x["cle"]] == ["mode", "jeu,"]
    mots = [{**x, "phrase": n} for n, t in enumerate(["un *deux* trois", "quatre cinq"]) for x in decouper(t)]
    aligner(mots, [("Un", 0.0, 0.2), (" trois.", 0.8, 1.0), (" quatres", 1.2, 1.6), (" cinq", 1.6, 2.0)], 2)
    assert mots[1]["debut"] == 0.2 and abs(mots[1]["fin"] - 0.8) < 1e-6
    assert mots[3]["debut"] == 1.2 and abs(mots[3]["fin"] - 1.6) < 1e-6
    t = [x["debut"] for x in mots]
    assert t == sorted(t)
    b = passages([{"texte": "a" * 100}, {"texte": "b" * 80}, {"texte": "c" * 50}])
    assert [x[0] for x in b] == [[0, 1], [2]]
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        test()
    elif sys.argv[1:2] == ["--generer"]:
        generer(sys.argv[2])
    elif len(sys.argv) == 2:
        main(Path(sys.argv[1]).resolve())
    else:
        sys.exit(__doc__)
