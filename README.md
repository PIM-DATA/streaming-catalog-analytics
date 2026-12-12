# Streaming Catalog Analytics

An interactive, single-file dashboard comparing the catalogues of four streaming platforms — Netflix, Prime Video, Hulu and Disney+ — 22,998 titles as of late 2021.

**Live:** https://pim-data.github.io/streaming-catalog-analytics/

## What is in it

- **Overview** — cross-filtered charts (platform, type, year, audience, rating, country, theme, people) and a searchable table
- **Platform comparison** — size, audience mix, themes, runtime, overlap between platforms
- **Seven topics**, each compared across platforms and then in detail per platform: content strategy, new vs. old, country × theme, release timing, seasons and runtime, people, description words

Where a platform's source data lacks a field (Prime Video has almost no country or date added; Hulu has no cast or director), the dashboard says so instead of drawing a chart.

## Data

Four Kaggle datasets, not redistributed in this repository:

| Platform | Dataset | Save as |
|---|---|---|
| Netflix | `shivamb/netflix-shows` | `data/netflix_titles.csv` |
| Prime Video | `rishantenis/amazon-prime-video-movies-and-tv-shows` | `data/prime_titles.csv` |
| Hulu | `rishantenis/hulu-movies-and-tv-shows` | `data/hulu_titles.csv` |
| Disney+ | `rishantenis/disney-movies-and-tv-shows` | `data/disney_titles.csv` |

Cleaning decisions and data coverage per platform are in [CLEANING_REPORT.md](CLEANING_REPORT.md).

## Rebuild

Python 3.9+ with pandas.

```
python3 scripts/clean_data.py        # data/*.csv -> data/clean/
python3 scripts/build_dashboard.py   # dashboard/template.html -> dashboard/index.html
```

`scripts/analysis.py` computes the topic pages; `scripts/fetch_icons.py` refreshes the icon cache.

## Credits and disclaimer

- Icons: [Lucide](https://lucide.dev) (ISC licence)
- This is an independent analysis project. It is not affiliated with, endorsed by or sponsored by Netflix, Amazon, Hulu or Disney. Platform names and logos are trademarks of their respective owners and are used only to identify the platforms.
