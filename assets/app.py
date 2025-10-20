import dash
from dash import dcc, html
import pandas as pd
import plotly.graph_objects as go

# ---------------- CONFIGURACIÓN ----------------
app = dash.Dash(__name__)
server = app.server

# ---------------- LECTURA DE DATOS ----------------
df = pd.read_csv("datos_proceso.csv")

# Tamaño de subgrupo (ajústalo si tus datos tienen otro tamaño)
n = 5  

# Agrupar los datos en subgrupos
subgrupos = [df.iloc[i:i+n]["Valor"].values for i in range(0, len(df), n)]
medias = [g.mean() for g in subgrupos]
rangos = [g.max() - g.min() for g in subgrupos]

# Cálculos de promedios
Xbar = sum(medias) / len(medias)
Rbar = sum(rangos) / len(rangos)

# Constantes del gráfico X̄-R (para n=5)
A2, D3, D4 = 0.577, 0, 2.114

# Límites de control
UCLx = Xbar + A2 * Rbar
LCLx = Xbar - A2 * Rbar
UCLR = D4 * Rbar
LCLR = D3 * Rbar

# ---------------- FIGURA DEL GRÁFICO R ----------------
fig_rango = go.Figure()

fig_rango.add_trace(go.Scatter(
    y=rangos, mode="lines+markers", name="Rango", line=dict(color="cornflowerblue")
))

fig_rango.add_hline(y=Rbar, line_dash="dot", line_color="green",
                    annotation_text="CL", annotation_position="right")

fig_rango.add_hline(y=UCLR, line_dash="dash", line_color="red",
                    annotation_text="UCL", annotation_position="right")

fig_rango.add_hline(y=LCLR, line_dash="dash", line_color="red",
                    annotation_text="LCL", annotation_position="right")

fig_rango.update_layout(
    title="Gráfico de Control R",
    xaxis_title="Subgrupo",
    yaxis_title="Rango",
    plot_bgcolor="#f9f9f9"
)

# ---------------- LAYOUT DE LA PÁGINA ----------------
app.layout = html.Div([
    html.H4("Gráficos de Control del Proceso", style={"margin": "20px"}),

    dcc.Tabs([
        dcc.Tab(label="Gráfico X̄-R", children=[
            html.Div([
                html.H5("Gráfico de Control R"),
                dcc.Graph(figure=fig_rango)
            ], style={"padding": "20px"})
        ]),
        dcc.Tab(label="Gráfico X-S", children=[
            html.P("Aquí puedes agregar el gráfico X-S más adelante.")
        ]),
        dcc.Tab(label="Indicadores de Capacidad", children=[
            html.P("Próximamente: Cp, Cpk, etc.")
        ]),
        dcc.Tab(label="Histograma del Proceso", children=[
            html.P("Aquí puedes colocar el histograma del proceso.")
        ]),
    ])
])

# ---------------- EJECUCIÓN ----------------
if __name__ == "__main__":
    app.run_server(debug=True)
