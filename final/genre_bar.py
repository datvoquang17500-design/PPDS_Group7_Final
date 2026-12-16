"""View 2 · WHAT (Rika) — Annual Global Music Market Review
Question: Which genres of music from the selected artist country are most popular
among listeners in the selected country?

Genre Share (%) = streams of the genre / all streams in scope x 100
(scope = artist country x listener country x year). Share of STREAMS, not of people.
Click a bar to select a genre (filters the timeline + insight); click it again or
'Clear genre' to go back to all genres. All numbers come from data_logic.genre_table().
"""
import plotly.graph_objects as go
from dash import Input, Output, State, ctx, html, dcc

import data_logic as dl
import theme as t

HEIGHT = 205


def genre_section():
    return html.Div(className="card", children=[
        html.Div(id="genre-title", className="chart-title"),
        html.Div(className="sub-row", children=[
            html.Div(["Share of total streams by genre. Select a genre to explore its streaming trend.",
                      t.info("Genre Share = streams of the genre / total streams across all genres in the "
                             "selected market and reporting year. It is a share of streaming volume, not of "
                             "listeners.")], className="chart-sub"),
            html.Button("✕ Clear genre", id="genre-clear", n_clicks=0, className="link-btn",
                        style={"display": "none"}),
        ]),
        dcc.Graph(id="genre-chart", style={"height": f"{HEIGHT}px"}, config={"displayModeBar": False}),
    ])


def make_genre_figure(artist_cc, year, listener_cc, selected_genre):
    g, total = dl.genre_table(artist_cc, year, listener_cc)
    if total == 0:
        return t.empty_figure(f"No streams of {dl.name(artist_cc)} music in {dl.name(listener_cc)} "
                              f"in {dl.year_label(year)}.", HEIGHT)
    g = g.iloc[::-1]   # plotly draws bottom-up: reverse so the biggest genre is on top
    colors = [t.ACCENT if (selected_genre is None or gen == selected_genre) else t.LIGHT for gen in g.genre]
    if selected_genre is None:
        colors = [t.MID] * len(g)
    fig = go.Figure(go.Bar(
        x=g.share, y=g.label, orientation="h", marker_color=colors, customdata=g[["streams", "genre"]].values,
        text=[f"{s:.1f}%" for s in g.share], textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Share of streams: %{x:.1f}%<br>Streams: %{customdata[0]:,}<extra></extra>"))
    t.base_layout(fig, HEIGHT)
    fig.update_layout(margin=dict(l=8, r=40, t=6, b=28), bargap=0.35, showlegend=False,
                      xaxis=dict(range=[0, min(100, g.share.max() * 1.18 + 2)], ticksuffix="%",
                                 gridcolor=t.GRID, zeroline=False, fixedrange=True),
                      yaxis=dict(fixedrange=True, ticksuffix="  "),
                      annotations=[dict(text=f"{total:,} streams in total", x=1, y=0, xref="paper", yref="paper",
                                        xanchor="right", yanchor="bottom", showarrow=False,
                                        font=dict(size=12, color=t.MUTED))])
    return fig


def register_genre_callbacks(app):
    @app.callback(Output("selected-genre", "data"), Output("genre-chart", "clickData"),
                  Input("genre-chart", "clickData"), Input("genre-clear", "n_clicks"),
                  Input("selected-cc", "data"), Input("artist-cc", "value"), Input("year", "value"),
                  Input("reset-all", "n_clicks"), State("selected-genre", "data"), prevent_initial_call=True)
    def select_genre(click, _clear, _cc, _artist, _year, _reset, current):
        """Click a bar = select it; click the same bar again = deselect. Any other change clears it."""
        if ctx.triggered_id == "genre-chart":
            if not click:
                return current, None
            genre = click["points"][0]["customdata"][1]
            return (None if genre == current else genre), None
        return None, None

    @app.callback(Output("genre-chart", "figure"), Output("genre-title", "children"),
                  Output("genre-clear", "style"), Output("genre-clear", "children"),
                  Input("artist-cc", "value"), Input("year", "value"),
                  Input("selected-cc", "data"), Input("selected-genre", "data"))
    def update_genre(artist_cc, year, listener_cc, genre):
        if not listener_cc:
            return t.empty_figure("Select a country on the map.", HEIGHT), "", {"display": "none"}, ""
        title = ["Genre distribution of music from ", t.hl(dl.name(artist_cc)), " in ",
                 t.hl(dl.name(listener_cc)), " in ", t.hl(dl.year_phrase(year))]
        clear_style = {"display": "inline-block"} if genre else {"display": "none"}
        clear_text = f"✕ Clear genre ({dl.genre_label(genre)})" if genre else ""
        return make_genre_figure(artist_cc, year, listener_cc, genre), title, clear_style, clear_text
