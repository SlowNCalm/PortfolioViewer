# portfolio_app.py
import os
import yfinance as yf
import pandas as pd
import dash
from dash import Dash, dcc, html, Input, Output, State
import plotly.graph_objs as go

# ---------------- DASH APP ----------------
app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "Portfolio Analyzer"
server = app.server

# ---------------- HOME PAGE LAYOUT ----------------
home_layout = html.Div(
    style={
        "minHeight": "100vh",
        "background": "linear-gradient(160deg, #0c0a14 0%, #1a1625 30%, #0f0d18 60%, #050408 100%)",
        "color": "#e5e7eb",
        "fontFamily": "'DM Sans', system-ui, -apple-system, sans-serif",
        "overflowX": "hidden",
    },
    children=[
        # Subtle grid overlay
        html.Div(
            style={
                "position": "fixed",
                "top": 0,
                "left": 0,
                "right": 0,
                "bottom": "0",
                "backgroundImage": "linear-gradient(rgba(34,197,94,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(34,197,94,0.03) 1px, transparent 1px)",
                "backgroundSize": "48px 48px",
                "pointerEvents": "none",
            },
        ),
        html.Div(
            style={
                "position": "relative",
                "maxWidth": "1000px",
                "margin": "0 auto",
                "padding": "48px 24px 64px",
                "textAlign": "center",
            },
            children=[
                # Logo / branding
                html.Div(
                    style={
                        "marginBottom": "12px",
                        "fontSize": "14px",
                        "fontWeight": "600",
                        "letterSpacing": "0.2em",
                        "color": "#22c55e",
                        "textTransform": "uppercase",
                    },
                    children="Portfolio Tools",
                ),
                html.H1(
                    "Compare. Weigh. Export.",
                    style={
                        "fontSize": "clamp(2.5rem, 6vw, 4rem)",
                        "fontWeight": "800",
                        "lineHeight": "1.1",
                        "margin": "0 0 16px",
                        "background": "linear-gradient(135deg, #ffffff 0%, #94a3b8 100%)",
                        "WebkitBackgroundClip": "text",
                        "WebkitTextFillColor": "transparent",
                        "backgroundClip": "text",
                    },
                ),
                html.P(
                    "Live portfolio analyzer with custom tickers, weighted returns, and CSV export — no login required.",
                    style={
                        "fontSize": "1.125rem",
                        "color": "#94a3b8",
                        "maxWidth": "520px",
                        "margin": "0 auto 40px",
                        "lineHeight": "1.6",
                    },
                ),
                # Primary CTA
                dcc.Link(
                    href="/analyzer",
                    style={"textDecoration": "none"},
                    children=html.Button(
                        "Launch Analyzer",
                        className="launch-analyzer-btn",
                        style={
                            "padding": "16px 40px",
                            "fontSize": "16px",
                            "fontWeight": "600",
                            "border": "none",
                            "borderRadius": "12px",
                            "cursor": "pointer",
                            "background": "linear-gradient(135deg, #22c55e 0%, #16a34a 100%)",
                            "color": "#0f172a",
                            "boxShadow": "0 0 20px rgba(34,197,94,0.6), 0 0 40px rgba(34,197,94,0.4), 0 4px 24px rgba(34,197,94,0.35)",
                        },
                    ),
                ),
                # Feature cards
                html.Div(
                    style={
                        "display": "grid",
                        "gridTemplateColumns": "repeat(auto-fit, minmax(200px, 1fr))",
                        "gap": "20px",
                        "marginTop": "64px",
                        "textAlign": "left",
                    },
                    children=[
                        html.Div(
                            style={
                                "padding": "20px",
                                "borderRadius": "12px",
                                "border": "1px solid rgba(148,163,184,0.2)",
                                "backgroundColor": "rgba(15,23,42,0.5)",
                            },
                            children=[
                                html.Div("📈", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Compare tickers", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("Multiple symbols, percent or relative to SPY.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                        html.Div(
                            style={
                                "padding": "20px",
                                "borderRadius": "12px",
                                "border": "1px solid rgba(148,163,184,0.2)",
                                "backgroundColor": "rgba(15,23,42,0.5)",
                            },
                            children=[
                                html.Div("⚖️", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Weighted portfolio", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("See combined returns with custom weights.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                        html.Div(
                            style={
                                "padding": "20px",
                                "borderRadius": "12px",
                                "border": "1px solid rgba(148,163,184,0.2)",
                                "backgroundColor": "rgba(15,23,42,0.5)",
                            },
                            children=[
                                html.Div("📥", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Export CSV", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("Download chart data for any view.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                    ],
                ),
                html.Div(
                    "© Jackie Chen",
                    style={
                        "marginTop": "56px",
                        "fontSize": "12px",
                        "color": "#64748b",
                    },
                ),
            ],
        ),
    ],
)

# ---------------- ANALYZER PAGE LAYOUT ----------------
analyzer_layout = html.Div(
    style={
        "background": "linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #020617 100%)",
        "color": "#e5e7eb",
        "minHeight": "100vh",
        "padding": "20px 0",
        "fontFamily": "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    },
    children=[
        dcc.Store(id="ticker-store", data=["SPY", "AAPL", "AMZN", "META"]),
        dcc.Download(id="download-csv"),

        html.Div(
            style={
                "maxWidth": "1200px",
                "margin": "0 auto",
                "backgroundColor": "rgba(15,23,42,0.9)",
                "borderRadius": "16px",
                "boxShadow": "0 20px 40px rgba(0,0,0,0.5)",
                "border": "1px solid rgba(148,163,184,0.3)",
                "overflow": "hidden",
            },
            children=[
                # Top bar
                html.Div(
                    [
                        dcc.Link(
                            "← Home",
                            href="/",
                            style={
                                "color": "#94a3b8",
                                "textDecoration": "none",
                                "fontSize": "14px",
                                "marginRight": "16px",
                            },
                        ),
                        html.H1(
                            "📈 Live Portfolio Analyzer",
                            style={
                                "margin": "0",
                                "flex": "1",
                                "fontSize": "28px",
                                "fontWeight": "700",
                                "color": "#e5e7eb",
                            },
                        ),
                    ],
                    style={
                        "display": "flex",
                        "justifyContent": "space-between",
                        "alignItems": "center",
                        "padding": "14px 24px",
                        "background": "linear-gradient(90deg,#0f172a,#1d4ed8)",
                        "borderBottom": "1px solid rgba(148,163,184,0.4)",
                    },
                ),

                # Main layout (chart + sidebar) similar to TradingView
                html.Div(
                    style={
                        "padding": "18px 24px 22px",
                        "backgroundColor": "#020617",
                    },
                    children=[
                        html.Div(
                            style={
                                "display": "flex",
                                "gap": "16px",
                            },
                            children=[
                                # Left: controls + chart
                                html.Div(
                                    style={
                                        "flex": "3",
                                        "paddingRight": "12px",
                                        "borderRight": "1px solid rgba(31,41,55,0.8)",
                                    },
                                    children=[
                                        # Ticker selector + timeline + focus/weights
                                        html.Div(
                                            style={
                                                "display": "flex",
                                                "flexWrap": "wrap",
                                                "gap": "16px",
                                                "marginBottom": "16px",
                                            },
                                            children=[
                                                html.Div(
                                                    style={"flex": "1 1 320px"},
                                                    children=[
                                                        html.Label(
                                                            "Select Tickers (comma separated):",
                                                            style={
                                                                "display": "block",
                                                                "marginBottom": "6px",
                                                                "fontSize": "13px",
                                                                "fontWeight": "600",
                                                                "color": "#9ca3af",
                                                            },
                                                        ),
                                                        html.Div(
                                                            style={
                                                                "display": "flex",
                                                                "gap": "8px",
                                                            },
                                                            children=[
                                                                dcc.Input(
                                                                    id="ticker-input",
                                                                    type="text",
                                                                    placeholder="e.g. SPY, AAPL, MSFT",
                                                                    style={
                                                                        "flex": "1",
                                                                        "padding": "8px 10px",
                                                                        "borderRadius": "999px",
                                                                        "border": "1px solid rgba(148,163,184,0.6)",
                                                                        "backgroundColor": "#020617",
                                                                        "color": "#e5e7eb",
                                                                    },
                                                                ),
                                                                html.Button(
                                                                    "Update",
                                                                    id="update-tickers-btn",
                                                                    n_clicks=0,
                                                                    style={
                                                                        "padding": "8px 16px",
                                                                        "borderRadius": "999px",
                                                                        "border": "none",
                                                                        "cursor": "pointer",
                                                                        "background": "linear-gradient(135deg,#22c55e,#16a34a)",
                                                                        "color": "#0f172a",
                                                                        "fontWeight": "600",
                                                                    },
                                                                ),
                                                            ],
                                                        ),
                                                        html.Div(
                                                            id="current-tickers",
                                                            style={
                                                                "marginTop": "6px",
                                                                "fontSize": "12px",
                                                                "color": "#9ca3af",
                                                            },
                                                            children="Current tickers: SPY, AAPL, AMZN, META",
                                                        ),
                                                    ],
                                                ),
                                                html.Div(
                                                    style={"flex": "0 0 220px"},
                                                    children=[
                                                        html.Label(
                                                            "Select Timeline:",
                                                            style={
                                                                "display": "block",
                                                                "marginBottom": "6px",
                                                                "fontSize": "13px",
                                                                "fontWeight": "600",
                                                                "color": "#9ca3af",
                                                            },
                                                        ),
                                                        dcc.Dropdown(
                                                            id="timeline-dropdown",
                                                            options=[
                                                                {"label": "1 Day", "value": "1d"},
                                                                {"label": "5 Days", "value": "5d"},
                                                                {"label": "1 Month", "value": "1mo"},
                                                                {"label": "6 Months", "value": "6mo"},
                                                                {"label": "1 Year", "value": "1y"},
                                                                {"label": "Max", "value": "max"},
                                                            ],
                                                            value="1mo",
                                                            clearable=False,
                                                            style={
                                                                "width": "100%",
                                                                "borderRadius": "999px",
                                                                "backgroundColor": "#020617",
                                                                "color": "#e5e7eb",
                                                            },
                                                        ),
                                                    ],
                                                ),
                                                html.Div(
                                                    style={"flex": "0 0 220px"},
                                                    children=[
                                                        html.Label(
                                                            "Focus line (highlight):",
                                                            style={
                                                                "display": "block",
                                                                "marginBottom": "6px",
                                                                "fontSize": "13px",
                                                                "fontWeight": "600",
                                                                "color": "#9ca3af",
                                                            },
                                                        ),
                                                        dcc.Dropdown(
                                                            id="focus-ticker-dropdown",
                                                            options=[],  # filled by callback
                                                            value=None,
                                                            clearable=False,
                                                            style={
                                                                "width": "100%",
                                                                "borderRadius": "999px",
                                                                "backgroundColor": "#020617",
                                                                "color": "#e5e7eb",
                                                            },
                                                        ),
                                                        html.Label(
                                                            "Weights (same order, optional):",
                                                            style={
                                                                "display": "block",
                                                                "marginTop": "10px",
                                                                "marginBottom": "4px",
                                                                "fontSize": "12px",
                                                                "fontWeight": "500",
                                                                "color": "#6b7280",
                                                            },
                                                        ),
                                                        dcc.Input(
                                                            id="weights-input",
                                                            type="text",
                                                            placeholder="e.g. 0.4, 0.3, 0.3",
                                                            style={
                                                                "width": "100%",
                                                                "padding": "6px 10px",
                                                                "borderRadius": "999px",
                                                                "border": "1px solid rgba(148,163,184,0.6)",
                                                                "backgroundColor": "#020617",
                                                                "color": "#e5e7eb",
                                                                "fontSize": "12px",
                                                            },
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),

                                        # View tabs (like chart modes)
                                        dcc.Tabs(
                                            id="view-tabs",
                                            value="percent",
                                            colors={
                                                "border": "#1f2937",
                                                "primary": "#22c55e",
                                                "background": "#020617",
                                            },
                                            style={"marginBottom": "12px"},
                                            children=[
                                                dcc.Tab(label="Percent Change (Live)", value="percent"),
                                                dcc.Tab(label="Relative to SPY", value="relative"),
                                                dcc.Tab(label="Absolute Price", value="absolute"),
                                                dcc.Tab(label="Historical", value="historical"),
                                            ],
                                        ),

                                        # Download CSV button
                                        html.Div(
                                            style={"marginBottom": "12px"},
                                            children=[
                                                html.Button(
                                                    "Download CSV",
                                                    id="download-csv-btn",
                                                    n_clicks=0,
                                                    style={
                                                        "padding": "8px 16px",
                                                        "borderRadius": "8px",
                                                        "border": "1px solid rgba(34,197,94,0.6)",
                                                        "backgroundColor": "transparent",
                                                        "color": "#22c55e",
                                                        "cursor": "pointer",
                                                        "fontSize": "13px",
                                                        "fontWeight": "500",
                                                    },
                                                ),
                                            ],
                                        ),

                                        # Main chart
                                        dcc.Graph(
                                            id="live-graph",
                                            style={
                                                "height": "700px",
                                                "backgroundColor": "#020617",
                                            },
                                        ),
                                        dcc.Interval(
                                            id="interval-component",
                                            interval=120 * 1000,
                                            n_intervals=0,
                                        ),
                                    ],
                                ),

                                # Right: watchlist-style sidebar
                                html.Div(
                                    style={
                                        "flex": "1",
                                        "paddingLeft": "4px",
                                    },
                                    children=[
                                        html.Div(
                                            style={
                                                "backgroundColor": "#020617",
                                                "borderRadius": "12px",
                                                "border": "1px solid rgba(31,41,55,0.9)",
                                                "padding": "10px 12px",
                                            },
                                            children=[
                                                html.Div(
                                                    "Watchlist",
                                                    style={
                                                        "fontSize": "13px",
                                                        "fontWeight": "600",
                                                        "marginBottom": "6px",
                                                        "color": "#e5e7eb",
                                                    },
                                                ),
                                                html.Div(
                                                    id="watchlist-panel",
                                                    style={
                                                        "fontSize": "12px",
                                                        "color": "#9ca3af",
                                                    },
                                                    children="Add tickers to populate your watchlist.",
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),

                html.Div(
                    "© Jackie Chen",
                    style={
                        "textAlign": "center",
                        "color": "#6b7280",
                        "padding": "10px 0 14px",
                        "fontSize": "12px",
                        "backgroundColor": "#020617",
                        "borderTop": "1px solid rgba(31,41,55,0.8)",
                    },
                ),
            ],
        ),
    ],
)

# ---------------- MAIN APP (ROUTER) ----------------
app.layout = html.Div(
    [
        dcc.Location(id="url", refresh=False),
        html.Div(id="page-content"),
    ],
    style={"minHeight": "100vh"},
)


@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
)
def display_page(pathname):
    if pathname in (None, "/", "/home"):
        return home_layout
    if pathname == "/analyzer":
        return analyzer_layout
    return home_layout


# ---------------- CALLBACKS ----------------
@app.callback(
    Output("ticker-store", "data"),
    Output("current-tickers", "children"),
    Output("watchlist-panel", "children"),
    Input("update-tickers-btn", "n_clicks"),
    State("ticker-input", "value"),
    State("ticker-store", "data"),
    prevent_initial_call=True,
)
def update_tickers(n_clicks, raw_value, current_tickers):
    if not current_tickers:
        current_tickers = ["SPY", "AAPL", "AMZN", "META"]

    if not raw_value:
        tickers = current_tickers
    else:
        tickers = [t.strip().upper() for t in raw_value.split(",") if t.strip()]
        if not tickers:
            tickers = current_tickers

    label = f"Current tickers: {', '.join(tickers)}"

    watchlist_children = [
        html.Div(
            t,
            style={
                "display": "flex",
                "justifyContent": "space-between",
                "padding": "4px 2px",
                "borderBottom": "1px solid rgba(31,41,55,0.6)" if i < len(tickers) - 1 else "none",
                "fontSize": "12px",
            },
        )
        for i, t in enumerate(tickers)
    ]

    return tickers, label, watchlist_children


@app.callback(
    Output("focus-ticker-dropdown", "options"),
    Output("focus-ticker-dropdown", "value"),
    Input("ticker-store", "data"),
)
def sync_focus_dropdown(tickers):
    if not tickers:
        tickers = ["SPY", "AAPL", "AMZN", "META"]
    options = [{"label": t, "value": t} for t in tickers]
    return options, tickers[0]


# Update graph
@app.callback(
    Output("live-graph", "figure"),
    Input("interval-component", "n_intervals"),
    Input("view-tabs", "value"),
    Input("timeline-dropdown", "value"),
    Input("ticker-store", "data"),
    Input("focus-ticker-dropdown", "value"),
    Input("weights-input", "value"),
)
def update_graph(n_intervals, view, timeline, tickers, focus_ticker, weights_value):
    if not tickers:
        tickers = ["SPY", "AAPL", "AMZN", "META"]

    # Ensure SPY is available for relative view
    download_tickers = list(dict.fromkeys(tickers))  # unique, preserve order
    add_spy = view == "relative" and "SPY" not in download_tickers
    if add_spy:
        download_tickers.append("SPY")

    if timeline in ["1d", "5d"]:
        interval = "5m"
    elif timeline in ["1mo", "6mo"]:
        interval = "1d"
    else:
        interval = "1wk"

    data = yf.download(download_tickers, period=timeline, interval=interval)["Close"]

    # Handle single-ticker case where yfinance returns a Series
    if isinstance(data, pd.Series):
        data = data.to_frame()

    # Drop rows that are all NaN
    data = data.dropna(how="all")

    if data.empty or len(data) == 0:
        layout = go.Layout(
            title="No data available — check tickers and timeline",
            plot_bgcolor="#020617",
            paper_bgcolor="#020617",
            font={"color": "#e5e7eb"},
        )
        return {"data": [], "layout": layout}

    if view == "percent":
        data = (data / data.iloc[0] - 1) * 100
        yaxis_title = "Change (%)"
        is_pct = True
    elif view == "relative":
        data = (data / data.iloc[0] - 1) * 100
        base = data["SPY"]
        data = data[[t for t in tickers if t in data.columns]]
        data = data.subtract(base, axis=0)
        yaxis_title = "Relative Change vs SPY (%)"
        is_pct = True
    elif view == "absolute":
        yaxis_title = "Price (USD)"
        is_pct = False
    else:
        data = (data / data.iloc[0] - 1) * 100
        yaxis_title = "Change (%)"
        is_pct = True

    # Compute portfolio series from weights (if provided), using current columns
    cols = list(data.columns)
    if cols:
        try:
            if weights_value:
                parts = [p.strip() for p in str(weights_value).split(",") if p.strip()]
                weights = [float(p) for p in parts]
                if len(weights) != len(cols) or sum(weights) == 0:
                    raise ValueError
            else:
                raise ValueError
            w = pd.Series(weights, index=cols)
            w = w / w.sum()
        except Exception:
            # Fallback to equal weights
            w = pd.Series(1.0, index=cols) / len(cols)

        portfolio_series = (data[cols] * w).sum(axis=1)
    else:
        portfolio_series = None

    # Focus line: standout color; others: shades of same color
    focus = focus_ticker if focus_ticker in data.columns else list(data.columns)[0]
    focus_color = "#22c55e"  # bright green
    shade_colors = ["#86efac", "#4ade80", "#22d3ee", "#a78bfa", "#f472b6", "#fbbf24", "#94a3b8"]

    if is_pct:
        hovertemplate = "%{x|%b %d, %Y}<br>%{fullData.name}: %{y:.2f}%<extra></extra>"
    else:
        hovertemplate = "%{x|%b %d, %Y}<br>%{fullData.name}: $%{y:.2f}<extra></extra>"

    traces = []
    for i, t in enumerate(data.columns):
        is_focus = t == focus
        color = focus_color if is_focus else shade_colors[i % len(shade_colors)]
        traces.append(
            go.Scatter(
                x=data.index,
                y=data[t],
                mode="lines",
                name=t,
                line=dict(color=color, width=4 if is_focus else 1.5),
                opacity=1.0 if is_focus else 0.35,
                hovertemplate=hovertemplate,
            )
        )

    # Add portfolio trace if we have it
    if portfolio_series is not None:
        traces.append(
            go.Scatter(
                x=portfolio_series.index,
                y=portfolio_series,
                mode="lines",
                name="Portfolio",
                line=dict(color="#f97316", width=3, dash="solid"),
                hovertemplate=hovertemplate,
            )
        )

    layout = go.Layout(
        title=f"Portfolio Performance ({view}, {timeline})",
        plot_bgcolor="#020617",
        paper_bgcolor="#020617",
        font={"color": "#e5e7eb"},
        yaxis={"title": yaxis_title},
        xaxis={"gridcolor": "#1f2933", "zerolinecolor": "#1f2933"},
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor="#1e293b",
            font_size=12,
            font_color="#e5e7eb",
        ),
    )
    return {"data": traces, "layout": layout}


def _build_export_df(tickers, view, timeline, weights_value):
    """Build the same dataframe we show on the chart, for CSV export. Always uses daily (trading-day) data."""
    if not tickers:
        tickers = ["SPY", "AAPL", "AMZN", "META"]
    download_tickers = list(dict.fromkeys(tickers))
    add_spy = view == "relative" and "SPY" not in download_tickers
    if add_spy:
        download_tickers.append("SPY")

    # Export by trading day: always use daily interval (1d) for CSV
    data = yf.download(download_tickers, period=timeline, interval="1d")["Close"]
    if isinstance(data, pd.Series):
        data = data.to_frame()
    data = data.dropna(how="all")
    if data.empty or len(data) == 0:
        return None

    if view == "percent":
        data = (data / data.iloc[0] - 1) * 100
    elif view == "relative":
        data = (data / data.iloc[0] - 1) * 100
        base = data["SPY"]
        data = data[[t for t in tickers if t in data.columns]]
        data = data.subtract(base, axis=0)
    elif view == "absolute":
        pass
    else:
        data = (data / data.iloc[0] - 1) * 100

    cols = list(data.columns)
    if cols:
        try:
            if weights_value:
                parts = [p.strip() for p in str(weights_value).split(",") if p.strip()]
                weights = [float(p) for p in parts]
                if len(weights) == len(cols) and sum(weights) != 0:
                    w = pd.Series(weights, index=cols) / sum(weights)
                    data["Portfolio"] = (data[cols] * w).sum(axis=1)
                else:
                    w = pd.Series(1.0, index=cols) / len(cols)
                    data["Portfolio"] = (data[cols] * w).sum(axis=1)
            else:
                w = pd.Series(1.0, index=cols) / len(cols)
                data["Portfolio"] = (data[cols] * w).sum(axis=1)
        except Exception:
            w = pd.Series(1.0, index=cols) / len(cols)
            data["Portfolio"] = (data[cols] * w).sum(axis=1)

    data.index.name = "Date"
    return data


@app.callback(
    Output("download-csv", "data"),
    Input("download-csv-btn", "n_clicks"),
    State("view-tabs", "value"),
    State("timeline-dropdown", "value"),
    State("ticker-store", "data"),
    State("weights-input", "value"),
    prevent_initial_call=True,
)
def download_csv(n_clicks, view, timeline, tickers, weights_value):
    df = _build_export_df(tickers, view, timeline, weights_value)
    if df is None or df.empty:
        return dash.no_update
    return dcc.send_data_frame(df.to_csv, f"portfolio_data_{view}_{timeline}.csv")


# ---------------- RUN ----------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    debug = os.environ.get("DASH_DEBUG", "false").lower() == "true"
    print(f"App running at http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)

