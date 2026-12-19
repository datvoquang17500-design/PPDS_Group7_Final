# Data Logic Note · Annual Global Music Market Review

All numbers come from one file, `final/data_logic.py`. The database is read once into one table of
streaming events (listener country, artist country, genre, listener, date). Every view filters this
same table with the same **scope**:

> **Scope** = streams of music by artists from the selected **Artist Country**, by listeners in the
> selected **Listener Country**, with a stream date inside the selected **Year**
> (+ the selected **Genre**, where it applies).

A year runs 1 Jan – 31 Dec. The data ends on **28 Nov 2026**, so 2026 is labelled **2026 YTD** everywhere
and is never shown as a full year.

## 1. Annual Qualified Listener (map, Top 5, insight)
- A listener is a **Qualified Listener** when they have **≥ 8 streams** of music from the selected artist
  country **inside the selected year**.
- Counted again from zero for each year (2024 only, 2025 only, 2026 YTD only). Streams are **never** added
  up across years.
- **Total Qualified Listeners** = number of unique qualified listeners in the listener country.

## 2. Total Active Listeners and Proportion
- **Total Active Listeners** = unique listeners in the listener country with **at least one stream of any music**
  in the selected year (active listeners). It does not depend on the artist country.
- **Qualified Listener Proportion (%)** = Qualified Listeners ÷ Total Active Listeners × 100, both for the same
  country and the same year.
- The artist's **home market** is not ranked (grey). There is no minimum-listener threshold: every listener
  country in the data has well over 30 active listeners each year, so a threshold would never apply. A country with qualified listeners = 0 is a real
  0 %, shown in the lightest green, not hidden.

## 3. Genre Share (genre bar, insight)
- **Genre Share (%)** = streams of that genre ÷ all streams in the scope × 100.
- It is a share of **streams** (listening volume), **not** a share of people.

## 4. Timeline: Total Streams and Unique Listeners
- **Total Streams** (bars, left axis) = number of streaming events in the month / day.
- **Unique Listeners** (line, right axis) = number of different listeners with at least one stream in
  that month / day. Listeners are not added across periods (one person can count in many months).
- These are different from Annual Qualified Listeners and must not be compared directly.
- Months / days inside the data range with no streams show **0**. Periods after 28 Nov 2026 are not drawn.
- When a genre is selected, both metrics use that genre's streams only.

## 5. Peak period
- **Peak** = the period with the most **Total Streams** in the current scope (the earliest one if tied).
- Monthly view → peak month; Daily view → peak day of that month.
- The Key Insight names both: the **peak month** (most streams of any month) and the **peak day** (the day with
  the most streams in the whole year). Both use the same scope, genre-only if a genre is selected. The busiest
  day is not always inside the busiest month.

## 6. How the four views stay consistent
| View | Artist country | Year | Listener country | Genre | Metric toggle |
|---|---|---|---|---|---|
| Map + Top 5 | ✔ | ✔ | highlight only | – | ✔ |
| Genre bar | ✔ | ✔ | ✔ | highlight | – |
| Timeline | ✔ | ✔ | ✔ | ✔ | – |
| Insight | ✔ | ✔ | ✔ | ✔ | – |

- All views call the same functions (`market_table`, `scope`, `genre_table`, `timeline_series`, `peak_day`),
  so the same selection always gives the same numbers.
- Changing Artist Country or Year clears the selected country and genre (no old selection survives).
- **Reset All** returns everything to the opening state.

## Check values (South Korea music · Vietnam · 2025)
`sql/verify_annual_review.sql` recomputes these directly in SQLite:

| Item | Value |
|---|---|
| Qualified listeners / active listeners | 68 / 150 = **45.3 %** |
| Total streams | 1,003 |
| Pop | 841 streams = **83.8 %** |
| Peak month | July · 185 streams (81 unique listeners) |
| Peak day | 6 June 2025 · 15 streams |
