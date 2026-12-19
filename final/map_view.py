"""View 1 · WHERE (David) — Annual Global Music Market Review
Question: How big is each listener market, and how well does music from the selected artist country perform there?

Map metric (this view only), two groups:
  Market size               : Total Active Listener (Market Size)      - independent of artist country
  Artist-country performance: Artist-Country Reach Rate, Total Qualified Listener (Fan),
                              Artist-Country Qualified Listener Rate
It changes ONLY the map colours, the legend and the Top 5 cards.
A click on the map or on a Top 5 card selects the listener country (shared store 'selected-cc').
Map, tooltip and Top 5 all read the same table: data_logic.market_table().
"""
import math

import plotly.graph_objects as go
from dash import ALL, Input, Output, State, ctx, dcc, html, no_update

import data_logic as dl
import theme as t

N = dl.QUALIFIED_MIN_STREAMS
LABELS = {
    "total_listeners": "Total Active Listener (Market Size)",
    "reach_rate": "Artist-Country Reach Rate",
    "qualified": "Total Qualified Listener (Fan)",
    "qualified_rate": "Artist-Country Qualified Listener Rate",
}
SIZE_METRICS = ["total_listeners"]
ARTIST_METRICS = ["reach_rate", "qualified", "qualified_rate"]
RATES = {"reach_rate", "qualified_rate"}
LEGEND = {"total_listeners": "Active listeners<br>(count)", "reach_rate": "Reach Rate (%)",
          "qualified": "Qualified listeners<br>(fans, count)", "qualified_rate": "Qualified Listener<br>Rate (%)"}
TOP5_TITLE = {"total_listeners": "Top 5 Markets by Total Active Listeners (Market Size)",
              "reach_rate": "Top 5 Markets by Artist-Country Reach Rate",
              "qualified": "Top 5 Markets by Total Qualified Listeners (Fans)",
              "qualified_rate": "Top 5 Markets by Artist-Country Qualified Listener Rate"}
DEFINITIONS = {
    "total_listeners": "Unique listeners who streamed any music in this market during the selected year, "
                       "regardless of Artist Country. This represents the overall size of the listening market. "
                       "Changing Artist Country does not change it.",
    "reach_rate": "Percentage of active listeners in this market who streamed at least one track from the "
                  "selected Artist Country during the selected year. "
                  "Artist-Country Listeners / Total Active Listeners × 100.",
    "qualified": f"Unique listeners who streamed at least {N} streams from the selected Artist Country in this "
                 f"market during the selected year. The threshold is applied within each year; streams from "
                 f"different years are not added together.",
    "qualified_rate": f"Percentage of listeners who streamed at least one track from the selected Artist Country "
                      f"and reached the threshold of at least {N} streams. "
                      f"Total Qualified Listeners / Artist-Country Listeners × 100. N/A when no one listened.",
}
DEFAULT_METRIC = "total_listeners"
NA_COLOR = "#E8DFCB"     # valid row, but the rate is undefined (0 artist-country listeners)


def compact(v):
    """150 -> '150', 12500 -> '12.5K', 150000 -> '150K'."""
    v = int(v)
    if v < 1000:
        return f"{v:,}"
    k = v / 1000
    return f"{k:.1f}".rstrip("0").rstrip(".") + "K" if k < 100 else f"{k:,.0f}K"


def fmt(metric, v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v:.1f}%" if metric in RATES else compact(v)


def _opts(keys, align):
    return [{"label": html.Span([LABELS[k], t.info(DEFINITIONS[k], align(k))]), "value": k} for k in keys]


def map_section():
    return html.Div(className="card", children=[
        html.Div(className="card-head", children=[
            html.Div([html.Div(id="map-title", className="chart-title"),
                      html.Div(id="map-sub", className="chart-sub")]),
            html.Div(className="metric-groups", children=[
                html.Div(className="metric-group", children=[
                    html.Div("Market size", className="group-label"),
                    dcc.RadioItems(id="metric-size", value=DEFAULT_METRIC, inline=True, className="metric-toggle",
                                   options=_opts(SIZE_METRICS, lambda k: "center"))]),
                html.Div(className="metric-group artist", children=[
                    html.Div("Artist-country performance", className="group-label"),
                    dcc.RadioItems(id="metric-artist", value=None, inline=True, className="metric-toggle",
                                   options=_opts(ARTIST_METRICS,
                                                 lambda k: "right" if k == "qualified_rate" else "center"))]),
            ]),
            dcc.Store(id="map-metric", data=DEFAULT_METRIC),
        ]),
        html.Div(id="top5-title", className="section-label"),
        html.Div(id="top5", className="top5"),
        html.Div(className="map-wrap", children=dcc.Graph(
            id="map", className="map-graph", responsive=True,
            config={"displayModeBar": False, "scrollZoom": False})),
        html.Div(id="map-foot", className="map-foot"),
    ])


def foot(metric, has_na):
    items = [html.Span(className="swatch", style={"background": t.HOME_GREY}), "Home market (not ranked)"]
    if has_na:
        items += [html.Span(className="swatch", style={"background": NA_COLOR, "marginLeft": "14px"}),
                  "N/A: no listeners of this artist country"]
    items += [html.Span(className="swatch", style={"background": t.LAND, "border": "1px solid #ccc",
                                                   "marginLeft": "14px"}), "No listener data"]
    return items


def hover_text(df, artist):
    """Full funnel for every country, counts beside every rate so the denominator is visible."""
    out = []
    for r in df.itertuples():
        qr = fmt("qualified_rate", r.qualified_rate)
        out.append(
            f"<b>{r.country_name}</b>"
            + (" (home market, not ranked)" if r.status != "ok" else "")
            + f"<br>Total Active Listener (Market Size): {r.total_listeners:,}"
            f"<br>Artist-Country Listeners ({artist}): {r.artist_listeners:,}"
            f"<br>Artist-Country Reach Rate: {r.reach_rate:.1f}% ({r.artist_listeners:,} / {r.total_listeners:,})"
            f"<br>Total Qualified Listener (Fan, {N}+ streams): {r.qualified:,}"
            f"<br>Artist-Country Qualified Listener Rate: {qr}"
            + (f" ({r.qualified:,} / {r.artist_listeners:,})" if qr != "N/A" else ""))
    return out


def make_map(artist_cc, year, metric, selected):
    df = dl.market_table(artist_cc, int(year))
    df = df.assign(hover=hover_text(df, dl.name(artist_cc)))
    ranked = df[df.status == "ok"]
    ok = ranked[ranked[metric].notna()]
    na = ranked[ranked[metric].isna()]
    home = df[df.status != "ok"]
    rate = metric in RATES
    fig = go.Figure(go.Choropleth(
        locations=ok.country_code, z=ok[metric], colorscale=t.MAP_SCALE,
        zmin=0, zmax=100 if rate else max(1, ok[metric].max() if len(ok) else 1),
        marker_line_color="white", marker_line_width=0.6,
        text=ok.hover, hovertemplate="%{text}<extra></extra>",
        # legend sits over the empty South Pacific so the map can use the full width
        colorbar=dict(title=dict(text=LEGEND[metric], font=dict(size=13)), thickness=12, len=0.45,
                      ticksuffix="%" if rate else "", tickformat="" if rate else "~s",
                      x=0.02, xanchor="left", y=0.08, yanchor="bottom", outlinewidth=0, tickfont=dict(size=12)),
    ))
    for part, color in ((na, NA_COLOR), (home, t.HOME_GREY)):
        if len(part):
            fig.add_trace(go.Choropleth(
                locations=part.country_code, z=[0] * len(part), showscale=False,
                colorscale=[[0, color], [1, color]], marker_line_color="white",
                text=part.hover, hovertemplate="%{text}<extra></extra>"))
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
                      hoverlabel=dict(font_size=13, align="left"))
    return fig, len(na) > 0


def make_top5(artist_cc, year, metric, selected):
    df = dl.market_table(artist_cc, int(year))
    # same table and rules as the map: ranked countries only, undefined (N/A) values never ranked,
    # ties broken by country name so the order is always the same
    top = (df[(df.status == "ok") & df[metric].notna()]
           .sort_values([metric, "country_name"], ascending=[False, True]).head(5))
    return [html.Button(
        id={"type": "top5-card", "index": r.country_code}, n_clicks=0, title=f"Select {r.country_name}",
        className="top5-card selected" if r.country_code == selected else "top5-card",
        children=[html.Div(f"#{i}", className="rank"),
                  html.Div(r.country_name, className="country"),
                  html.Div(fmt(metric, r[metric]), className="value")])
        for i, (_, r) in enumerate(top.iterrows(), start=1)]


def register_map_callbacks(app):
    @app.callback(Output("map-metric", "data"), Output("metric-size", "value"), Output("metric-artist", "value"),
                  Input("metric-size", "value"), Input("metric-artist", "value"), Input("reset-all", "n_clicks"),
                  prevent_initial_call=True)
    def pick_metric(size, artist, _reset):
        """Two radio groups act as one selector: picking in one group clears the other."""
        trigger = ctx.triggered_id
        if trigger == "reset-all":
            return DEFAULT_METRIC, DEFAULT_METRIC, None
        if trigger == "metric-size" and size:
            return size, no_update, None
        if trigger == "metric-artist" and artist:
            return artist, None, no_update
        return no_update, no_update, no_update

    @app.callback(Output("map", "figure"), Output("top5", "children"), Output("map-title", "children"),
                  Output("top5-title", "children"), Output("map-sub", "children"), Output("map-foot", "children"),
                  Input("artist-cc", "value"), Input("year", "value"), Input("map-metric", "data"),
                  Input("selected-cc", "data"))
    def update_map(artist_cc, year, metric, selected):
        title = ["Global distribution of music from ", t.hl(dl.name(artist_cc)), " in ", t.hl(dl.year_phrase(year))]
        # the definition comes first, before the metric buttons and their formulas
        yp = dl.year_phrase(year)
        sub = [html.B("Qualified listener (fan)", className="term"),
               f": streamed music from {dl.name(artist_cc)} at least {N} times in {yp}, counted within that year "
               "only. Select a market to explore its genres and streaming trend."]
        fig, has_na = make_map(artist_cc, year, metric, selected)
        return (fig, make_top5(artist_cc, year, metric, selected), title, TOP5_TITLE[metric], sub,
                foot(metric, has_na))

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
