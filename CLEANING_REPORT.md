# Cleaning report

22,998 titles from four Kaggle catalogues, all with the same 12 columns. `show_id` is prefixed with the
platform letter (N / P / H / D) so ids stay unique.

| platform | dataset | titles | rating column held a duration | no country | no date added | no director | no cast | no rating |
|---|---|---|---|---|---|---|---|---|
| Netflix | `shivamb/netflix-shows` | 8,807 | 3 | 9% | 0% | 30% | 9% | 0% |
| Prime Video | `rishantenis/amazon-prime-video-movies-and-tv-shows` | 9,668 | 0 | 93% | 98% | 22% | 13% | 3% |
| Hulu | `rishantenis/hulu-movies-and-tv-shows` | 3,073 | 292 | 47% | 1% | 100% | 100% | 26% |
| Disney+ | `rishantenis/disney-movies-and-tv-shows` | 1,450 | 0 | 15% | 0% | 33% | 13% | 0% |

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
| titles.csv | 22,998 |
| title_country.csv | 14,350 (128 countries) |
| title_genre.csv | 47,337 (118 genre labels) |
| title_actor.csv | 114,372 (62,442 actors) |
| title_director.csv | 16,338 (10,897 directors) |

## Things to know before comparing platforms
- Prime Video has almost no country or date added, and Hulu has no director or cast at all, so those
  comparisons only cover the platforms that have the data.
- Each platform names genres differently; `scripts/analysis.py` (`THEME`) merges them into shared themes.
- The catalogues are snapshots from late 2021; 2021 is a partial year.
- A title with several countries or genres counts once in each.
