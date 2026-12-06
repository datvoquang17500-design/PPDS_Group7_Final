# PPDS Group 7 – Final Dashboard

**User:** Director A, Director of International Growth at a music company. The President's target is +30% international market.
**Decision:** which country to launch a new artist group in, with which genre, and when to promote.

| View | Question | Owner | File |
|---|---|---|---|
| Map | **Where** are the overseas fans? | David | `final/map_view.py` |
| Genre bar chart | **What** genre do they listen to? | Rika | `final/genre_bar.py` |
| Monthly timeline | **When** do they listen most? | Kenzion | `final/monthly_timeline.py` |

**Full dashboard:** `final/app.py` combines the 3 views. Choosing an artist country X and clicking a country C on the map updates the genre bar and the timeline for X-music in C.

## Run locally
```bash
pip install -r requirements.txt
python final/app.py         # full dashboard, open http://127.0.0.1:8050
python final/map_view.py    # (or genre_bar.py / monthly_timeline.py) one view alone
```

## Deploy on Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --chdir final app:server`

## Folders
| Folder | Content |
|---|---|
| `final/` | the final code: `app.py` (full dashboard) + the 3 views |
| `data/` | `spotify_dashboard.db` (SQLite, 5 tables) |
| `scripts/` | `generate_data.py`, which rebuilds the database |
| `sql/` | SQL queries to verify the numbers on screen |
| `docs/` | screenshots (`dashboard_screenshot.png` = full dashboard) |

## Data
| Table | Rows | Source |
|---|---|---|
| Country | 30 | ISO-3 codes |
| Artist | 503 | REAL artists, from Kaggle "Top Spotify Songs in 73 Countries" |
| Song | 2,316 | REAL songs: chart file + Kaggle "30000 Spotify Songs" |
| Listener | 3,480 | synthetic |
| Streaming | 474,218 | synthetic, year 2024 |

Rebuild the database: `python scripts/generate_data.py universal_top_spotify_songs.csv spotify_songs.csv data/spotify_dashboard.db csv`
(The two Kaggle files are too large for the repo, so download them from Kaggle.)

### Assumptions
- **Fan:** a listener with 10 or more streams of songs by artists from the selected country (whole year).
- **Artist home country:** hand-labelled for big global artists (the `MANUAL` list in `generate_data.py`). Other artists get the country where they chart the most. Artists from countries outside our 30 are left out.
- **Genre:** taken from Kaggle "30000 Spotify Songs" when the artist is in it. Otherwise it is estimated from audio features (speechiness → rap, energy + danceability → edm, …). Artists from Latin countries are labelled latin.
- **Listeners and streams are synthetic.** They follow a built-in story, and songs that really charted in a country are picked more often there.
- **Stream times:** the listener's local time.

### Check values (SQL in `sql/`)
| File | Checks | Expected (KOR music, VNM listeners) |
|---|---|---|
| `verify_vietnam.sql` | map fan % | 58.7% (88/150) |
| `verify_genre_bar.sql` | genre bar for one artist country × listener country | pop 1,700 (81.0%) |
| `verify_genre_by_country.sql` | genre by listener country, all music | VNM pop 11,009 (55.6%) |
| `verify_genre_bar_simple.sql` | genre across all data | pop 176,257 (37.2%) |
