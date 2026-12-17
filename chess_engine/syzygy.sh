#!/usr/bin/env bash
# Download Syzygy 3-4-5 WDL+DTZ tablebases (290 files, ~939 MB) from the Lichess mirror and
# verify every file against the mirror's published sha256 list. Idempotent: verified files are kept.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIR="$ROOT/.cache/syzygy"; TB="$DIR/tb"; B=https://tablebase.lichess.ovh/tables/standard
mkdir -p "$TB"; cd "$DIR"
curl -fsSL "$B/sha256" -o sha256.txt
: > files.txt
for d in 3-4-5-wdl 3-4-5-dtz; do
  curl -fsSL "$B/$d/" | grep -oE 'href="[^"]+\.rtb[wz]"' | sed -E 's/href="(.*)"/\1/' | sed "s#^#$d/#" >> files.txt
done
while read -r f; do
  n="$(basename "$f")"
  if [ ! -s "$TB/$n" ]; then curl -fsSL --retry 4 "$B/$f" -o "$TB/$n.part" && mv "$TB/$n.part" "$TB/$n"; fi
done < files.txt
cd "$TB"
grep -E ' (K[A-Z]*v[A-Z]*)\.rtb[wz]$' "$DIR/sha256.txt" | awk 'NR==FNR{want[$2]=$1;next} {print want[$0]"  "$0}' - <(ls *.rtb?) > "$DIR/verify.txt"
sha256sum -c --quiet "$DIR/verify.txt"
echo "syzygy OK: $(ls *.rtb? | wc -l) files in $TB"
