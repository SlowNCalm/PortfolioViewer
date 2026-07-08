# portfolio_app.py
import os
import requests
import numpy as np
import yfinance as yf
import pandas as pd
import dash
from dash import Dash, dcc, html, Input, Output, State, ALL, ctx
import plotly.graph_objs as go

# ---------------- DASH APP ----------------
app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "Portfolio Analyzer"
server = app.server

DEFAULT_TICKERS = ["SPY", "AAPL", "AMZN", "META"]

# ================================================================
# HOME PAGE LAYOUT (unchanged branding, just relies on the global
# CSS reset in assets/custom.css to kill the white edge)
# ================================================================
home_layout = html.Div(
    className="app-shell",
    style={
        "minHeight": "100vh",
        "background": "linear-gradient(160deg, #0c0a14 0%, #1a1625 30%, #0f0d18 60%, #050408 100%)",
        "color": "#e5e7eb",
        "fontFamily": "'DM Sans', system-ui, -apple-system, sans-serif",
        "overflowX": "hidden",
    },
    children=[
        html.Div(
            style={
                "position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": "0",
                "backgroundImage": "linear-gradient(rgba(34,197,94,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(34,197,94,0.03) 1px, transparent 1px)",
                "backgroundSize": "48px 48px", "pointerEvents": "none",
            },
        ),
        html.Div(
            style={"position": "relative", "maxWidth": "1000px", "margin": "0 auto", "padding": "48px 24px 64px", "textAlign": "center"},
            children=[
                html.Div(
                    style={"marginBottom": "12px", "fontSize": "14px", "fontWeight": "600", "letterSpacing": "0.2em", "color": "#22c55e", "textTransform": "uppercase"},
                    children="Portfolio Tools",
                ),
                html.H1(
                    "Compare. Weigh. Export.",
                    style={
                        "fontSize": "clamp(2.5rem, 6vw, 4rem)", "fontWeight": "800", "lineHeight": "1.1", "margin": "0 0 16px",
                        "background": "linear-gradient(135deg, #ffffff 0%, #94a3b8 100%)",
                        "WebkitBackgroundClip": "text", "WebkitTextFillColor": "transparent", "backgroundClip": "text",
                    },
                ),
                html.P(
                    "Live portfolio analyzer with ticker search, weighted returns, candlestick drill-down, and CSV export.",
                    style={"fontSize": "1.125rem", "color": "#94a3b8", "maxWidth": "540px", "margin": "0 auto 40px", "lineHeight": "1.6"},
                ),
                dcc.Link(
                    href="/analyzer", style={"textDecoration": "none"},
                    children=html.Button(
                        "Launch Analyzer", className="launch-analyzer-btn",
                        style={
                            "padding": "16px 40px", "fontSize": "16px", "fontWeight": "600", "border": "none",
                            "borderRadius": "12px", "cursor": "pointer",
                            "background": "linear-gradient(135deg, #22c55e 0%, #16a34a 100%)", "color": "#0f172a",
                            "boxShadow": "0 0 20px rgba(34,197,94,0.6), 0 0 40px rgba(34,197,94,0.4), 0 4px 24px rgba(34,197,94,0.35)",
                        },
                    ),
                ),
                html.Div(
                    className="feature-grid",
                    style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(200px, 1fr))", "gap": "20px", "marginTop": "64px", "textAlign": "left"},
                    children=[
                        html.Div(
                            style={"padding": "20px", "borderRadius": "12px", "border": "1px solid rgba(148,163,184,0.2)", "backgroundColor": "rgba(15,23,42,0.5)"},
                            children=[
                                html.Div("🔎", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Search-to-add tickers", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("Type a company or symbol, pick from live suggestions.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                        html.Div(
                            style={"padding": "20px", "borderRadius": "12px", "border": "1px solid rgba(148,163,184,0.2)", "backgroundColor": "rgba(15,23,42,0.5)"},
                            children=[
                                html.Div("🕯️", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Candlestick drill-down", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("Historical tab shows real OHLC candles.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                        html.Div(
                            style={"padding": "20px", "borderRadius": "12px", "border": "1px solid rgba(148,163,184,0.2)", "backgroundColor": "rgba(15,23,42,0.5)"},
                            children=[
                                html.Div("⚡", style={"fontSize": "24px", "marginBottom": "8px"}),
                                html.Div("Instant view switching", style={"fontWeight": "600", "color": "#e5e7eb", "marginBottom": "4px"}),
                                html.Div("Data loads once and is cached client-side.", style={"fontSize": "13px", "color": "#94a3b8"}),
                            ],
                        ),
                    ],
                ),
                html.Div("© Jackie Chen", style={"marginTop": "56px", "fontSize": "12px", "color": "#64748b"}),
            ],
        ),
    ],
)

# ================================================================
# ANALYZER PAGE LAYOUT
# ================================================================
TIMELINE_OPTIONS = [
    ("1D", "1d"), ("5D", "5d"), ("1M", "1mo"),
    ("6M", "6mo"), ("1Y", "1y"), ("MAX", "max"),
]

analyzer_layout = html.Div(
    className="analyzer-shell",
    style={
        "background": "linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #020617 100%)",
        "color": "#e5e7eb", "minHeight": "100vh", "padding": "16px 0",
        "fontFamily": "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    },
    children=[
        dcc.Store(id="ticker-store", data=list(DEFAULT_TICKERS)),
        dcc.Store(id="timeline-store", data="1mo"),
        dcc.Store(id="raw-data-store"),
        dcc.Download(id="download-csv"),

        html.Div(
            className="analyzer-card",
            style={
                "maxWidth": "1200px", "margin": "0 auto", "backgroundColor": "rgba(15,23,42,0.9)",
                "borderRadius": "16px", "boxShadow": "0 20px 40px rgba(0,0,0,0.5)",
                "border": "1px solid rgba(148,163,184,0.3)",
            },
            children=[
                # Top bar
                html.Div(
                    [
                        dcc.Link("← Home", href="/", style={"color": "#94a3b8", "textDecoration": "none", "fontSize": "14px", "marginRight": "16px"}),
                        html.H1("📈 Live Portfolio Analyzer", style={"margin": "0", "flex": "1", "fontSize": "22px", "fontWeight": "700", "color": "#e5e7eb"}),
                        html.Div(
                            [html.Span(className="pulse-dot"), html.Span(id="last-updated-label", className="last-updated", children="")],
                            style={"display": "flex", "alignItems": "center", "gap": "8px"},
                        ),
                    ],
                    style={
                        "display": "flex", "justifyContent": "space-between", "alignItems": "center",
                        "padding": "14px 20px", "background": "linear-gradient(90deg,#0f172a,#1d4ed8)",
                        "borderBottom": "1px solid rgba(148,163,184,0.4)", "flexWrap": "wrap", "gap": "8px",
                        "borderRadius": "16px 16px 0 0",
                    },
                ),

                html.Div(
                    className="main-row",
                    style={"padding": "16px 20px 20px", "backgroundColor": "#020617"},
                    children=[
                        html.Div(
                            className="main-row-inner",
                            children=[
                                # ---- LEFT: controls + chart ----
                                html.Div(
                                    className="chart-col",
                                    children=[
                                        # Ticker search + chips
                                        html.Div(
                                            className="ticker-search-block",
                                            children=[
                                                html.Label("Add a ticker:", className="field-label"),
                                                html.Div(
                                                    className="search-wrap",
                                                    children=[
                                                        dcc.Input(
                                                            id="ticker-search-input",
                                                            type="text",
                                                            placeholder="Search company or symbol (e.g. Apple, AAPL)…",
                                                            autoComplete="off",
                                                            className="search-input",
                                                        ),
                                                        html.Div(id="ticker-suggestions", className="suggestions-panel"),
                                                    ],
                                                ),
                                                html.Div(id="ticker-chips", className="ticker-chips"),
                                                html.Div(id="ticker-warning", className="ticker-warning"),
                                            ],
                                        ),

                                        # Timeline segmented control + focus/weights
                                        html.Div(
                                            className="controls-row",
                                            children=[
                                                html.Div(
                                                    className="timeline-block",
                                                    children=[
                                                        html.Label("Timeline:", className="field-label"),
                                                        html.Div(
                                                            id="timeline-tabs",
                                                            className="segment-control",
                                                            children=[
                                                                html.Button(
                                                                    lbl,
                                                                    id={"type": "timeline-btn", "value": val},
                                                                    n_clicks=0,
                                                                    className="segment-btn active" if val == "1mo" else "segment-btn",
                                                                )
                                                                for lbl, val in TIMELINE_OPTIONS
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                html.Div(
                                                    className="focus-weights-block",
                                                    children=[
                                                        html.Label("Focus line:", className="field-label"),
                                                        dcc.Dropdown(
                                                            id="focus-ticker-dropdown", options=[], value=None, clearable=False,
                                                            className="dark-dropdown",
                                                        ),
                                                        html.Label("Weights (same order, optional):", className="field-label small"),
                                                        dcc.Input(id="weights-input", type="text", placeholder="e.g. 0.4, 0.3, 0.3", className="weights-input"),
                                                    ],
                                                ),
                                            ],
                                        ),

                                        # View tabs — custom segmented control (dcc.Tabs was leaking
                                        # its default white-background styling on the selected tab)
                                        dcc.Store(id="active-view-store", data="percent"),
                                        html.Div(
                                            id="view-tab-buttons",
                                            className="segment-control view-segment-control",
                                            children=[
                                                html.Button(lbl, id={"type": "view-btn", "value": val}, n_clicks=0,
                                                            className="segment-btn active" if val == "percent" else "segment-btn")
                                                for lbl, val in [
                                                    ("Percent Change", "percent"),
                                                    ("Relative to SPY", "relative"),
                                                    ("Absolute Price", "absolute"),
                                                    ("Historical", "historical"),
                                                    ("Diversification", "correlation"),
                                                ]
                                            ],
                                        ),

                                        html.Div(id="diversification-panel", className="diversification-panel", style={"display": "none"}),

                                        # Log scale toggle + CSV button
                                        html.Div(
                                            className="chart-toolbar",
                                            children=[
                                                dcc.Checklist(
                                                    id="log-scale-toggle",
                                                    options=[{"label": " Log scale", "value": "log"}],
                                                    value=[],
                                                    className="log-toggle",
                                                ),
                                                html.Button("Download CSV", id="download-csv-btn", n_clicks=0, className="csv-btn"),
                                            ],
                                        ),

                                        dcc.Loading(
                                            type="dot", color="#22c55e",
                                            children=dcc.Graph(
                                                id="live-graph",
                                                className="live-graph",
                                                config={"responsive": True, "displaylogo": False, "scrollZoom": False},
                                            ),
                                        ),
                                        dcc.Interval(id="interval-component", interval=120 * 1000, n_intervals=0),
                                    ],
                                ),

                                # ---- RIGHT: watchlist ----
                                html.Div(
                                    className="sidebar-col",
                                    children=[
                                        html.Div(
                                            className="watchlist-box",
                                            children=[
                                                html.Div("Watchlist", className="watchlist-title"),
                                                html.Div(id="watchlist-panel", className="watchlist-panel", children="Add tickers to populate your watchlist."),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),

                html.Div(
                    ["© Jackie Chen", html.Span(" · build v3", className="build-tag")],
                    style={"textAlign": "center", "color": "#6b7280", "padding": "10px 0 14px", "fontSize": "12px", "backgroundColor": "#020617", "borderTop": "1px solid rgba(31,41,55,0.8)", "borderRadius": "0 0 16px 16px"},
                ),
            ],
        ),
    ],
)

# ---------------- MAIN APP (ROUTER) ----------------
app.layout = html.Div(
    [dcc.Location(id="url", refresh=False), html.Div(id="page-content")],
    style={"minHeight": "100vh"},
)


@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if pathname == "/analyzer":
        return analyzer_layout
    return home_layout


# ================================================================
# TICKER SEARCH (Yahoo Finance symbol lookup, used for autocomplete)
# ================================================================
def search_symbols(query):
    """Look up matching tickers/companies. Powers the autocomplete dropdown."""
    query = (query or "").strip()
    if len(query) < 1:
        return []
    try:
        resp = requests.get(
            "https://query2.finance.yahoo.com/v1/finance/search",
            params={"q": query, "quotesCount": 6, "newsCount": 0},
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            timeout=4,
        )
        resp.raise_for_status()
        quotes = resp.json().get("quotes", [])
        results = []
        for q in quotes:
            symbol = q.get("symbol")
            if not symbol:
                continue
            name = q.get("shortname") or q.get("longname") or ""
            exch = q.get("exchDisp", "")
            results.append({"symbol": symbol, "name": name, "exch": exch})
        return results
    except Exception:
        return []


@app.callback(Output("ticker-suggestions", "children"), Input("ticker-search-input", "value"))
def show_suggestions(query):
    if not query or len(query.strip()) < 1:
        return []
    results = search_symbols(query)
    if not results:
        return [html.Div("No matches", className="suggestion-empty")]
    items = []
    for r in results:
        items.append(
            html.Div(
                [
                    html.Span(r["symbol"], className="suggestion-symbol"),
                    html.Span(f'{r["name"]} · {r["exch"]}' if r["name"] else r["exch"], className="suggestion-name"),
                ],
                id={"type": "suggestion-item", "symbol": r["symbol"]},
                n_clicks=0,
                className="suggestion-row",
            )
        )
    return items


@app.callback(
    Output("ticker-store", "data", allow_duplicate=True),
    Output("ticker-search-input", "value"),
    Output("ticker-suggestions", "children", allow_duplicate=True),
    Input({"type": "suggestion-item", "symbol": ALL}, "n_clicks"),
    State("ticker-store", "data"),
    prevent_initial_call=True,
)
def add_ticker_from_suggestion(n_clicks_list, current_tickers):
    triggered = ctx.triggered_id
    if not triggered or not any(n_clicks_list or []):
        return dash.no_update, dash.no_update, dash.no_update
    symbol = triggered["symbol"]
    tickers = list(current_tickers or [])
    if symbol not in tickers:
        tickers.append(symbol)
    return tickers, "", []


@app.callback(
    Output("ticker-store", "data", allow_duplicate=True),
    Input({"type": "remove-ticker", "symbol": ALL}, "n_clicks"),
    State("ticker-store", "data"),
    prevent_initial_call=True,
)
def remove_ticker(n_clicks_list, current_tickers):
    triggered = ctx.triggered_id
    if not triggered or not any(n_clicks_list or []):
        return dash.no_update
    symbol = triggered["symbol"]
    return [t for t in (current_tickers or []) if t != symbol]


@app.callback(Output("ticker-chips", "children"), Input("ticker-store", "data"))
def render_chips(tickers):
    tickers = tickers or []
    if not tickers:
        return html.Div("No tickers selected — search above to add one.", className="chip-empty")
    return [
        html.Div(
            [html.Span(t), html.Button("×", id={"type": "remove-ticker", "symbol": t}, n_clicks=0, className="chip-remove")],
            className="ticker-chip",
        )
        for t in tickers
    ]


@app.callback(Output("focus-ticker-dropdown", "options"), Output("focus-ticker-dropdown", "value"), Input("ticker-store", "data"))
def sync_focus_dropdown(tickers):
    tickers = tickers or DEFAULT_TICKERS
    return [{"label": t, "value": t} for t in tickers], tickers[0]


# ================================================================
# TIMELINE SEGMENTED CONTROL
# ================================================================
@app.callback(
    Output("timeline-store", "data"),
    Output({"type": "timeline-btn", "value": ALL}, "className"),
    Input({"type": "timeline-btn", "value": ALL}, "n_clicks"),
    State({"type": "timeline-btn", "value": ALL}, "id"),
    State("timeline-store", "data"),
)
def set_timeline(n_clicks_list, ids, current):
    triggered = ctx.triggered_id
    selected = triggered["value"] if triggered else (current or "1mo")
    classes = ["segment-btn active" if i["value"] == selected else "segment-btn" for i in ids]
    return selected, classes


@app.callback(
    Output("active-view-store", "data"),
    Output({"type": "view-btn", "value": ALL}, "className"),
    Input({"type": "view-btn", "value": ALL}, "n_clicks"),
    State({"type": "view-btn", "value": ALL}, "id"),
    State("active-view-store", "data"),
)
def set_view(n_clicks_list, ids, current):
    triggered = ctx.triggered_id
    selected = triggered["value"] if triggered else (current or "percent")
    classes = ["segment-btn active" if i["value"] == selected else "segment-btn" for i in ids]
    return selected, classes


# ================================================================
# DATA FETCH — runs only when tickers/timeline change (or on the
# 2-minute auto-refresh). Populates raw-data-store. View switches
# read from this cache instead of re-downloading, so they're instant.
# ================================================================
@app.callback(
    Output("raw-data-store", "data"),
    Output("last-updated-label", "children"),
    Output("ticker-warning", "children"),
    Input("ticker-store", "data"),
    Input("timeline-store", "data"),
    Input("interval-component", "n_intervals"),
)
def fetch_raw_data(tickers, timeline, n_intervals):
    tickers = tickers or DEFAULT_TICKERS
    timeline = timeline or "1mo"
    download_tickers = list(dict.fromkeys(tickers))
    if "SPY" not in download_tickers:
        download_tickers.append("SPY")

    if timeline in ("1d", "5d"):
        interval = "5m"
    elif timeline in ("1mo", "6mo"):
        interval = "1d"
    else:
        interval = "1wk"

    try:
        raw = yf.download(download_tickers, period=timeline, interval=interval, group_by="ticker", auto_adjust=False, progress=False)
    except Exception:
        return {}, "Data unavailable", f"⚠ Couldn't reach the data provider — try again shortly"

    is_multi = isinstance(raw.columns, pd.MultiIndex)
    result = {}
    for t in download_tickers:
        try:
            sub = raw[t] if is_multi else raw
            sub = sub.dropna(how="all")
            if sub.empty or "Close" not in sub.columns:
                continue
            result[t] = {
                "dates": [d.isoformat() for d in sub.index],
                "open": sub["Open"].round(4).tolist(),
                "high": sub["High"].round(4).tolist(),
                "low": sub["Low"].round(4).tolist(),
                "close": sub["Close"].round(4).tolist(),
            }
        except Exception:
            continue

    import datetime
    stamp = datetime.datetime.now().strftime("%-I:%M:%S %p")
    missing = [t for t in tickers if t not in result]
    warning = f"⚠ No data returned for: {', '.join(missing)} — check the symbol or try again" if missing else ""
    return result, f"Updated {stamp}", warning


def _close_df(raw_data, tickers):
    """Rebuild a close-price DataFrame from the cached raw-data-store payload."""
    series = {}
    for t in tickers:
        d = raw_data.get(t)
        if not d:
            continue
        idx = pd.to_datetime(d["dates"])
        series[t] = pd.Series(d["close"], index=idx)
    if not series:
        return pd.DataFrame()
    df = pd.concat(series, axis=1)
    df = df.dropna(how="all")
    return df


def _returns_df(raw_data, tickers):
    data = _close_df(raw_data, tickers)
    if data.empty:
        return pd.DataFrame()
    return data.pct_change().dropna(how="all")


def _parse_weights(weights_value, cols):
    try:
        if weights_value:
            parts = [p.strip() for p in str(weights_value).split(",") if p.strip()]
            w_vals = [float(p) for p in parts]
            if len(w_vals) != len(cols) or sum(w_vals) == 0:
                raise ValueError
        else:
            raise ValueError
        w = pd.Series(w_vals, index=cols)
        return w / w.sum()
    except Exception:
        return pd.Series(1.0, index=cols) / len(cols)


def _diversification_stats(raw_data, tickers, weights_value):
    """Correlation matrix + a diversification ratio (Choueifaty-Coignard):
    weighted-average volatility divided by actual portfolio volatility.
    A ratio near 1 means the holdings move together (little diversification
    benefit); a higher ratio means real diversification is happening."""
    if not raw_data or not tickers or len(tickers) < 2:
        return None
    returns = _returns_df(raw_data, tickers)
    cols = [c for c in tickers if c in returns.columns]
    returns = returns[cols].dropna()
    if len(cols) < 2 or returns.shape[0] < 3:
        return None

    corr = returns.corr()
    w = _parse_weights(weights_value, cols)

    vol = returns.std()
    weighted_avg_vol = float((w * vol).sum())
    cov = returns.cov()
    port_var = float(w.values @ cov.values @ w.values.T)
    port_vol = port_var ** 0.5 if port_var > 0 else 0.0
    div_ratio = (weighted_avg_vol / port_vol) if port_vol > 0 else 1.0

    n = len(cols)
    upper = corr.values[np.triu_indices(n, k=1)]
    avg_corr = float(upper.mean()) if len(upper) else 0.0

    if avg_corr < 0.3:
        label, color = "Well diversified", "#22c55e"
    elif avg_corr < 0.6:
        label, color = "Moderately diversified", "#fbbf24"
    else:
        label, color = "Concentrated", "#ef4444"

    return {"corr": corr, "avg_corr": avg_corr, "div_ratio": div_ratio, "label": label, "color": color, "cols": cols}


def _stat_card(title, value, color):
    return html.Div(
        [html.Div(title, className="stat-title"), html.Div(value, className="stat-value", style={"color": color})],
        className="stat-card",
    )


def _empty_figure(message):
    layout = go.Layout(
        title=message, plot_bgcolor="#020617", paper_bgcolor="#020617", font={"color": "#e5e7eb"},
    )
    return {"data": [], "layout": layout}


# ================================================================
# RENDER — pure transform of cached data. No network calls, so
# switching between Percent / Relative / Absolute / Historical is
# instant once the data has loaded once.
# ================================================================
@app.callback(
    Output("live-graph", "figure"),
    Input("raw-data-store", "data"),
    Input("active-view-store", "data"),
    Input("focus-ticker-dropdown", "value"),
    Input("weights-input", "value"),
    Input("log-scale-toggle", "value"),
    State("ticker-store", "data"),
    State("timeline-store", "data"),
)
def render_graph(raw_data, view, focus_ticker, weights_value, log_scale_value, tickers, timeline):
    tickers = tickers or DEFAULT_TICKERS
    log_scale = "log" in (log_scale_value or [])
    if not raw_data:
        return _empty_figure("Loading data…")

    focus = focus_ticker if focus_ticker in raw_data else next((t for t in tickers if t in raw_data), None)

    # ---- Diversification / correlation view ----
    if view == "correlation":
        stats = _diversification_stats(raw_data, tickers, weights_value)
        if not stats:
            return _empty_figure("Add at least 2 tickers with enough history to see correlation")
        corr = stats["corr"]
        z = corr.values
        text = [[f"{v:.2f}" for v in row] for row in z]
        heat = go.Heatmap(
            z=z, x=corr.columns.tolist(), y=corr.columns.tolist(),
            colorscale=[[0.0, "#1d4ed8"], [0.5, "#0f172a"], [1.0, "#ef4444"]],
            zmin=-1, zmax=1, text=text, texttemplate="%{text}",
            hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>",
            colorbar=dict(title="ρ", tickfont={"color": "#e5e7eb"}, titlefont={"color": "#e5e7eb"}),
        )
        layout = go.Layout(
            title=f"Return Correlation Matrix ({timeline})",
            plot_bgcolor="#020617", paper_bgcolor="#020617", font={"color": "#e5e7eb"},
            xaxis={"side": "bottom"}, yaxis={"autorange": "reversed"},
        )
        return {"data": [heat], "layout": layout}

    # ---- Candlestick view ----
    if view == "historical":
        if not focus:
            return _empty_figure("No data available — check tickers and timeline")
        d = raw_data[focus]
        trace = go.Candlestick(
            x=d["dates"], open=d["open"], high=d["high"], low=d["low"], close=d["close"],
            increasing_line_color="#22c55e", decreasing_line_color="#ef4444", name=focus,
        )
        layout = go.Layout(
            title=f"{focus} — Historical ({timeline})",
            plot_bgcolor="#020617", paper_bgcolor="#020617", font={"color": "#e5e7eb"},
            yaxis={"title": "Price (USD)", "type": "log" if log_scale else "linear", "gridcolor": "#1f2933", "zerolinecolor": "#334155"},
            xaxis={"gridcolor": "#1f2933", "rangeslider": {"visible": False}},
            hovermode="x unified",
            hoverlabel=dict(bgcolor="#1e293b", font_size=12, font_color="#e5e7eb"),
            margin=dict(l=60, r=24, t=60, b=48),
            autosize=True,
        )
        return {"data": [trace], "layout": layout}

    # ---- Line views: percent / relative / absolute ----
    needed = list(dict.fromkeys(tickers + (["SPY"] if view == "relative" else [])))
    data = _close_df(raw_data, needed)
    if data.empty:
        return _empty_figure("No data available — check tickers and timeline")

    if view == "percent":
        data = (data / data.iloc[0] - 1) * 100
        yaxis_title, is_pct = "Change (%)", True
    elif view == "relative":
        data = (data / data.iloc[0] - 1) * 100
        base = data["SPY"] if "SPY" in data.columns else 0
        data = data[[t for t in tickers if t in data.columns]]
        data = data.subtract(base, axis=0)
        yaxis_title, is_pct = "Relative Change vs SPY (%)", True
    else:  # absolute
        yaxis_title, is_pct = "Price (USD)", False

    cols = list(data.columns)
    portfolio_series = None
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
            w = pd.Series(1.0, index=cols) / len(cols)
        portfolio_series = (data[cols] * w).sum(axis=1)

    focus_col = focus if focus in data.columns else (cols[0] if cols else None)
    focus_color = "#22c55e"
    shade_colors = ["#86efac", "#4ade80", "#22d3ee", "#a78bfa", "#f472b6", "#fbbf24", "#94a3b8"]
    hovertemplate = "%{x|%b %d, %Y}<br>%{fullData.name}: %{y:.2f}%<extra></extra>" if is_pct else "%{x|%b %d, %Y}<br>%{fullData.name}: $%{y:.2f}<extra></extra>"

    traces = []
    for i, t in enumerate(data.columns):
        is_focus = t == focus_col
        color = focus_color if is_focus else shade_colors[i % len(shade_colors)]
        traces.append(go.Scatter(
            x=data.index, y=data[t], mode="lines", name=t,
            line=dict(color=color, width=4 if is_focus else 1.5),
            opacity=1.0 if is_focus else 0.35, hovertemplate=hovertemplate,
        ))

    if portfolio_series is not None:
        traces.append(go.Scatter(
            x=portfolio_series.index, y=portfolio_series, mode="lines", name="Portfolio",
            line=dict(color="#f97316", width=3), hovertemplate=hovertemplate,
        ))

    layout = go.Layout(
        title=f"Portfolio Performance ({view}, {timeline})",
        plot_bgcolor="#020617", paper_bgcolor="#020617", font={"color": "#e5e7eb"},
        yaxis={"title": yaxis_title, "type": "log" if (log_scale and view == "absolute") else "linear", "gridcolor": "#1f2933", "zerolinecolor": "#334155"},
        xaxis={"gridcolor": "#1f2933", "zerolinecolor": "#1f2933"},
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#1e293b", font_size=12, font_color="#e5e7eb"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=60, r=24, t=60, b=48),
        autosize=True,
    )
    return {"data": traces, "layout": layout}


@app.callback(Output("diversification-panel", "style"), Input("active-view-store", "data"))
def toggle_diversification_panel(view):
    base = {"marginBottom": "10px", "gap": "12px", "flexWrap": "wrap"}
    base["display"] = "flex" if view == "correlation" else "none"
    return base


@app.callback(
    Output("diversification-panel", "children"),
    Input("raw-data-store", "data"),
    Input("ticker-store", "data"),
    Input("weights-input", "value"),
)
def render_diversification_panel(raw_data, tickers, weights_value):
    stats = _diversification_stats(raw_data, tickers, weights_value)
    if not stats:
        return [html.Div("Add at least 2 tickers with enough history to see diversification stats.", className="chip-empty")]
    return [
        _stat_card("Avg. pairwise correlation", f"{stats['avg_corr']:.2f}", stats["color"]),
        _stat_card("Diversification ratio", f"{stats['div_ratio']:.2f}×", "#38bdf8"),
        _stat_card("Verdict", stats["label"], stats["color"]),
    ]


@app.callback(Output("watchlist-panel", "children"), Input("raw-data-store", "data"), Input("ticker-store", "data"))
def render_watchlist(raw_data, tickers):
    tickers = tickers or []
    if not raw_data or not tickers:
        return html.Div("Add tickers to populate your watchlist.", className="chip-empty")
    rows = []
    for t in tickers:
        d = raw_data.get(t)
        if not d or not d.get("close"):
            rows.append(html.Div([html.Span(t, className="wl-symbol"), html.Span("—", className="wl-price")], className="wl-row"))
            continue
        closes = d["close"]
        last = closes[-1]
        prev = closes[-2] if len(closes) > 1 else last
        pct = ((last - prev) / prev * 100) if prev else 0
        color = "#22c55e" if pct >= 0 else "#ef4444"
        arrow = "▲" if pct >= 0 else "▼"
        rows.append(html.Div(
            [
                html.Span(t, className="wl-symbol"),
                html.Span(f"${last:,.2f}", className="wl-price"),
                html.Span(f"{arrow} {abs(pct):.2f}%", style={"color": color, "fontSize": "11px"}),
            ],
            className="wl-row",
        ))
    return rows


# ================================================================
# CSV EXPORT
# ================================================================
def _build_export_df(tickers, view, timeline, weights_value):
    if not tickers:
        tickers = DEFAULT_TICKERS
    download_tickers = list(dict.fromkeys(tickers))
    add_spy = view == "relative" and "SPY" not in download_tickers
    if add_spy:
        download_tickers.append("SPY")

    if view == "correlation":
        dl = list(dict.fromkeys(tickers))
        data = yf.download(dl, period=timeline, interval="1d", progress=False)["Close"]
        if isinstance(data, pd.Series):
            data = data.to_frame()
        data = data.dropna(how="all")
        returns = data.pct_change().dropna(how="all")
        if returns.shape[1] < 2:
            return None
        corr = returns.corr()
        corr.index.name = "Ticker"
        return corr

    if view == "historical":
        focus = tickers[0]
        data = yf.download([focus], period=timeline, interval="1d", progress=False)
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        data = data.dropna(how="all")
        if data.empty:
            return None
        data.index.name = "Date"
        return data[["Open", "High", "Low", "Close", "Volume"]]

    data = yf.download(download_tickers, period=timeline, interval="1d", progress=False)["Close"]
    if isinstance(data, pd.Series):
        data = data.to_frame()
    data = data.dropna(how="all")
    if data.empty:
        return None

    if view == "percent":
        data = (data / data.iloc[0] - 1) * 100
    elif view == "relative":
        data = (data / data.iloc[0] - 1) * 100
        base = data["SPY"] if "SPY" in data.columns else 0
        data = data[[t for t in tickers if t in data.columns]]
        data = data.subtract(base, axis=0)
    # absolute: leave as-is

    cols = list(data.columns)
    if cols:
        try:
            if weights_value:
                parts = [p.strip() for p in str(weights_value).split(",") if p.strip()]
                weights = [float(p) for p in parts]
                if len(weights) == len(cols) and sum(weights) != 0:
                    w = pd.Series(weights, index=cols) / sum(weights)
                else:
                    raise ValueError
            else:
                raise ValueError
        except Exception:
            w = pd.Series(1.0, index=cols) / len(cols)
        data["Portfolio"] = (data[cols] * w).sum(axis=1)

    data.index.name = "Date"
    return data


@app.callback(
    Output("download-csv", "data"),
    Input("download-csv-btn", "n_clicks"),
    State("active-view-store", "data"),
    State("timeline-store", "data"),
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
