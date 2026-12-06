"""Team 7 dashboard — all three views in one app.

User:     Director A, Director of International Growth (music company)
Decision: which country to launch a new artist group in, with which genre, and when to promote.

Flow: 1 choose artist country X -> 2 map shows fans of X-music by listener country
      -> 3 click a country C -> genre bar (What) and timeline (When) show X-music in C.

Run:    python final/app.py      then open http://127.0.0.1:8050
Render: gunicorn --chdir final app:server
"""
from dash import Dash, html

from map_view import FAN_MIN_STREAMS, map_controls, map_layout, register_map_callbacks, top5_row
from genre_bar import genre_layout, register_genre_callbacks
from monthly_timeline import timeline_layout, register_timeline_callbacks

app = Dash(__name__)
server = app.server          # used by gunicorn on Render
app.title = "Global Music Trend Distribution"

app.layout = html.Div(style={"fontFamily": "Arial", "maxWidth": "1600px", "margin": "auto", "padding": "8px 16px"}, children=[
    html.H2("GLOBAL MUSIC TREND DISTRIBUTION", style={"margin": "0", "color": "#145A32", "letterSpacing": "1px"}),
    html.Div("Where should we launch our next artist group overseas, with which genre, and when?",
             style={"margin": "2px 0 0"}),
    html.Div(f"Fan = listener with ≥{FAN_MIN_STREAMS} streams of songs by artists from the selected country · "
             "our label covers music from South Korea, Japan, Taiwan, Vietnam, the US and the UK · "
             "real songs & artists, synthetic listeners & streams (Jan 2024 – Nov 2026)",
             style={"color": "#666", "fontSize": "12px", "margin": "2px 0 8px"}),
    map_controls(),
    top5_row(),
    html.Div(style={"display": "grid", "gridTemplateColumns": "minmax(0, 1.25fr) minmax(0, 1fr)", "gap": "16px"}, children=[
        map_layout(),
        html.Div([genre_layout(), timeline_layout()], style={"display": "flex", "flexDirection": "column", "gap": "6px"}),
    ]),
])

register_map_callbacks(app)
register_genre_callbacks(app)
register_timeline_callbacks(app)

if __name__ == "__main__":
    app.run(debug=False)
