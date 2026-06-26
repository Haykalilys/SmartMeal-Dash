"""pages/favorit.py — Halaman favorit"""

import dash
from dash import html, dcc, Input, Output, callback, State
import dash_bootstrap_components as dbc
from modules.database import get_favorites
from modules.preprocessing import load_data

dash.register_page(__name__, path="/favorit")

def layout():
    return html.Div([
        html.Div([
            html.H2("Favorit Saya"),
            html.P("Daftar menu yang Anda tandai sebagai favorit."),
        ], className="page-header"),
        html.Div(id="favorit-content"),
        dcc.Interval(id="fav-refresh", interval=1000, n_intervals=0, max_intervals=1),
    ], className="page-body")


@callback(
    Output("favorit-content","children"),
    Input("fav-refresh","n_intervals"),
    State("store-user","data"),
)
def load_favs(_, user_data):
    if not user_data:
        return dbc.Alert("Silakan login terlebih dahulu.", color="warning")

    username = user_data.get("username","guest")
    favs     = get_favorites(username)

    if not favs:
        return dbc.Alert("Belum ada favorit. Tambahkan dari halaman Rekomendasi.", color="info")

    df  = load_data("data/Dataset_Final_RefIndonesia.xlsx").fillna(0)
    favs_title = [f.title() for f in favs]
    df_fav = df[df["nama_menu"].str.title().isin(favs_title)]

    if df_fav.empty:
        return dbc.Alert("Menu favorit tidak ditemukan di dataset.", color="warning")

    cards = []
    for _, row in df_fav.iterrows():
        nama = str(row.get("nama_menu","-")).title()
        kal  = float(row.get("kalori",0) or 0)
        prot = float(row.get("protein",0) or 0)
        cards.append(dbc.Col(
            dbc.Card(dbc.CardBody([
                html.Strong(f"🍽️ {nama}", className="d-block mb-2"),
                html.Span(f"🔥 {round(kal)} kkal", className="pill"),
                html.Span(f"🥩 {round(prot,1)}g",  className="pill"),
            ]), className="food-card h-100"),
            md=6, className="mb-3",
        ))

    return [
        html.P(f"{len(df_fav)} menu favorit", className="mb-3"),
        dbc.Row(cards, className="g-3"),
    ]
