"""pages/analisis.py — Halaman analisis dataset"""

import dash
from dash import html, dcc, Input, Output, callback
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from modules.preprocessing import load_data, normalize_data
from modules.clustering import train_kmeans
from modules.evaluation import evaluate_classification

dash.register_page(__name__, path="/analisis")

_df = _kmeans = _gizi_cols = None


# =====================================================
# LOAD RESOURCE
# =====================================================
def get_resources():
    global _df, _kmeans, _gizi_cols

    if _df is None:
        _df = load_data("data/Dataset_Final_RefIndonesia.xlsx").fillna(0)

        X, _, _gizi_cols = normalize_data(_df)

        _kmeans = train_kmeans(X)

    return _df, _kmeans, _gizi_cols


# =====================================================
# GLOBAL PLOT STYLE
# =====================================================
PL = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="#F9FAFB",
    font=dict(
        family="DM Sans",
        color="#374151"
    ),
    title_font=dict(
        family="Lora",
        size=16,
        color="#111827"
    ),
    margin=dict(
        t=50,
        b=30,
        l=20,
        r=20
    ),
)


# =====================================================
# LAYOUT
# =====================================================
def layout():

    df, km, gizi_cols = get_resources()

    m1 = len(df)

    m2 = int(
        (df["sumber"] == "MyMeal Catering").sum()
    )

    m3 = int(
        (df["sumber"] != "MyMeal Catering").sum()
    )

    m4 = f"{df['kalori'].mean():.0f} kkal"

    return html.Div([

        # HEADER
        html.Div([
            html.H2("Analisis Dataset"),
            html.P(
                "Eksplorasi distribusi gizi, cluster K-Means, dan label penyakit."
            ),
        ], className="page-header"),

        # METRIC
        dbc.Row([

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Total Menu",
                            className="metric-label"
                        ),
                        html.Div(
                            f"{m1:,}",
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Sumber Catering",
                            className="metric-label"
                        ),
                        html.Div(
                            m2,
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Sumber TKPI",
                            className="metric-label"
                        ),
                        html.Div(
                            m3,
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Rata-rata Kalori",
                            className="metric-label"
                        ),
                        html.Div(
                            m4,
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

        ], className="g-3 mb-4"),

        # TAB BUTTON
        html.Div([

            dbc.Button(
                "Distribusi Gizi",
                id="tab-btn-1",
                color="success",
                outline=True,
                className="me-2 mb-2"
            ),

            dbc.Button(
                "Cluster K-Means",
                id="tab-btn-2",
                color="success",
                outline=True,
                className="me-2 mb-2"
            ),

            dbc.Button(
                "Label Penyakit",
                id="tab-btn-3",
                color="success",
                outline=True,
                className="me-2 mb-2"
            ),

            dbc.Button(
                "Telusuri Data",
                id="tab-btn-4",
                color="success",
                outline=True,
                className="me-2 mb-2"
            ),

            dbc.Button(
                "Scoring Model",
                id="tab-btn-5",
                color="success",
                outline=True,
                className="mb-2"
            ),

        ], className="mb-4"),

        # TAB CONTENT
        html.Div(id="analisis-content")

    ], className="page-body")


# =====================================================
# SWITCH TAB
# =====================================================
@callback(
    Output("analisis-content", "children"),

    Input("tab-btn-1", "n_clicks"),
    Input("tab-btn-2", "n_clicks"),
    Input("tab-btn-3", "n_clicks"),
    Input("tab-btn-4", "n_clicks"),
    Input("tab-btn-5", "n_clicks"),
)
def switch_tab(b1, b2, b3, b4, b5):

    ctx = dash.callback_context

    df, km, gizi_cols = get_resources()

    if not ctx.triggered:
        return tab_distribusi(df, gizi_cols)

    btn = ctx.triggered[0]["prop_id"]

    if "tab-btn-2" in btn:
        return tab_cluster(df, km)

    if "tab-btn-3" in btn:
        return tab_label(df)

    if "tab-btn-4" in btn:
        return tab_telusuri(df)

    if "tab-btn-5" in btn:
        return tab_scoring()

    return tab_distribusi(df, gizi_cols)


# =====================================================
# DISTRIBUSI
# =====================================================
def tab_distribusi(df, gizi_cols):

    avail = [c for c in gizi_cols if c in df.columns]

    cats = avail[:5]

    c_avg = [
        df[df["sumber"] == "MyMeal Catering"][c].mean()
        for c in cats
    ]

    t_avg = [
        df[df["sumber"] != "MyMeal Catering"][c].mean()
        for c in cats
    ]

    radar = go.Figure()

    radar.add_trace(
        go.Scatterpolar(
            r=c_avg,
            theta=cats,
            fill="toself",
            name="Catering",
            line_color="#16a34a"
        )
    )

    radar.add_trace(
        go.Scatterpolar(
            r=t_avg,
            theta=cats,
            fill="toself",
            name="TKPI 2019",
            line_color="#3b82f6"
        )
    )

    radar.update_layout(
        polar=dict(bgcolor="#F9FAFB"),
        title="Profil Gizi: Catering vs TKPI",
        **PL
    )

    return html.Div([

        dbc.Select(
            id="dist-col",
            options=[
                {"label": c, "value": c}
                for c in avail
            ],
            value=avail[0],
            className="mb-3"
        ),

        dcc.Graph(id="dist-hist"),

        dcc.Graph(figure=radar),

    ])


@callback(
    Output("dist-hist", "figure"),
    Input("dist-col", "value")
)
def update_hist(col):

    df, _, _ = get_resources()

    if col not in df.columns:
        return {}

    fig = px.histogram(
        df[df[col] > 0],
        x=col,
        nbins=40,
        color_discrete_sequence=["#16a34a"],
        title=f"Distribusi {col.title()}",
        labels={col: col.title()}
    )

    fig.update_layout(**PL)

    return fig


# =====================================================
# CLUSTER
# =====================================================
def tab_cluster(df, km):

    df_c = df.copy()

    df_c["cluster"] = km.labels_

    vc = (
        df_c["cluster"]
        .value_counts()
        .sort_index()
        .reset_index()
    )

    vc.columns = ["Cluster", "Jumlah"]

    scatter = px.scatter(
        df_c[df_c["kalori"] > 0],
        x="kalori",
        y="protein",
        color="cluster",
        hover_data=["nama_menu"],
        title="Sebaran Cluster"
    )

    scatter.update_layout(**PL)

    bar = px.bar(
        vc,
        x="Cluster",
        y="Jumlah",
        title="Jumlah Menu per Cluster"
    )

    bar.update_layout(**PL)

    return html.Div([

        dbc.Alert(
            "K-Means 5 cluster berdasarkan profil nutrisi.",
            color="info",
            className="mb-3"
        ),

        dcc.Graph(figure=scatter),

        dcc.Graph(figure=bar),

    ])


# =====================================================
# LABEL
# =====================================================
def tab_label(df):

    opts = {
        "🩸 Diabetes": "label_diabetes",
        "❤️ Hipertensi": "label_hipertensi",
        "🫘 Gagal Ginjal": "label_gagal_ginjal",
        "🫀 Jantung": "label_jantung",
        "🧠 Stroke": "label_stroke",
    }

    return html.Div([

        dbc.Select(
            id="lbl-sel",
            options=[
                {"label": k, "value": v}
                for k, v in opts.items()
            ],
            value="label_diabetes",
            className="mb-3"
        ),

        dcc.Graph(id="lbl-pie"),

    ])


@callback(
    Output("lbl-pie", "figure"),
    Input("lbl-sel", "value")
)
def update_pie(col):

    df, _, _ = get_resources()

    if col not in df.columns:
        return {}

    vc2 = df[col].value_counts().reset_index()

    vc2.columns = ["Label", "Jumlah"]

    fig = px.pie(
        vc2,
        values="Jumlah",
        names="Label",
        hole=0.44
    )

    fig.update_layout(**PL)

    return fig


# =====================================================
# SEARCH
# =====================================================
def tab_telusuri(df):

    return html.Div([

        dbc.Input(
            id="search-q",
            placeholder="🔍 Cari menu...",
            className="mb-3"
        ),

        html.Div(id="search-table"),

    ])


@callback(
    Output("search-table", "children"),
    Input("search-q", "value")
)
def search_table(q):

    df, _, _ = get_resources()

    df_s = df.copy()

    if q:
        df_s = df_s[
            df_s["nama_menu"]
            .str.lower()
            .str.contains(q.lower(), na=False)
        ]

    cols = [
        c for c in [
            "nama_menu",
            "kategori",
            "sumber",
            "kalori",
            "protein",
            "karbo",
            "lemak"
        ]
        if c in df_s.columns
    ]

    rows = df_s[cols].head(100).to_dict("records")

    table = dbc.Table(

        [html.Thead(
            html.Tr([html.Th(c) for c in cols])
        )]

        +

        [html.Tbody([
            html.Tr([
                html.Td(r.get(c, ""))
                for c in cols
            ])
            for r in rows
        ])],

        bordered=True,
        hover=True,
        responsive=True,
        size="sm",
        striped=True,
    )

    return [
        table,
        html.Caption(
            f"Menampilkan {min(100, len(df_s))} dari {len(df_s)} data"
        )
    ]


# =====================================================
# SCORING
# =====================================================
def tab_scoring():

    y_true = [1, 0, 1, 1, 0, 1]

    y_pred = [1, 0, 0, 1, 0, 1]

    h = evaluate_classification(
        y_true,
        y_pred,
        average="binary"
    )

    return html.Div([

        html.H5(
            "Scoring Model",
            className="mb-3"
        ),

        dbc.Row([

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Accuracy",
                            className="metric-label"
                        ),
                        html.Div(
                            f"{h['accuracy']:.2f}",
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Precision",
                            className="metric-label"
                        ),
                        html.Div(
                            f"{h['precision']:.2f}",
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "Recall",
                            className="metric-label"
                        ),
                        html.Div(
                            f"{h['recall']:.2f}",
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

            dbc.Col(
                dbc.Card(
                    dbc.CardBody([
                        html.Div(
                            "F1 Score",
                            className="metric-label"
                        ),
                        html.Div(
                            f"{h['f1_score']:.2f}",
                            className="metric-val"
                        )
                    ])
                ),
                md=3
            ),

        ], className="g-3 mb-3"),

        html.Pre(
            h["report"],
            className="score-report"
        ),

    ])