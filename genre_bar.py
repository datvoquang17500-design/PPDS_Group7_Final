import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, ctx, dcc, html

with closing(sqlite3.connect(Path(__file__).with_name("spotify_dashboard.db"))) as connection:
    df = pd.read_sql_query(
        """
        SELECT Country.country_name AS country, Song.genre, COUNT(*) AS counts
        FROM Streaming
        JOIN Listener USING (listener_id)
        JOIN Country USING (country_code)
        JOIN Song USING (song_id)
        GROUP BY Country.country_name, Song.genre
        """,
        connection,
    )

# Precompute global streaming proportions for the benchmark line shown when a bar is clicked.
global_total = df["counts"].sum()
global_genre_share = (
    df.groupby("genre")["counts"]
    .sum()
    .div(global_total)
    .mul(100)
    .to_dict()
)

# Initialize the Dash application.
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
                dcc.Dropdown(
                    id="country-dropdown",
                    options=[{"label": c, "value": c} for c in country_options],
                    value="Indonesia",
                    clearable=False,
                    style={"width": "220px"},
                ),
                html.Span(
                    "Tip: click any genre to display the global streaming proportion benchmark line",
                    style={"color": "#666", "fontSize": "14px"},
                ),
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
    # Determine whether the user changed the country or clicked a genre bar.
    triggered_id = ctx.triggered_id
    selected_genre = None

    if triggered_id == "genre-bar-chart" and click_data:
        selected_genre = click_data["points"][0]["y"]

    # Filter the data for Global or a single country.
    if selected_country == "Global":
        filtered_df = df
    else:
        filtered_df = df[df["country"] == selected_country]

    total_count = filtered_df["counts"].sum()

    # Calculate the stream count and proportion for each genre.
    summary = (
        filtered_df.groupby("genre", as_index=False)["counts"]
        .sum()
    )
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
        title=f"Genre Distribution in {selected_country} (Total: {total_count} streams)",
        labels={"percentage": "Streaming Proportion (%)", "genre": "Genre"},
        color_continuous_scale=["#C7EEFF", "#168BCC"],
    )

    # Leave space to the right of the bars.
    max_x = max(summary["percentage"].max(), 50)
    fig.update_traces(
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b><br>Streaming proportion: %{x:.2f}%"
            "<br>Streams: %{customdata[0]}<extra></extra>"
        ),
    )
    fig.update_coloraxes(showscale=False)
    fig.update_layout(
        xaxis=dict(range=[0, max_x + 18], tickformat=".2f", ticksuffix="%"),
        yaxis_title="",
        plot_bgcolor="white",
        margin=dict(l=80, r=60, t=80, b=40),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#EEEEEE")

    # Draw the global proportion benchmark line when the user clicks a genre.
    if selected_genre and selected_genre in global_genre_share:
        global_pct = global_genre_share[selected_genre]
        fig.add_vline(
            x=global_pct,
            line_dash="dash",
            line_color="#D9534F",
            line_width=2,
            annotation_text=f"Global {selected_genre}: {global_pct:.2f}%",
            annotation_position="top right",
            annotation_y=1.05,
            annotation_font_color="#D9534F",
        )

    return fig


if __name__ == "__main__":
    app.run(debug=True)