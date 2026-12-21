# PPDS Group 7 – Annual Global Music Market Review

**User:** management of an international music company that manages artists from South Korea, Japan, Taiwan, Vietnam, the US and the UK.
**Decision (yearly review):** which artist country's music to promote, in which overseas markets, with which genre, and when.

| View | Question | Owner | File |
|---|---|---|---|
| Map + Top 5 | **Where** is the music popular? | David | `final/map_view.py` |
| Genre bar chart | **What** genres are popular there? | Rika | `final/genre_bar.py` |
| Timeline | **When** is streaming highest? | Kenzion | `final/monthly_timeline.py` |
| Key insight | **What does it mean?** | team | `final/app.py` |

`final/app.py` puts everything together. Shared numbers come from `final/data_logic.py`.
Choose Artist Country + Year → click a country on the map (or a Top 5 card) → click a genre → click a month.
Definitions are in [docs/DATA_LOGIC_NOTE.md](docs/DATA_LOGIC_NOTE.md), and the change history is in [CHANGELOG.md](CHANGELOG.md).

## Run locally
Needs Python 3.11 or newer (tested with 3.13). Run these from the project folder (the folder with this README):
```bash
pip install -r requirements.txt
python final/app.py
```
Then open http://127.0.0.1:8050 in a browser. Stop the app with Ctrl+C.
The database `data/spotify_dashboard.db` is included, so nothing else needs to be downloaded.

## Deploy on Render
New Web Service from this GitHub repository, language Python:
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --chdir final app:server`

Render reads the Python version from `.python-version` (3.13).

## Folders
| Folder | Content |
|---|---|
| `final/` | the final code: `app.py`, the 3 views, `data_logic.py` (all calculations), `theme.py` + `assets/style.css` (look) |
| `data/` | `spotify_dashboard.db` (SQLite, 5 tables) |
| `scripts/` | `generate_data.py`, which rebuilds the database |
| `sql/` | SQL queries to verify the numbers on screen |
| `docs/` | `DATA_LOGIC_NOTE.md`, screenshots (`dashboard_opening.png`, `dashboard_screenshot.png`) |

## Data
| Table | Rows | Source |
|---|---|---|
| Country | 30 | ISO-3 codes |
| Artist | 506 | REAL artists, from Kaggle "Top Spotify Songs in 73 Countries" |
| Song | 2,447 | REAL songs: chart file + Kaggle "30000 Spotify Songs" |
| Listener | 3,480 | synthetic |
| Streaming | 547,228 | synthetic, Jan 2024 – Nov 2026 |

Rebuild the database: `python scripts/generate_data.py universal_top_spotify_songs.csv spotify_songs.csv data/spotify_dashboard.db csv`
(The two Kaggle files are too large for the repo, so download them from Kaggle.)

### Assumptions
- **Annual Qualified Listener:** a listener with 8 or more streams of music from the selected artist country **within the selected year** (not added up across years). 2026 = year to date (data ends 28 Nov 2026).
- **Artist home country:** hand-labelled for big global artists (the `MANUAL` list in `generate_data.py`). Other artists get the country where they chart the most. Artists from countries outside our 30 are left out.
- **Genre:** taken from Kaggle "30000 Spotify Songs" when the artist is in it. Otherwise it is estimated from audio features (speechiness → rap, energy + danceability → edm, …). Artists from Latin countries are labelled latin.
- **Listeners and streams are synthetic.** They follow a built-in story, and songs that really charted in a country are picked more often there.
- **Stream times:** the listener's local time.

### Check values
`sql/verify_annual_review.sql` (South Korea music, Vietnam, 2025): market size 150, artist-country listeners 114 (reach rate 76.0 %), qualified 68 (qualified listener rate 59.6 %), 1,003 streams, Pop 841 (83.8 %), peak month July (185 streams), peak day 6 Jun 2025 (15 streams).
