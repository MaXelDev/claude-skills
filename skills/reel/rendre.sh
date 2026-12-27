#!/usr/bin/env bash
# Usage : rendre.sh <dossier moteur> <nom du reel> [brouillon|final]   -> <projet>/videos/<nom>.mp4
# brouillon : 1080x1920, 30 images/s, quelques minutes, pour vérifier.
# final     : calculé en double définition à 240 images/s, puis réduit en 1080x1920 à 60 images/s :
#             bords lisses, vrai flou de mouvement. Environ 1 min par seconde de vidéo ; reprend où il s'est arrêté.
# GL=swangle si la machine n'a pas de carte graphique utilisable (3 fois plus lent).
set -euo pipefail
cd "$1"; nom=$2; mode=${3:-brouillon}; sortie="$(cd .. && pwd)/videos"; mkdir -p "$sortie"
# Priorité minimale et moitié des coeurs : le PC reste utilisable.
doux=(nice -n 19 taskset -c "${COEURS:-$(($(nproc) / 2))-$(($(nproc) - 1))}")
r=$(echo "$PWD"/node_modules/@remotion/compositor-linux-*-gnu)
ffr() { LD_LIBRARY_PATH="$r" "${doux[@]}" "$r/ffmpeg" -y -loglevel error "$@"; }
travail="${XDG_CACHE_HOME:-$HOME/.cache}/reel/rendu/$nom"; mkdir -p "$travail"
npx tsc --noEmit
if [ "$mode" = final ]; then ips=240 echelle=2; else ips=30 echelle=1; fi
export REMOTION_IPS=$ips
nav="${CHROME:-$(command -v google-chrome || command -v chromium)}"
total=$(jq "(.duree * $ips) | ceil" "src/reels/$nom/voix.json")
# Toute modification du moteur ou de ce reel invalide les morceaux déjà calculés.
cle=$({ find src/*.* "src/reels/$nom" public/*.* public/sons "public/$nom" -type f -print0 | sort -z | xargs -0 sha256sum; echo "$mode"; } | sha256sum | cut -c1-12)
find "$travail" -mindepth 1 -maxdepth 1 ! -name "$cle" -exec rm -r {} +
mkdir -p "$travail/$cle"; m="$travail/$cle"
[ -d "$m/site" ] || "${doux[@]}" npx remotion bundle src/index.ts --out-dir="$m/site" --log=error
pas=$((ips * 2)); : > "$m/liste.txt"
for ((d = 0; d < total; d += pas)); do
  f=$((d + pas - 1 < total ? d + pas - 1 : total - 1)); bout="$m/$(printf %06d "$d").mp4"
  echo "file '$bout'" >> "$m/liste.txt"
  [ -f "$bout" ] && continue
  "${doux[@]}" npx remotion render "$m/site" "$nom" "$m/tmp.mp4" --frames="$d-$f" --muted --scale="$echelle" --concurrency="${CONC:-4}" \
    --browser-executable="$nav" --gl="${GL:-angle}" --color-space=bt709 --image-format=jpeg --jpeg-quality=96 --codec=h264 --crf=12 --x264-preset=veryfast --log=error
  if [ "$mode" = final ]; then
    # Médiane de 3 images : efface les lettres que la carte graphique abîme parfois sur une seule image.
    # Moyenne de 4 images : l'obturateur d'une vraie caméra.
    # Le ffmpeg de Remotion a libx264 mais pas ces filtres, celui de Fedora l'inverse : on les enchaîne.
    brut=(-c:v rawvideo -pix_fmt yuv420p -f avi)
    ffr -i "$m/tmp.mp4" -vf "scale=1080:1920:flags=lanczos+accurate_rnd" "${brut[@]}" - |
      "${doux[@]}" ffmpeg -loglevel error -f avi -i - -vf "tpad=start=1:stop=1:start_mode=clone:stop_mode=clone,tmedian=radius=1,tmix=frames=4,select='eq(mod(n,4),3)',setpts=N/60/TB" -r 60 "${brut[@]}" - |
      ffr -f avi -i - -c:v libx264 -preset slow -crf 14 -g 60 -pix_fmt yuv420p "$m/tmp2.mp4"
    rm "$m/tmp.mp4"; mv "$m/tmp2.mp4" "$bout"
  else mv "$m/tmp.mp4" "$bout"; fi
  echo "$((100 * (f + 1) / total)) %"
done
"${doux[@]}" npx remotion render "$m/site" "$nom" "$m/son.wav" --codec=wav --browser-executable="$nav" --log=error
# Volume TikTok en deux passes : mesure, puis réglage exact.
mes=$(ffmpeg -hide_banner -nostats -i "$m/son.wav" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
j() { jq -r ".$1" <<<"$mes"; }
ffmpeg -y -loglevel error -f concat -safe 0 -i "$m/liste.txt" -i "$m/son.wav" -map 0:v -map 1:a -c:v copy \
  -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(j input_i):measured_TP=$(j input_tp):measured_LRA=$(j input_lra):measured_thresh=$(j input_thresh):offset=$(j target_offset)" -ar 48000 -c:a aac -b:a 256k -shortest -movflags +faststart "$sortie/$nom.mp4"
echo "$sortie/$nom.mp4"
