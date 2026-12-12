"""Clean the four platform catalogues in data/ -> data/clean/*.csv (one combined set, with a `platform` column)

Run from the project root:  python3 scripts/clean_data.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "clean"
OUT.mkdir(parents=True, exist_ok=True)

# platform -> (raw file, show_id prefix, date format, Kaggle dataset)
SOURCES = {
    "Netflix": ("netflix_titles.csv", "N", "%B %d, %Y", "shivamb/netflix-shows"),
    "Prime Video": ("prime_titles.csv", "P", "%d-%b-%y", "rishantenis/amazon-prime-video-movies-and-tv-shows"),
    "Hulu": ("hulu_titles.csv", "H", "%d-%b-%y", "rishantenis/hulu-movies-and-tv-shows"),
    "Disney+": ("disney_titles.csv", "D", "%d-%b-%y", "rishantenis/disney-movies-and-tv-shows"),
}
RATING_ALIAS = {"UR": "NR", "UNRATED": "NR", "NOT RATED": "NR", "NOT_RATE": "NR", "TV-NR": "NR",
                "AGES_18_": "18+", "AGES_16_": "16+", "16": "16+", "ALL_AGES": "ALL"}
# Audience group from the maturity rating. Prime Video uses its own age scale (ALL / 7+ / 13+ / 16+ / 18+).
AUDIENCE = {
    "TV-Y": "Kids", "TV-Y7": "Kids", "TV-Y7-FV": "Kids", "TV-G": "Kids", "G": "Kids", "ALL": "Kids", "7+": "Kids",
    "PG": "Family", "TV-PG": "Family",
    "PG-13": "Teens", "TV-14": "Teens", "13+": "Teens", "16+": "Teens",
    "R": "Adults", "TV-MA": "Adults", "NC-17": "Adults", "18+": "Adults",
    "NR": "Not rated",
}

frames, notes = [], []
for platform, (fname, prefix, datefmt, dataset) in SOURCES.items():
    df = pd.read_csv(ROOT / "data" / fname)
    n_raw = len(df)
    for c in df.select_dtypes("object"):
        df[c] = df[c].str.strip()
    df["platform"] = platform
    df["show_id"] = prefix + "-" + df["show_id"]

    # Some rows have the duration typed into the rating column ("74 min", "2 Seasons")
    misplaced = df["rating"].str.fullmatch(r"\d+ (min|Seasons?)", na=False)
    fill = misplaced & df["duration"].isna()
    df.loc[fill, "duration"] = df.loc[fill, "rating"]
    df.loc[misplaced, "rating"] = pd.NA
    df["rating"] = df["rating"].replace(RATING_ALIAS)
    unknown = sorted(set(df["rating"].dropna()) - set(AUDIENCE))
    assert not unknown, f"{platform}: unmapped ratings {unknown}"

    df["date_added"] = pd.to_datetime(df["date_added"], format=datefmt, errors="coerce")
    # One Prime genre contains commas itself; protect it before splitting on commas
    df["listed_in"] = df["listed_in"].str.replace("Arts, Entertainment, and Culture", "Arts & Culture", regex=False)
    frames.append(df)
    notes.append(f"| {platform} | `{dataset}` | {n_raw:,} | {int(misplaced.sum())} | "
                 f"{df['country'].isna().mean():.0%} | {df['date_added'].isna().mean():.0%} | "
                 f"{df['director'].isna().mean():.0%} | {df['cast'].isna().mean():.0%} | {df['rating'].isna().mean():.0%} |")

df = pd.concat(frames, ignore_index=True)
df["year_added"] = df["date_added"].dt.year.astype("Int64")
df["month_added"] = df["date_added"].dt.month.astype("Int64")
# Years between release and arrival on the platform (negative = listed before release year)
df["years_to_netflix"] = (df["year_added"] - df["release_year"]).astype("Int64")
num = df["duration"].str.extract(r"(\d+)")[0].astype("Int64")
df["duration_min"] = num.where(df["type"] == "Movie")
df["seasons"] = num.where(df["type"] == "TV Show")
df["audience"] = df["rating"].map(AUDIENCE)

titles = df[[
    "show_id", "platform", "type", "title", "date_added", "year_added", "month_added",
    "release_year", "years_to_netflix", "rating", "audience",
    "duration_min", "seasons", "description",
]]
titles.to_csv(OUT / "titles.csv", index=False)


def explode(col, name):
    """One row per (show_id, value) for a comma-separated column."""
    s = df[["show_id", col]].dropna()
    s = s.assign(**{name: s[col].str.split(",")}).explode(name)
    s[name] = s[name].str.strip()
    s = s[s[name] != ""][["show_id", name]].drop_duplicates()
    s.to_csv(OUT / f"title_{name}.csv", index=False)
    return s


countries = explode("country", "country")
genres = explode("listed_in", "genre")
cast = explode("cast", "actor")
directors = explode("director", "director")

report = f"""# Cleaning report

{len(df):,} titles from four Kaggle catalogues, all with the same 12 columns. `show_id` is prefixed with the
platform letter (N / P / H / D) so ids stay unique.

| platform | dataset | titles | rating column held a duration | no country | no date added | no director | no cast | no rating |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(notes)}

## Fixes
- Durations typed into the `rating` column were moved to `duration` when it was empty; the rating is left empty.
- Rating spellings merged (`UR`, `UNRATED`, `TV-NR`, `NOT_RATE` -> `NR`; `AGES_18_` -> `18+`, ...).
- `date_added` parsed to a real date (Netflix writes "September 25, 2021", the others "26-Nov-21").
- `duration` split into `duration_min` (movies) and `seasons` (TV shows).
- Added `audience` (Kids / Family / Teens / Adults / Not rated) from `rating`. Prime Video's own scale is mapped
  ALL and 7+ -> Kids, 13+ and 16+ -> Teens, 18+ -> Adults. That mapping is a judgement call.
- Comma-separated columns split into one-row-per-value tables. Missing values are left empty, not guessed.

## Output (`data/clean/`)
| file | rows |
|---|---|
| titles.csv | {len(titles):,} |
| title_country.csv | {len(countries):,} ({countries['country'].nunique()} countries) |
| title_genre.csv | {len(genres):,} ({genres['genre'].nunique()} genre labels) |
| title_actor.csv | {len(cast):,} ({cast['actor'].nunique():,} actors) |
| title_director.csv | {len(directors):,} ({directors['director'].nunique():,} directors) |

## Things to know before comparing platforms
- Prime Video has almost no country or date added, and Hulu has no director or cast at all, so those
  comparisons only cover the platforms that have the data.
- Each platform names genres differently; `scripts/analysis.py` (`THEME`) merges them into shared themes.
- The catalogues are snapshots from late 2021; 2021 is a partial year.
- A title with several countries or genres counts once in each.
"""
(ROOT / "CLEANING_REPORT.md").write_text(report)
print(report)
