"""Shared data logic for the Annual Global Music Market Review dashboard.

Every view (map, Top 5, genre bar, timeline, insight) gets its numbers from the
functions in this file, so one (artist country, year, listener country, genre)
selection always gives the same numbers everywhere. Metric definitions are in README.md.

The database is read ONCE at start-up into one table of streaming events.
"""
import calendar
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path

import pandas as pd

DB = Path(__file__).resolve().parent.parent / "data" / "spotify_dashboard.db"

QUALIFIED_MIN_STREAMS = 8      # a Qualified Listener streams >= 8 songs of the artist country in the year
COVERED = ["KOR", "JPN", "TWN", "VNM", "USA", "GBR"]   # artist countries the company manages
DEFAULT_ARTIST = "KOR"
DEFAULT_YEAR = 2025
YEARS = [2024, 2025, 2026]

GENRE_LABELS = {"edm": "EDM", "latin": "Latin", "pop": "Pop", "r&b": "R&B", "rap": "Rap", "rock": "Rock"}


# ---------------------------------------------------------------- load once
def _load():
    with closing(sqlite3.connect(DB)) as con:
        ev = pd.read_sql_query(
            """SELECT s.stream_start, s.listener_id,
                      l.country_code AS listener_cc, a.country_code AS artist_cc, so.genre
               FROM Streaming s
               JOIN Listener l ON s.listener_id = l.listener_id
               JOIN Song so    ON s.song_id     = so.song_id
               JOIN Artist a   ON so.artist_id  = a.artist_id""", con)
        names = dict(con.execute("SELECT country_code, country_name FROM Country").fetchall())
    ev["date"] = pd.to_datetime(ev.stream_start.str[:10])
    ev["year"] = ev.date.dt.year
    ev["month"] = ev.date.dt.month
    ev = ev.drop(columns="stream_start")
    return ev, names


EVENTS, NAMES = _load()
DATA_END = EVENTS.date.max()                       # last day with data (2026-11-28)
GENRES = sorted(EVENTS.genre.unique())

# Annual building blocks (all calculated inside one reporting year)
# streams per listener x artist country x year -> used for Qualified Listeners
_PER_LISTENER = (EVENTS.groupby(["year", "listener_cc", "listener_id", "artist_cc"], observed=True)
                 .size().rename("streams").reset_index())
# Market Size: unique listeners with >= 1 stream of ANY music in that year (independent of artist country)
_ACTIVE = (EVENTS.groupby(["year", "listener_cc"]).listener_id.nunique()
           .rename("total_listeners").reset_index())
# events split by (artist country, listener country) so chart queries stay fast
_BY_PAIR = {k: g for k, g in EVENTS.groupby(["artist_cc", "listener_cc"])}


def name(cc):
    return NAMES.get(cc, cc)


def genre_label(g):
    return GENRE_LABELS.get(g, str(g).title())


# ---------------------------------------------------------------- reporting period
def is_ytd(year):
    return pd.Timestamp(int(year), 12, 31) > DATA_END


def year_label(year):
    """'2025' or '2026 YTD' (data stops before 31 Dec)."""
    return f"{year} YTD" if is_ytd(year) else str(year)


def year_phrase(year):
    """'2025' or '2026 (year to date)' for use inside a sentence."""
    return f"{year} (year to date)" if is_ytd(year) else str(year)


def period_end(year):
    """Last day of data inside the reporting year."""
    return min(pd.Timestamp(int(year), 12, 31), DATA_END)


def ytd_note(year):
    return f"Data for {year} runs only until {period_end(year).day} {period_end(year):%B %Y}" if is_ytd(year) else ""


# ---------------------------------------------------------------- WHERE (map, Top 5, insight)
@lru_cache(maxsize=64)
def market_table(artist_cc, year):
    """One row per listener country for one artist country and one year (all counts inside that year only).

    total_listeners  : Total Active Listener (Market Size) = unique listeners with >= 1 stream of ANY music
                       in the listener country. Does not depend on artist_cc.
    artist_listeners : Artist-Country Listeners = unique listeners with >= 1 stream of artist_cc music
    reach_rate       : Artist-Country Reach Rate = artist_listeners / total_listeners * 100
    qualified        : Total Qualified Listener (Fan) = unique listeners with >= 8 streams of artist_cc music
    qualified_rate   : Artist-Country Qualified Listener Rate = qualified / artist_listeners * 100
                       (NaN = N/A when artist_listeners is 0; never shown as 0 %)
    status           : 'ok' | 'home market' (the artist's own country is not ranked)
    """
    year = int(year)
    act = _ACTIVE[_ACTIVE.year == year][["listener_cc", "total_listeners"]]
    pl = _PER_LISTENER[(_PER_LISTENER.year == year) & (_PER_LISTENER.artist_cc == artist_cc)]
    reach = pl.groupby("listener_cc").size().rename("artist_listeners").reset_index()
    q = (pl[pl.streams >= QUALIFIED_MIN_STREAMS].groupby("listener_cc").size()
         .rename("qualified").reset_index())
    df = (act.merge(reach, on="listener_cc", how="left").merge(q, on="listener_cc", how="left")
          .fillna({"artist_listeners": 0, "qualified": 0}))
    df["artist_listeners"] = df.artist_listeners.astype(int)
    df["qualified"] = df.qualified.astype(int)
    df["reach_rate"] = (df.artist_listeners / df.total_listeners * 100).round(1)       # total_listeners >= 1
    df["qualified_rate"] = (df.qualified / df.artist_listeners.where(df.artist_listeners > 0) * 100).round(1)
    df = df.rename(columns={"listener_cc": "country_code"})
    df["country_name"] = df.country_code.map(name)
    df["status"] = "ok"
    df.loc[df.country_code == artist_cc, "status"] = "home market"
    return df.sort_values("country_name").reset_index(drop=True)


def market_row(artist_cc, year, listener_cc):
    df = market_table(artist_cc, int(year))
    row = df[df.country_code == listener_cc]
    return None if row.empty else row.iloc[0]


def selectable(artist_cc, year, listener_cc):
    """Only ranked (status 'ok') countries can be selected."""
    row = market_row(artist_cc, year, listener_cc)
    return row is not None and row.status == "ok"


# ---------------------------------------------------------------- shared scope
def scope(artist_cc, year, listener_cc, genre=None):
    """Streams of artist_cc music by listeners in listener_cc during the year (optionally one genre)."""
    ev = _BY_PAIR.get((artist_cc, listener_cc))
    if ev is None:
        return EVENTS.iloc[0:0]
    ev = ev[ev.year == int(year)]
    if genre:
        ev = ev[ev.genre == genre]
    return ev


# ---------------------------------------------------------------- WHAT (genre bar)
def genre_table(artist_cc, year, listener_cc):
    """Genre Share (%) = genre streams / all streams in scope * 100 (share of STREAMS, not people)."""
    ev = scope(artist_cc, year, listener_cc)
    total = len(ev)
    g = ev.groupby("genre").size().rename("streams").reset_index()
    g["share"] = (g.streams / total * 100) if total else 0.0
    g["label"] = g.genre.map(genre_label)
    return g.sort_values(["share", "genre"], ascending=[False, True]).reset_index(drop=True), total


# ---------------------------------------------------------------- WHEN (timeline)
def timeline_series(artist_cc, year, listener_cc, genre=None, month=None):
    """Streams and unique listeners per month (month=None) or per day of one month.

    Periods after the last day of data (2026 YTD) are left out; periods inside the
    data range with no streams are shown as 0.
    """
    year = int(year)
    ev = scope(artist_cc, year, listener_cc, genre)
    end = period_end(year)
    if month is None:
        periods = [p for p in pd.date_range(f"{year}-01-01", periods=12, freq="MS") if p <= end]
        key = ev.month
        labels = [calendar.month_abbr[p.month] for p in periods]
        index = [p.month for p in periods]
    else:
        days = calendar.monthrange(year, month)[1]
        periods = [p for p in pd.date_range(f"{year}-{month:02d}-01", periods=days, freq="D") if p <= end]
        ev = ev[ev.month == month]
        key = ev.date
        labels = [f"{p.day} {calendar.month_abbr[month]}" for p in periods]
        index = periods
    streams = ev.groupby(key).size().reindex(index, fill_value=0).astype(int)
    listeners = ev.groupby(key).listener_id.nunique().reindex(index, fill_value=0).astype(int)
    return pd.DataFrame({"period": periods, "label": labels,
                         "streams": streams.values, "listeners": listeners.values})


def peak(series_df):
    """Period with the highest total streams (earliest one if tied). None if no streams."""
    if series_df.empty or series_df.streams.max() == 0:
        return None
    return series_df.loc[series_df.streams.idxmax()]


def peak_day(artist_cc, year, listener_cc, genre=None):
    """Date with the highest number of streams in the whole reporting year (same scope as the charts)."""
    ev = scope(artist_cc, year, listener_cc, genre)
    if ev.empty:
        return None, 0
    daily = ev.groupby("date").size().sort_index()
    return daily.idxmax(), int(daily.max())


# ---------------------------------------------------------------- INSIGHT
def insight_facts(artist_cc, year, listener_cc, genre=None):
    """All numbers the insight sentence needs, from the same functions as the charts."""
    row = market_row(artist_cc, year, listener_cc)
    if row is None:
        return None
    total_streams = len(scope(artist_cc, year, listener_cc))
    facts = {
        "year": year_label(year), "listener": name(listener_cc), "artist": name(artist_cc),
        "qualified": int(row.qualified), "total_listeners": int(row.total_listeners),
        "artist_listeners": int(row.artist_listeners), "reach_rate": float(row.reach_rate),
        "qualified_rate": None if row.qualified_rate != row.qualified_rate else float(row.qualified_rate),
        "total_streams": total_streams,
    }
    monthly = timeline_series(artist_cc, year, listener_cc, genre)
    pm = peak(monthly)
    facts["peak_month"] = None if pm is None else (calendar.month_name[pm.period.month], int(pm.streams))
    day, n = peak_day(artist_cc, year, listener_cc, genre)
    facts["peak_day"] = None if day is None else (day, n)
    if genre:
        gt, total = genre_table(artist_cc, year, listener_cc)
        r = gt[gt.genre == genre]
        facts["genre"] = genre_label(genre)
        facts["genre_streams"] = int(r.streams.iloc[0]) if len(r) else 0
        facts["genre_share"] = float(r.share.iloc[0]) if len(r) else 0.0
    return facts
