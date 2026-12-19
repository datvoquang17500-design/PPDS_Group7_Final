"""View 3 · WHEN (Kenzion) — Annual Global Music Market Review
Question: When does music from the selected artist country receive the highest
streaming activity in the selected listener market?

Bars = Total Streams per period (left axis). Line = Unique Listeners per period (right axis).
Two levels only: Monthly (Jan-Dec of the global year) -> click a month -> Daily.
'Back to Monthly Chart' returns to the same year. The peak period (most streams) is marked.
Respects artist country, year, listener country and the selected genre.
All numbers come from data_logic.timeline_series().
"""
import calendar

import plotly.graph_objects as go
from dash import Input, Output, State, ctx, dcc, html

import data_logic as dl
import theme as t

HEIGHT = 268


def timeline_section():
    return html.Div(className="card", children=[
        html.Div(id="timeline-title", className="chart-title"),
        html.Div(className="sub-row", children=[
            html.Div([html.Span(id="timeline-sub"),
                      t.info("Total Streams: number of streams in each period. Unique Listeners: distinct "
                             "listeners in each period, counted separately for every month or day, not added "
                             "up across the year. Peak = the period with the most streams.")],
                     className="chart-sub"),
            html.Button("◀ Back to Monthly Chart", id="timeline-back", n_clicks=0, className="link-btn",
                        style={"display": "none"}),
        ]),
        dcc.Graph(id="timeline-graph", style={"height": f"{HEIGHT}px"}, config={"displayModeBar": False}),
    ])


def make_timeline_figure(artist_cc, year, listener_cc, genre, month):
    s = dl.timeline_series(artist_cc, year, listener_cc, genre, month)
    if s.empty:
        return t.empty_figure("No data for this period.", HEIGHT)
    if s.streams.sum() == 0:
        what = f"{dl.genre_label(genre)} songs" if genre else "music"
        return t.empty_figure(f"No streams of {dl.name(artist_cc)} {what} in {dl.name(listener_cc)} "
                              "in this period.", HEIGHT)
    x = list(s.label)      # category axis: hover shows the month / day name
    pk = dl.peak(s)
    pk_i = int(s.streams.idxmax())
    colors = [t.PEAK if i == pk_i else t.MID for i in range(len(s))]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=s.streams, name="Total Streams (streams)", marker_color=colors,
                         hovertemplate="Streams: %{y:,}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=s.listeners, name="Unique Listeners (people)", yaxis="y2",
                             mode="lines+markers", line=dict(color=t.ACCENT_DARK, width=2),
                             marker=dict(size=5),
                             hovertemplate="Unique listeners: %{y:,}<extra></extra>"))
    n = int(pk.streams)
    when = f"in {pk.period:%B}" if month is None else f"on {pk.period.day} {pk.period:%B}"
    fig.add_annotation(x=x[pk_i], y=n, text=f"Peak streaming {when}: {n:,} stream{'' if n == 1 else 's'}.",
                       showarrow=True, arrowhead=2, arrowcolor=t.PEAK, ax=0, ay=-22,
                       # near an edge the label opens inwards, so it is never cut off
                       xanchor="left" if pk_i < len(x) * 0.25 else "right" if pk_i > len(x) * 0.75 else "center",
                       font=dict(color="#9A5B00", size=12), bgcolor="white", borderpad=3)
    if month is None:
        tickvals = x
    else:   # every 5th day
        tickvals = [lab for i, lab in enumerate(x) if i == 0 or (i + 1) % 5 == 0]
    t.base_layout(fig, HEIGHT)
    top = max(int(s.streams.max()), 1)
    fig.update_layout(
        margin=dict(l=50, r=50, t=26, b=40), bargap=0.25, hovermode="x unified",
        clickmode="event" if month is None else "none",
        legend=dict(orientation="h", y=-0.17, x=0.5, xanchor="center", yanchor="top", font_size=12),
        xaxis=dict(type="category", categoryorder="array", categoryarray=x, range=[-0.5, len(x) - 0.5],
                   tickmode="array", tickvals=tickvals, ticktext=tickvals,
                   fixedrange=True, tickangle=0),
        yaxis=dict(title=dict(text="Streams", font_size=12), rangemode="tozero", range=[0, top * 1.28],
                   tickformat=",d", gridcolor=t.GRID, fixedrange=True),
        yaxis2=dict(title=dict(text="Unique listeners", font_size=12), overlaying="y", side="right",
                    rangemode="tozero", range=[0, max(int(s.listeners.max()), 1) * 1.28],
                    tickformat=",d", showgrid=False, fixedrange=True),
    )
    return fig


def register_timeline_callbacks(app):
    @app.callback(Output("timeline-month", "data"), Output("timeline-graph", "clickData"),
                  Input("timeline-graph", "clickData"), Input("timeline-back", "n_clicks"),
                  Input("selected-cc", "data"), Input("artist-cc", "value"), Input("year", "value"),
                  Input("reset-all", "n_clicks"), State("timeline-month", "data"), prevent_initial_call=True)
    def change_level(click, _back, _cc, _artist, _year, _reset, month):
        """Monthly -> click a month -> Daily. Back, a new country, artist country, year or Clear All -> Monthly.
        Selecting a genre keeps the current level."""
        if ctx.triggered_id == "timeline-graph":
            if click and month is None:
                return int(click["points"][0]["pointIndex"]) + 1, None    # bar 0..11 -> month 1..12
            return month, None
        return None, None

    @app.callback(Output("timeline-graph", "figure"), Output("timeline-title", "children"),
                  Output("timeline-sub", "children"), Output("timeline-back", "style"),
                  Input("artist-cc", "value"), Input("year", "value"), Input("selected-cc", "data"),
                  Input("selected-genre", "data"), Input("timeline-month", "data"))
    def update_timeline(artist_cc, year, listener_cc, genre, month):
        if not listener_cc:
            return t.empty_figure("Select a country on the map.", HEIGHT), "", "", {"display": "none"}
        level = "Monthly" if month is None else "Daily"
        music = [t.hl(dl.genre_label(genre)), " music"] if genre else ["music"]
        when = dl.year_phrase(year) if month is None else f"{calendar.month_name[month]} {year}"
        title = [f"{level} streaming trend of "] + music + [" from ", t.hl(dl.name(artist_cc)), " in ",
                 t.hl(dl.name(listener_cc)), " in ", t.hl(when)]
        sub = ("Select a month to explore daily streaming activity." if month is None
               else "Daily streaming activity for the selected month.")
        if dl.is_ytd(year) and month is None:
            sub += f" Data until {dl.period_end(year).day} {dl.period_end(year):%B}."
        back = {"display": "inline-block"} if month is not None else {"display": "none"}
        return make_timeline_figure(artist_cc, year, listener_cc, genre, month), title, sub, back
