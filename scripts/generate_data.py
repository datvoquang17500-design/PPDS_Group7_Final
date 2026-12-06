"""
Team 7 dashboard - build the full database (version 2).

Combines:
  1. universal_top_spotify_songs.csv  (Kaggle "Top Spotify Songs in 73 Countries", daily charts)
     -> REAL songs, REAL artists, and which country charts each song.
  2. spotify_songs.csv                (Kaggle "30000 Spotify Songs", the old data)
     -> genre labels + extra songs for the same artists.
  3. SYNTHETIC listeners and streams (made up for the course, built around a clear story).

Tables: Country, Artist, Song, Listener, Streaming  (same schema as version 1)

Assumptions (write these in the README):
  - Artist home country: hand-labelled for big global artists, otherwise the country where
    the artist charts most (only countries in our 30-country list are kept).
  - Genre: from the old Kaggle file when the artist is in it; otherwise estimated from audio
    features (speechiness -> rap, energy+danceability -> edm, ...). Latin-country artists = latin.
  - Listeners and streams are synthetic, Jan 2024 - Nov 2026. Songs released after Nov 2026 are left out.

Run:  python generate_data.py universal_top_spotify_songs.csv spotify_songs.csv spotify_dashboard.db csv_folder
"""
import os, random, sqlite3, sys
from datetime import date, datetime
import pandas as pd

random.seed(7)
CHART, KAGGLE, OUT, CSV_DIR = sys.argv[1:5]
YEARS = {2024: 1.0, 2025: 1.3, 2026: 1.6}   # listening grows each year
LAST_DAY = "2026-11-30"                      # data ends here

# ---------------- Countries (30) ----------------
COUNTRIES = [  # iso2, iso3, name, region, listeners
    ("US", "USA", "United States", "North America", 300), ("CA", "CAN", "Canada", "North America", 100),
    ("MX", "MEX", "Mexico", "Latin America", 150), ("BR", "BRA", "Brazil", "Latin America", 200),
    ("CO", "COL", "Colombia", "Latin America", 90), ("AR", "ARG", "Argentina", "Latin America", 90),
    ("CL", "CHL", "Chile", "Latin America", 70),
    ("GB", "GBR", "United Kingdom", "Europe", 150), ("FR", "FRA", "France", "Europe", 120),
    ("DE", "DEU", "Germany", "Europe", 130), ("ES", "ESP", "Spain", "Europe", 100),
    ("IT", "ITA", "Italy", "Europe", 100), ("NL", "NLD", "Netherlands", "Europe", 70),
    ("SE", "SWE", "Sweden", "Europe", 60), ("PL", "POL", "Poland", "Europe", 80),
    ("TR", "TUR", "Turkey", "Europe", 80),
    ("KR", "KOR", "South Korea", "Asia", 120), ("JP", "JPN", "Japan", "Asia", 150),
    ("TW", "TWN", "Taiwan", "Asia", 80), ("HK", "HKG", "Hong Kong", "Asia", 60),
    ("VN", "VNM", "Vietnam", "Asia", 150), ("TH", "THA", "Thailand", "Asia", 120),
    ("PH", "PHL", "Philippines", "Asia", 140), ("ID", "IDN", "Indonesia", "Asia", 220),
    ("MY", "MYS", "Malaysia", "Asia", 90), ("SG", "SGP", "Singapore", "Asia", 50),
    ("IN", "IND", "India", "Asia", 200), ("AU", "AUS", "Australia", "Oceania", 90),
    ("EG", "EGY", "Egypt", "Africa", 60), ("ZA", "ZAF", "South Africa", "Africa", 60),
]
ISO3 = {c[0]: c[1] for c in COUNTRIES}
LATIN = {"MEX", "BRA", "COL", "ARG", "CHL", "ESP"}
EUROPE = {"GBR", "FRA", "DEU", "ESP", "ITA", "NLD", "SWE", "POL"}
SEA = {"VNM", "THA", "PHL", "IDN", "MYS", "SGP"}
CHINESE = {"TWN", "HKG", "SGP", "MYS"}

# ---------------- Artist home countries (hand-labelled, ISO-2; None = not in our 30 countries) ----------------
MANUAL = {
 "Sabrina Carpenter":"US","Taylor Swift":"US","Billie Eilish":"US","Bad Bunny":None,"Jung Kook":"KR","Lady Gaga":"US",
 "Kendrick Lamar":"US","KAROL G":"CO","ROSÉ":"KR","The Weeknd":"CA","Benson Boone":"US","V":"KR","Ariana Grande":"US",
 "Tate McRae":"CA","SZA":"US","Teddy Swims":"US","Zach Bryan":"US","Chappell Roan":"US","aespa":"KR","NewJeans":"KR",
 "Morgan Wallen":"US","JENNIE":"KR","Gracie Abrams":"US","LE SSERAFIM":"KR","FloyyMenor":"CL","Myke Towers":None,
 "Hozier":None,"Jin":"KR","ILLIT":"KR","Noah Kahan":"US","Drake":"CA","Shaboozey":"US","Post Malone":"US","BABYMONSTER":"KR",
 "Rauw Alejandro":None,"Doja Cat":"US","Gigi Perez":"US","Mitski":"US","Dua Lipa":"GB","Artemas":"GB","Djo":"US",
 "Tommy Richman":"US","Coldplay":"GB","Dasha":"US","Myles Smith":"GB","Alex Warren":"US","Tyla":"ZA","Bruno Mars":"US",
 "G-DRAGON":"KR","Luke Combs":"US","Olivia Rodrigo":"US","Charli xcx":"GB","One Direction":"GB","Kapo":"CO","cassö":"GB",
 "Future":"US","Kenya Grace":"GB","Mark Ambor":"US","yung kai":None,"Bizarrap":"AR","Jack Harlow":"US","David Guetta":"FR",
 "Lola Young":"GB","Eminem":"US","Manuel Turizo":"CO","Michael Marcagi":"US","Travis Scott":"US","Mariah Carey":"US",
 "The Kid LAROI":"AU","Beyoncé":"US","CYRIL":"AU","Arctic Monkeys":"GB","IVE":"KR","iñigo quintero":"ES","Lord Huron":"US",
 "Rvssian":None,"Michael Bublé":"CA","Plan B":None,"Doechii":"US","sombr":"US","21 Savage":"US","Natasha Bedingfield":"GB",
 "Alleh":None,"Wham!":"GB","Trueno":"AR","¥$":"US","Omar Courtz":None,"Justin Bieber":"CA","Playboi Carti":"US","NIKI":"ID",
 "Danny Ocean":None,"KATSEYE":"US","The Killers":"US","KISS OF LIFE":"KR","Sia":"AU","Jombriel":"CO","The Goo Goo Dolls":"US",
 "Ofenbach":"FR","Adam Port":"DE","LBI利比":None,"Kanye West":"US","Sevdaliza":"NL","Brenda Lee":"US","David Kushner":"US",
 "Dhruv":None,"Gunna":"US","Disturbed":"US","BL3SS":"US","Miley Cyrus":"US","Bobby Helms":"US","Central Cee":"GB","ZICO":"KR",
 "Kelly Clarkson":"US","Hanumankind":"IN","Jaxomy":"DE","Ed Sheeran":"GB","WizTheMc":None,"Bryson Tiller":"US","Lil Tecca":"US",
 "j-hope":"KR","Kygo":None,"Dean Martin":"US","Chrystal":"GB","The Neighbourhood":"US","Andy Williams":"US","The Marías":"US",
 "SEVENTEEN":"KR","*NSYNC":"US","Dave":"GB","Sophie Ellis-Bextor":"GB","Young Miko":None,"Shakira":"CO","Darell":None,
 "J. Cole":"US","YG Marley":"US","iZaak":None,"José Feliciano":None,"Jordan Adetunji":"GB","Richy Mitch & The Coal Miners":"US",
 "Harry Styles":"GB","Frank Sinatra":"US","JISOO":"KR","Tom Odell":"GB","Ravyn Lenae":"US","Addison Rae":"US","PARTYNEXTDOOR":"CA",
 "The Ronettes":"US","JID":"US","Sam Barber":"US","Megan Thee Stallion":"US","Nat King Cole":"US","Good Neighbours":"GB",
 "John Lennon":"GB","Flo Milli":"US","Alemán":"MX","Bing Crosby":"US","MEOVV":"KR","League of Legends":None,"Chris Rea":"GB",
 "Jimin":"KR","Stray Kids":"KR","BTS":"KR","TWICE":"KR","BLACKPINK":"KR","LISA":"KR","IU":"KR","NMIXX":"KR","ENHYPEN":"KR",
 "TOMORROW X TOGETHER":"KR","ATEEZ":"KR","Peso Pluma":"MX","Feid":"CO","Grupo Frontera":"US","Fuerza Regida":"US",
 "Tyler, The Creator":"US","Linkin Park":"US","Firdhaus":"MY","Nadhif Basalamah":"ID","(G)I-DLE":"KR","James Arthur":"GB",
 "Henry Moodie":"GB","Chris Brown":"US","Marshmello":"US","Dimitri Vegas & Like Mike":None,"Fabio Asher":"ID","HUGEL":"FR",
 "Los Ángeles Azules":"MX","卢卢快闭嘴":None,"Atif Aslam":None,"Mora":None,"Yan Block":None,"Arijit Singh":"IN",
}
CAP = {"USA": 45, "KOR": 35, "GBR": 25}   # max artists per home country (others: 15)

# ---------------- The data story (synthetic) ----------------
def fan_target(L, A):
    """Share of listeners in country L who become fans of music from artist country A."""
    if L == A: return 0.70
    if A == "USA": return 0.40
    if A == "GBR": return 0.25
    if A == "CAN": return 0.20 if L == "USA" else 0.10
    if A == "KOR":   # K-music wave: strongest in South-East Asia
        return {"VNM": .58, "THA": .46, "PHL": .38, "MYS": .36, "IDN": .34, "SGP": .32, "TWN": .30,
                "HKG": .28, "JPN": .22, "USA": .12, "AUS": .12, "CAN": .10, "IND": .10}.get(L, 0.05)
    if A in LATIN:   # Latin music travels within Latin markets
        if L in LATIN: return 0.40
        return 0.25 if L == "USA" else 0.04
    if A == "JPN": return {"TWN": .30, "HKG": .25, "KOR": .15, "THA": .15, "VNM": .12}.get(L, 0.05)
    if A in EUROPE: return 0.15 if L in EUROPE else 0.04
    if A in CHINESE and L in CHINESE: return 0.15
    if {A, L} == {"IDN", "MYS"}: return 0.20
    if A in ("AUS", "ZAF"): return 0.08
    return 0.03

GENRE_TASTE = {
    "VNM": {"pop": 5, "r&b": 3}, "THA": {"edm": 5, "pop": 2}, "PHL": {"r&b": 5, "pop": 3},
    "IDN": {"pop": 3, "rap": 3}, "MYS": {"pop": 3, "r&b": 2}, "TWN": {"pop": 3, "r&b": 2},
    "JPN": {"rock": 4, "pop": 2}, "USA": {"rap": 4, "pop": 2}, "BRA": {"latin": 3, "edm": 3},
    "MEX": {"latin": 5}, "DEU": {"edm": 4, "rock": 2}, "GBR": {"rock": 3, "pop": 2},
    "IND": {"pop": 3, "edm": 2}, "NLD": {"edm": 4}, "TUR": {"rap": 4},
}
PEAKS = {"VNM": [6, 7], "THA": [4], "PHL": [12], "IDN": [12, 1], "MYS": [12], "TWN": [1, 2],
         "HKG": [1, 2], "JPN": [8], "KOR": [12], "USA": [7, 12], "MEX": [12, 1], "BRA": [2],
         "IND": [10, 11], "GBR": [12], "AUS": [1]}
HOUR_W = [1,1,1,1,1,1,2,3,4,3,3,4,5,4,3,3,4,5,6,7,8,9,7,3]

# ---------------- 1. Chart data ----------------
print("reading chart file ...")
ch = pd.read_csv(CHART, keep_default_na=False, usecols=[
    "spotify_id", "name", "artists", "country", "duration_ms", "album_release_date",
    "danceability", "energy", "speechiness", "acousticness"])
ch = ch[ch.country.isin(ISO3)].copy()
ch["cc"] = ch.country.map(ISO3)
ch["artist"] = ch.artists.str.split(", ").str[0]

# artist home country
a = ch.groupby(["artist", "cc"]).size().rename("days").reset_index()
tot = a.groupby("artist").days.sum()
nc = a.groupby("artist").cc.nunique()
top = a.sort_values("days", ascending=False).drop_duplicates("artist").set_index("artist")
art = pd.DataFrame({"days": tot, "nc": nc, "top": top.cc, "share": top.days / tot})
art = art.sort_values("days", ascending=False).head(2500)
def home_of(name, r):
    if name in MANUAL:
        return ISO3.get(MANUAL[name]) if MANUAL[name] else None
    return r.top if (r.share >= 0.5 or r.nc <= 3) else None
art["home"] = [home_of(n, r) for n, r in art.iterrows()]
art = art.dropna(subset=["home"])
art = art[art.groupby("home").cumcount() < art.home.map(lambda h: CAP.get(h, 15))]
print("artists:", len(art))

# ---------------- 2. Old Kaggle data ----------------
kg = pd.read_csv(KAGGLE)
kg = kg[kg.track_artist.isin(art.index)].drop_duplicates("track_id")
kaggle_genre = kg.groupby("track_artist").playlist_genre.agg(lambda s: s.mode().iloc[0])

def fix_date(d):
    d = str(d).replace("/", "-")
    if len(d) == 4: d += "-01-01"
    if len(d) == 7: d += "-01"
    try:
        return date.fromisoformat(d).isoformat()
    except ValueError:
        return None

def rule_genre(home, r):
    if home in LATIN: return "latin"
    if r.speechiness >= 0.20: return "rap"
    if r.energy >= 0.75 and r.danceability >= 0.68: return "edm"
    if r.energy >= 0.75 and r.danceability < 0.50: return "rock"
    if r.acousticness >= 0.45: return "r&b"
    return "pop"

# songs: up to 6 charting songs + up to 3 old Kaggle songs per artist
days_song = ch.groupby(["spotify_id", "cc"]).size()          # chart days per song per country
songs, artists = {}, []
song_chart = {}                                               # song_id -> {cc: days}
by_artist = dict(tuple(ch[ch.artist.isin(art.index)].groupby("artist")))
for aid, (name, r) in enumerate(art.iterrows(), start=1):
    artists.append((aid, name, r.home))
    rows = by_artist[name]
    sub = rows.drop_duplicates("spotify_id")
    sub = sub.assign(d=sub.spotify_id.map(rows.spotify_id.value_counts()))
    for _, s in sub.sort_values("d", ascending=False).iterrows():
        rel = fix_date(s.album_release_date)
        if not rel or rel > LAST_DAY or s.duration_ms < 60000: continue
        g = kaggle_genre.get(name) or rule_genre(r.home, s)
        songs[s.spotify_id] = (s.spotify_id, s["name"], aid, g, round(s.duration_ms / 1000), rel)
        song_chart[s.spotify_id] = days_song.loc[s.spotify_id].to_dict()
        if sum(1 for v in songs.values() if v[2] == aid) >= 6: break
    for _, s in kg[kg.track_artist == name].sort_values("track_popularity", ascending=False).head(3).iterrows():
        rel = fix_date(s.track_album_release_date)
        if s.track_id in songs or not rel or rel > LAST_DAY: continue
        songs[s.track_id] = (s.track_id, s.track_name, aid, s.playlist_genre, round(s.duration_ms / 1000), rel)
        song_chart[s.track_id] = {}
artists = [a_ for a_ in artists if any(s[2] == a_[0] for s in songs.values())]
home_of_artist = {a_[0]: a_[2] for a_ in artists}
songs_by_home = {}
for s in songs.values():
    songs_by_home.setdefault(home_of_artist[s[2]], []).append(s)
HOMES = sorted(songs_by_home)
print("songs:", len(songs), "artist countries:", len(HOMES))

# ---------------- 3. Listeners (synthetic) ----------------
FIRST = ["Alex", "Sam", "Kim", "Lee", "Mai", "Ana", "Leo", "Mia", "Noah", "Yuki", "Minh", "Wei",
         "Sofia", "Lucas", "Emma", "Arjun", "Hana", "Omar", "Nina", "Tom", "Linh", "Budi", "Aisha", "Jose"]
listeners = []
for _, code, _, _, n in COUNTRIES:
    for _ in range(n):
        lid = len(listeners) + 1
        fn = random.choice(FIRST)
        listeners.append((lid, f"{fn} {code}-{lid:04d}", f"{fn.lower()}.{lid:04d}@example.com", code))

# ---------------- 4. Streams (synthetic) ----------------
def month_weights(L):
    w = [1.0] * 12
    for m in PEAKS.get(L, []):
        w[m - 1] = 3.0
        for nb in (m - 1, m + 1):
            if 1 <= nb <= 12 and w[nb - 1] < 3: w[nb - 1] = 1.8
    return w

pool_cache = {}
def song_pool(L, A):
    if (L, A) not in pool_cache:
        p = songs_by_home[A]
        taste = GENRE_TASTE.get(L, {})
        # real chart presence in L (and overall) makes a song more likely
        w = [taste.get(s[3], 1) * (1 + song_chart[s[0]].get(L, 0) / 30 + sum(song_chart[s[0]].values()) / 600) for s in p]
        pool_cache[(L, A)] = (p, w)
    return pool_cache[(L, A)]

streams = []
PERIODS = [(y, m) for y in YEARS for m in range(1, 13) if f"{y}-{m:02d}-01" <= LAST_DAY]
for lid, _, _, L in listeners:
    mw = month_weights(L)
    pw = [YEARS[y] * mw[m - 1] for y, m in PERIODS]
    for A in HOMES:
        if random.random() < fan_target(L, A):
            n = random.randint(15, 45)                       # fan: 8+ streams
        else:
            n = random.choice([0, 0, 0, 1, 2, 3, 5, 7])      # casual: always below 8
        if not n: continue
        p, w = song_pool(L, A)
        for _ in range(n):
            y, m = random.choices(PERIODS, weights=pw)[0]
            d = date(y, m, random.randint(1, 28))
            for s in random.choices(p, weights=w, k=10):     # a song already released on that day
                if s[5] <= d.isoformat(): break
            else:
                continue
            start = datetime(d.year, d.month, d.day, random.choices(range(24), weights=HOUR_W)[0], random.randint(0, 59))
            streams.append((len(streams) + 1, lid, s[0], random.randint(30, max(30, s[4])), start.strftime("%Y-%m-%d %H:%M")))

# ---------------- 5. Write SQLite + CSV ----------------
if os.path.exists(OUT): os.remove(OUT)
con = sqlite3.connect(OUT)
con.executescript("""
PRAGMA foreign_keys = ON;
CREATE TABLE Country (
  country_code TEXT PRIMARY KEY,          -- ISO-3, used by the Plotly map
  country_name TEXT NOT NULL,
  region       TEXT NOT NULL);
CREATE TABLE Artist (
  artist_id    INTEGER PRIMARY KEY,
  artist_name  TEXT NOT NULL,
  country_code TEXT NOT NULL REFERENCES Country(country_code));
CREATE TABLE Song (
  song_id      TEXT PRIMARY KEY,          -- Spotify track id
  title        TEXT NOT NULL,
  artist_id    INTEGER NOT NULL REFERENCES Artist(artist_id),
  genre        TEXT NOT NULL,
  duration_sec INTEGER NOT NULL CHECK (duration_sec > 0),
  release_date TEXT);
CREATE TABLE Listener (
  listener_id  INTEGER PRIMARY KEY,
  name         TEXT NOT NULL,
  email        TEXT NOT NULL UNIQUE,
  country_code TEXT NOT NULL REFERENCES Country(country_code));
CREATE TABLE Streaming (
  streaming_id   INTEGER PRIMARY KEY,
  listener_id    INTEGER NOT NULL REFERENCES Listener(listener_id),
  song_id        TEXT NOT NULL REFERENCES Song(song_id),
  seconds_played INTEGER NOT NULL CHECK (seconds_played >= 30),
  stream_start   TEXT NOT NULL);          -- 'YYYY-MM-DD HH:MM', listener local time (assumption)
CREATE INDEX idx_stream_listener ON Streaming(listener_id);
CREATE INDEX idx_stream_song ON Streaming(song_id);
""")
tables = {
    "Country": ([c[1:4] for c in COUNTRIES], ["country_code", "country_name", "region"]),
    "Artist": (artists, ["artist_id", "artist_name", "country_code"]),
    "Song": (list(songs.values()), ["song_id", "title", "artist_id", "genre", "duration_sec", "release_date"]),
    "Listener": (listeners, ["listener_id", "name", "email", "country_code"]),
    "Streaming": (streams, ["streaming_id", "listener_id", "song_id", "seconds_played", "stream_start"]),
}
os.makedirs(CSV_DIR, exist_ok=True)
for t, (rows, cols) in tables.items():
    con.executemany(f"INSERT INTO {t} VALUES ({','.join('?' * len(cols))})", rows)
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(CSV_DIR, f"{t}.csv"), index=False, encoding="utf-8-sig")
    print(t, len(rows))
con.commit()
con.close()
