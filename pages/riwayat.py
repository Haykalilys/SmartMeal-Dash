"""pages/riwayat.py — Halaman riwayat"""

import dash
from dash import html, dcc, Input, Output, callback, State
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
from modules.database import get_history

dash.register_page(__name__, path="/riwayat")

PL = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#F9FAFB",
          font=dict(family="DM Sans", color="#374151"),
          title_font=dict(family="Lora", size=15, color="#111827"),
          margin=dict(t=50,b=30,l=20,r=20))

def layout():
    return html.Div([
        html.Div([
            html.H2("Riwayat Saya"),
            html.P("Menu yang pernah Anda simpan dari hasil rekomendasi."),
        ], className="page-header"),
        html.Div(id="riwayat-content"),
        dcc.Interval(id="riwayat-refresh", interval=1000, n_intervals=0, max_intervals=1),
    ], className="page-body")


@callback(
    Output("riwayat-content","children"),
    Input("riwayat-refresh","n_intervals"),
    State("store-user","data"),
)
def load_riwayat(_, user_data):
    if not user_data:
        return dbc.Alert("Silakan login terlebih dahulu.", color="warning")

    username = user_data.get("username","guest")
    rows     = get_history(username, limit=50)

    if not rows:
        return dbc.Alert("Belum ada riwayat. Klik Simpan pada kartu menu untuk mencatat.", color="info")

    df_h = pd.DataFrame(rows)

    avg_kal = df_h["kalori"].mean() if "kalori" in df_h else 0
    top_p   = df_h["penyakit"].mode()[0].title() if "penyakit" in df_h and len(df_h) > 0 else "-"

    metrics = dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([html.Div("Total Tersimpan",   className="metric-label"), html.Div(len(df_h),          className="metric-val")])), md=4),
        dbc.Col(dbc.Card(dbc.CardBody([html.Div("Rata-rata Kalori",  className="metric-label"), html.Div(f"{avg_kal:.0f} kkal",className="metric-val")])), md=4),
        dbc.Col(dbc.Card(dbc.CardBody([html.Div("Kondisi Terbanyak", className="metric-label"), html.Div(top_p,               className="metric-val")])), md=4),
    ], className="g-3 mb-4")

    show_cols = [c for c in ["nama_menu","penyakit","bmi","kalori","protein","karbo","lemak","timestamp"] if c in df_h.columns]
    rename    = {"nama_menu":"Menu","penyakit":"Penyakit","bmi":"BMI",
                 "kalori":"Kalori","protein":"Protein","karbo":"Karbo","lemak":"Lemak","timestamp":"Waktu"}
    table = dbc.Table.from_dataframe(
        df_h[show_cols].rename(columns=rename),
        striped=True, bordered=True, hover=True, responsive=True, size="sm",
    )

    charts = []
    if "kalori" in df_h.columns and len(df_h) >= 3:
        df_plot = df_h.head(20)[::-1].reset_index(drop=True)
        fig = px.line(df_plot, y="kalori", markers=True,
                      title="Tren Kalori (20 Entri Terakhir)",
                      color_discrete_sequence=["#16a34a"],
                      labels={"kalori":"Kalori (kkal)","index":"Urutan"})
        fig.update_layout(**PL)
        fig.update_traces(line_width=2.5, marker_size=7)
        charts.append(dcc.Graph(figure=fig))

    return [metrics, table] + charts
