"""Annual Global Music Market Review — Team 7 dashboard (Dash + Plotly).

User:     management of an international music company (annual market review)
Question: WHERE is our artist country's music popular -> WHAT genres -> WHEN -> what it means.

Shared state (one place, used by every view):
  artist-cc (dropdown), year (dropdown), selected-cc (store), selected-genre (store)
Map only: map-metric (store, set by the two metric radio groups). Timeline only: timeline-month (store, None = monthly view).
Reset All returns everything to the opening state.

Run:    python final/app.py      then open http://127.0.0.1:8050
Render: gunicorn --chdir final app:server
"""
from dash import Dash, Input, Output, dcc, html

import data_logic as dl
import theme as t
from genre_bar import genre_section, register_genre_callbacks
from map_view import map_section, register_map_callbacks
from monthly_timeline import register_timeline_callbacks, timeline_section

app = Dash(__name__)
server = app.server          # used by gunicorn on Render
app.title = "Annual Global Music Market Review"

HIDDEN = {"display": "none"}


def header():
    return html.Div(className="header", children=[
        html.Div([
            html.H1("Annual Global Music Market Review"),
            html.Div("Understanding global music demand to support annual artist-country promotion decisions.",
                     className="subtitle"),
        ]),
        html.Div(className="filters", children=[
            html.Div([html.Label("Artist Country"),
                      dcc.Dropdown(id="artist-cc", value=dl.DEFAULT_ARTIST, clearable=False, searchable=False,
                                   options=[{"label": dl.name(c), "value": c}
                                            for c in sorted(dl.COVERED, key=dl.name)],
                                   style={"width": "190px"})]),
            html.Div([html.Label("Year"),
                      dcc.Dropdown(id="year", value=dl.DEFAULT_YEAR, clearable=False, searchable=False,
                                   options=[{"label": dl.year_label(y), "value": y} for y in dl.YEARS],
                                   style={"width": "130px"})]),
            html.Button("Reset All", id="reset-all", n_clicks=0, className="reset-btn"),
        ]),
    ])


app.layout = html.Div(className="page", children=[
    header(),
    html.Div(id="year-note", className="year-note"),
    dcc.Store(id="selected-cc", data=None),
    dcc.Store(id="selected-genre", data=None),
    dcc.Store(id="timeline-month", data=None),
    html.Div(id="main-grid", className="grid single", children=[
        html.Div(map_section(), className="col"),
        html.Div(id="details", className="col details", style=HIDDEN, children=[genre_section(), timeline_section()]),
    ]),
    html.Div(id="insight", className="card insight", style=HIDDEN),
    html.Div("Songs and artists are real (Kaggle Spotify data). Listeners and streams are simulated, "
             f"from January 2024 to {dl.DATA_END.day} {dl.DATA_END:%B %Y}.", className="source"),
])

register_map_callbacks(app)
register_genre_callbacks(app)
register_timeline_callbacks(app)


@app.callback(Output("artist-cc", "value"), Output("year", "value"),
              Input("reset-all", "n_clicks"), prevent_initial_call=True)
def reset_all(_):
    """Clear All: filters and map metric back to defaults (the stores clear themselves on this click)."""
    return dl.DEFAULT_ARTIST, dl.DEFAULT_YEAR   # the map metric is reset in map_view.pick_metric


@app.callback(Output("main-grid", "className"), Output("details", "style"), Output("insight", "style"),
              Input("selected-cc", "data"))
def show_details(listener_cc):
    """Opening state = map only. A selected country reveals Genre, Timeline and Insight."""
    if not listener_cc:
        return "grid single", HIDDEN, HIDDEN
    return "grid split", {}, {}


@app.callback(Output("year-note", "children"), Input("year", "value"))
def year_note(year):
    return (f"⚠ {dl.ytd_note(year)}, so these figures are year to date and not a full-year result."
            if dl.is_ytd(year) else "")


def insight_children(artist_cc, year, listener_cc, genre):
    f = dl.insight_facts(artist_cc, year, listener_cc, genre)
    head = html.Div("Key Insight", className="insight-label")
    if f is None or f["total_streams"] == 0:
        return [head, html.P(["No streams of ", t.hl(dl.name(artist_cc)), " music were recorded in ",
                              t.hl(dl.name(listener_cc)), " in ", t.hl(dl.year_phrase(year)),
                              ", so there is no insight for this selection."])]
    if genre and f["genre_streams"] == 0:
        return [head, html.P(["No ", t.hl(f["genre"]), " streams of ", t.hl(f["artist"]), " music in ",
                              t.hl(f["listener"]), " in ", t.hl(dl.year_phrase(year)), "."])]
    day = f["peak_day"][0]
    day_text = f"{day.day} {day:%B %Y}"
    end = dl.period_end(year)
    year_text = f"{year} (year to date, until {end.day} {end:%B})" if dl.is_ytd(year) else str(year)
    qr = f["qualified_rate"]
    month_name, month_streams = f["peak_month"]
    day_streams = f["peak_day"][1]
    month_text = f"{month_name} ({month_streams:,} streams)"
    day_text = f"{day_text} ({day_streams:,} streams)"
    # descriptive only: who streamed, how much (genre), and when it peaked
    text = ["In ", t.hl(year_text), ", ", t.hl(f"{f['artist_listeners']:,}"), " of ",
            t.hl(f"{f['total_listeners']:,}"), " active listeners in ", t.hl(f["listener"]), " (",
            t.hl(f"{f['reach_rate']:.1f}%"), ") streamed music from ", t.hl(f["artist"]), ", and ",
            t.hl(f"{f['qualified']:,}"), " of them (", t.hl("N/A" if qr is None else f"{qr:.1f}%"),
            (") was a qualified listener" if f["qualified"] == 1 else ") were qualified listeners"),
            f" with at least {dl.QUALIFIED_MIN_STREAMS} streams. "]
    if genre:
        text += ["There were ", t.hl(f"{f['total_streams']:,}"), " total streams, and ", t.hl(f["genre"]),
                 " accounted for ", t.hl(f"{f['genre_streams']:,}"), " of them (", t.hl(f"{f['genre_share']:.1f}%"), "). ",
                 "Monthly ", t.hl(f["genre"]), " streaming peaked in ", t.hl(month_text),
                 ", while its highest daily activity occurred on ", t.hl(day_text), "."]
    else:
        text += ["There were ", t.hl(f"{f['total_streams']:,}"), " total streams. ",
                 "Monthly streaming peaked in ", t.hl(month_text),
                 ", while the highest daily activity occurred on ", t.hl(day_text), "."]
    kpis = [("Market size", f"{f['total_listeners']:,}"),
            ("Artist-country listeners", f"{f['artist_listeners']:,}"),
            ("Total qualified listeners", f"{f['qualified']:,}")]
    return [html.Div([head, html.P(text, className="insight-text")], className="insight-main"),
            html.Div([html.Div([html.Div(k, className="kpi-label"), html.Div(v, className="kpi-value")],
                               className="kpi") for k, v in kpis], className="kpis")]


@app.callback(Output("insight", "children"),
              Input("artist-cc", "value"), Input("year", "value"),
              Input("selected-cc", "data"), Input("selected-genre", "data"))
def update_insight(artist_cc, year, listener_cc, genre):
    if not listener_cc:
        return []
    return insight_children(artist_cc, year, listener_cc, genre)


if __name__ == "__main__":
    app.run(debug=False)
