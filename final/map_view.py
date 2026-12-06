"""
View 1 · WHERE (David) — Team 7 dashboard
Question: In which overseas country does music from a chosen artist country have the most fans?

Fan (assumption): a listener with >= 8 streams of songs by artists from the chosen country.
Fan %  = fans in listener country C / all listeners in C
Run:   python final/map_view.py   then open http://127.0.0.1:8050
"""
import os
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import ALL, Dash, dcc, html, Input, Output, State, ctx

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "spotify_dashboard.db")
FAN_MIN_STREAMS = 8      # streams needed to count as a fan
MIN_LISTENERS = 30       # countries with fewer listeners are not coloured

con = sqlite3.connect(DB)
countries = pd.read_sql("SELECT country_code, country_name FROM Country ORDER BY country_name", con)
# The company only works with music from these artist countries (it cannot cover every market).
# All other artists stay in the data: they are part of each listener country's total listening.
COVERED = ["KOR", "JPN", "TWN", "VNM", "USA", "GBR"]
artist_countries = pd.read_sql(
    """SELECT DISTINCT c.country_code, c.country_name
       FROM Artist a JOIN Country c ON a.country_code = c.country_code
       ORDER BY c.country_name""", con)
listeners = pd.read_sql(
    """SELECT l.country_code, c.country_name, COUNT(*) AS listeners
       FROM Listener l JOIN Country c ON l.country_code = c.country_code
       GROUP BY l.country_code""", con)
# streams per listener per artist country (one JOIN across 4 tables)
per_listener = pd.read_sql(
    """SELECT l.listener_id, l.country_code AS listener_cc, a.country_code AS artist_cc,
              COUNT(*) AS streams
       FROM Streaming s
       JOIN Listener l ON s.listener_id = l.listener_id
       JOIN Song so    ON s.song_id     = so.song_id
       JOIN Artist a   ON so.artist_id  = a.artist_id
       GROUP BY l.listener_id, a.country_code""", con)
con.close()
name_of = dict(zip(countries.country_code, countries.country_name))


def fan_table(artist_cc):
    """Fans of music from artist_cc, per listener country."""
    sel = per_listener[per_listener.artist_cc == artist_cc]
    fans = (sel[sel.streams >= FAN_MIN_STREAMS]
            .groupby("listener_cc").size().rename("fans").reset_index()
            .rename(columns={"listener_cc": "country_code"}))
    df = listeners.merge(fans, on="country_code", how="left").fillna({"fans": 0})
    df["fans"] = df.fans.astype(int)
    df["fan_pct"] = (df.fans / df.listeners * 100).round(1)
    df["status"] = "ok"
    df.loc[df.country_code == artist_cc, "status"] = "home"
    df.loc[(df.listeners < MIN_LISTENERS) & (df.status == "ok"), "status"] = "too few listeners"
    return df


METRICS = {"fan_pct": "% fans of total listeners", "fans": "Total fans", "listeners": "Total listeners"}


def map_controls():
    """Top control bar. artist-cc is shared with Views 2 and 3."""
    return html.Div(style={"display": "flex", "gap": "32px", "alignItems": "flex-end", "marginBottom": "12px"}, children=[
        html.Div([html.Label("Artist country", style={"fontWeight": "bold"}),
                  dcc.Dropdown(id="artist-cc", value="KOR", clearable=False, style={"width": "240px"},
                               options=[{"label": n, "value": c} for c, n in artist_countries.values if c in COVERED])]),
        html.Div([html.Label("Colour the map by", style={"fontWeight": "bold"}),
                  dcc.RadioItems(id="metric", value="fan_pct", inline=True, inputStyle={"marginRight": "4px"},
                                 labelStyle={"marginRight": "16px"},
                                 options=[{"label": v, "value": k} for k, v in METRICS.items()])]),
        html.Div(id="selected-label", style={"marginLeft": "auto", "fontWeight": "bold"}),
    ])


def top5_row():
    return html.Div(id="top5", style={"display": "flex", "gap": "10px", "margin": "4px 0 8px"})


def map_layout():
    """Top 5 row + map. Default selected country = top % fans for the default artist country."""
    default = fan_table("KOR").query("status == 'ok'").sort_values("fan_pct").country_code.iloc[-1]
    return html.Div([
        dcc.Graph(id="map", style={"height": "620px"}, config={"displayModeBar": False}),
        dcc.Store(id="selected-cc", data=default),   # the clicked listener country; Views 2 and 3 read this
    ])


def fmt(metric, v):
    return f"{v:.1f}%" if metric == "fan_pct" else f"{int(v):,}"


def register_map_callbacks(app):
    @app.callback(Output("map", "figure"), Output("top5", "children"),
                  Input("artist-cc", "value"), Input("metric", "value"), Input("selected-cc", "data"))
    def update_map(artist_cc, metric, selected):
        df = fan_table(artist_cc)
        ok = df[df.status == "ok"]
        label = METRICS[metric]
        fig = px.choropleth(ok, locations="country_code", color=metric, color_continuous_scale="Greens",
                            hover_name="country_name",
                            hover_data={"country_code": False, "fan_pct": ":.1f", "fans": True, "listeners": True},
                            labels={"fan_pct": "% fans", "fans": "Fans", "listeners": "Listeners"})
        grey = df[df.status != "ok"]
        fig.add_trace(go.Choropleth(locations=grey.country_code, z=[0] * len(grey), showscale=False,
                                    colorscale=[[0, "#c8c8c8"], [1, "#c8c8c8"]],
                                    text=grey.country_name + " (" + grey.status + ")", hoverinfo="text"))
        if selected:
            fig.add_trace(go.Choropleth(locations=[selected], z=[0], showscale=False, hoverinfo="skip",
                                        colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                        marker_line_color="#d62728", marker_line_width=3))
        fig.update_geos(showframe=False, showcoastlines=False, projection_type="equirectangular",
                        showcountries=True, countrycolor="#ffffff", landcolor="#eeeeee",
                        lataxis_range=[-58, 85])
        fig.update_layout(margin=dict(l=0, r=0, t=40, b=0), coloraxis_colorbar_title=label.replace(" of ", "<br>of "),
                          coloraxis_colorbar=dict(len=0.6, thickness=12),
                          title=dict(text=f"{label} · {name_of[artist_cc]} music<br><sup>click a country to see its genres and timeline</sup>",
                                     font_size=15))

        top = ok.sort_values(metric, ascending=False).head(5)
        cards = [html.Button(id={"type": "top5-card", "index": r.country_code}, n_clicks=0,
                             title=f"Show {r.country_name}",
                             style={"flex": "1", "background": "#E8F5E9" if r.country_code != selected else "#C8E6C9",
                                    "border": "none", "borderRadius": "6px", "padding": "6px 12px",
                                    "textAlign": "left", "cursor": "pointer", "fontFamily": "Arial"},
                             children=[
                    html.Div(f"#{i} {r.country_name}", style={"fontSize": "13px", "color": "#145A32"}),
                    html.Div(fmt(metric, r[metric]), style={"fontSize": "20px", "fontWeight": "bold", "color": "#145A32"}),
                 ]) for i, (_, r) in enumerate(top.iterrows(), start=1)]
        return fig, [html.Div(f"Top 5 · {label}", style={"alignSelf": "center", "fontWeight": "bold", "width": "130px", "fontSize": "14px"})] + cards

    @app.callback(Output("selected-cc", "data"),
                  Input("map", "clickData"), Input({"type": "top5-card", "index": ALL}, "n_clicks"),
                  State("selected-cc", "data"), prevent_initial_call=True)
    def select_country(map_click, card_clicks, current):
        """A click on the map or on a Top 5 card selects the listener country (for Views 2 and 3)."""
        trigger = ctx.triggered_id
        if trigger == "map" and map_click:
            return map_click["points"][0]["location"]
        if isinstance(trigger, dict) and ctx.triggered[0]["value"]:   # ignore cards being redrawn (n_clicks = 0)
            return trigger["index"]
        return current

    @app.callback(Output("selected-label", "children"),
                  Input("selected-cc", "data"), Input("artist-cc", "value"))
    def show_selected(cc, artist_cc):
        if not cc:
            return "Selected: none (click a country)"
        row = fan_table(artist_cc).set_index("country_code").loc[cc]
        return f"Selected: {row.country_name} · {row.fan_pct}% fans ({row.fans:,}/{row.listeners:,} listeners)"


def create_app():
    """Standalone map view: python map_view.py"""
    app = Dash(__name__)
    app.title = "Where are the fans?"
    app.layout = html.Div(style={"fontFamily": "Arial", "maxWidth": "1200px", "margin": "auto", "padding": "16px"}, children=[
        html.H2("Where are the overseas fans?", style={"marginBottom": "4px", "color": "#145A32"}),
        html.Div(f"Fan = listener with ≥{FAN_MIN_STREAMS} streams of songs by artists from the selected country · real songs & artists, synthetic listeners & streams (Jan 2024 – Nov 2026)",
                 style={"color": "#666", "marginBottom": "12px"}),
        map_controls(), top5_row(), map_layout(),
    ])
    register_map_callbacks(app)
    return app


if __name__ == "__main__":
    create_app().run(debug=False)
