"""View 3 · WHEN — Team 7 dashboard.

Run from the repository root: python monthly_timeline.py
Integration: add timeline_layout() to the shared Dash layout, then call
register_timeline_callbacks(app). Uses the map's artist-cc and selected-cc IDs.
"""
import calendar
import sqlite3
from contextlib import closing
from pathlib import Path
from functools import lru_cache

import pandas as pd
import plotly.graph_objects as go

DB = Path(__file__).resolve().parent / "data" / "spotify_dashboard.db"
BLUE = "#168BCC"
PEAK = "#D9534F"


@lru_cache(maxsize=1)
def load_data():
    """Load distinct listening days, not individual streams, for each listener."""
    with closing(sqlite3.connect(DB)) as con:
        events = pd.read_sql_query("""
            SELECT DISTINCT date(s.stream_start) AS day,
                   s.listener_id, l.country_code AS listener_cc,
                   a.country_code AS artist_cc
            FROM Streaming s
            JOIN Listener l ON s.listener_id = l.listener_id
            JOIN Song so ON s.song_id = so.song_id
            JOIN Artist a ON so.artist_id = a.artist_id
        """, con, parse_dates=["day"])
        countries = pd.read_sql_query("""
            SELECT country_code, country_name FROM Country ORDER BY country_name
        """, con)
    events = events.dropna(subset=["day"])
    events["year"] = events.day.dt.year
    events["month"] = events.day.dt.month
    events["day_number"] = events.day.dt.day
    return events, dict(zip(countries.country_code, countries.country_name))


def available_years():
    events, _ = load_data()
    return sorted(int(y) for y in events.year.unique())


def listener_counts(artist_cc, listener_cc, year, month=None):
    """Unique listeners in each month (or each day of the selected month).

    A listener with one or more matching streams counts once per period.
    This is not the map's >=10-stream annual fan definition.
    Missing periods are represented by zero.
    """
    events, _ = load_data()
    selected = events[(events.artist_cc == artist_cc) &
                      (events.listener_cc == listener_cc) &
                      (events.year == year)]
    if month is None:
        return (selected.groupby("month").listener_id.nunique()
                .reindex(range(1, 13), fill_value=0).astype(int))
    days = calendar.monthrange(year, month)[1]
    selected = selected[selected.month == month]
    return (selected.groupby("day_number").listener_id.nunique()
            .reindex(range(1, days + 1), fill_value=0).astype(int))


def make_figure(artist_cc, listener_cc, year, month=None):
    """Build the timeline and mark all tied maximum periods."""
    _, names = load_data()
    fig = go.Figure()
    fig.update_layout(template="plotly_white", font=dict(family="Arial"),
                      margin=dict(l=55, r=24, t=78, b=55), height=420,
                      showlegend=False, clickmode="event", hovermode="closest",
                      yaxis=dict(title="Unique listeners", rangemode="tozero",
                                 tickformat=",d", gridcolor="#EEEEEE"),
                      xaxis=dict(fixedrange=True))
    if not listener_cc or not artist_cc or year is None:
        fig.update_layout(title="When do listeners tune in?", xaxis_visible=False,
                          yaxis_visible=False)
        fig.add_annotation(text="Select a listener country on the map to see its timeline.",
                           x=.5, y=.5, xref="paper", yref="paper", showarrow=False)
        return fig
    year = int(year)
    counts = listener_counts(artist_cc, listener_cc, year, month)
    x = counts.index.tolist()
    y = counts.tolist()
    maximum = max(y, default=0)
    peaks = [i for i, count in zip(x, y) if maximum > 0 and count == maximum]
    yearly = month is None
    labels = [calendar.month_abbr[i] for i in x] if yearly else [str(i) for i in x]
    periods = [f"{calendar.month_name[i]} {year}" for i in x] if yearly else [f"{calendar.month_name[month]} {i}, {year}" for i in x]
    fig.add_trace(go.Scatter(
        x=x, y=y, customdata=x, text=periods, mode="lines+markers",
        line=dict(color=BLUE, width=3),
        marker=dict(size=[11 if i in peaks else (8 if yearly else 6) for i in x],
                    color=[PEAK if i in peaks else BLUE for i in x]),
        fill="tozeroy", fillcolor="rgba(22,139,204,0.08)",
        hovertemplate="%{text}<br>Unique listeners: %{y:,}" +
                      ("<br>Click to explore this month" if yearly else "") + "<extra></extra>"))
    title = f"{names.get(artist_cc, artist_cc)} music · {names.get(listener_cc, listener_cc)}"
    subtitle = f"Monthly listeners · {year}" if yearly else f"Daily listeners · {calendar.month_name[month]} {year}"
    fig.update_layout(title=dict(text=title + "<br><sup>" + subtitle + "</sup>", x=.03))
    fig.update_xaxes(title="Month" if yearly else "Day of month", tickmode="array",
                     tickvals=x if yearly else [i for i in x if i == 1 or i % 5 == 0 or i == x[-1]],
                     ticktext=labels if yearly else None,
                     range=[.5, x[-1]+.5])
    fig.update_yaxes(range=[0, max(1, maximum * 1.25)])
    if peaks:
        first = peaks[0]
        label = calendar.month_abbr[first] if yearly else f"Day {first}"
        extra = f" (+{len(peaks)-1} tied)" if len(peaks)>1 else ""
        fig.add_annotation(x=first, y=maximum,
                           text=f"Peak: {label} · {maximum:,}{extra}",
                           showarrow=True, arrowhead=2, ax=0, ay=-28,
                           font=dict(color=PEAK, size=12), bgcolor="white", borderpad=3)
    else:
        fig.add_annotation(x=.5, y=.5, xref="paper", yref="paper",
                           text="No matching streams in this period", showarrow=False)
    return fig


def next_month(trigger, click_data, current_month):
    """Only yearly points drill down; filter changes and Back reset the view."""
    if trigger != "timeline-graph":
        return None
    if current_month is not None:
        return current_month
    if click_data and click_data.get("points"):
        value = click_data["points"][0].get("customdata")
        if isinstance(value, int) and 1 <= value <= 12:
            return value
    return None


def timeline_layout():
    from dash import dcc, html
    years = available_years()
    return html.Div([
        html.H3("When do listeners tune in?", style={"marginBottom": "4px"}),
        html.Div("Unique listeners with at least one matching stream per period · synthetic streaming data",
                 style={"fontSize": "13px", "color": "#666"}),
        html.Div([
            html.Label("Year"),
            dcc.Dropdown(id="timeline-year", value=years[-1] if years else None,
                         options=[{"label": str(y), "value": y} for y in years],
                         clearable=False, style={"width": "115px"}),
            html.Button("Back to year", id="timeline-back", n_clicks=0, disabled=True,
                        style={"padding": "8px 12px", "cursor": "pointer"}),
        ], style={"display": "flex", "alignItems": "center", "gap": "10px", "marginTop": "12px"}),
        dcc.Store(id="timeline-month"),
        dcc.Graph(id="timeline-graph", config={"displayModeBar": False, "responsive": True}),
        html.Div(id="timeline-hint", style={"fontSize": "13px", "color": "#666", "textAlign": "center"}),
    ], style={"minWidth": "0", "fontFamily": "Arial", "padding": "12px"})


def register_timeline_callbacks(app):
    from dash import Input, Output, State, ctx, no_update

    @app.callback(Output("timeline-month", "data"),
                  Output("timeline-graph", "clickData"),
                  Input("timeline-graph", "clickData"),
                  Input("timeline-back", "n_clicks"),
                  Input("artist-cc", "value"), Input("selected-cc", "data"),
                  Input("timeline-year", "value"), State("timeline-month", "data"))
    def select_month(click_data, back, artist_cc, listener_cc, year, month):
        trigger = ctx.triggered_id
        # Clear old click data on reset so the same dot can be clicked again.
        return next_month(trigger, click_data, month), (no_update if trigger == "timeline-graph" else None)

    @app.callback(Output("timeline-graph", "figure"),
                  Output("timeline-back", "disabled"), Output("timeline-hint", "children"),
                  Input("artist-cc", "value"), Input("selected-cc", "data"),
                  Input("timeline-year", "value"), Input("timeline-month", "data"))
    def update_timeline(artist_cc, listener_cc, year, month):
        fig = make_figure(artist_cc, listener_cc, year, month)
        hint = "Click a monthly dot to explore daily listeners." if month is None else "Daily view · use Back to year to return."
        if not listener_cc:
            hint = "Select a country to begin."
        return fig, month is None, hint


def create_app():
    """Standalone version; shared dashboard can import only layout/callbacks."""
    from dash import Dash, dcc, html, Input, Output
    events, names = load_data()
    app = Dash(__name__)
    app.title = "When do listeners tune in?"
    app.layout = html.Div([
        html.Div([
            html.Div([html.Label("Artist country"), dcc.Dropdown(id="artist-cc", value="KOR", clearable=False,
                options=[{"label": names[c], "value": c} for c in sorted(events.artist_cc.unique(), key=names.get)])]),
            html.Div([html.Label("Listener country"), dcc.Dropdown(id="timeline-country-demo", value="IDN", clearable=False,
                options=[{"label": n, "value": c} for c, n in names.items()])]),
        ], style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"}),
        dcc.Store(id="selected-cc", data="IDN"), timeline_layout(),
    ], style={"maxWidth": "820px", "margin": "32px auto", "padding": "12px", "fontFamily": "Arial"})

    @app.callback(Output("selected-cc", "data"), Input("timeline-country-demo", "value"))
    def choose_country(cc):
        return cc

    register_timeline_callbacks(app)
    return app


if __name__ == "__main__":
    create_app().run(debug=False)
