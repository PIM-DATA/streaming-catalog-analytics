"""Download the Lucide icons (ISC licence) used by the dashboard into dashboard/icons/icons.json.

Run once, or after adding a name to ICONS:  python3 scripts/fetch_icons.py
"""
import json
import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dashboard" / "icons" / "icons.json"
ICONS = """layout-dashboard trending-up history globe calendar-days layers users text-search clapperboard film tv
users-round calendar-plus shield-check drama timer hourglass search library laugh video swords heart siren ghost
blocks eye sparkles rocket mic music star trophy rainbow leaf graduation-cap church flag map-pin calendar-check
calendar-clock repeat percent user handshake megaphone baby popcorn ticket languages archive clock-arrow-up
circle-play flame palette landmark coffee scale""".split()

icons = json.loads(OUT.read_text()) if OUT.exists() else {}
for name in ICONS:
    if name in icons:
        continue
    try:
        svg = urllib.request.urlopen(f"https://unpkg.com/lucide-static@0.460.0/icons/{name}.svg", timeout=20).read().decode()
        icons[name] = re.sub(r"\s+", " ", re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)).strip()
    except Exception as e:
        print("missing:", name, e)
OUT.write_text(json.dumps(icons, indent=0))
print(len(icons), "icons")
