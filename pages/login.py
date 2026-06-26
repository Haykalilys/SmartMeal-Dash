import dash
from dash import html, dcc, Input, Output, State, callback
import dash_bootstrap_components as dbc
from modules.database import login, register

dash.register_page(__name__, path="/login", name="Login")


# =========================
# LAYOUT
# =========================
def layout():
    return html.Div([

        # MODE LOGIN / REGISTER
        dcc.Store(id="auth-mode", data="login"),

        # HEADER
        html.Div([
            html.H1("SmartMeal Health", className="login-title"),
            html.P(
                "Rekomendasi Menu Sehat Berbasis AI\nuntuk Penderita Penyakit Kronis",
                className="login-sub",
            ),
        ], className="login-logo"),

        # LOGIN FORM
        html.Div(
            id="login-form",
            className="login-box",
            children=[

                dbc.Input(
                    id="li-user",
                    placeholder="Username",
                    className="mb-3 mt-3"
                ),

                dbc.Input(
                    id="li-pass",
                    placeholder="Password",
                    type="password",
                    className="mb-3"
                ),

                dbc.Button(
                    "Masuk →",
                    id="btn-login",
                    color="success",
                    className="w-100"
                ),

                html.Div([
                    html.Span("Belum memiliki akun? "),
                    html.A(
                        "Register",
                        href="#",
                        id="link-to-reg",
                        style={
                            "color": "#0d6efd",
                            "textDecoration": "none",
                            "cursor": "pointer"
                        }
                    ),
                ], className="mt-3 text-center"),

            ]
        ),

        # REGISTER FORM
        html.Div(
            id="register-form",
            className="login-box",
            style={"display": "none"},
            children=[

                dbc.Input(
                    id="reg-user",
                    placeholder="Username baru",
                    className="mb-3 mt-3"
                ),

                dbc.Input(
                    id="reg-pass1",
                    placeholder="Password (min. 6 karakter)",
                    type="password",
                    className="mb-3"
                ),

                dbc.Input(
                    id="reg-pass2",
                    placeholder="Konfirmasi password",
                    type="password",
                    className="mb-3"
                ),

                dbc.Button(
                    "Buat Akun →",
                    id="btn-reg",
                    color="success",
                    className="w-100"
                ),

                html.Div([
                    html.Span("Sudah memiliki akun? "),
                    html.A(
                        "Login",
                        href="#",
                        id="link-to-login",
                        style={
                            "color": "#0d6efd",
                            "textDecoration": "none",
                            "cursor": "pointer"
                        }
                    ),
                ], className="mt-3 text-center"),

            ]
        ),

        # MESSAGE
        html.Div(id="auth-msg"),

        # REDIRECT
        dcc.Location(id="redirect-login"),

    ], className="login-wrap")


# =========================
# SWITCH LOGIN / REGISTER
# =========================
@callback(
    Output("login-form", "style"),
    Output("register-form", "style"),
    Output("auth-mode", "data"),

    Input("link-to-reg", "n_clicks"),
    Input("link-to-login", "n_clicks"),

    State("auth-mode", "data"),

    prevent_initial_call=True,
)
def switch_mode(n_reg, n_login, current_mode):

    ctx = dash.callback_context

    if not ctx.triggered:
        return {"display": "block"}, {"display": "none"}, "login"

    trigger = ctx.triggered[0]["prop_id"]

    if "link-to-reg" in trigger:
        return (
            {"display": "none"},
            {"display": "block"},
            "register"
        )

    return (
        {"display": "block"},
        {"display": "none"},
        "login"
    )


# =========================
# LOGIN
# =========================
@callback(
    Output("store-user", "data"),
    Output("redirect-login", "pathname"),
    Output("auth-msg", "children"),

    Input("btn-login", "n_clicks"),

    State("li-user", "value"),
    State("li-pass", "value"),

    prevent_initial_call=True,
)
def do_login(n, username, password):

    if not username or not password:
        return (
            dash.no_update,
            dash.no_update,
            dbc.Alert(
                "Username dan password wajib diisi.",
                color="danger"
            )
        )

    if login(username, password):
        return (
            {"username": username},
            "/rekomendasi",
            dash.no_update
        )

    return (
        dash.no_update,
        dash.no_update,
        dbc.Alert(
            "Username atau password salah.",
            color="danger"
        )
    )


# =========================
# REGISTER
# =========================
@callback(
    Output("auth-msg", "children", allow_duplicate=True),

    Input("btn-reg", "n_clicks"),

    State("reg-user", "value"),
    State("reg-pass1", "value"),
    State("reg-pass2", "value"),

    prevent_initial_call=True,
)
def do_register(n, username, p1, p2):

    if not username or not p1 or not p2:
        return dbc.Alert(
            "Semua field harus diisi.",
            color="danger"
        )

    if p1 != p2:
        return dbc.Alert(
            "Password tidak cocok.",
            color="danger"
        )

    ok, msg = register(username, p1)

    return dbc.Alert(
        msg + (" Silakan login." if ok else ""),
        color="success" if ok else "danger"
    )