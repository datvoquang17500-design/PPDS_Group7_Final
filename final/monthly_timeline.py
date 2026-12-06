"""View 3 · WHEN (Kenzion) — Team 7 dashboard
Question: When do listeners in the selected country tune in to music from the artist country?

Two lines:
  - Listeners: unique listeners with at least one matching stream in the period
  - Fans: cumulative fans at the end of the period (listener whose total streams of the
          artist country's music since Jan 2024 have reached FAN_MIN_STREAMS)
Drill down by clicking a point: Yearly -> Monthly -> Daily -> Hourly. "Back" goes up one level.

Run alone:   python final/monthly_timeline.py
Integration: timeline_layout() + register_timeline_callbacks(app). Uses the map's artist-cc and selected-cc.
"""
import calendar
import sqlite3
from contextlib import closing
from functools import lru_cache
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

DB = Path(__file__).resolve().parent.parent / "data" / "spotify_dashboard.db"
FAN_MIN_STREAMS = 8
GREEN = "#2E9E5B"
RED = "#D62728"
DARK_GREEN = "#145A32"
DEFAULT = {"level": "month", "year": 2025}
LEVELS = ["year", "month", "day", "hour"]


@lru_cache(maxsize=1)
def load_data():
    with closing(sqlite3.connect(DB)) as con:
        events = pd.read_sql_query("""
            SELECT s.stream_start AS ts, s.listener_id,
                   l.country_code AS listener_cc, a.country_code AS artist_cc
            FROM Streaming s
            JOIN Listener l ON s.listener_id = l.listener_id
            JOIN Song so ON s.song_id = so.song_id
            JOIN Artist a ON so.artist_id = a.artist_id
        """, con)
        countries = pd.read_sql_query("SELECT country_code, country_name FROM Country", con)
    events["ts"] = pd.to_datetime(events.ts)
    events = events.sort_values("ts")
    # the moment each listener became a fan of each artist country (their Nth stream)
    events["n"] = events.groupby(["listener_id", "artist_cc"]).cumcount() + 1
    fan_since = events[events.n == FAN_MIN_STREAMS][["listener_id", "listener_cc", "artist_cc", "ts"]]
    return events, fan_since, dict(zip(countries.country_code, countries.country_name))


def periods(state):
    """Start times of each period at the current level, plus the label for each."""
    level = state["level"]
    if level == "year":
        starts = [pd.Timestamp(y, 1, 1) for y in (2024, 2025, 2026)]
        return starts, "YS", [str(s.year) for s in starts]
    if level == "month":
        starts = list(pd.date_range(f"{state['year']}-01-01", periods=12, freq="MS"))
        return starts, "MS", [calendar.month_abbr[s.month] for s in starts]
    if level == "day":
        days = calendar.monthrange(state["year"], state["month"])[1]
        starts = list(pd.date_range(f"{state['year']}-{state['month']:02d}-01", periods=days, freq="D"))
        return starts, "D", [str(s.day) for s in starts]
    starts = list(pd.date_range(f"{state['year']}-{state['month']:02d}-{state['day']:02d}", periods=24, freq="h"))
    return starts, "h", [f"{s.hour:02d}h" for s in starts]


def series(artist_cc, listener_cc, state):
    events, fan_since, _ = load_data()
    starts, freq, labels = periods(state)
    ends = starts[1:] + [starts[-1] + pd.tseries.frequencies.to_offset(freq)]
    ev = events[(events.artist_cc == artist_cc) & (events.listener_cc == listener_cc)]
    ev = ev[(ev.ts >= starts[0]) & (ev.ts < ends[-1])]
    idx = pd.cut(ev.ts, bins=starts + [ends[-1]], right=False, labels=False)
    listeners = ev.groupby(idx).listener_id.nunique().reindex(range(len(starts)), fill_value=0).astype(int).tolist()
    fs = fan_since[(fan_since.artist_cc == artist_cc) & (fan_since.listener_cc == listener_cc)].ts
    fans = [int((fs < e).sum()) for e in ends]
    return starts, labels, listeners, fans


def title_for(state, names, artist_cc, listener_cc):
    path = {"year": "Yearly · 2024–2026",
            "month": f"Monthly · {state.get('year')}",
            "day": f"Daily · {calendar.month_name[state.get('month') or 1]} {state.get('year')}",
            "hour": f"Hourly · {state.get('day')} {calendar.month_name[state.get('month') or 1]} {state.get('year')}"}
    hint = "" if state["level"] == "hour" else " · click a point to zoom in"
    return (f"<b>{names.get(artist_cc, artist_cc)}'s Listeners & Fans in {names.get(listener_cc, listener_cc)}</b>"
            f"<br><sup>{path[state['level']]}{hint}</sup>")


def make_figure(artist_cc, listener_cc, state):
    _, _, names = load_data()
    fig = go.Figure()
    fig.update_layout(template="plotly_white", font=dict(family="Arial"), height=320,
                      margin=dict(l=55, r=55, t=55, b=55), hovermode="x",
                      legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center", yanchor="top", font_size=11))
    if not listener_cc or not artist_cc:
        fig.update_layout(title="When do listeners tune in?", xaxis_visible=False, yaxis_visible=False)
        fig.add_annotation(text="Click a country on the map to see its timeline.",
                           x=.5, y=.5, xref="paper", yref="paper", showarrow=False)
        return fig
    starts, labels, listeners, fans = series(artist_cc, listener_cc, state)
    x = list(range(len(starts)))
    clickable = state["level"] != "hour"
    fig.add_trace(go.Scatter(x=x, y=listeners, name="Listeners", mode="lines+markers",
                             line=dict(color=GREEN, width=3), fill="tozeroy",
                             fillcolor="rgba(46,158,91,0.10)", customdata=x,
                             hovertemplate="Listeners: %{y:,}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=fans, name=f"Fans (cumulative, ≥{FAN_MIN_STREAMS} streams)",
                             mode="lines", yaxis="y2", line=dict(color=DARK_GREEN, width=2, dash="dash"),
                             hovertemplate="Fans: %{y:,}<extra></extra>"))
    peak = max(listeners, default=0)
    if peak > 0:   # mark every tied peak in red
        peaks = [i for i, v in enumerate(listeners) if v == peak]
        fig.add_trace(go.Scatter(x=peaks, y=[peak] * len(peaks), mode="markers", showlegend=False,
                                 marker=dict(color=RED, size=12), hoverinfo="skip"))
        i = peaks[0]
        fig.add_annotation(x=i, y=peak, text=f"Peak: {labels[i]} · {peak:,}", showarrow=True,
                           arrowhead=2, arrowcolor=RED, ax=0, ay=-28, font=dict(color=RED, size=12),
                           bgcolor="white", borderpad=3)
    fig.update_layout(
        title=dict(text=title_for(state, names, artist_cc, listener_cc), x=.03),
        xaxis=dict(tickmode="array", tickvals=x, ticktext=labels, fixedrange=True,
                   tickangle=0, nticks=16),
        yaxis=dict(title="Listeners", rangemode="tozero", tickformat=",d", gridcolor="#EEEEEE"),
        yaxis2=dict(title="Fans", overlaying="y", side="right", rangemode="tozero",
                    tickformat=",d", showgrid=False),
        clickmode="event" if clickable else "none")
    if state["level"] == "day":   # thin out the day ticks
        fig.update_xaxes(tickvals=[i for i in x if i == 0 or (i + 1) % 5 == 0],
                         ticktext=[labels[i] for i in x if i == 0 or (i + 1) % 5 == 0])
    if state["level"] == "hour":  # one tick every 3 hours
        fig.update_xaxes(tickvals=x[::3], ticktext=labels[::3])
    if peak < 10:                 # whole numbers only on small counts
        fig.update_layout(yaxis_dtick=1)
    return fig


def drill(state, point):
    """Go one level down from the clicked point."""
    starts, _, _ = periods(state)
    s = starts[point]
    if state["level"] == "year":
        return {"level": "month", "year": s.year}
    if state["level"] == "month":
        return {"level": "day", "year": s.year, "month": s.month}
    if state["level"] == "day":
        return {"level": "hour", "year": s.year, "month": s.month, "day": s.day}
    return state


def go_back(state):
    level = state["level"]
    if level == "hour":
        return {"level": "day", "year": state["year"], "month": state["month"]}
    if level == "day":
        return {"level": "month", "year": state["year"]}
    return {"level": "year"}


def timeline_layout():
    from dash import dcc, html
    return html.Div([
        html.Div(style={"display": "flex", "alignItems": "center", "gap": "6px", "flexWrap": "nowrap"}, children=[
                  html.Button("◀ Back", id="timeline-back", n_clicks=0,
                              style={"padding": "2px 10px", "cursor": "pointer"}),
                  html.Span("Year", style={"marginLeft": "10px", "fontSize": "13px"}),
                  dcc.Dropdown(id="timeline-year", value=DEFAULT["year"], clearable=False, searchable=False,
                               options=[{"label": "All years", "value": "all"}] +
                                       [{"label": str(y), "value": y} for y in (2024, 2025, 2026)],
                               style={"width": "110px", "fontSize": "13px"})]),
        dcc.Store(id="timeline-state", data=DEFAULT),
        dcc.Graph(id="timeline-graph", style={"height": "320px"}, config={"displayModeBar": False}),
    ], style={"minWidth": "0", "fontFamily": "Arial"})


def register_timeline_callbacks(app):
    from dash import Input, Output, State, ctx

    @app.callback(Output("timeline-state", "data"), Output("timeline-graph", "clickData"),
                  Input("timeline-graph", "clickData"), Input("timeline-back", "n_clicks"),
                  Input("timeline-year", "value"),
                  State("timeline-state", "data"), prevent_initial_call=True)
    def change_level(click, back, year, state):
        if ctx.triggered_id == "timeline-year":   # year filter: one year by month, or all years
            return ({"level": "year"} if year == "all" else {"level": "month", "year": int(year)}), None
        if ctx.triggered_id == "timeline-back":
            return go_back(state), None
        if click and click.get("points"):
            return drill(state, int(click["points"][0]["x"])), None
        return state, None

    @app.callback(Output("timeline-graph", "figure"), Output("timeline-back", "disabled"),
                  Input("artist-cc", "value"), Input("selected-cc", "data"), Input("timeline-state", "data"))
    def update_timeline(artist_cc, listener_cc, state):
        return make_figure(artist_cc, listener_cc, state), state["level"] == "year"


def create_app():
    """Standalone version with its own country pickers."""
    from dash import Dash, Input, Output, dcc, html
    _, _, names = load_data()
    app = Dash(__name__)
    app.title = "When do listeners tune in?"
    opts = [{"label": n, "value": c} for c, n in sorted(names.items(), key=lambda kv: kv[1])]
    app.layout = html.Div([
        html.Div([
            html.Div([html.Label("Artist country"), dcc.Dropdown(id="artist-cc", value="KOR", clearable=False,
                                                                   options=[o for o in opts if o["value"] in ("KOR", "JPN", "TWN", "VNM", "USA", "GBR")])]),
            html.Div([html.Label("Listener country"), dcc.Dropdown(id="demo-cc", value="VNM", clearable=False, options=opts)]),
        ], style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"}),
        dcc.Store(id="selected-cc", data="VNM"), timeline_layout(),
    ], style={"maxWidth": "820px", "margin": "32px auto", "padding": "12px", "fontFamily": "Arial"})

    @app.callback(Output("selected-cc", "data"), Input("demo-cc", "value"))
    def choose(cc):
        return cc

    register_timeline_callbacks(app)
    return app


if __name__ == "__main__":
    create_app().run(debug=False)
