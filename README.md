# Annual Global Music Market Review (PPDS Team 7)

**Team 7:** David, Rika, Kenzion. Programming for Data-driven Systems, NTHU, Fall 2026.

**User and decision.** An international music company manages artists from six countries (South Korea, Japan, Taiwan, Vietnam, the US and the UK). Once a year, its regional manager for international growth reviews global listening data and decides which artist country's music to promote, in which overseas market, with which genre, and when. Every number is counted inside one selected year (2024, 2025, or 2026 year to date; data ends 28 Nov 2026).

## Run locally
Needs Python 3.11 or newer (tested with 3.13). Run these from this folder:
```bash
pip install -r requirements.txt
python final/app.py
```
Then open http://127.0.0.1:8050 in a browser. Stop the app with Ctrl+C.
The database `data/spotify_dashboard.db` is included, so nothing else needs to be downloaded.

## Deploy on Render
New Web Service from this repository, language Python.
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --chdir final app:server`

Render reads the Python version from `.python-version` (3.13).

## Files
| Path | Content |
|---|---|
| `final/app.py` | Starts the dashboard: header, global filters, layout, Key Insight |
| `final/map_view.py` | Map + Top 5 markets (David) |
| `final/genre_bar.py` | Genre bar chart (Rika) |
| `final/monthly_timeline.py` | Timeline (Kenzion) |
| `final/data_logic.py` | All calculations, shared by every view |
| `final/theme.py`, `final/assets/style.css` | Colours, fonts and layout |
| `data/spotify_dashboard.db` | SQLite database (Country, Artist, Song, Listener, Streaming) |

## How to use the dashboard
**Stage 1: Opening view (choose where to look).** Only the header, map metric, Top 5 and map are shown.
1. Choose **Artist Country** and **Year** at the top (default South Korea, 2025). **Reset All** returns to this view.
2. Choose a **map metric**. The "i" icon next to each metric shows its definition.
3. **Click a country on the map or a Top 5 card.** This is the only way to open the market view.

**Stage 2: Market view (explore what and when).** The genre chart, timeline and Key Insight appear.
1. The selected market has a red outline on the map. Click another country or card to switch.
2. **Click a genre bar** to filter the timeline and Key Insight to that genre. Click it again, or Clear genre, to undo.
3. **Click a month bar** to see that month day by day. Back to Monthly Chart returns.
4. The **Key Insight** sums up the selection in one sentence.

Changing Artist Country or Year clears the selected market and genre. Hover any chart to see the counts behind each value.

## Metrics
| Question | View | Metric |
|---|---|---|
| Where is this music popular? | Map + Top 5 | **Total Active Listener (Market Size)**: unique listeners of any music in the market in the year (does not change with Artist Country) |
| | | **Artist-Country Reach Rate (%)**: listeners with at least 1 stream of music from the artist country ÷ Total Active Listeners × 100 |
| | | **Total Qualified Listener (Fan)**: listeners with 8 or more streams of music from the artist country within the selected year (not added up across years) |
| | | **Artist-Country Qualified Listener Rate (%)**: Qualified Listeners ÷ artist-country listeners × 100 (N/A if no one listened) |
| What do listeners there play? | Genre bar | **Genre Share (%)**: share of streams by genre |
| When do they listen most? | Timeline | **Total Streams** (bars), **Unique Listeners** (line), peak month and peak day |
| What does it mean? | Key Insight | One summary sentence with the numbers above |

Example check (South Korea music in Vietnam, 2025): 150 active listeners, 114 artist-country listeners (Reach Rate 76.0%), 68 qualified listeners (Qualified Listener Rate 59.6%); peak month July with 185 streams.

## Data
| Table | Rows | Source |
|---|---|---|
| Country | 30 | ISO-3 country codes and regions |
| Artist | 506 | Real artists, Kaggle [Top Spotify Songs in 73 Countries](https://www.kaggle.com/datasets/asaniczka/top-spotify-songs-in-73-countries-daily-updated) |
| Song | 2,447 | Real songs, the file above + Kaggle [30000 Spotify Songs](https://www.kaggle.com/datasets/joebeachcapital/30000-spotify-songs) |
| Listener | 3,480 | Synthetic |
| Streaming | 547,228 | Synthetic, January 2024 to 28 November 2026 |

**Limitations.** Listener accounts and plays are synthetic, so insights only show simulated demand. An artist's home country was labelled by us based on their popularity in a specific country. 2026 data is year to date.
