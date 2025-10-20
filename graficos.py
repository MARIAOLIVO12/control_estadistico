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
                "Arrastra o selecciona un archivo CSV o Excel aquí"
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
    try:
        # Limpiar el dataframe: eliminar filas y columnas completamente vacías
        df = df.dropna(how='all', axis=0).dropna(how='all', axis=1)
        
        # Seleccionar SOLO columnas numéricas (excluye Hora, Subgrupos, etc.)
        df_numeric = df.select_dtypes(include=['number'])
        
        # Si no hay columnas numéricas, intentar convertir todas las columnas posibles
        if df_numeric.empty:
            for col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            df_numeric = df.select_dtypes(include=['number'])
        
        # Eliminar columnas que claramente son identificadores
        cols_to_drop = []
        for col in df_numeric.columns:
            col_lower = str(col).lower()
            if any(word in col_lower for word in ['subgrupo', 'hora', 'tiempo', 'id', 'muestra']):
                cols_to_drop.append(col)
        
        if cols_to_drop:
            df_numeric = df_numeric.drop(columns=cols_to_drop)
        
        # Verificar que hay datos numéricos
        if df_numeric.empty or len(df_numeric.columns) == 0:
            raise ValueError("No se encontraron columnas numéricas válidas en el archivo. Asegúrate de que el archivo contenga datos numéricos.")
        
        # IMPORTANTE: Cada FILA es un subgrupo (no columna)
        # Calcular estadísticos por fila
        datos = pd.DataFrame()
        datos["Subgrupo"] = range(1, len(df_numeric) + 1)
        datos["Media"] = df_numeric.mean(axis=1)  # Promedio por fila
        datos["Rango"] = df_numeric.max(axis=1) - df_numeric.min(axis=1)  # Rango por fila
        datos["DesvEst"] = df_numeric.std(axis=1)  # Desviación estándar por fila
        
        # Eliminar filas con valores NaN
        datos = datos.dropna()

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
        if not fuera_x.empty:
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

        if not fuera_s.empty:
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
                html.H3("⚠ Se detectaron puntos fuera de control", style={"color": "red"}),
                html.P(f"Puntos fuera en gráfico X̅: {len(fuera_x)}", style={"color": "red"}),
                html.P(f"Puntos fuera en gráfico S: {len(fuera_s)}", style={"color": "red"})
            ])
        else:
            alerta_html = html.Div([
                html.H3("✓ Todos los puntos están bajo control", style={"color": "green"})
            ])

        return fig_xr, fig_xs, alerta_html, None

    except Exception as e:
        # Si hay error, devolver gráficos vacíos y mensaje de error
        error_msg = html.Div([
            html.H3("⚠ Error al procesar los datos", style={"color": "red"}),
            html.P(f"Detalle: {str(e)}", style={"color": "gray", "fontSize": "14px"}),
            html.P("Asegúrate de que el archivo CSV contenga columnas numéricas válidas.", 
                   style={"color": "gray", "fontSize": "12px"})
        ])
        return go.Figure(), go.Figure(), error_msg, str(e)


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

    try:
        import base64
        import io
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        
        # Determinar el tipo de archivo y leer apropiadamente
        if filename.endswith('.csv'):
            # Leer CSV
            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
        elif filename.endswith(('.xlsx', '.xls')):
            # Leer Excel
            try:
                df = pd.read_excel(io.BytesIO(decoded), engine='openpyxl')
            except ImportError:
                error_msg = html.Div([
                    html.H3("⚠ Error: Librería no disponible", style={"color": "red"}),
                    html.P("Para leer archivos Excel, instala: pip install openpyxl", 
                           style={"color": "gray", "fontSize": "14px"})
                ])
                return go.Figure(), go.Figure(), error_msg, f"❌ Error: {filename}"
            except Exception as e:
                # Intentar con xlrd para archivos .xls antiguos
                try:
                    df = pd.read_excel(io.BytesIO(decoded), engine='xlrd')
                except:
                    error_msg = html.Div([
                        html.H3("⚠ Error al leer archivo Excel", style={"color": "red"}),
                        html.P(f"Detalle: {str(e)}", style={"color": "gray", "fontSize": "14px"}),
                        html.P("Intenta convertir el archivo a CSV o verifica que no esté corrupto.", 
                               style={"color": "gray", "fontSize": "12px"})
                    ])
                    return go.Figure(), go.Figure(), error_msg, f"❌ Error: {filename}"
        else:
            error_msg = html.Div([
                html.H3("⚠ Formato no soportado", style={"color": "red"}),
                html.P("Solo se aceptan archivos .csv, .xlsx o .xls", 
                       style={"color": "gray", "fontSize": "14px"})
            ])
            return go.Figure(), go.Figure(), error_msg, f"❌ Formato no válido: {filename}"
        
        # Detectar y eliminar la fila de encabezados secundarios (X1, X2, X3, etc.)
        # Si la primera fila contiene valores como "X1", "X2", saltarla
        first_row_values = df.iloc[0].astype(str).str.strip()
        if any(val.upper().startswith('X') and val[1:].isdigit() for val in first_row_values if pd.notna(val)):
            df = df.iloc[1:]  # Saltar la primera fila
            df = df.reset_index(drop=True)
        
        # Convertir columnas numéricas (forzar conversión)
        for col in df.columns:
            try:
                df[col] = pd.to_numeric(df[col], errors='ignore')
            except:
                pass

        fig_xr, fig_xs, alerta_html, error = calcular_graficos(df)
        
        if error:
            return fig_xr, fig_xs, alerta_html, f"Error en archivo: {filename}"
        else:
            return fig_xr, fig_xs, alerta_html, f"✓ Archivo cargado: {filename}"
    
    except Exception as e:
        error_msg = html.Div([
            html.H3("⚠ Error al cargar el archivo", style={"color": "red"}),
            html.P(f"Detalle: {str(e)}", style={"color": "gray", "fontSize": "14px"})
        ])
        return go.Figure(), go.Figure(), error_msg, f"❌ Error: {filename}"


# ---------------- MAIN ----------------
if __name__ == "__main__":
    app.run(debug=True)