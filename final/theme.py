"""One colour / font system for all views, so the dashboard reads as one report."""
from dash import html

FONT = "Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"
ACCENT = "#1E8449"        # main green: highlights, selected items, dynamic values
ACCENT_DARK = "#0B3D20"   # selected-country outline, line series
MID = "#7DC59A"           # normal bars
LIGHT = "#CFE9D8"         # faded bars (another genre is selected)
HOME_GREY = "#C9CED3"
SELECT_RED = "#D62728"    # outline of the selected country on the map
PEAK = "#E39B2D"          # timeline peak bar (amber, so it is not read as the selected genre)     # home market / not ranked
LAND = "#F1F3F4"          # countries with no listener data
TEXT = "#1F2D27"
MUTED = "#45524B"
GRID = "#EDF1EE"
MAP_SCALE = [[0, "#EAF6EE"], [0.5, "#5DB57F"], [1, "#0B5A2B"]]


def hl(text):
    """Dynamic value inside a title or insight: bold + accent colour."""
    return html.B(text, className="hl")


def info(tip, align="center"):
    """Small (i) icon; the definition shows as a tooltip on hover. align: center | right."""
    return html.Span("i", className=f"info tip-{align}", tabIndex="0", **{"data-tip": tip})


def base_layout(fig, height):
    fig.update_layout(template="plotly_white", height=height, font=dict(family=FONT, color=TEXT, size=13),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def empty_figure(message, height):
    import plotly.graph_objects as go
    fig = base_layout(go.Figure(), height)
    fig.update_layout(xaxis_visible=False, yaxis_visible=False, margin=dict(l=10, r=10, t=10, b=10))
    fig.add_annotation(text=message, x=.5, y=.5, xref="paper", yref="paper", showarrow=False,
                       font=dict(color=MUTED, size=13))
    return fig
