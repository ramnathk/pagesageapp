#!/bin/bash
# Split a PDF into as few parts as possible, each guaranteed under a max size.
# Usage: ./split.sh input.pdf [max-size-MB]
#   max-size-MB  hard cap per part, 1024-based (default 48)
set -euo pipefail

SRC="${1:?usage: $0 input.pdf [max-size-MB]}"
MAXMB="${2:-48}"
LIMIT=$((MAXMB * 1024 * 1024))

command -v qpdf >/dev/null || { echo "qpdf not found: brew install qpdf" >&2; exit 1; }
[[ -f "$SRC" ]] || { echo "no such file: $SRC" >&2; exit 1; }

PROBE=$(mktemp -t splitprobe).pdf
trap 'rm -f "$PROBE"' EXIT

fits() { qpdf "$SRC" --pages "$SRC" "$1-$2" -- "$PROBE" 2>/dev/null && [[ $(stat -f%z "$PROBE") -le $LIMIT ]]; }
mb() { awk -v b="$1" 'BEGIN{printf "%.1f", b/1048576}'; }

TOTAL=$(qpdf --show-npages "$SRC")
SRCBYTES=$(stat -f%z "$SRC")
BASE="${SRC%.pdf}"

# Starting guess: even split at the average density implied by the cap.
CHUNK=$(( TOTAL * LIMIT / SRCBYTES )); (( CHUNK < 1 )) && CHUNK=1

echo "source : $SRC  ($(mb "$SRCBYTES")MB, $TOTAL pages)"
echo "cap    : ${MAXMB}MB per part  (starting guess ~$CHUNK pages/part)"
echo

part=1; start=1
while (( start <= TOTAL )); do
  hi=$TOTAL; lo=$start; best=0
  guess=$(( start + CHUNK - 1 )); (( guess > TOTAL )) && guess=$TOTAL

  printf "part %-2d: probing from page %d ... " "$part" "$start"
  if fits "$start" "$guess"; then
    best=$guess; lo=$((guess + 1))          # guess fits, try to grow
  else
    hi=$((guess - 1))                        # too big, shrink
  fi

  while (( lo <= hi )); do
    mid=$(( (lo + hi) / 2 ))
    if fits "$start" "$mid"; then best=$mid; lo=$((mid + 1)); else hi=$((mid - 1)); fi
  done

  if (( best == 0 )); then
    echo "FAILED"
    echo "  page $start alone exceeds ${MAXMB}MB — raise the cap or compress the source." >&2
    exit 1
  fi

  out=$(printf "%s-part%02d.pdf" "$BASE" "$part")
  qpdf "$SRC" --pages "$SRC" "$start-$best" -- "$out"
  printf "pages %d-%d -> %s (%sMB)\n" "$start" "$best" "$(basename "$out")" "$(mb "$(stat -f%z "$out")")"

  start=$((best + 1)); part=$((part + 1))
done

echo
echo "done: $((part - 1)) parts, all under ${MAXMB}MB"
