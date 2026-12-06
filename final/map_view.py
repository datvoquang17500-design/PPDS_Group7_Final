"""
View 1 · WHERE (David) — Team 7 dashboard
Question: In which overseas country does music from a chosen artist country have the most fans?

Fan (assumption): a listener with >= 10 streams of songs by artists from the chosen country.
Fan %  = fans in listener country C / all listeners in C
Run:   python map_view.py   then open http://127.0.0.1:8050
"""
import os
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State, ctx

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "spotify_dashboard.db")
FAN_MIN_STREAMS = 10     # streams needed to count as a fan
MIN_LISTENERS = 30       # countries with fewer listeners are not coloured

con = sqlite3.connect(DB)
countries = pd.read_sql("SELECT country_code, country_name FROM Country ORDER BY country_name", con)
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


def map_controls():
    """Top control bar. artist-cc and selected-cc are shared with Views 2 and 3."""
    return html.Div(style={"display": "flex", "gap": "24px", "alignItems": "flex-end", "marginBottom": "12px"}, children=[
        html.Div([html.Label("1 · Artist country"),
                  dcc.Dropdown(id="artist-cc", value="KOR", clearable=False, style={"width": "220px"},
                               options=[{"label": n, "value": c} for c, n in artist_countries.values])]),
        html.Div([html.Label("2 · Colour by"),
                  dcc.RadioItems(id="metric", value="fan_pct", inline=True,
                                 options=[{"label": " Fan % ", "value": "fan_pct"},
                                          {"label": " Fan count", "value": "fans"}])]),
        html.Div([html.Label("3 · Or pick listener country"),
                  dcc.Dropdown(id="pick-cc", placeholder="select…", style={"width": "220px"},
                               options=[{"label": n, "value": c} for c, n in countries.values])]),
        html.Div(id="selected-label", style={"marginLeft": "auto", "fontWeight": "bold"}),
    ])


def map_layout():
    """Map + Top 5. Default selected country = top Fan % for the default artist country."""
    default = fan_table("KOR").query("status == 'ok'").sort_values("fan_pct").country_code.iloc[-1]
    return html.Div([
        html.Div(style={"display": "flex", "gap": "12px"}, children=[
            dcc.Graph(id="map", style={"flex": "3", "height": "480px"}),
            dcc.Graph(id="top5", style={"flex": "1.2", "height": "480px"}),
        ]),
        dcc.Store(id="selected-cc", data=default),   # the selected listener country; Views 2 and 3 read this
    ])


def register_map_callbacks(app):
    @app.callback(Output("map", "figure"), Output("top5", "figure"),
                  Input("artist-cc", "value"), Input("metric", "value"), Input("selected-cc", "data"))
    def update_map(artist_cc, metric, selected):
        df = fan_table(artist_cc)
        ok = df[df.status == "ok"]
        label = "Fan %" if metric == "fan_pct" else "Fans"
        fig = px.choropleth(ok, locations="country_code", color=metric, color_continuous_scale="Blues",
                            hover_name="country_name",
                            hover_data={"country_code": False, "fan_pct": ":.1f", "fans": True, "listeners": True},
                            labels={"fan_pct": "Fan %", "fans": "Fans", "listeners": "Listeners"})
        grey = df[df.status != "ok"]
        fig.add_trace(go.Choropleth(locations=grey.country_code, z=[0] * len(grey), showscale=False,
                                    colorscale=[[0, "#c8c8c8"], [1, "#c8c8c8"]],
                                    text=grey.country_name + " (" + grey.status + ")", hoverinfo="text"))
        if selected:
            fig.add_trace(go.Choropleth(locations=[selected], z=[0], showscale=False, hoverinfo="skip",
                                        colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                        marker_line_color="#d62728", marker_line_width=3))
        fig.update_geos(showframe=False, showcoastlines=False, projection_type="natural earth",
                        showcountries=True, countrycolor="#ffffff", landcolor="#eeeeee")
        fig.update_layout(margin=dict(l=0, r=0, t=30, b=0), coloraxis_colorbar_title=label,
                          title=f"{label} of {name_of[artist_cc]} music by listener country")

        top = ok.sort_values(metric, ascending=False).head(5).iloc[::-1]
        bar = px.bar(top, x=metric, y="country_name", orientation="h", text=metric,
                     color=metric, color_continuous_scale="Blues", labels={metric: label, "country_name": ""})
        bar.update_traces(texttemplate="%{text:.1f}%" if metric == "fan_pct" else "%{text}",
                          textposition="outside", cliponaxis=False)
        bar.update_layout(title="Top 5 countries", coloraxis_showscale=False,
                          margin=dict(l=0, r=30, t=30, b=0), xaxis_visible=False)
        return fig, bar


    @app.callback(Output("selected-cc", "data"),
                  Input("map", "clickData"), Input("top5", "clickData"), Input("pick-cc", "value"),
                  State("selected-cc", "data"))
    def select_country(map_click, bar_click, picked, current):
        """When a country is clicked (map, Top 5 or dropdown) store it for Views 2 and 3."""
        if ctx.triggered_id == "map" and map_click:
            return map_click["points"][0]["location"]
        if ctx.triggered_id == "top5" and bar_click:
            name = bar_click["points"][0]["y"]
            return countries.loc[countries.country_name == name, "country_code"].iloc[0]
        if ctx.triggered_id == "pick-cc":
            return picked
        return current


    @app.callback(Output("selected-label", "children"),
                  Input("selected-cc", "data"), Input("artist-cc", "value"))
    def show_selected(cc, artist_cc):
        if not cc:
            return "Selected: none (click a country)"
        row = fan_table(artist_cc).set_index("country_code").loc[cc]
        return f"Selected: {row.country_name} · {row.fan_pct}% fans ({row.fans}/{row.listeners})"


def create_app():
    """Standalone map view: python map_view.py"""
    app = Dash(__name__)
    app.title = "Where are the fans?"
    app.layout = html.Div(style={"fontFamily": "Arial", "maxWidth": "1200px", "margin": "auto", "padding": "16px"}, children=[
        html.H2("Where are the overseas fans?", style={"marginBottom": "4px"}),
        html.Div(f"Fan = listener with ≥{FAN_MIN_STREAMS} streams of songs by artists from the selected country · real songs & artists, synthetic listeners & streams (2024)",
                 style={"color": "#666", "marginBottom": "12px"}),
        map_controls(), map_layout(),
    ])
    register_map_callbacks(app)
    return app


if __name__ == "__main__":
    create_app().run(debug=False)
