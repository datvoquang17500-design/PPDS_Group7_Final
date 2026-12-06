"""View 2 · WHAT (Rika) — Team 7 dashboard
Question: Which genre do listeners in the selected country stream most?

Standalone:  python final/genre_bar.py   (country dropdown, all music)
Integration: genre_layout() + register_genre_callbacks(app).
             Reads the map's artist-cc (artist country X) and selected-cc (listener country C),
             and shows the genres of X-music streamed in C.
"""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, ctx, dcc, html

DB = Path(__file__).resolve().parent.parent / "data" / "spotify_dashboard.db"

# Streams per listener country x artist country x genre (one query, filtered in pandas)
with closing(sqlite3.connect(DB)) as connection:
    df = pd.read_sql_query(
        """
        SELECT l.country_code AS listener_cc, lc.country_name AS country,
               a.country_code AS artist_cc, Song.genre, COUNT(*) AS counts
        FROM Streaming
        JOIN Listener l USING (listener_id)
        JOIN Country lc ON l.country_code = lc.country_code
        JOIN Song USING (song_id)
        JOIN Artist a ON Song.artist_id = a.artist_id
        GROUP BY l.country_code, a.country_code, Song.genre
        """,
        connection,
    )
name_of = dict(zip(df.listener_cc, df.country))
with closing(sqlite3.connect(DB)) as connection:
    name_of.update(dict(connection.execute("SELECT country_code, country_name FROM Country").fetchall()))


def global_share(data):
    """Streaming proportion (%) of each genre in the given data, used as the benchmark line."""
    return data.groupby("genre")["counts"].sum().div(data["counts"].sum()).mul(100).to_dict()


def make_figure(filtered_df, benchmark, title_place, selected_genre=None, benchmark_label="Global"):
    """Horizontal bar chart of genre proportions (Rika's design)."""
    total_count = int(filtered_df["counts"].sum())
    summary = filtered_df.groupby("genre", as_index=False)["counts"].sum()
    summary["percentage"] = (summary["counts"] / total_count) * 100
    # Sort in ascending order so the genre with the highest proportion appears at the top.
    summary = summary.sort_values("percentage", ascending=True)

    fig = px.bar(
        summary,
        x="percentage",
        y="genre",
        color="percentage",
        orientation="h",
        custom_data=["counts"],
        title=title_place if title_place.startswith("<b>") else f"Genre Distribution in {title_place} (Total: {total_count:,} streams)",
        labels={"percentage": "Streaming Proportion (%)", "genre": "Genre"},
        color_continuous_scale=["#C8E6C9", "#2E9E5B"],
    )
    max_x = max(summary["percentage"].max() if len(summary) else 0, 50)
    fig.update_traces(
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b><br>Streaming proportion: %{x:.2f}%"
            "<br>Streams: %{customdata[0]:,}<extra></extra>"
        ),
    )
    fig.update_coloraxes(showscale=False)
    fig.update_layout(
        xaxis=dict(range=[0, max_x + 18], tickformat=".0f", ticksuffix="%"),
        yaxis_title="",
        plot_bgcolor="white",
        margin=dict(l=80, r=60, t=80, b=40),
        height=420,
    )
    fig.update_xaxes(showgrid=True, gridcolor="#EEEEEE")

    # Draw the benchmark line when the user clicks a genre.
    if selected_genre and selected_genre in benchmark:
        pct = benchmark[selected_genre]
        fig.add_vline(
            x=pct,
            line_dash="dash",
            line_color="#D9534F",
            line_width=2,
            annotation_text=f"{benchmark_label} {selected_genre}: {pct:.1f}%",
            annotation_position="top right",
            annotation_y=1.05,
            annotation_font_color="#D9534F",
        )
    return fig


# ---------------- Integrated dashboard ----------------
def genre_layout():
    return html.Div([
        html.H3("What genre do they listen to?", style={"marginBottom": "4px"}),
        html.Div("Click a genre to compare with all listener countries (dashed line)",
                 style={"fontSize": "13px", "color": "#666"}),
        dcc.Graph(id="genre-bar-chart", config={"displayModeBar": False}),
    ], style={"minWidth": "0", "fontFamily": "Arial", "padding": "12px"})


def register_genre_callbacks(app):
    @app.callback(
        Output("genre-bar-chart", "figure"),
        Input("artist-cc", "value"),
        Input("selected-cc", "data"),
        Input("genre-bar-chart", "clickData"),
    )
    def update_genre_chart(artist_cc, listener_cc, click_data):
        selected_genre = None
        if ctx.triggered_id == "genre-bar-chart" and click_data:
            selected_genre = click_data["points"][0]["y"]
        x_music = df[df["artist_cc"] == artist_cc]
        benchmark = global_share(x_music)          # X-music in ALL listener countries
        if listener_cc:
            filtered = x_music[x_music["listener_cc"] == listener_cc]
            where = name_of.get(listener_cc, listener_cc)
        else:
            filtered = x_music
            where = "all countries"
        place = (f"<b>{name_of.get(artist_cc, artist_cc)}'s Song Distribution in {where}</b>"
                 f"<br><sup>Total: {int(filtered['counts'].sum()):,} streams · hover a bar for details</sup>")
        return make_figure(filtered, benchmark, place, selected_genre, "All countries")


# ---------------- Standalone version (Rika's original) ----------------
def create_app():
    app = Dash(__name__)
    country_options = ["Global"] + sorted(df["country"].unique().tolist())
    app.layout = html.Div(
        style={"maxWidth": "820px", "margin": "40px auto", "fontFamily": "sans-serif"},
        children=[
            html.H3("What genre do listeners stream most in each country?"),
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "12px", "marginBottom": "16px"},
                children=[
                    html.Label("Country Selection:", style={"fontWeight": "bold"}),
                    dcc.Dropdown(id="country-dropdown",
                                 options=[{"label": c, "value": c} for c in country_options],
                                 value="Indonesia", clearable=False, style={"width": "220px"}),
                    html.Span("Tip: click any genre to display the global streaming proportion benchmark line",
                              style={"color": "#666", "fontSize": "14px"}),
                ],
            ),
            dcc.Graph(id="genre-bar-chart"),
        ],
    )

    @app.callback(
        Output("genre-bar-chart", "figure"),
        Input("country-dropdown", "value"),
        Input("genre-bar-chart", "clickData"),
    )
    def update_genre_chart(selected_country, click_data):
        selected_genre = None
        if ctx.triggered_id == "genre-bar-chart" and click_data:
            selected_genre = click_data["points"][0]["y"]
        filtered = df if selected_country == "Global" else df[df["country"] == selected_country]
        return make_figure(filtered, global_share(df), selected_country, selected_genre)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
