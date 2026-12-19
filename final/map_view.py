"""View 1 · WHERE (David) — Annual Global Music Market Review
Question: In which listener countries is music from the selected artist country most popular?

Map metric (this view only): Qualified Listener Proportion (%), Total Qualified Listeners, Total Active Listeners.
It changes ONLY the map colours, the legend and the Top 5 cards.
A click on the map or on a Top 5 card selects the listener country (shared store 'selected-cc').
All numbers come from data_logic.market_table().
"""
import plotly.graph_objects as go
from dash import ALL, Input, Output, State, ctx, dcc, html, no_update

import data_logic as dl
import theme as t

# order: total active listeners (default) -> qualified listeners -> their ratio
METRICS = {
    "total_listeners": "Total Active Listeners",
    "qualified": "Total Qualified Listeners",
    "penetration": "Qualified Listener Proportion (%)",
}
SHORT = {"penetration": "Proportion", "qualified": "Qualified listeners", "total_listeners": "Active listeners"}
TOP5_TITLE = {"penetration": "Top 5 Markets by Qualified Listener Proportion",
              "qualified": "Top 5 Markets by Qualified Listeners",
              "total_listeners": "Top 5 Markets by Total Active Listeners"}
DEFINITIONS = {
    "penetration": "Share of active listeners (who streamed the selected artist country's music at least once) "
                   "who became qualified listeners: Qualified Listeners / Total Active Listeners × 100%.",
    "qualified": f"A unique listener who streamed music from the selected artist country at least "
                 f"{dl.QUALIFIED_MIN_STREAMS} times within the selected reporting year.",
    "total_listeners": "Unique listeners in the market who streamed music from the selected artist country "
                       "at least once during the selected reporting year.",
}
DEFAULT_METRIC = "total_listeners"


def fmt(metric, v):
    return f"{v:.1f}%" if metric == "penetration" else f"{int(v):,}"


def map_section():
    return html.Div(className="card", children=[
        html.Div(className="card-head", children=[
            html.Div([html.Div(id="map-title", className="chart-title"),
                      html.Div(id="map-sub", className="chart-sub")]),
            dcc.RadioItems(id="map-metric", value=DEFAULT_METRIC, inline=True, className="metric-toggle",
                           options=[{"label": html.Span([v, t.info(DEFINITIONS[k], "right" if k == "penetration" else "center")]),
                                     "value": k} for k, v in METRICS.items()]),
        ]),
        html.Div(id="top5-title", className="section-label"),
        html.Div(id="top5", className="top5"),
        html.Div(className="map-wrap", children=dcc.Graph(
            id="map", className="map-graph", responsive=True,
            config={"displayModeBar": False, "scrollZoom": False})),
        html.Div(className="map-foot", children=[
            html.Span(className="swatch", style={"background": t.HOME_GREY}), "Home market (not ranked)",
            html.Span(className="swatch", style={"background": t.LAND, "border": "1px solid #ccc", "marginLeft": "14px"}),
            "No listener data",
        ]),
    ])


def make_map(artist_cc, year, metric, selected):
    df = dl.market_table(artist_cc, int(year))
    ok = df[df.status == "ok"]
    other = df[df.status != "ok"]
    fig = go.Figure(go.Choropleth(
        locations=ok.country_code, z=ok[metric], colorscale=t.MAP_SCALE, zmin=0,
        marker_line_color="white", marker_line_width=0.6,
        customdata=ok[["country_name", "penetration", "qualified", "total_listeners"]].values,
        hovertemplate="<b>%{customdata[0]}</b><br>Qualified listener proportion: %{customdata[1]:.1f}%"
                      "<br>Qualified listeners: %{customdata[2]:,}<br>Active listeners: %{customdata[3]:,}<extra></extra>",
        # legend sits over the empty South Pacific so the map can use the full width
        colorbar=dict(title=dict(text=SHORT[metric], font=dict(size=13)), thickness=12, len=0.45,
                      ticksuffix="%" if metric == "penetration" else "", x=0.02, xanchor="left",
                      y=0.08, yanchor="bottom", outlinewidth=0, tickfont=dict(size=12)),
    ))
    if len(other):
        fig.add_trace(go.Choropleth(
            locations=other.country_code, z=[0] * len(other), showscale=False,
            colorscale=[[0, t.HOME_GREY], [1, t.HOME_GREY]], marker_line_color="white",
            text=other.country_name + " (" + other.status + ", not ranked)", hovertemplate="%{text}<extra></extra>"))
    if selected:
        fig.add_trace(go.Choropleth(locations=[selected], z=[0], showscale=False, hoverinfo="skip",
                                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                    marker_line_color=t.SELECT_RED, marker_line_width=2.5))
    fig.update_geos(showframe=False, showcoastlines=False, projection_type="equirectangular",
                    showcountries=True, countrycolor="white", landcolor=t.LAND, showocean=False,
                    lataxis_range=[-56, 80], bgcolor="rgba(0,0,0,0)",
                    # side-by-side layout: trim the empty Pacific edges so the map is taller
                    lonaxis_range=[-135, 158] if selected else [-170, 180])
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=t.FONT, size=13), uirevision="map",
                      hoverlabel=dict(font_size=13))
    return fig


def make_top5(artist_cc, year, metric, selected):
    df = dl.market_table(artist_cc, int(year))
    top = df[df.status == "ok"].sort_values([metric, "country_name"], ascending=[False, True]).head(5)
    return [html.Button(
        id={"type": "top5-card", "index": r.country_code}, n_clicks=0, title=f"Select {r.country_name}",
        className="top5-card selected" if r.country_code == selected else "top5-card",
        children=[html.Div(f"#{i}", className="rank"),
                  html.Div(r.country_name, className="country"),
                  html.Div(fmt(metric, r[metric]), className="value")])
        for i, (_, r) in enumerate(top.iterrows(), start=1)]


def register_map_callbacks(app):
    @app.callback(Output("map", "figure"), Output("top5", "children"), Output("map-title", "children"),
                  Output("top5-title", "children"), Output("map-sub", "children"),
                  Input("artist-cc", "value"), Input("year", "value"), Input("map-metric", "value"),
                  Input("selected-cc", "data"))
    def update_map(artist_cc, year, metric, selected):
        title = ["Global distribution of music from ", t.hl(dl.name(artist_cc)), " in ", t.hl(dl.year_phrase(year))]
        # the definition comes first, before the metric buttons and their formulas
        src = f"music from {dl.name(artist_cc)}"
        sub = [html.B("Active listener", className="term"), f": streamed {src} at least once in {dl.year_phrase(year)}. ",
               html.B("Qualified listener", className="term"), f": streamed {src} at least "
               f"{dl.QUALIFIED_MIN_STREAMS} times in {dl.year_phrase(year)}. "
               "Select a market to explore its genres and streaming trend."]
        return (make_map(artist_cc, year, metric, selected), make_top5(artist_cc, year, metric, selected), title,
                TOP5_TITLE[metric], sub)

    @app.callback(Output("selected-cc", "data"), Output("map", "clickData"),
                  Input("map", "clickData"), Input({"type": "top5-card", "index": ALL}, "n_clicks"),
                  Input("artist-cc", "value"), Input("year", "value"), Input("reset-all", "n_clicks"),
                  State("selected-cc", "data"), prevent_initial_call=True)
    def select_country(map_click, _cards, artist_cc, year, _reset, current):
        """Map click and Top 5 click do exactly the same thing. Filters / Clear All clear the selection."""
        trigger = ctx.triggered_id
        if trigger in ("artist-cc", "year", "reset-all"):
            return None, None
        cc = None
        if trigger == "map" and map_click:
            cc = map_click["points"][0].get("location")
        elif isinstance(trigger, dict) and ctx.triggered[0]["value"]:   # ignore cards being redrawn (n_clicks 0)
            cc = trigger["index"]
        clear_click = None if trigger == "map" else no_update
        if cc and cc != current and dl.selectable(artist_cc, year, cc):
            return cc, clear_click
        # nothing new: do NOT re-send the same country, or genre/timeline would reset
        return no_update, clear_click
