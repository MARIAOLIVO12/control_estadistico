import os
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output, State, callback_context

# ---------------- CONFIGURACIÓN INICIAL ----------------
app = Dash(__name__)
server = app.server  # Necesario para despliegue

# Ruta del logo
logo_path = "assets/logo.png"  # Asegúrate que esté dentro de /assets

# ---------------- LAYOUT ----------------
app.layout = html.Div([
    html.Div([
        html.Img(src="/assets/logo.png", style={"width": "180px", "margin-bottom": "20px"}),
        html.H2("Control Estadístico de Procesos", style={"textAlign": "center", "color": "#003366"}),
    ], style={"textAlign": "center"}),

    html.Div([
        dcc.Upload(
            id="upload-data",
            children=html.Div([
                "Arrastra o selecciona un archivo CSV aquí"
            ]),
            style={
                "width": "60%",
                "height": "60px",
                "lineHeight": "60px",
                "borderWidth": "2px",
                "borderStyle": "dashed",
                "borderRadius": "10px",
                "textAlign": "center",
                "margin": "20px auto",
                "cursor": "pointer",
                "backgroundColor": "#f9f9f9"
            },
            multiple=False
        ),
        html.Div(id="file-name", style={"textAlign": "center", "color": "gray", "marginTop": "10px"})
    ]),

    html.Div(id="alerta", style={"textAlign": "center", "marginTop": "20px"}),

    html.Div([
        dcc.Graph(id="grafico-xr", style={"margin": "40px"}),
        dcc.Graph(id="grafico-xs", style={"margin": "40px"})
    ])
])

# ---------------- FUNCIONES AUXILIARES ----------------
def calcular_graficos(df):
    """
    Calcula medias, desviaciones estándar y límites de control.
    Genera los gráficos X-R y X-S con alertas visuales.
    """

    # Asumimos que cada columna es un subgrupo
    datos = pd.DataFrame()
    datos["Subgrupo"] = df.columns
    datos["Media"] = df.mean()
    datos["Rango"] = df.max() - df.min()
    datos["DesvEst"] = df.std()

    # Constantes para n=5 (puedes ajustar según tus datos)
    A2, D3, D4, B3, B4 = 0.577, 0, 2.114, 0, 2.089

    Xb = datos["Media"].mean()
    Rb = datos["Rango"].mean()
    Sb = datos["DesvEst"].mean()

    # Límites X-R
    UCLx = Xb + A2 * Rb
    LCLx = Xb - A2 * Rb
    UCLr = D4 * Rb
    LCLr = D3 * Rb

    # Límites X-S
    UCLs = B4 * Sb
    LCLs = B3 * Sb

    # Detección de puntos fuera de control
    datos["FueraControl_X"] = (datos["Media"] > UCLx) | (datos["Media"] < LCLx)
    datos["FueraControl_S"] = (datos["DesvEst"] > UCLs) | (datos["DesvEst"] < LCLs)

    fuera_x = datos[datos["FueraControl_X"]]
    fuera_s = datos[datos["FueraControl_S"]]

    # ---------------- GRÁFICO X̅-R ----------------
    fig_xr = go.Figure()

    # Línea de medias
    fig_xr.add_trace(go.Scatter(
        x=datos["Subgrupo"],
        y=datos["Media"],
        mode="lines+markers",
        name="Media",
        marker=dict(size=8, color="blue")
    ))

    # Puntos fuera de control
    fig_xr.add_trace(go.Scatter(
        x=fuera_x["Subgrupo"],
        y=fuera_x["Media"],
        mode="markers+text",
        name="Fuera de control",
        marker=dict(size=12, color="red", symbol="x"),
        text=["⚠" for _ in fuera_x["Media"]],
        textposition="top center"
    ))

    # Líneas de control
    fig_xr.add_hline(y=UCLx, line_dash="dash", line_color="red", annotation_text="UCL")
    fig_xr.add_hline(y=Xb, line_dash="dot", line_color="green", annotation_text="Media")
    fig_xr.add_hline(y=LCLx, line_dash="dash", line_color="red", annotation_text="LCL")

    fig_xr.update_layout(
        title="Gráfico X̅-R (Medias)",
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title="Estado",
    )

    # ---------------- GRÁFICO X̅-S ----------------
    fig_xs = go.Figure()

    fig_xs.add_trace(go.Scatter(
        x=datos["Subgrupo"],
        y=datos["DesvEst"],
        mode="lines+markers",
        name="Desv. Estándar",
        marker=dict(size=8, color="blue")
    ))

    fig_xs.add_trace(go.Scatter(
        x=fuera_s["Subgrupo"],
        y=fuera_s["DesvEst"],
        mode="markers+text",
        name="Fuera de control",
        marker=dict(size=12, color="red", symbol="x"),
        text=["⚠" for _ in fuera_s["DesvEst"]],
        textposition="top center"
    ))

    fig_xs.add_hline(y=UCLs, line_dash="dash", line_color="red", annotation_text="UCL")
    fig_xs.add_hline(y=Sb, line_dash="dot", line_color="green", annotation_text="Media")
    fig_xs.add_hline(y=LCLs, line_dash="dash", line_color="red", annotation_text="LCL")

    fig_xs.update_layout(
        title="Gráfico X̅-S (Desviaciones Estándar)",
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title="Estado",
    )

    # ---------------- MENSAJE DE ALERTA ----------------
    alerta_html = None
    if not fuera_x.empty or not fuera_s.empty:
        alerta_html = html.Div([
            html.H3("⚠ Se detectaron puntos fuera de control", style={"color": "red"})
        ])
    else:
        alerta_html = html.Div([
            html.H3(" Todos los puntos están bajo control", style={"color": "green"})
        ])

    return fig_xr, fig_xs, alerta_html


# ---------------- CALLBACK ----------------
@app.callback(
    [Output("grafico-xr", "figure"),
     Output("grafico-xs", "figure"),
     Output("alerta", "children"),
     Output("file-name", "children")],
    [Input("upload-data", "contents")],
    [State("upload-data", "filename")]
)
def actualizar_graficos(contents, filename):
    if contents is None:
        return go.Figure(), go.Figure(), "", ""

    import base64
    import io
    content_type, content_string = contents.split(',')
    decoded = base64.b64decode(content_string)
    df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))

    fig_xr, fig_xs, alerta_html = calcular_graficos(df)
    return fig_xr, fig_xs, alerta_html, f"Archivo cargado: {filename}"


# ---------------- MAIN ----------------
if __name__ == "__main__":
    app.run_server(debug=True)

