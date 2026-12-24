#!/usr/bin/env bash
#
# Render a chart from the site to a PNG, for posting somewhere that cannot
# run JavaScript.
#
#   tools/export-chart.sh                        # the scatter, 2400 px wide
#   tools/export-chart.sh tier3                  # another chart
#   tools/export-chart.sh scatter 3000           # another width
#   tools/export-chart.sh scatter 2400 social    # 16:9, for feeds that crop
#
# The picture comes from the site's own code and data by way of
# tools/export-chart.html, so it cannot say something the site does not.
# Run docs/build_data.py first if results/ has changed.
#
# Chrome renders at a device scale factor rather than a larger layout, so
# text and lines stay at the proportions the site uses and come out sharp.

set -euo pipefail

CHART="${1:-scatter}"
WIDTH="${2:-2400}"
PRESET="${3:-full}"

case "$CHART" in
  scatter|tier3|tier4) ;;
  *) echo "export-chart.sh: unknown chart '$CHART' (scatter, tier3 or tier4)" >&2; exit 2 ;;
esac
case "$PRESET" in
  full|social) ;;
  *) echo "export-chart.sh: unknown preset '$PRESET' (full or social)" >&2; exit 2 ;;
esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(dirname "$here")"
name="chart-$CHART"
[ "$PRESET" = social ] && name="$name-social"
out="$root/docs/assets/$name.png"

if [ ! -f "$root/docs/assets/data.js" ]; then
  echo "export-chart.sh: docs/assets/data.js is missing; run python3 docs/build_data.py" >&2
  exit 1
fi

chrome=""
for c in \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "/Applications/Chromium.app/Contents/MacOS/Chromium" \
  "$(command -v google-chrome || true)" \
  "$(command -v chromium || true)" \
  "$(command -v chromium-browser || true)"
do
  if [ -n "$c" ] && [ -x "$c" ]; then chrome="$c"; break; fi
done
if [ -z "$chrome" ]; then
  echo "export-chart.sh: no Chrome or Chromium found; install one, or screenshot the site by hand" >&2
  exit 1
fi

# The page is laid out at 1000 px and scaled up, so the factor sets the
# resolution. bc keeps the fraction; without it 2400/1000 would be 2.
#
# Render a tenth larger than asked for. Trimming to the card takes an unknown
# slice off the edges, so this leaves room to come back down to exactly the
# requested width, and reducing an image keeps it sharp where enlarging would
# not.
#
# The social preset lays out wider. The plot keeps its own proportions
# whatever the width, while the heading and the source line are a fixed
# height, so a wider page is a shallower card — which is what 16:9 wants.
# Widening indefinitely would shrink the lettering, so this goes far enough
# to leave only a slim margin either side.
PAGE_W=1000
[ "$PRESET" = social ] && PAGE_W=1250
SCALE="$(echo "scale=4; $WIDTH * 1.1 / $PAGE_W" | bc)"

# Taller than any of the charts needs, because Chrome photographs the window
# rather than the page: too short silently cuts the bottom off, while too tall
# only leaves background that the trim below takes away.
PAGE_H=1100

profile="$(mktemp -d)"
trap 'rm -rf "$profile"' EXIT

"$chrome" \
  --headless \
  --disable-gpu \
  --hide-scrollbars \
  --force-device-scale-factor="$SCALE" \
  --window-size="$PAGE_W,$PAGE_H" \
  --user-data-dir="$profile" \
  --screenshot="$out" \
  "file://$here/export-chart.html?chart=$CHART&preset=$PRESET" \
  >/dev/null 2>&1

if [ ! -s "$out" ]; then
  echo "export-chart.sh: Chrome produced no image" >&2
  exit 1
fi

# Chrome photographs the whole window, so the picture ends in whatever
# background the chart did not need. Cut back to the card itself and give it
# an even margin, which also makes the height follow the chart instead of
# a number kept in step by hand.
python3 - "$out" "$WIDTH" "$PRESET" <<'PY'
import sys
from PIL import Image

path, want, preset = sys.argv[1], int(sys.argv[2]), sys.argv[3]
im = Image.open(path).convert("RGB")
bg = im.getpixel((0, 0))

# Where the picture stops being page background. The card's shadow fades out
# over several pixels, so allow a little drift before calling it content.
def differs(px):
    return any(abs(a - b) > 6 for a, b in zip(px, bg))

w, h = im.size
px = im.load()
rows = [y for y in range(h) if any(differs(px[x, y]) for x in range(0, w, 4))]
cols = [x for x in range(w) if any(differs(px[x, y]) for y in range(0, h, 4))]
if not rows or not cols:
    print("export-chart.sh: the page rendered blank", file=sys.stderr)
    sys.exit(1)

card = im.crop((cols[0], rows[0], cols[-1] + 1, rows[-1] + 1))

if preset == "social":
    # Exactly 16:9, with the whole card inside it. Feeds crop a taller
    # picture towards its middle, which would take the heading off the top
    # and the source off the bottom; sized to fit, nothing is lost. Any
    # room left over becomes background, which the card already sits on.
    W, H = want, round(want * 9 / 16)
    m = round(W * 0.014)
    fit = min((W - 2 * m) / card.width, (H - 2 * m) / card.height)
    card = card.resize(
        (max(1, round(card.width * fit)), max(1, round(card.height * fit))),
        Image.LANCZOS,
    )
    out = Image.new("RGB", (W, H), bg)
    out.paste(card, ((W - card.width) // 2, (H - card.height) // 2))
else:
    m = round(card.width * 0.016)
    out = Image.new("RGB", (card.width + 2 * m, card.height + 2 * m), bg)
    out.paste(card, (m, m))
    # Down to the width that was asked for, keeping the proportions.
    if out.width != want:
        out = out.resize((want, round(out.height * want / out.width)), Image.LANCZOS)

out.save(path, optimize=True)
PY

size="$(python3 -c "
import struct
d = open('$out','rb').read(33)
print('%dx%d' % struct.unpack('>II', d[16:24]))
")"
bytes="$(wc -c < "$out" | tr -d ' ')"
echo "Wrote docs/assets/$name.png  ($size, $bytes bytes)"
