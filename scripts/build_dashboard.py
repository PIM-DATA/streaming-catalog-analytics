"""Embed data/clean/*.csv into dashboard/template.html -> dashboard/index.html

Run from the project root:  python3 scripts/build_dashboard.py
"""
import json
from pathlib import Path

import pandas as pd

from analysis import THEME, build as build_analysis
from decor import bundle, decorate

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"

t = pd.read_csv(CLEAN / "titles.csv")


def bridge(name):
    """Return (sorted label list, {show_id: [label index, ...]})."""
    b = pd.read_csv(CLEAN / f"title_{name}.csv")
    labels = b[name].value_counts().index.tolist()
    idx = {v: i for i, v in enumerate(labels)}
    b["i"] = b[name].map(idx)
    return labels, b.groupby("show_id")["i"].apply(list).to_dict()


countries, c_map = bridge("country")
# genres are shown as shared themes, because every platform names its genres differently
_g = pd.read_csv(CLEAN / "title_genre.csv")
_g["theme"] = _g["genre"].map(THEME)
_g = _g.dropna(subset=["theme"])[["show_id", "theme"]].drop_duplicates()
genres = _g["theme"].value_counts().index.tolist()
_gi = {v: i for i, v in enumerate(genres)}
g_map = _g.assign(i=_g["theme"].map(_gi)).groupby("show_id")["i"].apply(list).to_dict()
platforms = ["Netflix", "Prime Video", "Hulu", "Disney+"]
p_idx = {v: i for i, v in enumerate(platforms)}
directors, d_map = bridge("director")
actors, a_map = bridge("actor")

ratings = t["rating"].dropna().value_counts().index.tolist()
r_idx = {v: i for i, v in enumerate(ratings)}
audiences = ["Kids", "Family", "Teens", "Adults", "Not rated"]
au_idx = {v: i for i, v in enumerate(audiences)}


def num(v):
    return None if pd.isna(v) else int(v)


rows = []
for r in t.itertuples():
    rows.append([
        0 if r.type == "Movie" else 1,
        r.title,
        num(r.year_added),
        r.release_year,
        r_idx.get(r.rating),
        au_idx.get(r.audience),
        num(r.duration_min),
        num(r.seasons),
        c_map.get(r.show_id, []),
        g_map.get(r.show_id, []),
        d_map.get(r.show_id, []),
        a_map.get(r.show_id, []),
        p_idx[r.platform],
    ])

data = {
    "rows": rows, "countries": countries, "genres": genres,
    "directors": directors, "actors": actors,
    "ratings": ratings, "audiences": audiences, "platforms": platforms,
}
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
analysis = json.dumps(decorate(build_analysis()), ensure_ascii=False, separators=(",", ":"),
                      default=lambda o: o.item()).replace("</", "<\\/")
html = (ROOT / "dashboard" / "template.html").read_text()
html = html.replace("/*__DATA__*/null", blob).replace("/*__ANALYSIS__*/null", analysis)
html = html.replace("/*__ICONS__*/null", json.dumps(bundle(THEME), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
out = ROOT / "dashboard" / "index.html"
out.write_text(html)
print(f"{out} — {out.stat().st_size / 1e6:.1f} MB, {len(rows):,} titles")
