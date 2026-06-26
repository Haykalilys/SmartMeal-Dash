"""
SmartMeal Health — Dash Version
Entry point: multi-page app dengan sidebar navigasi
"""

import dash
from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc
from modules.database import init_db

app = Dash(
    __name__,
    use_pages=True,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
)

server = app.server
init_db()

def sidebar(username: str):
    nav_items = [
        ("/rekomendasi", "Rekomendasi", "bi bi-stars"),
        ("/analisis", "Analisis Data", "bi bi-bar-chart"),
        ("/favorit", "Favorit Saya", "bi bi-heart"),
        ("/riwayat", "Riwayat", "bi bi-clock-history"),
    ]
    links = [
        dbc.NavLink(
            [html.I(className=icon, style={"marginRight": "8px"}), label],
            href=href,
            active="exact",
            className="sidebar-link",
        )
        for href, label, icon in nav_items
    ]
    return html.Div(
        [
            html.Div([
                html.H1("SmartMeal", className="sidebar-title"),
                html.P("Rekomendasi Menu Sehat", className="sidebar-sub"),
            ], className="sidebar-logo"),

            html.Div([
                html.Div(f"👤 {username}", className="sidebar-uname"),
                html.Div("Pengguna Terdaftar", className="sidebar-urole"),
            ], className="sidebar-user"),

            dbc.Nav(links, vertical=True, className="sidebar-nav"),

            html.Div([
                html.P("📦 499 menu halal"),
                html.P("🤖 K-Means · 4 cluster"),
                html.P("📚 PERKENI · Kemenkes · PERNEFRI · PERKI"),
            ], className="sb-info"),

            html.Div(
                dbc.Button("Keluar", id="btn-logout", color="danger",
                           outline=True, className="w-100"),
                className="sidebar-logout",
            ),
        ],
        className="sidebar",
    )

app.layout = html.Div([
    dcc.Store(id="store-user", storage_type="session"),
    dcc.Location(id="url", refresh=False),
    html.Div(id="main-content"),
])

@app.callback(
    Output("main-content", "children"),
    Input("store-user", "data"),
    Input("url", "pathname"),
)
def render_layout(user_data, pathname):
    if pathname == "/login":
        return dash.page_container

    if not user_data:
        return dash.page_registry["pages.login"]["layout"]()

    username = user_data.get("username", "User")
    return html.Div([
        sidebar(username),
        html.Div(dash.page_container, className="main-content"),
    ], className="app-shell")

@app.callback(
    Output("store-user", "data", allow_duplicate=True),
    Output("url", "pathname", allow_duplicate=True),
    Input("btn-logout", "n_clicks"),
    prevent_initial_call=True,
)
def logout(n):
    if n:
        return None, "/login"
    return dash.no_update, dash.no_update

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)