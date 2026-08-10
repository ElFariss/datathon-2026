#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/../out}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
RAW="$OUT/raw"
FINAL="$OUT/final"
THUMBS="$OUT/thumbnails"
mkdir -p "$RAW" "$FINAL" "$THUMBS"
cd "$HERE"
export PYTHONPATH="$HERE:${PYTHONPATH:-}"
export LIBGL_ALWAYS_SOFTWARE=1
export MESA_GL_VERSION_OVERRIDE=4.5
BG="#F8FAFC"

render_one() {
  local file="$1" scene="$2" slug="$3"
  echo "=== Rendering $slug ($scene) ==="
  xvfb-run -a -s "-screen 0 1920x1080x24" \
    manimgl "$file" "$scene" -w --hd --fps 30 --color "$BG" \
    --video_dir "$RAW" --file_name "$slug" --log-level WARNING
  local src
  src="$(find "$RAW" -type f -name "$slug*.mp4" -print | head -n 1)"
  if [[ -z "$src" ]]; then
    echo "Could not locate rendered file for $slug" >&2
    find "$RAW" -maxdepth 4 -type f -print
    exit 2
  fi
  local dur
  dur="$(ffprobe -v error -show_entries format=duration -of default=nk=1:nw=1 "$src")"
  python "$HERE/audio.py" "$slug" "$dur" "$OUT/${slug}.wav"
  ffmpeg -y -loglevel error -i "$src" -i "$OUT/${slug}.wav" \
    -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest \
    -movflags +faststart "$FINAL/${slug}.mp4"
  ffmpeg -y -loglevel error -ss 1.2 -i "$FINAL/${slug}.mp4" -frames:v 1 -q:v 2 "$THUMBS/${slug}.jpg"
  rm -f "$OUT/${slug}.wav"
}

render_one scenes_1_3.py RepoScanDemoFirst       01_repo_scan_demo_first
render_one scenes_1_3.py BeatSyncedSaaSFilm      02_beat_synced_saas_film
render_one scenes_1_3.py URLToAdBrief             03_url_to_ad_brief
render_one scenes_4_5.py OpenScreenWalkthrough    04_openscreen_walkthrough
render_one scenes_4_5.py OriginalManimExplainer   05_manim_original_explainer

printf '%s\n' "PasarPulse promotional suite — all light mode" > "$OUT/README.txt"
for f in "$FINAL"/*.mp4; do
  printf '%s\t%s seconds\n' "$(basename "$f")" "$(ffprobe -v error -show_entries format=duration -of default=nk=1:nw=1 "$f")" >> "$OUT/README.txt"
done
