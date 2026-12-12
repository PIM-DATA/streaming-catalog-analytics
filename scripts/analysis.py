"""Deep-dive analyses for the dashboard's extra pages.

build() returns {"pages": [...]}: each page has KPI tiles and chart cards that
dashboard/template.html draws as-is. Run directly to print the headline numbers:
    python3 scripts/analysis.py
"""
import math
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd

CLEAN = Path(__file__).resolve().parent.parent / "data" / "clean"

# Colours checked with the dataviz palette validator against the dark card surface:
# RED/TVC are the two categories (movie / TV show); R4 and R3 are one-hue ordered ramps, dark -> bright.
RED, TVC = "#e50914", "#c28f2a"
R4 = ["#96151c", "#c9161f", "#f0424b", "#ff9a9e"]
R3 = ["#96151c", "#d81b24", "#ff6f76"]
YEARS = list(range(2016, 2022))
MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
WEEKDAYS = ["จันทร์", "อังคาร", "พุธ", "พฤหัส", "ศุกร์", "เสาร์", "อาทิตย์"]

# Netflix lists the same genre separately for movies and TV; merge them.
# None = not really a genre (language / region / catch-all labels).
THEME = {
    "Action & Adventure": "Action", "TV Action & Adventure": "Action",
    "Anime Features": "Anime", "Anime Series": "Anime",
    "Children & Family Movies": "Kids & Family", "Kids' TV": "Kids & Family",
    "Classic Movies": "Classic & Cult", "Cult Movies": "Classic & Cult", "Classic & Cult TV": "Classic & Cult",
    "Comedies": "Comedy", "TV Comedies": "Comedy",
    "Documentaries": "Documentary", "Docuseries": "Documentary",
    "Dramas": "Drama", "TV Dramas": "Drama",
    "Horror Movies": "Horror", "TV Horror": "Horror",
    "Romantic Movies": "Romance", "Romantic TV Shows": "Romance",
    "Sci-Fi & Fantasy": "Sci-Fi & Fantasy", "TV Sci-Fi & Fantasy": "Sci-Fi & Fantasy",
    "Stand-Up Comedy": "Stand-Up", "Stand-Up Comedy & Talk Shows": "Stand-Up",
    "Thrillers": "Thriller", "TV Thrillers": "Thriller",
    "Crime TV Shows": "Crime", "TV Mysteries": "Mystery", "Reality TV": "Reality",
    "Independent Movies": "Independent", "Music & Musicals": "Music", "Sports Movies": "Sports",
    "LGBTQ Movies": "LGBTQ", "Faith & Spirituality": "Faith", "Science & Nature TV": "Science & Nature",
    "Teen TV Shows": "Teen",
    # Disney+, Hulu and Prime Video labels
    "Action-Adventure": "Action", "Action": "Action", "Adventure": "Action", "Superhero": "Action", "Disaster": "Action",
    "Survival": "Action", "Western": "Action",
    "Animation": "Animation", "Adult Animation": "Animation", "Cartoons": "Animation", "Anime": "Anime",
    "Comedy": "Comedy", "Parody": "Comedy", "Sitcom": "Comedy", "Sketch Comedy": "Comedy", "Buddy": "Comedy",
    "Drama": "Drama", "Medical": "Drama", "Soap Opera / Melodrama": "Drama", "Biographical": "Drama",
    "Documentary": "Documentary", "Kids": "Kids & Family", "Family": "Kids & Family",
    "Fantasy": "Sci-Fi & Fantasy", "Science Fiction": "Sci-Fi & Fantasy",
    "Crime": "Crime", "Police/Cop": "Crime", "Mystery": "Mystery", "Horror": "Horror",
    "Thriller": "Thriller", "Suspense": "Thriller", "Spy/Espionage": "Thriller",
    "Romance": "Romance", "Romantic Comedy": "Romance",
    "Reality": "Reality", "Game Show / Competition": "Reality", "Game Shows": "Reality", "Unscripted": "Reality", "Variety": "Reality",
    "Talk Show": "Stand-Up", "Late Night": "Stand-Up", "Stand Up": "Stand-Up", "Talk Show and Variety": "Stand-Up",
    "Music": "Music", "Musical": "Music", "Concert Film": "Music", "Dance": "Music", "Music Videos and Concerts": "Music",
    "Sports": "Sports", "Classics": "Classic & Cult", "Arthouse": "Independent",
    "LGBTQ+": "LGBTQ", "LGBTQ": "LGBTQ", "Faith and Spirituality": "Faith",
    "Teen": "Teen", "Coming of Age": "Teen", "Young Adult Audience": "Teen",
    "Animals & Nature": "Science & Nature", "Science & Technology": "Science & Nature",
    "Historical": "History", "History": "History", "Military and War": "History",
    "Lifestyle": "Lifestyle", "Lifestyle & Culture": "Lifestyle", "Cooking & Food": "Lifestyle", "Health & Wellness": "Lifestyle",
    "Travel": "Lifestyle", "Fitness": "Lifestyle", "Arts & Culture": "Lifestyle",
    "Anthology": None, "Series": None, "Black Stories": None, "International": None, "Latino": None, "News": None,
    "Special Interest": None,
    "International Movies": None, "International TV Shows": None, "Movies": None, "TV Shows": None,
    "British TV Shows": None, "Korean TV Shows": None, "Spanish-Language TV Shows": None,
}
STOP = set("""about after also been before being between both come comes could does each even ever every from
have having help helps here into just know learn like make makes more most much must only other over same
some such take takes than that their them then there these they this those through true turn turns under
until very want wants what when where which while will with within would your whose ways gets goes
becomes become begins finds find lives live life world series film story stories show movie follows""".split())


def pct(a, b):
    return round(100 * a / b, 1) if b else 0


class NoData(Exception):
    """A scope lacks the data a page needs; the page shows the reason instead."""


def need(ok, why):
    if not ok:
        raise NoData(why)


def tokens(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if len(w) >= 4 and w not in STOP}


def distinctive(inside, df_all, n_all, k=7):
    """Words found in `inside` descriptions far more often than in the rest (log-odds z-score), as bar rows."""
    n_g = len(inside)
    df_g = Counter(w for ws in inside for w in ws)
    scored = []
    for w, a in df_g.items():
        if a < 12:
            continue
        b, n2 = df_all[w] - a, n_all - n_g
        z = (math.log((a + .5) / (n_g - a + .5)) - math.log((b + .5) / (n2 - b + .5))) / math.sqrt(1 / (a + .5) + 1 / (b + .5))
        scored.append((z, w, a))
    rows = [{"label": w, "v": pct(a, n_g), "text": f"{pct(a, n_g):.0f}%"} for z, w, a in sorted(scored, reverse=True)[:k]]
    return sorted(rows, key=lambda r: -r["v"])


def shares(frame, col, n):
    """% of rows in each of n integer buckets of `col` (missing ignored)."""
    v = frame[col].dropna().astype(int).value_counts()
    tot = v.sum()
    return [pct(v.get(i, 0), tot) for i in range(n)]


def hstack(groups, col, names, colors, sort_i):
    """groups: [(label, frame)] -> 100% bars, sorted by the share of bucket sort_i."""
    rows = [{"label": lb, "n": int(f[col].notna().sum()), "vals": shares(f, col, len(names))} for lb, f in groups]
    rows.sort(key=lambda r: -r["vals"][sort_i])
    return {"type": "hstack", "rows": rows, "series": [{"name": nm, "color": c} for nm, c in zip(names, colors)]}

def hbar(rows, wide=False, max_v=None):
    """max_v=100 for percentages, so each bar reads against the full 100%."""
    return {"type": "hbar", "rows": rows, "wide": wide, **({"max": max_v} if max_v else {})}


def build():
    t = pd.read_csv(CLEAN / "titles.csv", parse_dates=["date_added"])
    t["description"] = t["description"].fillna("")
    tc = pd.read_csv(CLEAN / "title_country.csv")
    tg = pd.read_csv(CLEAN / "title_genre.csv")
    ta = pd.read_csv(CLEAN / "title_actor.csv")
    td = pd.read_csv(CLEAN / "title_director.csv")

    missing = set(tg["genre"]) - set(THEME)
    assert not missing, f"unmapped genres: {missing}"
    tg["theme"] = tg["genre"].map(THEME)
    th = tg.dropna(subset=["theme"])[["show_id", "theme"]].drop_duplicates()

    t["tv"] = t["type"] == "TV Show"
    t["lag"] = t["years_to_netflix"].clip(lower=0)
    t["lagb"] = pd.cut(t["lag"], [-1, 1, 5, 10, 200], labels=False)
    AUD = ["Kids", "Family", "Teens", "Adults"]
    t["audi"] = t["audience"].map({a: i for i, a in enumerate(AUD)})
    t["era"] = pd.cut(t["release_year"], [0, 1999, 2009, 2015, 2100], labels=False)
    def topics(t, tc, th, ta, td):
        """The seven topic pages for one scope (one platform, or all of them)."""
        t = t.copy()
        # only years with enough titles to say something
        YEARS = [y for y in range(2016, 2022) if (t["year_added"] == y).sum() >= 30]
        cset = tc.groupby("show_id")["country"].apply(set)
        origin = cset.map(lambda s: 0 if s == {"United States"} else 1 if "United States" in s else 2)
        t["origin"] = t["show_id"].map(origin)
        ty = t[t["year_added"].isin(YEARS)]
        ty = t[t["year_added"].isin(YEARS)]
        top_c = tc["country"].value_counts()
        top_t = th["theme"].value_counts()
        big_c = [c for c in top_c.index if top_c[c] >= 20]  # countries with enough titles to compare

        def by_year(col, n):
            return [shares(ty[ty["year_added"] == y], col, n) for y in YEARS]

        def stackcol(per_x, names, colors, x=YEARS):
            return {"type": "stackcol", "x": [str(v) for v in x],
                    "series": [{"name": nm, "color": c, "vals": [p[i] for p in per_x]}
                               for i, (nm, c) in enumerate(zip(names, colors))]}

        def of_country(c):
            return t[t["show_id"].isin(tc.loc[tc["country"] == c, "show_id"])]

        def of_theme(g):
            return t[t["show_id"].isin(th.loc[th["theme"] == g, "show_id"])]

        pages = []

        # ── 1. Strategy ─────────────────────────────────────────────────────────
        try:
            need(len(YEARS) >= 2, "แพลตฟอร์มนี้ไม่มีวันที่เข้าของเนื้อหา จึงดูแนวโน้มรายปีไม่ได้")
            ty_known = ty[ty["origin"].notna()]
            n_known = ty_known.groupby("year_added").size()

            type_y = [[pct((~f["tv"]).sum(), len(f)), pct(f["tv"].sum(), len(f))] for f in (ty[ty["year_added"] == y] for y in YEARS)]
            origin_y = by_year("origin", 3)
            aud_y = by_year("audi", 4)
            n_countries = [tc[tc["show_id"].isin(ty.loc[ty["year_added"] == y, "show_id"])]["country"].nunique() for y in YEARS]

            tiles = []
            for c in [c for c in top_c.index if c != "United States"][:8]:
                ids = set(tc.loc[tc["country"] == c, "show_id"])
                vals = [pct(ty_known[(ty_known["year_added"] == y)]["show_id"].isin(ids).sum(), n_known.get(y, 0)) for y in YEARS]
                tiles.append({"label": c, "vals": vals})

            arrow = lambda a, b: f"{a:.0f}% <small>→</small> {b:.0f}%"
            pages.append({
                "id": "strategy", "name": "กลยุทธ์เนื้อหา",
                "kpis": [
                    {"v": arrow(type_y[0][1], type_y[-1][1]), "l": f"สัดส่วนซีรีส์ {YEARS[0]} → {YEARS[-1]}"},
                    {"v": arrow(origin_y[0][2], origin_y[-1][2]), "l": f"ไม่มีสหรัฐฯ ร่วมผลิต {YEARS[0]} → {YEARS[-1]} · จากเรื่องที่ระบุประเทศ"},
                    {"v": arrow(aud_y[0][3], aud_y[-1][3]), "l": f"เนื้อหาผู้ใหญ่ {YEARS[0]} → {YEARS[-1]}"},
                    {"v": f"{n_countries[0]} <small>→</small> {n_countries[-1]}", "l": f"ประเทศผู้ผลิตต่อปี {YEARS[0]} → {YEARS[-1]}"},
                ],
                "cards": [
                    {"t": "สัดส่วนซีรีส์ในเรื่องที่เข้าแต่ละปี", "span": 6, "type": "line", "x": [str(y) for y in YEARS],
                     "vals": [p[1] for p in type_y], "color": TVC, "unit": "%", "sub": "ที่เหลือคือภาพยนตร์"},
                    {"t": "ผลิตที่ไหน ตามปีที่เข้า", "span": 6,
                     **stackcol([v[::-1] for v in origin_y], ["ไม่มีสหรัฐฯ", "สหรัฐฯ ร่วมผลิต", "สหรัฐฯ ล้วน"], R3),
                     "sub": "นับเฉพาะเรื่องที่ระบุประเทศ · แถบล่างสุด “ไม่มีสหรัฐฯ” คือตัวเลขเดียวกับการ์ดสรุปด้านบน"},
                    {"t": "ส่วนแบ่งของแต่ละประเทศในเรื่องที่เข้าใหม่", "span": 8, "type": "spark", "tiles": tiles,
                     "x": [str(YEARS[0]), str(YEARS[-1])]},
                    {"t": "กลุ่มผู้ชม ตามปีที่เข้า", "span": 4,
                     **stackcol(aud_y, ["เด็ก", "ครอบครัว", "วัยรุ่น", "ผู้ใหญ่"], R4)},
                ],
            })
        except NoData as e:
            pages.append({"id": "strategy", "name": "กลยุทธ์เนื้อหา", "note": str(e), "kpis": [], "cards": []})

        # ── 2. Fresh vs library ─────────────────────────────────────────────────
        try:
            need(len(YEARS) >= 2, "แพลตฟอร์มนี้ไม่มีวันที่เข้าของเนื้อหา จึงวัดอายุเนื้อหาตอนเข้าไม่ได้")
            LAG_N = ["ใหม่ (0–1 ปี)", "2–5 ปี", "6–10 ปี", "11 ปีขึ้นไป"]
            LAG_C = R4[::-1]  # newest = brightest
            lag_all = shares(t, "lagb", 4)
            dec = (t["release_year"] // 10 * 10).value_counts().sort_index()
            dec = dec[dec.index >= 1960]
            pages.append({
                "id": "freshness", "name": "ใหม่หรือเก่า",
                "kpis": [
                    {"v": f"{lag_all[0]:.0f}%", "l": "เข้าแพลตฟอร์มภายใน 1 ปีหลังฉาย"},
                    {"v": f"{lag_all[3]:.0f}%", "l": "เก่ากว่า 10 ปีตอนเข้า"},
                    {"v": f"{t.loc[~t['tv'], 'lag'].median():.0f}<small>ปี</small>", "l": "อายุมัธยฐานของภาพยนตร์ตอนเข้า"},
                    {"v": f"{t.loc[t['tv'], 'lag'].median():.0f}<small>ปี</small>", "l": "อายุมัธยฐานของซีรีส์ตอนเข้า"},
                ],
                "cards": [
                    {"t": "อายุเนื้อหาตอนเข้า ตามประเทศ", "span": 6,
                     **hstack([(c, of_country(c)) for c in big_c[:12]], "lagb", LAG_N, LAG_C, 0)},
                    {"t": "อายุเนื้อหาตอนเข้า ตามแนว", "span": 6,
                     **hstack([(g, of_theme(g)) for g in top_t.index[:12]], "lagb", LAG_N, LAG_C, 0)},
                    {"t": "อายุเนื้อหาตอนเข้า ตามปีที่เข้า", "span": 6, **stackcol(by_year("lagb", 4), LAG_N, LAG_C)},
                    {"t": "ทศวรรษที่ฉายครั้งแรก", "span": 6, "type": "cols",
                     "items": [{"x": f"{d}s", "v": int(n), "text": f"{n:,}"} for d, n in dec.items()],
                     "sub": f"เรื่องเก่าสุดฉายปี {t['release_year'].min()}"},
                ],
            })
        except NoData as e:
            pages.append({"id": "freshness", "name": "ใหม่หรือเก่า", "note": str(e), "kpis": [], "cards": []})

        # ── 3. Country × genre ──────────────────────────────────────────────────
        try:
            need(len(cset) >= 0.3 * len(t), "แพลตฟอร์มนี้แทบไม่มีข้อมูลประเทศ")
            C12 = list(big_c[:12])
            G12 = list(top_t.index[:12])
            ct = tc.merge(th, on="show_id")
            n_c = tc.groupby("country")["show_id"].nunique()
            cross = ct.groupby(["country", "theme"]).size()
            heat_rows = [{"label": c, "vals": [pct(cross.get((c, g), 0), n_c[c]) for g in G12]} for c in C12]

            overall = top_t / t["show_id"].nunique()
            sig = []
            for c in top_c.index[:15]:
                best = max(((cross.get((c, g), 0) / n_c[c] / overall[g], g) for g in top_t.index if cross.get((c, g), 0) >= 20),
                           default=None)
                if best:
                    sig.append({"label": f"{c} · {best[1]}", "v": round(best[0], 1), "text": f"×{best[0]:.1f}"})
            sig.sort(key=lambda r: -r["v"])
            sig = sig[:12]

            multi = cset[cset.map(len) > 1]
            pairs = Counter(p for s in multi for p in combinations(sorted(s), 2)).most_common(12)
            pages.append({
                "id": "countries", "name": "ประเทศ × แนว",
                "kpis": [{"v": s["text"], "l": s["label"] + " (เทียบค่าเฉลี่ยทั้งคลัง)"} for s in sig[:3]] + [
                    {"v": f"{pct(len(multi), len(cset)):.0f}%", "l": "เรื่องที่ร่วมผลิตมากกว่า 1 ประเทศ"}],
                "cards": [
                    {"t": "% ของเรื่องจากแต่ละประเทศที่อยู่ในแนวนั้น", "span": 12, "type": "heat", "cols": G12, "rows": heat_rows,
                     "sub": "รวมแนวของภาพยนตร์และซีรีส์เข้าด้วยกัน · หนึ่งเรื่องมีได้หลายแนว"},
                    {"t": "แนวที่เด่นกว่าค่าเฉลี่ยที่สุดของแต่ละประเทศ", "span": 4, **hbar(sig, wide=True)},
                    {"t": "กลุ่มผู้ชม ตามประเทศ", "span": 4,
                     **hstack([(c, of_country(c)) for c in C12], "audi", ["เด็ก", "ครอบครัว", "วัยรุ่น", "ผู้ใหญ่"], R4, 3)},
                    {"t": "คู่ประเทศที่ร่วมผลิตบ่อยที่สุด", "span": 4,
                     **hbar([{"label": f"{a} + {b}", "v": n, "text": f"{n:,}"} for (a, b), n in pairs], wide=True)},
                ],
            })
        except NoData as e:
            pages.append({"id": "countries", "name": "ประเทศ × แนว", "note": str(e), "kpis": [], "cards": []})

        # ── 4. Release timing ───────────────────────────────────────────────────
        try:
            need(len(YEARS) >= 2, "แพลตฟอร์มนี้ไม่มีวันที่เข้าของเนื้อหา")
            d = t.dropna(subset=["date_added"])
            dy = d[d["year_added"].isin(YEARS)]
            ym = dy.groupby([dy["year_added"], dy["date_added"].dt.month]).size()
            wd = d["date_added"].dt.weekday.value_counts()
            dom = d["date_added"].dt.day.value_counts()
            mon = d["date_added"].dt.month.value_counts()
            days = d["date_added"].value_counts().head(8)
            thai_date = lambda x: f"{x.day} {MONTHS[x.month - 1]} {x.year}"
            pages.append({
                "id": "timing", "name": "จังหวะการลง",
                "kpis": [
                    {"v": f"{pct(dom[1], len(d)):.0f}%", "l": "ลงในวันที่ 1 ของเดือน"},
                    {"v": f"{pct(wd.max(), len(d)):.0f}%", "l": f"ลงวัน{WEEKDAYS[wd.idxmax()]} (มากที่สุด)"},
                    {"v": MONTHS[mon.idxmax() - 1], "l": f"เดือนที่ลงมากที่สุด ({mon.max():,} เรื่อง)"},
                    {"v": f"{days.iloc[0]:,}", "l": f"เรื่องในวันเดียว ({thai_date(days.index[0])})"},
                ],
                "cards": [
                    {"t": "จำนวนเรื่องที่ลง ตามปีและเดือน", "span": 8, "type": "heat", "cols": MONTHS, "num": True,
                     "rows": [{"label": str(y), "vals": [int(ym.get((y, m), 0)) for m in range(1, 13)]} for y in YEARS],
                     "sub": "ปี 2021 ยังไม่ครบปี"},
                    {"t": "วันในสัปดาห์", "span": 4, "type": "cols",
                     "hi": [int(wd.idxmax())],
                     "items": [{"x": WEEKDAYS[i], "v": int(wd.get(i, 0)), "text": f"{wd.get(i, 0):,}"} for i in range(7)]},
                    {"t": "วันที่ของเดือน", "span": 8, "type": "cols",
                     "hi": [i - 1 for i in range(1, 32) if dom.get(i, 0) > 2 * dom.median()],
                     "items": [{"x": str(i), "v": int(dom.get(i, 0)), "text": f"{dom.get(i, 0):,}"} for i in range(1, 32)]},
                    {"t": "วันที่ลงมากที่สุด", "span": 4,
                     **hbar([{"label": thai_date(k), "v": int(n), "text": f"{n:,}"} for k, n in days.items()])},
                ],
            })
        except NoData as e:
            pages.append({"id": "timing", "name": "จังหวะการลง", "note": str(e), "kpis": [], "cards": []})

        # ── 5. Series length & runtime ──────────────────────────────────────────
        try:
            tv = t[t["tv"] & t["seasons"].notna()].copy()
            tv["one"] = tv["seasons"] == 1
            mv = t[~t["tv"] & t["duration_min"].notna()]

            def one_rows(groups, min_n):
                rows = [{"label": lb, "v": pct(f["one"].sum(), len(f)), "text": f"{pct(f['one'].sum(), len(f)):.0f}%"}
                        for lb, f in groups if len(f) >= min_n]
                return sorted(rows, key=lambda r: -r["v"])

            def med_rows(groups, min_n):
                rows = [{"label": lb, "v": float(f["duration_min"].median()), "text": f"{f['duration_min'].median():.0f}"}
                        for lb, f in groups if len(f) >= min_n]
                return sorted(rows, key=lambda r: -r["v"])

            tvc = tc[tc["show_id"].isin(tv["show_id"])]["country"].value_counts()
            in_c = lambda f, c: f[f["show_id"].isin(tc.loc[tc["country"] == c, "show_id"])]
            in_g = lambda f, g: f[f["show_id"].isin(th.loc[th["theme"] == g, "show_id"])]
            old = tv[tv["year_added"] <= 2018]
            pages.append({
                "id": "length", "name": "ซีซันและความยาว",
                "kpis": [
                    {"v": f"{pct(tv['one'].sum(), len(tv)):.0f}%", "l": "ซีรีส์ที่มีซีซันเดียว"},
                    {"v": f"{pct(old['one'].sum(), len(old)):.0f}%" if len(old) >= 30 else "–", "l": "ซีซันเดียว เฉพาะที่เข้าก่อนปี 2019"},
                    {"v": f"{mv['duration_min'].median():.0f}<small>นาที</small>", "l": "ความยาวมัธยฐานของภาพยนตร์"},
                    {"v": f"{pct((mv['duration_min'] > 120).sum(), len(mv)):.0f}%", "l": "ภาพยนตร์ที่ยาวเกิน 2 ชั่วโมง"},
                ],
                "cards": [
                    {"t": "% ซีรีส์ซีซันเดียว ตามประเทศ", "span": 4, **hbar(one_rows([(c, in_c(tv, c)) for c in tvc.index[:14]], 40), max_v=100)},
                    {"t": "% ซีรีส์ซีซันเดียว ตามแนว", "span": 4, **hbar(one_rows([(g, in_g(tv, g)) for g in top_t.index], 60), max_v=100)},
                    {"t": "% ซีรีส์ซีซันเดียว ตามปีที่เข้า", "span": 4, "type": "line", "x": [str(y) for y in YEARS], "color": TVC, "unit": "%",
                     "vals": [pct(f["one"].sum(), len(f)) for f in (tv[tv["year_added"] == y] for y in YEARS)],
                     "sub": "ซีรีส์ที่เพิ่งเข้ายังไม่มีเวลาได้ซีซัน 2"},
                    {"t": "ความยาวมัธยฐานของภาพยนตร์ ตามแนว (นาที)", "span": 6,
                     **hbar(med_rows([(g, in_g(mv, g)) for g in top_t.index], 80))},
                    {"t": "ความยาวมัธยฐานของภาพยนตร์ ตามประเทศ (นาที)", "span": 6,
                     **hbar(med_rows([(c, in_c(mv, c)) for c in top_c.index[:20]], 80)[:12])},
                ],
            })
        except NoData as e:
            pages.append({"id": "length", "name": "ซีซันและความยาว", "note": str(e), "kpis": [], "cards": []})

        # ── 6. People ───────────────────────────────────────────────────────────
        try:
            need(len(ta) > 0 and len(td) > 0, "แพลตฟอร์มนี้ไม่มีข้อมูลผู้กำกับและนักแสดง")
            da = td.merge(ta, on="show_id")
            self_dir = da[da["director"] == da["actor"]]["director"].value_counts().head(10)
            da = da[da["director"] != da["actor"]]
            da_pairs = da.groupby(["director", "actor"]).size().sort_values(ascending=False).head(10)
            aa = Counter()
            for cast in ta.groupby("show_id")["actor"].apply(list):
                aa.update(combinations(sorted(set(cast)), 2))
            ta2 = ta.merge(t[["show_id", "tv"]], on="show_id")
            mt = ta2.groupby(["actor", "tv"]).size().unstack(fill_value=0)
            mt.columns = ["m", "s"]
            per_actor = mt.sum(axis=1)
            both = mt.assign(lo=mt.min(axis=1), tot=per_actor).sort_values(["lo", "tot"], ascending=False).head(10)
            pages.append({
                "id": "people", "name": "บุคคล",
                "kpis": [
                    {"v": f"{ta['actor'].nunique():,}", "l": "นักแสดง"},
                    {"v": f"{td['director'].nunique():,}", "l": "ผู้กำกับ"},
                    {"v": f"{pct((per_actor == 1).sum(), len(per_actor)):.0f}%", "l": "นักแสดงที่มีเรื่องเดียวในคลัง"},
                    {"v": f"{pct(((mt['m'] > 0) & (mt['s'] > 0)).sum(), len(mt)):.0f}%", "l": "นักแสดงที่มีทั้งภาพยนตร์และซีรีส์"},
                ],
                "cards": [
                    {"t": "คู่ผู้กำกับ + นักแสดงที่ร่วมงานกันบ่อยที่สุด", "span": 6,
                     **hbar([{"label": f"{a} + {b}", "v": int(n), "text": str(n)} for (a, b), n in da_pairs.items()], wide=True)},
                    {"t": "คู่นักแสดงที่เล่นด้วยกันบ่อยที่สุด", "span": 6,
                     **hbar([{"label": f"{a} + {b}", "v": n, "text": str(n)} for (a, b), n in aa.most_common(10)], wide=True)},
                    {"t": "เล่นทั้งภาพยนตร์และซีรีส์มากที่สุด", "span": 6,
                     **hbar([{"label": a, "v": int(r.tot), "a": int(r.m), "b": int(r.s), "text": f"{r.m} หนัง · {r.s} ซีรีส์"} for a, r in both.iterrows()]),
                     "series": [{"name": "ภาพยนตร์", "color": RED}, {"name": "ซีรีส์", "color": TVC}],
                     "valw": 130},
                    {"t": "กำกับและแสดงเองในเรื่องเดียวกัน", "span": 6,
                     **hbar([{"label": a, "v": int(n), "text": str(n)} for a, n in self_dir.items()])},
                ],
            })
        except NoData as e:
            pages.append({"id": "people", "name": "บุคคล", "note": str(e), "kpis": [], "cards": []})

        # ── 7. Description words ────────────────────────────────────────────────
        try:
            words = t.set_index("show_id")["description"].map(
                lambda s: {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) >= 4 and w not in STOP})
            df_all = Counter(w for ws in words for w in ws)
            n_all = len(words)
            cards = []
            for g in ["Drama", "Comedy", "Documentary", "Action", "Romance", "Crime", "Horror", "Kids & Family",
                      "Thriller", "Anime", "Sci-Fi & Fantasy", "Reality"]:
                ids = th.loc[th["theme"] == g, "show_id"]
                n_g = len(ids)
                if n_g < 30:
                    continue
                df_g = Counter(w for ws in words.loc[ids] for w in ws)
                scored = []
                for w, a in df_g.items():
                    if a < 12:
                        continue
                    b, n2 = df_all[w] - a, n_all - n_g
                    z = (math.log((a + .5) / (n_g - a + .5)) - math.log((b + .5) / (n2 - b + .5))) / math.sqrt(1 / (a + .5) + 1 / (b + .5))
                    scored.append((z, w, a))
                rows = [{"label": w, "v": pct(a, n_g), "text": f"{pct(a, n_g):.0f}%"} for z, w, a in sorted(scored, reverse=True)[:7]]
                rows.sort(key=lambda r: -r["v"])
                cards.append({"t": g, "span": 3, **hbar(rows)})
            cards[-1]["sub"] = "% ของเรื่องย่อในแนวนั้นที่มีคำนี้ · เลือกคำที่พบในแนวนี้มากกว่าแนวอื่นชัดที่สุด"
            pages.append({"id": "words", "name": "คำในเรื่องย่อ", "kpis": [], "cards": cards})
        except NoData as e:
            pages.append({"id": "words", "name": "คำในเรื่องย่อ", "note": str(e), "kpis": [], "cards": []})

        return pages

    # ── Platform comparison (all four catalogues) ───────────────────────────
    T, TC, TH = t, tc, th
    pages = []
    PLATFORMS = ["Netflix", "Prime Video", "Hulu", "Disney+"]
    by_p = {p: T[T["platform"] == p] for p in PLATFORMS}
    th_p = TH.merge(T[["show_id", "platform"]], on="show_id")
    themes = th_p["theme"].value_counts()
    cross_p = th_p.groupby(["platform", "theme"]).size()
    overall_p = themes / len(T)
    sig_p = []
    for p in PLATFORMS:
        lifts = sorted(((cross_p.get((p, g), 0) / len(by_p[p]) / overall_p[g], g) for g in themes.index
                        if cross_p.get((p, g), 0) >= 30), reverse=True)[:2]
        sig_p += [{"label": f"{p} · {g}", "v": round(v, 1), "text": f"×{v:.1f}"} for v, g in lifts]

    keys = {p: set(zip(f["title"].str.lower(), f["type"])) for p, f in by_p.items()}
    shared = sorted(((len(keys[a] & keys[b]), a, b) for a, b in combinations(PLATFORMS, 2)), reverse=True)
    others = lambda p: set().union(*(keys[q] for q in PLATFORMS if q != p))
    dated = [p for p in PLATFORMS if by_p[p]["year_added"].notna().mean() > 0.5]
    with_country = set(TC["show_id"])
    cover = {"ประเทศ": lambda f: f["show_id"].isin(with_country).mean(), "วันที่เข้า": lambda f: f["year_added"].notna().mean(),
             "เรต": lambda f: f["rating"].notna().mean(), "ความยาว": lambda f: (f["duration_min"].notna() | f["seasons"].notna()).mean()}
    tv_p = {p: f[f["tv"] & f["seasons"].notna()] for p, f in by_p.items()}
    pages.insert(0, {
        "id": "compare", "name": "เปรียบเทียบแพลตฟอร์ม",
        "kpis": [{"logo": p, "v": f"{len(by_p[p]):,}", "l": f"{p} · ซีรีส์ {pct(by_p[p]['tv'].sum(), len(by_p[p])):.0f}%"} for p in PLATFORMS],
        "cards": [
            {"t": "ขนาดคลัง", "span": 6,
             **hbar([{"label": p, "v": len(f), "a": int((~f["tv"]).sum()), "b": int(f["tv"].sum()), "text": f"{len(f):,}"} for p, f in by_p.items()]),
             "series": [{"name": "ภาพยนตร์", "color": RED}, {"name": "ซีรีส์", "color": TVC}]},
            {"t": "กลุ่มผู้ชมของแต่ละแพลตฟอร์ม", "span": 6,
             **hstack(list(by_p.items()), "audi", ["เด็ก", "ครอบครัว", "วัยรุ่น", "ผู้ใหญ่"], R4, 3)},
            {"t": "% ของเรื่องในแต่ละแพลตฟอร์มที่อยู่ในแนวนั้น", "span": 12, "type": "heat", "cols": list(themes.index[:12]),
             "rows": [{"label": p, "vals": [pct(cross_p.get((p, g), 0), len(by_p[p])) for g in themes.index[:12]]} for p in PLATFORMS],
             "sub": "ชื่อแนวของแต่ละแพลตฟอร์มถูกรวมเป็นแนวกลางชุดเดียว · หนึ่งเรื่องมีได้หลายแนว"},
            {"t": "แนวที่เด่นกว่าค่าเฉลี่ยของแต่ละแพลตฟอร์ม", "span": 6, **hbar(sig_p, wide=True)},
            {"t": "ความยาวมัธยฐานของภาพยนตร์ (นาที)", "span": 4,
             **hbar([{"label": p, "v": float(f["duration_min"].median()), "text": f"{f['duration_min'].median():.0f}"} for p, f in by_p.items()])},
            {"t": "% ซีรีส์ที่มีซีซันเดียว", "span": 4,
             **hbar([{"label": p, "v": pct((f["seasons"] == 1).sum(), len(f)), "text": f"{pct((f['seasons'] == 1).sum(), len(f)):.0f}%"}
                     for p, f in tv_p.items()], max_v=100)},
            {"t": "เนื้อหาฉายครั้งแรกยุคไหน", "span": 6,
             **hstack(list(by_p.items()), "era", ["ก่อนปี 2000", "2000–2009", "2010–2015", "2016 เป็นต้นมา"], R4, 3)},
            {"t": "เรื่องที่เพิ่มเข้าแต่ละปี", "span": 6, "type": "heat", "cols": [str(y) for y in YEARS], "num": True,
             "rows": [{"label": p, "vals": [int((by_p[p]["year_added"] == y).sum()) for y in YEARS]} for p in dated],
             "sub": "Prime Video ไม่มีวันที่เข้าเกือบทั้งหมด จึงไม่อยู่ในตารางนี้ · Disney+ เปิดบริการปลายปี 2019"},
            {"t": "เรื่องที่มีซ้ำกันสองแพลตฟอร์ม", "span": 6,
             **hbar([{"label": f"{a} + {b}", "v": n, "text": f"{n:,}"} for n, a, b in shared], wide=True),
             "sub": "จับคู่ด้วยชื่อเรื่องและประเภทที่ตรงกันทุกตัวอักษร ตัวเลขจริงน่าจะสูงกว่านี้"},
            {"t": "% ของคลังที่ไม่ซ้ำกับแพลตฟอร์มอื่น", "span": 4,
             **hbar([{"label": p, "v": pct(len(keys[p] - others(p)), len(keys[p])), "text": f"{pct(len(keys[p] - others(p)), len(keys[p])):.0f}%"}
                     for p in PLATFORMS], max_v=100)},
            {"t": "ข้อมูลครบแค่ไหน (% ของเรื่องที่มีค่า)", "span": 12, "type": "heat", "cols": list(cover),
             "rows": [{"label": p, "vals": [round(100 * fn(by_p[p])) for fn in cover.values()]} for p in PLATFORMS],
             "sub": "ช่องที่จางคือข้อมูลที่ขาด การเปรียบเทียบด้านนั้นจึงใช้ไม่ได้กับแพลตฟอร์มนั้น"},
        ],
    })
    # put cards of similar height side by side
    order = ["ขนาดคลัง", "กลุ่มผู้ชมของแต่ละแพลตฟอร์ม", "% ของเรื่องในแต่ละแพลตฟอร์มที่อยู่ในแนวนั้น",
             "ความยาวมัธยฐานของภาพยนตร์ (นาที)", "% ซีรีส์ที่มีซีซันเดียว", "% ของคลังที่ไม่ซ้ำกับแพลตฟอร์มอื่น",
             "แนวที่เด่นกว่าค่าเฉลี่ยของแต่ละแพลตฟอร์ม", "เรื่องที่มีซ้ำกันสองแพลตฟอร์ม",
             "เนื้อหาฉายครั้งแรกยุคไหน", "เรื่องที่เพิ่มเข้าแต่ละปี", "ข้อมูลครบแค่ไหน (% ของเรื่องที่มีค่า)"]
    pages[0]["cards"].sort(key=lambda c: order.index(c["t"]))
    # ── The same seven topics, compared across platforms ────────────────────
    scopes = {"all": topics(t, tc, th, ta, td)}
    for p in PLATFORMS:
        ids = set(by_p[p]["show_id"])
        scopes[p] = topics(by_p[p], *(f[f["show_id"].isin(ids)] for f in (tc, th, ta, td)))

    geo = [p for p in PLATFORMS if by_p[p]["show_id"].isin(with_country).mean() >= 0.5]
    geo_note = "คิดจากเรื่องที่ระบุประเทศ · เฉพาะแพลตฟอร์มที่ระบุประเทศเกินครึ่ง (Prime Video แทบไม่มี)"
    date_note = "Prime Video ไม่มีวันที่เข้า จึงไม่อยู่ในกราฟนี้"
    csets = TC.groupby("show_id")["country"].apply(set)
    known = {p: csets[csets.index.isin(by_p[p]["show_id"])] for p in PLATFORMS}
    tc_p = TC.merge(T[["show_id", "platform"]], on="show_id")
    top_countries = list(tc_p[tc_p["platform"].isin(geo)]["country"].value_counts().index[:10])
    cc = tc_p.groupby(["platform", "country"])["show_id"].nunique()
    d_p = {p: by_p[p].dropna(subset=["date_added"]) for p in dated}
    ta_p = ta.merge(T[["show_id", "platform"]], on="show_id")
    per_actor = {p: ta_p[ta_p["platform"] == p]["actor"].value_counts() for p in PLATFORMS if (ta_p["platform"] == p).any()}
    mv_p = {p: f[~f["tv"] & f["duration_min"].notna()] for p, f in by_p.items()}
    yrs = lambda p: [y for y in YEARS if (by_p[p]["year_added"] == y).sum() >= 30]

    def prow(ps, fn, fmt="{:.0f}%"):
        return [{"label": p, "v": fn(p), "text": fmt.format(fn(p))} for p in ps]

    words_all = T.set_index("show_id")["description"].map(tokens)
    df_all = Counter(w for ws in words_all for w in ws)
    word_cards = []
    for p in PLATFORMS:
        inside = words_all.loc[by_p[p]["show_id"]]
        word_cards.append({"t": p, "logo": p, "span": 3, **hbar(distinctive(inside, df_all, len(words_all)))})
    word_cards[-1]["sub"] = "คำที่พบในเรื่องย่อของแพลตฟอร์มนี้มากกว่าแพลตฟอร์มอื่นชัดที่สุด · % ของเรื่องที่มีคำนี้"

    LAG_N = ["ใหม่ (0–1 ปี)", "2–5 ปี", "6–10 ปี", "11 ปีขึ้นไป"]
    compare = {
        "strategy": [
            {"t": "สัดส่วนซีรีส์ในเรื่องที่เข้าแต่ละปี", "span": 6, "type": "spark", "x": [],
             "tiles": [{"label": p, "vals": [pct((by_p[p]["tv"] & (by_p[p]["year_added"] == y)).sum(), (by_p[p]["year_added"] == y).sum())
                                             for y in yrs(p)], "from": yrs(p)[0]} for p in dated],
             "sub": "แต่ละช่องใช้สเกลของตัวเอง และเริ่มจากปีแรกที่มีเรื่องเข้าอย่างน้อย 30 เรื่อง · " + date_note},
            {"t": "% เรื่องที่ไม่มีสหรัฐฯ ร่วมผลิต", "span": 6, "sub": geo_note,
             **hbar(prow(geo, lambda p: pct((~known[p].map(lambda s: "United States" in s)).sum(), len(known[p]))), max_v=100)},
        ],
        "freshness": [
            {"t": "อายุเนื้อหาตอนเข้าแพลตฟอร์ม", "span": 6, "sub": date_note,
             **hstack([(p, by_p[p]) for p in dated], "lagb", LAG_N, R4[::-1], 0)},
            {"t": "เนื้อหาฉายครั้งแรกยุคไหน", "span": 6,
             **hstack(list(by_p.items()), "era", ["ก่อนปี 2000", "2000–2009", "2010–2015", "2016 เป็นต้นมา"], R4, 3)},
        ],
        "countries": [
            {"t": "% ของเรื่องในแต่ละแพลตฟอร์มที่มาจากประเทศนั้น", "span": 8, "type": "heat", "cols": top_countries, "sub": geo_note,
             "rows": [{"label": p, "vals": [pct(cc.get((p, c), 0), len(known[p])) for c in top_countries]} for p in geo]},
            {"t": "% เรื่องที่ร่วมผลิตมากกว่า 1 ประเทศ", "span": 4,
             **hbar(prow(geo, lambda p: pct((known[p].map(len) > 1).sum(), len(known[p]))), max_v=100)},
        ],
        "timing": [
            {"t": "% ของเรื่องที่ลงในแต่ละวันของสัปดาห์", "span": 8, "type": "heat", "cols": WEEKDAYS, "sub": date_note,
             "rows": [{"label": p, "vals": [pct((d_p[p]["date_added"].dt.weekday == i).sum(), len(d_p[p])) for i in range(7)]} for p in dated]},
            {"t": "% ที่ลงในวันที่ 1 ของเดือน", "span": 4,
             **hbar(prow(dated, lambda p: pct((d_p[p]["date_added"].dt.day == 1).sum(), len(d_p[p]))), max_v=100)},
        ],
        "length": [
            {"t": "% ซีรีส์ที่มีซีซันเดียว", "span": 4,
             **hbar(prow(PLATFORMS, lambda p: pct((tv_p[p]["seasons"] == 1).sum(), len(tv_p[p]))), max_v=100)},
            {"t": "ความยาวมัธยฐานของภาพยนตร์ (นาที)", "span": 4,
             **hbar(prow(PLATFORMS, lambda p: float(mv_p[p]["duration_min"].median()), "{:.0f}"))},
            {"t": "% ภาพยนตร์ที่ยาวเกิน 2 ชั่วโมง", "span": 4,
             **hbar(prow(PLATFORMS, lambda p: pct((mv_p[p]["duration_min"] > 120).sum(), len(mv_p[p]))), max_v=100)},
        ],
        "people": [
            {"t": "จำนวนนักแสดงที่ไม่ซ้ำกัน", "span": 6, "sub": "Hulu ไม่มีข้อมูลนักแสดง",
             **hbar(prow(list(per_actor), lambda p: len(per_actor[p]), "{:,}"))},
            {"t": "% นักแสดงที่มีเรื่องเดียวในแพลตฟอร์ม", "span": 6,
             **hbar(prow(list(per_actor), lambda p: pct((per_actor[p] == 1).sum(), len(per_actor[p]))), max_v=100)},
        ],
        "words": word_cards,
    }
    # ── Three headline findings for the overview, each linked to its source chart ──
    tv_share = {p: pct(by_p[p]["tv"].sum(), len(by_p[p])) for p in PLATFORMS}
    kids = {p: pct(cross_p.get((p, "Kids & Family"), 0), len(by_p[p])) for p in PLATFORMS}
    adult = {p: pct((by_p[p]["audi"] == 3).sum(), by_p[p]["audi"].notna().sum()) for p in PLATFORMS}
    non_us = {p: pct((~known[p].map(lambda s: "United States" in s)).sum(), len(known[p])) for p in geo}
    hi = lambda d: (max(d, key=d.get), min(d, key=d.get))
    a, b = hi(tv_share); c, _ = hi(kids); e, f = hi(non_us)
    highlights = [
        {"logo": a, "v": f"{tv_share[a]:.0f}%", "t": f"{a} คือแพลตฟอร์มสายซีรีส์",
         "d": f"ซีรีส์คิดเป็น {tv_share[a]:.0f}% ของคลัง {a} สูงสุดในสี่เจ้า ส่วน {b} มีเพียง {tv_share[b]:.0f}%",
         "href": "#compare", "go": "ดูขนาดคลังแยกภาพยนตร์/ซีรีส์"},
        {"logo": c, "v": f"{kids[c]:.0f}%", "t": f"{c} คือคลังของครอบครัว",
         "d": f"{kids[c]:.0f}% ของคลัง {c} เป็นแนว Kids & Family และมีเนื้อหาผู้ใหญ่ {adult[c]:.0f}% เทียบกับ {adult[hi(adult)[0]]:.0f}% ของ {hi(adult)[0]}",
         "href": "#compare", "go": "ดูแนวและกลุ่มผู้ชมของแต่ละแพลตฟอร์ม"},
        {"logo": e, "v": f"{non_us[e]:.0f}%", "t": f"กว่า {int(non_us[e] // 10)} ใน 10 เรื่องบน {e} ไม่มีสหรัฐฯ ร่วมผลิต",
         "d": f"เฉพาะเรื่องที่ระบุประเทศ · {e} {non_us[e]:.0f}% สูงสุดในกลุ่มที่เทียบได้ ส่วน {f} มีเพียง {non_us[f]:.0f}%",
         "href": "#strategy", "go": "ดูสัดส่วนที่ไม่มีสหรัฐฯ ร่วมผลิต"},
    ]
    return {"highlights": highlights, "pages": pages, "topics": [{"id": p["id"], "name": p["name"]} for p in scopes["all"]],
            "scopes": scopes, "compare": compare}


if __name__ == "__main__":
    out = build()
    show = lambda cards: [print("  -", c["t"], "::", str(c.get("rows") or c.get("items") or c.get("tiles") or c.get("vals") or "")[:200]) for c in cards]
    for h in out["highlights"]:
        print(h["v"], h["t"], "|", h["d"])
    for pid, cards in out["compare"].items():
        print("\n== compare:", pid)
        show(cards)
    for scope, pages in out["scopes"].items():
        print("\n==", scope)
        for p in pages:
            print("  ", p["name"], "|", p.get("note") or " · ".join(re.sub("<[^>]+>", "", k["v"]) for k in p["kpis"]), "|", len(p["cards"]), "cards")
