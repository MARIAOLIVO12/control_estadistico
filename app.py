import dash
from dash import dcc, html, Input, Output, State, dash_table
import plotly.express as px
import plotly.graph_objs as go
import pandas as pd
import numpy as np
import io, base64

# ---------------- CONFIGURACIÓN ----------------
external_css = ["https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css"]
app = dash.Dash(__name__, external_stylesheets=external_css)
app.title = "Control Estadístico - Universidad del Magdalena"

# Colores institucionales
COLOR_AZUL = "#003366"      # Azul institucional Unimagdalena
COLOR_AMARILLO = "#FDBB30"  # Amarillo de acento
COLOR_FONDO = "#f4f6fa"
COLOR_TEXTO = "#2b2b2b"

# ---------------- LAYOUT ----------------
app.layout = html.Div(
    style={
        "backgroundColor": COLOR_FONDO,
        "fontFamily": "Segoe UI, sans-serif",
        "minHeight": "100vh",
    },
    children=[
       # Barra superior institucional CENTRADA
html.Div(
    style={
        "backgroundColor": COLOR_AZUL,
        "color": "white",
        "padding": "20px",
        "display": "flex",
        "alignItems": "center",
        "justifyContent": "center",   # <-- CENTRAR TODO
        "flexDirection": "column",    # <-- APILAR EN COLUMNA
        "textAlign": "center",
        "boxShadow": "0 2px 8px rgba(0,0,0,0.2)",
        "borderBottom": f"5px solid {COLOR_AMARILLO}",
    },
    children=[
        html.Img(
            src="/assets/escudo_unimagdalena.png",
            style={"height": "80px", "objectFit": "contain", "marginBottom": "10px"},
        ),
        html.H3("UNIVERSIDAD DEL MAGDALENA", style={"margin": "0", "fontWeight": "bold"}),
        html.H5("Facultad de Ingeniería Industrial · Control Estadístico de Procesos",
                style={"margin": "0", "fontWeight": "300"}),
    ],
),


        # Contenedor principal
        html.Div(
            style={"padding": "30px 60px"},
            children=[
                html.H2("Aplicación de Gráficos de Control", style={"color": COLOR_AZUL, "marginBottom": "20px"}),

                # Sección de carga de datos
                html.H4("1. Carga de datos", style={"color": COLOR_TEXTO}),
                dcc.Upload(
                    id="upload-data",
                    children=html.Div("Arrastra o selecciona tu archivo CSV o Excel aquí"),
                    style={
                        "width": "100%",
                        "height": "70px",
                        "lineHeight": "70px",
                        "borderWidth": "2px",
                        "borderStyle": "dashed",
                        "borderColor": COLOR_AZUL,
                        "borderRadius": "12px",
                        "textAlign": "center",
                        "backgroundColor": "white",
                        "color": COLOR_AZUL,
                        "fontWeight": "500",
                    },
                    multiple=False,
                ),
                html.Div(id="output-data-upload", style={"marginTop": "20px"}),

                html.Hr(),

                # Configuración
                html.H4("2. Configuración del gráfico", style={"color": COLOR_TEXTO}),
                html.Div(
                    style={"display": "flex", "gap": "10px", "flexWrap": "wrap"},
                    children=[
                        dcc.Dropdown(id="columna-dato", placeholder="Selecciona la columna con los valores", style={"flex": "1"}),
                        dcc.Input(id="tamano-subgrupo", type="number", placeholder="Tamaño del subgrupo", min=2, step=1),
                        dcc.Input(id="limite_inferior", type="number", placeholder="Límite inferior (LSL)"),
                        dcc.Input(id="limite_superior", type="number", placeholder="Límite superior (USL)"),
                    ],
                ),
                html.Br(),
                html.Button(
                    "Generar gráficos",
                    id="boton-grafico",
                    n_clicks=0,
                    className="btn btn-primary",
                    style={"backgroundColor": COLOR_AZUL, "border": "none", "padding": "10px 25px", "borderRadius": "10px"},
                ),

                html.Div(id="alerta", style={"marginTop": "20px", "fontWeight": "bold"}),

                html.Br(),
                dcc.Tabs(
                    id="tabs",
                    value="tab1",
                    children=[
                        dcc.Tab(label="Gráfico X̅-R", value="tab1"),
                        dcc.Tab(label="Gráfico X–S", value="tab2"),
                        dcc.Tab(label="Indicadores de Capacidad", value="tab3"),
                        dcc.Tab(label="Histograma del Proceso", value="tab4"),
                    ],
                ),
                html.Div(id="tabs-content", style={"marginTop": "20px"}),
            ],
        ),

        # Pie de página institucional
        html.Footer(
            "© 2025 Universidad del Magdalena · Programa de Ingeniería Industrial",
            style={
                "textAlign": "center",
                "backgroundColor": COLOR_AZUL,
                "color": "white",
                "padding": "15px",
                "marginTop": "30px",
                "fontSize": "14px",
            },
        ),
    ],
)

# ---------------- FUNCIONES ----------------
def leer_archivo(contents, filename):
    if contents is None:
        return None
    content_type, content_string = contents.split(",")
    decoded = base64.b64decode(content_string)
    try:
        if "csv" in filename:
            df = pd.read_csv(io.StringIO(decoded.decode("utf-8")))
        elif "xls" in filename:
            df = pd.read_excel(io.BytesIO(decoded))
        else:
            return None
    except Exception as e:
        print(e)
        return None
    return df

def calcular_graficos(df, columna, n):
    subgrupos = [df[columna][i:i + n] for i in range(0, len(df), n)]
    medias = [grupo.mean() for grupo in subgrupos]
    rangos = [grupo.max() - grupo.min() for grupo in subgrupos]
    desvios = [grupo.std(ddof=1) for grupo in subgrupos]

    datos = pd.DataFrame({
        "Subgrupo": range(1, len(medias) + 1),
        "Media": medias,
        "Rango": rangos,
        "DesvEst": desvios,
    })

    Xb, Rb, Sb = np.mean(medias), np.mean(rangos), np.mean(desvios)
    A2, D3, D4, B3, B4 = 0.577, 0, 2.115, 0, 2.089  # Para n=5

    # Límites
    UCLx, LCLx = Xb + A2 * Rb, Xb - A2 * Rb
    UCLs, LCLs = B4 * Sb, B3 * Sb

    datos["FueraControl_X"] = (datos["Media"] > UCLx) | (datos["Media"] < LCLx)
    datos["FueraControl_S"] = (datos["DesvEst"] > UCLs) | (datos["DesvEst"] < LCLs)

    fig_xr = px.line(datos, x="Subgrupo", y="Media", markers=True,
                     color=datos["FueraControl_X"].map({True: "Fuera de control", False: "En control"}))
    fig_xr.update_layout(title="Gráfico X̅-R", plot_bgcolor="white", paper_bgcolor="white")
    fig_xr.add_hline(y=UCLx, line_dash="dash", line_color="red", annotation_text="UCL")
    fig_xr.add_hline(y=Xb, line_dash="dot", line_color="green", annotation_text="Media")
    fig_xr.add_hline(y=LCLx, line_dash="dash", line_color="red", annotation_text="LCL")

    fig_xs = px.line(datos, x="Subgrupo", y="DesvEst", markers=True,
                     color=datos["FueraControl_S"].map({True: "Fuera de control", False: "En control"}))
    fig_xs.update_layout(title="Gráfico X–S", plot_bgcolor="white", paper_bgcolor="white")
    fig_xs.add_hline(y=UCLs, line_dash="dash", line_color="red", annotation_text="UCL")
    fig_xs.add_hline(y=Sb, line_dash="dot", line_color="green", annotation_text="Promedio")
    fig_xs.add_hline(y=LCLs, line_dash="dash", line_color="red", annotation_text="LCL")

    return fig_xr, fig_xs, datos

def calcular_capacidad(df, columna, LSL, USL):
    media = df[columna].mean()
    sigma = df[columna].std(ddof=1)
    Cp = (USL - LSL) / (6 * sigma) if sigma != 0 else None
    Cpk = min((USL - media) / (3 * sigma), (media - LSL) / (3 * sigma)) if sigma != 0 else None
    return media, sigma, Cp, Cpk

# ---------------- CALLBACKS ----------------
@app.callback(
    Output("output-data-upload", "children"),
    Input("upload-data", "contents"),
    State("upload-data", "filename"),
)
def mostrar_datos(contents, filename):
    if contents is None:
        return html.Div("Esperando archivo...")
    df = leer_archivo(contents, filename)
    if df is not None:
        return html.Div([
            html.H5(f"Archivo cargado: {filename}", style={"color": COLOR_AZUL}),
            dash_table.DataTable(
                data=df.head().to_dict("records"),
                columns=[{"name": i, "id": i} for i in df.columns],
                page_size=5,
                style_table={"overflowX": "auto"},
            ),
            html.Div(f"Columnas detectadas: {', '.join(df.columns)}", style={"marginTop": "10px"})
        ])
    else:
        return html.Div("Error al leer el archivo")

@app.callback(
    Output("columna-dato", "options"),
    Input("upload-data", "contents"),
    State("upload-data", "filename")
)
def actualizar_columnas(contents, filename):
    if contents is None:
        return []
    df = leer_archivo(contents, filename)
    if df is not None:
        return [{"label": col, "value": col} for col in df.columns]
    return []

@app.callback(
    Output("tabs-content", "children"),
    Output("alerta", "children"),
    Input("boton-grafico", "n_clicks"),
    State("upload-data", "contents"),
    State("upload-data", "filename"),
    State("columna-dato", "value"),
    State("tamano-subgrupo", "value"),
    State("limite_inferior", "value"),
    State("limite_superior", "value"),
    Input("tabs", "value"),
)
def generar_graficos(n_clicks, contents, filename, columna, n, LSL, USL, tab):
    if n_clicks == 0 or contents is None or columna is None or n is None:
        return dash.no_update, ""
    df = leer_archivo(contents, filename)
    if df is None or columna not in df.columns:
        return dash.no_update, "Error en los datos."

    fig_xr, fig_xs, datos = calcular_graficos(df, columna, n)
    media, sigma, Cp, Cpk = (None,)*4
    if LSL is not None and USL is not None:
        media, sigma, Cp, Cpk = calcular_capacidad(df, columna, LSL, USL)

    mensaje = "Gráficos generados correctamente."
    if datos["FueraControl_X"].any() or datos["FueraControl_S"].any():
        mensaje = "Se detectaron puntos fuera de control."

    # Histograma
    histograma = go.Figure()
    histograma.add_trace(go.Histogram(x=df[columna], nbinsx=20, name="Datos"))
    if sigma and media:
        x_vals = np.linspace(df[columna].min(), df[columna].max(), 200)
        y_vals = len(df) * (x_vals[1] - x_vals[0]) * (1/(sigma*np.sqrt(2*np.pi))) * np.exp(-0.5*((x_vals-media)/sigma)**2)
        histograma.add_trace(go.Scatter(x=x_vals, y=y_vals, mode="lines", line=dict(color="red"), name="Curva normal"))
    histograma.update_layout(title="Histograma del proceso", xaxis_title=columna, yaxis_title="Frecuencia")

    if tab == "tab1":
        contenido = dcc.Graph(figure=fig_xr)
    elif tab == "tab2":
        contenido = dcc.Graph(figure=fig_xs)
    elif tab == "tab3":
        capaz = "El proceso ES CAPAZ." if Cpk and Cpk >= 1 else "El proceso NO es capaz."
        color = "green" if "ES" in capaz else "red"
        contenido = html.Div([
            html.H4("Indicadores de Capacidad del Proceso", style={"color": COLOR_AZUL}),
            html.P(f"Media: {media:.3f}" if media else "Media: No calculada"),
            html.P(f"Desviación estándar: {sigma:.3f}" if sigma else "Desv. estándar: No calculada"),
            html.P(f"Cp: {Cp:.3f}" if Cp else "Cp: No calculado"),
            html.P(f"Cpk: {Cpk:.3f}" if Cpk else "Cpk: No calculado"),
            html.H5(capaz, style={"color": color, "fontWeight": "bold", "marginTop": "15px"})
        ])
    else:
        contenido = dcc.Graph(figure=histograma)

    return contenido, mensaje

# ---------------- EJECUTAR ----------------
if __name__ == "__main__":
    app.run()
