# Changelog

## 2026-12-21: Ready for submission and Render
- requirements.txt pins the tested versions (dash 4.5.2, pandas 3.1.2, plotly 7.2.0, gunicorn 27.0.1); `.python-version` = 3.13 for Render.
- README: clearer local run steps and Render settings.
- Screenshots in docs/ retaken from the current version (opening view and market view).
- Removed the "·" separators from docs and file headers.

## 2026-12-19: Map metrics: market size vs artist-country performance
- Four map metrics in two groups. **Market size**: Total Active Listener (Market Size), listeners of any music, the same for every artist country (default, also after Reset All). **Artist-country performance**: Artist-Country Reach Rate, Total Qualified Listener (Fan), Artist-Country Qualified Listener Rate.
- Replaces "Qualified Listener Proportion" (Qualified ÷ all active listeners). That value still equals Reach Rate × Qualified Listener Rate (South Korea × Vietnam 2025: 76.0 % × 59.6 % = 45.3 %).
- Legend title, number format and colour range follow the selected metric (counts: count scale; rates: fixed 0–100 %).
- Tooltip shows the full funnel with counts behind each rate (150 / 114 / 68 for South Korea × Vietnam 2025).
- Qualified Listener Rate is N/A (own colour, not ranked) when a market has 0 artist-country listeners.
- Top 5 follows the selected metric, same table as the map, ties by country name.
- Key Insight: "114 of 150 active listeners in Vietnam (76.0%) streamed music from South Korea, and 68 of them (59.6%) were qualified listeners with at least 8 streams."
- Key Insight states the total streams; with a genre selected also that genre's streams and share (e.g. "There were 1,003 total streams, and Pop accounted for 841 of them (83.8%).").
- Key Insight chips: Market size, Artist-country listeners, Total qualified listeners.
- Right-hand charts a little larger (genre 240 px, timeline 268 px; columns 1.5 : 1) so both sides end level; peak label near a chart edge opens inwards.
- (i) tooltips use the agreed definitions; DATA_LOGIC_NOTE, README and the SQL check updated.

## 2026-12-19: Small refinements after final testing
- Key Insight now shows the number of streams for the peak month and the peak day, e.g. "peaked in July (185 streams) ... on 6 June 2025 (15 streams)".
- Default map metric is now Total Active Listeners, the first option (order stays Total Active Listeners, Total Qualified Listeners, Qualified Listener Proportion).
- Removed the 30-listener minimum (MIN_LISTENERS). Every listener country has at least 50 active listeners in every year, so it never changed the map or Top 5. Only the artist's home market stays unranked.

## 2026-12-18: Changes after user testing
- "Penetration" renamed to **Qualified Listener Proportion** everywhere (map metric, legend, hover, Top 5 label, Key Insight now says "% of total active listeners"). Calculation unchanged.
- The meaning of a qualified listener is now shown under the map title, with the selected artist country and year, before the metric buttons and their formulas.
- Selected country on the map has a red outline so it stands out from the green fill.
- Timeline peak bar is amber instead of dark green, so it is not read as the selected genre.
- Map metric order: Total Active Listeners, then Total Qualified Listeners, then Qualified Listener Proportion (default stays Proportion).
- Genre total streams moved from inside the chart to the subtitle under the title.
- Key Insight says "% of total active listeners"; KPI label "Total active listeners".
- Map metric buttons: clicking the dot now works the same as clicking the text (custom dot; the native one did not react in some browsers).

## 2026-12-16: Microcopy and clarity refinement
- Map: one-line hint under the title, dynamic "Top 5 Markets by …" label, metric renamed to Total Active Listeners, and an (i) tooltip with the definition beside each metric.
- Genre: subtitle "Share of total streams by genre. Select a genre to explore its streaming trend." plus a Genre Share tooltip. Clear genre sits on the subtitle row, like Back to Monthly Chart.
- Timeline: monthly / daily subtitles, one tooltip for Total Streams, Unique Listeners (counted per period) and Peak; peak label "Peak streaming in July: 158 streams."
- Key Insight: factual summary that names both the peak month and the peak day; KPI chips cut to Active listeners and Streams so values are not repeated.
- Smaller screens: columns stack, filters and Top 5 cards wrap, no horizontal scrolling.
- Data logic unchanged.

## 2026-12-16: Polish after David's review
- Chart titles written as full phrases without "·" separators (for example "Monthly streaming trend of Pop music from South Korea in Vietnam in 2025"). Peak label, notes and footer rewritten as sentences.
- Green accent borders removed from all blocks; Top 5 cards and buttons have no borders.
- Smoother change from the map-only view to the three-chart view (fade and slide-in animation).
- Larger, darker text across titles, labels, cards, axes and the insight.
- Map fills its card: the map keeps the world-map shape at any width, the legend sits over the empty South Pacific, and the side-by-side view trims empty Pacific edges. Both columns end on the same line.
- Daily timeline axis fixed (no empty space before 1st of the month).

## 2026-12-16: Redesign: Annual Global Music Market Review

### Business framing
- New title **Annual Global Music Market Review** and subtitle *Understanding global music demand to support annual artist-country promotion decisions.*
- One story: **WHERE** (map) → **WHAT** (genre) → **WHEN** (timeline) → **Key insight**.

### Global filters and state
- Header holds the only global filters: **Artist Country** (6 managed countries, default South Korea) and **Year** (2024, 2025, 2026 YTD, default 2025), plus one **Reset All** button.
- Shared state: `artist-cc`, `year`, `selected-cc` (listener country), `selected-genre`. Map-only state: `map-metric`. Timeline-only state: `timeline-month`.
- Changing Artist Country or Year clears the selected country and genre and sends the timeline back to Monthly.
- **Reset All** restores artist country, year, map metric, clears country + genre, timeline back to Monthly, and hides Genre, Timeline and Insight.

### Layout
- Opening state shows only the header, Top 5 cards and the map.
- After a country is selected: map + Top 5 on the left, Genre (top) and Timeline (bottom) on the right, Key insight across the bottom.
- Top 5 cards live inside the map card. One card style, one green palette, one font for all views (`final/theme.py`, `final/assets/style.css`).
- Dynamic values in every title and in the insight are bold green.

### Map (WHERE)
- Metrics renamed: Qualified Listener Penetration (%), Total Qualified Listeners, Total Listeners. The selector sits inside the map card and only changes the map, legend and Top 5.
- **Qualified Listener is now annual** (≥ 8 streams inside the selected year). The old cumulative "Fan" count since Jan 2024 is removed.
- Home market shown in grey and not ranked or selectable; countries with no listener data stay light grey (not mixed with zero).
- Selected country has a dark outline and its Top 5 card turns solid green. Map click and Top 5 click run the same code.

### Genre bar (WHAT)
- Uses the global year (before: all years together).
- Average / benchmark line removed. Bars sorted high → low, % labels, streams on hover, total streams shown.
- Click a bar to select a genre (highlighted, filters timeline + insight); click it again or **✕ Clear genre** to deselect.

### Timeline (WHEN)
- Removed: timeline Year dropdown, yearly level, hourly level, cumulative Fans line.
- Two levels only: Monthly → click a month → Daily, with **◀ Back to Monthly Chart** (shown only on Daily).
- Bars = Total Streams (left axis), line = Unique Listeners (right axis).
- **Peak Streaming** annotation on the period with the most streams (genre-only when a genre is selected).
- 2026 shows Jan–Nov only and Nov 1–28, labelled YTD.

### Insight (new)
- Generated from the same functions as the charts; two templates (no genre / with genre); clear message when there is no data.
- KPI chips: qualified listeners / active listeners, penetration, streams, genre share, peak month, peak day.

### Code
- New `final/data_logic.py`: every number on screen comes from here (one database read at start-up).
- New `final/theme.py` + `final/assets/style.css`.
- Removed the stand-alone `create_app()` versions of each view (they had their own filters and could show different numbers). Run the full dashboard with `python final/app.py`.
- Fixed: Top 5 cards being redrawn no longer re-sends the same country (that used to reset the genre and timeline).
- New `sql/verify_annual_review.sql` checks the on-screen numbers independently. Old `sql/verify_*.sql` files (cumulative fan logic) and the old map screenshot removed.
- Database and data unchanged. Render start command unchanged: `gunicorn --chdir final app:server`.
