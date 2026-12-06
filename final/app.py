"""Team 7 dashboard — all three views in one app.

User:     Director A, Director of International Growth (music company)
Decision: which country to launch a new artist group in, with which genre, and when to promote.

Flow: 1 choose artist country X -> 2 map shows fans of X-music by listener country
      -> 3 click a country C -> genre bar (What) and timeline (When) show X-music in C.

Run:    python final/app.py      then open http://127.0.0.1:8050
Render: gunicorn --chdir final app:server
"""
from dash import Dash, html

from map_view import FAN_MIN_STREAMS, map_controls, map_layout, register_map_callbacks
from genre_bar import genre_layout, register_genre_callbacks
from monthly_timeline import timeline_layout, register_timeline_callbacks

app = Dash(__name__)
server = app.server          # used by gunicorn on Render
app.title = "Global Music Trend Distribution"

app.layout = html.Div(style={"fontFamily": "Arial", "maxWidth": "1280px", "margin": "auto", "padding": "16px"}, children=[
    html.H1("GLOBAL MUSIC TREND DISTRIBUTION", style={"marginBottom": "2px", "color": "#145A32", "letterSpacing": "1px"}),
    html.Div("Where should we launch our next artist group overseas, with which genre, and when?",
             style={"fontSize": "17px", "marginBottom": "4px"}),
    html.Div(f"Fan = listener with ≥{FAN_MIN_STREAMS} streams of songs by artists from the selected country · "
             "real songs & artists, synthetic listeners & streams (Jan 2024 – Nov 2026)",
             style={"color": "#666", "marginBottom": "12px"}),
    map_controls(),
    html.H3("Where are the overseas fans?", style={"margin": "8px 0 0"}),
    map_layout(),
    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px", "marginTop": "8px"}, children=[
        genre_layout(),
        timeline_layout(),
    ]),
])

register_map_callbacks(app)
register_genre_callbacks(app)
register_timeline_callbacks(app)

if __name__ == "__main__":
    app.run(debug=False)
