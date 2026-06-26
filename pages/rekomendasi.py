"""pages/rekomendasi.py — Halaman rekomendasi menu (Dash, tampilan premium)"""

import dash
from dash import html, dcc, Input, Output, State, callback, ALL, MATCH, ctx
import dash_bootstrap_components as dbc
import pandas as pd
from modules.preprocessing import load_data, normalize_data, hitung_bmi, kategori_bmi
from modules.clustering import train_kmeans
from modules.recommender import rekomendasi, rekomendasi_per_waktu
from modules.database import save_history, toggle_favorite, is_favorite

dash.register_page(__name__, path="/rekomendasi")

# ─── Load data & model sekali saja (module-level cache) ────
_df     = None
_kmeans = None

def get_resources():
    global _df, _kmeans
    if _df is None:
        _df = load_data("data/Dataset_Final_RefIndonesia.xlsx").fillna(0)
        X, _, _ = normalize_data(_df)
        _kmeans  = train_kmeans(X)
    return _df, _kmeans

LABEL_COLS = {
    "diabetes":    "label_diabetes",
    "hipertensi":  "label_hipertensi",
    "gagal ginjal":"label_gagal_ginjal",
    "jantung":     "label_jantung",
    "stroke":      "label_stroke",
}

# ─── Layout ────────────────────────────────────────────────
def layout():
    return html.Div([
        # Page header
        html.Div([
            html.H2("Rekomendasi Menu"),
            html.P("Masukkan data diri untuk mendapatkan rekomendasi menu sehat yang dipersonalisasi."),
        ], className="page-header"),

        # Input row
        dbc.Row([
            dbc.Col([
                dbc.Label("Berat Badan (kg)", className="form-label"),
                dbc.Input(id="input-berat", type="number", value=60, min=30, max=200, step=0.5,
                          placeholder="Berat (kg)"),
            ], md=4),
            dbc.Col([
                dbc.Label("Tinggi Badan (cm)", className="form-label"),
                dbc.Input(id="input-tinggi", type="number", value=165, min=100, max=230, step=0.5,
                          placeholder="Tinggi (cm)"),
            ], md=4),
            dbc.Col([
                dbc.Label("Kondisi Kesehatan", className="form-label"),
                dbc.Select(id="input-penyakit", options=[
                    {"label": p, "value": p.lower()}
                    for p in ["Tidak Ada Penyakit", "Diabetes", "Hipertensi",
                              "Gagal Ginjal", "Jantung", "Stroke"]
                ], value="tidak ada penyakit"),
            ], md=4),
        ], className="mb-4 g-3"),

        # BMI Panel
        html.Div(id="bmi-panel", className="mb-4"),

        # Action buttons


        dbc.Row([
            dbc.Col(dbc.Button(children=[html.I(className="bi bi-stars me-2"), "Generate Rekomendasi"], id="btn-gen",  color="success",
                               className="w-100"), md=8),
            dbc.Col(dbc.Button("Rencana Makan 1 Hari",  id="btn-plan", color="success",
                               outline=True, className="w-100"), md=4),
        ], className="mb-4 g-3"),

        # Stores
        dcc.Store(id="store-hasil"),

        # Results
        html.Div(id="hasil-panel"),

    ], className="page-body")


# ─── BMI Panel ─────────────────────────────────────────────
@callback(
    Output("bmi-panel", "children"),
    Input("input-berat",   "value"),
    Input("input-tinggi",  "value"),
    Input("input-penyakit","value"),
)
def update_bmi(berat, tinggi, penyakit):
    if not berat or not tinggi:
        return ""
    bmi = hitung_bmi(float(berat), float(tinggi) / 100)
    kat, warna, saran = kategori_bmi(bmi)
    return dbc.Row([
        dbc.Col(html.Div([
            html.Div("Indeks Massa Tubuh", className="bmi-label"),
            html.Div(f"{bmi:.1f}", className="bmi-num", style={"color": warna}),
            html.Div(kat, style={"color": warna, "fontWeight": 600, "fontSize": "13px", "marginTop": "6px"}),
        ], className="bmi-card"), md=3),
        dbc.Col(html.Div([
            html.Div("💡 Rekomendasi Pola Makan", className="info-label"),
            html.P(saran, className="info-text"),
            html.Hr(style={"margin": "12px 0"}),
            html.Span(f"⚖️ {berat} kg",   className="pill"),
            html.Span(f"📏 {tinggi} cm",   className="pill"),
            html.Span(f"🩺 {penyakit.title()}", className="pill"),
        ], className="info-box"), md=9),
    ], className="g-3")


# ─── Generate Rekomendasi ───────────────────────────────────
@callback(
    Output("hasil-panel", "children"),
    Input("btn-gen",  "n_clicks"),
    Input("btn-plan", "n_clicks"),
    State("input-berat",    "value"),
    State("input-tinggi",   "value"),
    State("input-penyakit", "value"),
    State("store-user",     "data"),
    prevent_initial_call=True,
)
def generate(n_gen, n_plan, berat, tinggi, penyakit, user_data):
    if not ctx.triggered_id or not berat or not tinggi:
        return dash.no_update

    df, _ = get_resources()
    bmi      = hitung_bmi(float(berat), float(tinggi) / 100)
    username = (user_data or {}).get("username", "guest")
    btn      = ctx.triggered_id

    if btn == "btn-gen":
        hasil, _ = rekomendasi(df, bmi, penyakit, top_n=10)
        cards_l = []
        cards_r = []
        for i, (_, row) in enumerate(hasil.iterrows()):
            card = food_card(row, f"rec_{i}", penyakit, username)
            (cards_l if i % 2 == 0 else cards_r).append(card)

        return html.Div([
            html.Div(className="section-divider"),
            html.Div([
                html.Span(f"✨ {len(hasil)} Menu Direkomendasikan", className="section-heading"),
                dbc.Badge(f"untuk {penyakit.title()}", color="success",
                          className="ms-2 badge-aman", style={"fontSize":"11px"}),
            ], className="mb-3"),
            dbc.Row([
                dbc.Col(cards_l, md=6),
                dbc.Col(cards_r, md=6),
            ], className="g-3"),
        ])

    if btn == "btn-plan":
        rencana, _ = rekomendasi_per_waktu(df, bmi, penyakit)
        sections = []
        for waktu, df_w in rencana.items():
            waktu_cards = [food_card(row, f"plan_{waktu}_{j}", penyakit, username)
                           for j, (_, row) in enumerate(df_w.iterrows())]
            sections.append(
                dbc.Card([
                    dbc.CardHeader(html.Strong(waktu, className="plan-header")),
                    dbc.CardBody(dbc.Row([
                        dbc.Col([c for i, c in enumerate(waktu_cards) if i % 2 == 0], md=6),
                        dbc.Col([c for i, c in enumerate(waktu_cards) if i % 2 != 0], md=6),
                    ], className="g-3")),
                ], className="mb-3", style={"border": "1px solid #E5E7EB", "borderRadius": "16px"})
            )

        return html.Div([
            html.Div(className="section-divider"),
            html.Div([
                html.Span("Rencana Makan Hari Ini", className="section-heading"),
            ], className="mb-3"),
            html.Div(sections),
        ])

    return dash.no_update


# ─── Helpers ───────────────────────────────────────────────
def badge_label(lbl_val):
    css = {
        "Aman":              "badge-aman",
        "Perlu Hati-hati":   "badge-hati",
        "Tidak Disarankan":  "badge-hindari",
    }.get(lbl_val, "badge-kat")
    ikon = {
        "Aman": "✓",
        "Perlu Hati-hati": "⚠",
        "Tidak Disarankan": "✗",
    }.get(lbl_val, "?")
    return dbc.Badge(f"{ikon} {lbl_val}", className=css)


def badge_sumber(sumber):
    if "Catering" in str(sumber):
        return dbc.Badge("🍽 Catering", className="badge-catering me-1")
    return dbc.Badge("📊 TKPI 2019", className="badge-tkpi me-1")


def gizi_bar_html(label, val, max_val, color):
    val = val or 0
    pct = min(100, round(val / max_val * 100)) if max_val > 0 else 0
    return html.Div([
        html.Div([
            html.Span(label),
            html.Span(html.B(f"{round(val,1)}")),
        ], className="gbar-top"),
        html.Div(
            html.Div(className="gbar-fill",
                     style={"width": f"{pct}%", "background": color}),
            className="gbar-bg"
        ),
    ], className="gbar-wrap")


def detail_panel(row, uid, penyakit):
    nama  = str(row.get("nama_menu", "-")).title()
    kal   = float(row.get("kalori",  0) or 0)
    prot  = float(row.get("protein", 0) or 0)
    karbo = float(row.get("karbo",   0) or 0)
    lemak = float(row.get("lemak",   0) or 0)
    gula  = float(row.get("gula",    0) or 0)
    nat   = float(row.get("natrium", 0) or 0)
    serat = float(row.get("serat",   0) or 0)
    sumber= str(row.get("sumber",    ""))
    kat   = str(row.get("kategori",  ""))
    sv    = str(row.get("serving_size", "75 g"))

    all_labels = {
        "🩸 Diabetes":    row.get("label_diabetes",    "-"),
        "❤️ Hipertensi":  row.get("label_hipertensi",  "-"),
        "🫘 Gagal Ginjal":row.get("label_gagal_ginjal","-"),
        "🫀 Jantung":     row.get("label_jantung",     "-"),
        "🧠 Stroke":      row.get("label_stroke",      "-"),
    }

    gizi_cells = [
        ("Kalori",      f"{round(kal)} kkal"),
        ("Karbohidrat", f"{round(karbo,1)} g"),
        ("Protein",     f"{round(prot,1)} g"),
        ("Lemak",       f"{round(lemak,1)} g"),
        ("Gula",        f"{round(gula,1)} g"),
        ("Natrium",     f"{round(nat)} mg"),
        ("Serat",       f"{round(serat,1)} g"),
        ("Sajian",      sv),
    ]

    return html.Div([
        # ── Informasi Lengkap ──
        html.Div("INFORMASI LENGKAP", className="detail-title"),
        html.Div([
            html.Div([html.Label("Nama Menu"), html.Span(nama)], className="info-grid-item"),
            html.Div([html.Label("Kategori"),  html.Span(kat)],  className="info-grid-item"),
            html.Div([html.Label("Sumber Data"), html.Span(sumber)], className="info-grid-item"),
            html.Div([html.Label("Serving Size"), html.Span(sv)], className="info-grid-item"),
        ], className="info-grid"),

        # ── Nilai Gizi ──
        html.Div("NILAI GIZI PER SAJIAN", className="detail-title"),
        html.Div([
            html.Div([
                html.Div(n, className="gizi-cell-label"),
                html.Div(v, className="gizi-cell-val"),
            ], className="gizi-cell")
            for n, v in gizi_cells
        ], className="gizi-grid"),

        # ── Label kesesuaian diet ──
        html.Div("LABEL KESESUAIAN DIET", className="detail-title"),
        html.Div([
            html.Div([
                html.Span(p, className="label-penyakit"),
                badge_label(str(l)),
            ], className="label-row")
            for p, l in all_labels.items()
        ]),

        html.Hr(style={"marginTop": "10px", "borderColor": "#E5E7EB"}),
        html.Div("Ref: PERKENI 2021 · Kemenkes 2021 · PERNEFRI · PERKI 2022 · Almatsier 2010",
                 style={"fontSize": "11px", "color": "#9CA3AF"}),
    ], className="detail-panel", id={"type": "detail-panel", "index": uid})


def food_card(row, uid, penyakit, username):
    nama   = str(row.get("nama_menu", "-")).title()
    kal    = float(row.get("kalori",  0) or 0)
    prot   = float(row.get("protein", 0) or 0)
    karbo  = float(row.get("karbo",   0) or 0)
    lemak  = float(row.get("lemak",   0) or 0)
    nat    = float(row.get("natrium", 0) or 0)
    sumber = str(row.get("sumber",    ""))
    kat    = str(row.get("kategori",  ""))

    lbl_col = LABEL_COLS.get(penyakit, "")
    lbl_val = str(row.get(lbl_col, "Aman")) if lbl_col else ""

    fav_now  = is_favorite(username, nama)
    fav_icon = "" if fav_now else ""

    return html.Div([
        dbc.Card([
            dbc.CardBody([
                # Title row
                html.Div([
                    html.Div([
                        html.Strong(f"🍽️ {nama}", className="card-title-text"),
                        badge_label(lbl_val) if lbl_val else "",
                    ], style={"display":"flex","alignItems":"center","gap":"8px","flexWrap":"wrap","marginBottom":"8px"}),
                    html.Div(fav_icon, style={"fontSize":"18px"}),
                ], style={"display":"flex","justifyContent":"space-between","alignItems":"flex-start"}),

                # Source + category badges
                html.Div([
                    badge_sumber(sumber),
                    dbc.Badge(kat, className="badge-kat"),
                ], className="mb-2"),

                # Pills
                html.Div([
                    html.Span(f"🔥 {round(kal)} kkal", className="pill"),
                    html.Span(f"🥩 P {round(prot,1)}g", className="pill"),
                    html.Span(f"🍞 K {round(karbo,1)}g", className="pill"),
                    html.Span(f"🧈 L {round(lemak,1)}g", className="pill"),
                    html.Span(f"🧂 Na {round(nat)}mg",   className="pill"),
                ], className="mb-3"),

                # Gizi bars
                gizi_bar_html("Kalori",  kal,   600, "#f97316"),
                gizi_bar_html("Protein", prot,   50, "#16a34a"),
                gizi_bar_html("Karbo",   karbo, 100, "#3b82f6"),
                gizi_bar_html("Lemak",   lemak,  40, "#f59e0b"),

                html.Hr(style={"margin":"12px 0","borderColor":"#F0F1F5"}),

                # Action buttons
                dbc.Row([
                    dbc.Col(dbc.Button([html.I(className="bi bi-info-circle me-1"), "Detail"], id={"type": "btn-detail", "index": uid},
                        className="btn-card w-100", size="sm", n_clicks=0,
                    ), width=4),
                    dbc.Col(dbc.Button(
                        [html.I(className=f"bi bi-heart{'-fill' if fav_now else ''} me-1"), "Hapus" if fav_now else "Favorit"],
                        id={"type": "btn-fav", "index": uid},
                        className="btn-card w-100", size="sm",
                    ), width=4),
                    dbc.Col(dbc.Button([html.I(className="bi bi-floppy me-1"), "Simpan"], id={"type": "btn-save", "index": uid},
                        className="btn-card w-100", size="sm",
                    ), width=4),
                ], className="g-2"),

                # Toast area
                html.Div(id={"type": "toast-area", "index": uid}),

                # Detail panel (hidden by default)
                dcc.Store(id={"type": "store-row",  "index": uid},
                          data={**row.to_dict(), "_penyakit": penyakit}),
                dcc.Store(id={"type": "store-open", "index": uid}, data=False),

                html.Div(id={"type": "detail-area", "index": uid}),
            ])
        ], className="food-card h-100"),
    ], className="mb-3")


# ─── Toggle Detail Panel ───────────────────────────────────
@callback(
    Output({"type": "detail-area", "index": MATCH}, "children"),
    Output({"type": "store-open",  "index": MATCH}, "data"),
    Output({"type": "btn-detail",  "index": MATCH}, "children"),
    Input({"type": "btn-detail",   "index": MATCH}, "n_clicks"),
    State({"type": "store-open",   "index": MATCH}, "data"),
    State({"type": "store-row",    "index": MATCH}, "data"),
    prevent_initial_call=True,
)
def toggle_detail(n_clicks, is_open, row_data):
    if not n_clicks:
        return dash.no_update, dash.no_update, dash.no_update
    row     = row_data or {}
    uid     = ctx.triggered_id["index"]
    penyakit= row.get("_penyakit", "tidak ada penyakit")
    new_open= not is_open
    panel   = detail_panel(row, uid, penyakit) if new_open else ""
    btn_lbl = "Tutup" if new_open else "Detail"
    return panel, new_open, btn_lbl


# ─── Save & Favorite callbacks ─────────────────────────────
@callback(
    Output({"type": "toast-area", "index": ALL}, "children"),
    Input({"type": "btn-save",    "index": ALL}, "n_clicks"),
    Input({"type": "btn-fav",     "index": ALL}, "n_clicks"),
    State({"type": "store-row",   "index": ALL}, "data"),
    State("store-user", "data"),
    prevent_initial_call=True,
)
def handle_card_btns(n_save, n_fav, row_data, user_data):
    import re
    if not ctx.triggered:
        return [dash.no_update] * len(n_save)

    outputs  = [dash.no_update] * len(n_save)
    prop_id  = ctx.triggered[0]["prop_id"]
    username = (user_data or {}).get("username", "guest")

    m = re.search(r'"index":"([^"]+)"', prop_id)
    if not m:
        return outputs
    idx_str = m.group(1)
    ids = [o["id"]["index"] for o in ctx.outputs_list]
    try:
        pos = ids.index(idx_str)
    except ValueError:
        return outputs

    row  = row_data[pos] or {}
    nama = str(row.get("nama_menu", "-")).title()

    if "btn-save" in prop_id:
        save_history(username, nama, row.get("_penyakit", ""), row.get("bmi", 0), row)
        outputs[pos] = dbc.Toast(
            f"'{nama}' disimpan ke riwayat",
            duration=2500, is_open=True, color="success",
            className="custom-toast", style={"marginTop": "8px"},
        )
    elif "btn-fav" in prop_id:
        added = toggle_favorite(username, nama)
        msg   = f"'{nama}' {' ditambahkan ke' if added else 'dihapus dari'} favorit"
        outputs[pos] = dbc.Toast(
            msg, duration=2500, is_open=True,
            color="success" if added else "warning",
            className="custom-toast", style={"marginTop": "8px"},
        )
    return outputs