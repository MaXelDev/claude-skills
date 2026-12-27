#!/usr/bin/env python3
"""Affiche le quota Claude (session de 5 h et semaine) et les heures de remise à zéro.

Lit le jeton de Claude Code sur ce PC et ne l'envoie qu'à api.anthropic.com. Il n'est ni affiché, ni copié, ni renouvelé.
shortcut: adresse non documentée par Anthropic, à revoir si elle change ; sur macOS le jeton est dans le trousseau, non géré ici.
Usage : python3 quota.py | python3 quota.py --test"""
import json, os, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

CHAMPS = {"session": "five_hour", "semaine": "seven_day"}


def lire():
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    o = json.loads((base / ".credentials.json").read_text())["claudeAiOauth"]
    if o.get("expiresAt", 0) < time.time() * 1000:
        raise RuntimeError("jeton expiré, relancer Claude Code")
    req = urllib.request.Request("https://api.anthropic.com/api/oauth/usage", headers={
        "Authorization": "Bearer " + o["accessToken"], "anthropic-beta": "oauth-2025-04-20"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def lignes(v):
    for nom, champ in CHAMPS.items():
        pct, fin = float(v[champ]["utilization"]), v[champ].get("resets_at")
        quand = datetime.fromisoformat(fin).astimezone().strftime("%d/%m à %H:%M") if fin else "heure inconnue"
        yield f"{nom} : {pct:.0f} % utilisés, remise à zéro : {quand}"


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        r = list(lignes({"five_hour": {"utilization": 12.4, "resets_at": None}, "seven_day": {"utilization": 90, "resets_at": "2026-01-02T03:04:05+00:00"}}))
        assert r[0] == "session : 12 % utilisés, remise à zéro : heure inconnue" and r[1].startswith("semaine : 90 %")
        print("ok")
    else:
        try:
            print(*lignes(lire()), sep="\n")
        except Exception as e:
            sys.exit(f"Quota indisponible ({type(e).__name__}) : {e}")
