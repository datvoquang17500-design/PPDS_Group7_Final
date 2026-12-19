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

## 2. Map metrics: market size and artist-country performance
Four map metrics, all inside the selected year, one row per listener country (`market_table`):

| Group | Metric | Formula |
|---|---|---|
| Market size | **Total Active Listener (Market Size)** | unique listeners with ≥ 1 stream of **any** music in the listener country |
| Artist-country performance | **Artist-Country Reach Rate (%)** | Artist-Country Listeners ÷ Total Active Listeners × 100 |
| Artist-country performance | **Total Qualified Listener (Fan)** | unique listeners with ≥ 8 streams of music from the artist country |
| Artist-country performance | **Artist-Country Qualified Listener Rate (%)** | Total Qualified Listeners ÷ Artist-Country Listeners × 100 |

- **Artist-Country Listeners** = unique listeners with ≥ 1 stream of music from the selected artist country.
  It is shown in the tooltip and is the link between the two rates.
- Funnel: Total Active Listeners ≥ Artist-Country Listeners ≥ Total Qualified Listeners (checked for every
  artist country × year × listener country: 540 rows, no violation).
- **Market Size does not depend on the artist country**: changing Artist Country never changes it.
- Rates are rounded to 1 decimal. If Artist-Country Listeners = 0, the Qualified Listener Rate is **N/A**
  (no division by zero), drawn in a separate colour and never ranked. Reach Rate is then a valid 0 %.
  No such case exists in the current data, but the rule is implemented and tested.
- The two rates are not called conversion or retention: the data does not follow a listener's journey over time.
- Small markets can give a high % from few people (e.g. Singapore × South Korea 2025: 13 / 27 = 48.1 %),
  so the tooltip always shows the counts behind every rate.
- The artist's **home market** is not ranked (grey) for any metric. There is no minimum-listener threshold.
- Map, tooltip and Top 5 read the same table. Top 5 sorts the selected metric high to low, ties by country
  name, and leaves out N/A values.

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
| Market size / artist-country listeners / qualified | 150 / 114 / 68 |
| Reach rate · qualified listener rate | 114 / 150 = **76.0 %** · 68 / 114 = **59.6 %** |
| Total streams | 1,003 |
| Pop | 841 streams = **83.8 %** |
| Peak month | July · 185 streams (81 unique listeners) |
| Peak day | 6 June 2025 · 15 streams |
