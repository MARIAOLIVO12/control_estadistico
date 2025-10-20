import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ------------------- CONFIGURACIÓN -------------------
# Carga el archivo CSV
df = pd.read_csv("datos_proceso.csv")

# Verifica las primeras filas
print(df.head())

# Ajusta el nombre de la columna si es necesario
# (por ejemplo, si la columna se llama 'Mediciones', cámbiala aquí)
columna_datos = df.columns[0]
datos = df[columna_datos].dropna().values

# ------------------- PARÁMETROS -------------------
# Tamaño del subgrupo
n = 5  # cámbialo según tus datos (ej. 4, 5, etc.)

# Número de subgrupos
k = int(len(datos) / n)

# Divide los datos en subgrupos
subgrupos = np.array_split(datos[:k*n], k)

# Calcula medias y rangos
xbar = np.array([np.mean(s) for s in subgrupos])
R = np.array([np.max(s) - np.min(s) for s in subgrupos])

# ------------------- CÁLCULOS DE LÍMITES -------------------
# Promedios generales
Xbar_prom = np.mean(xbar)
Rbar = np.mean(R)

# Constantes de control según n
# (fuente: estándar de Shewhart)
constantes = {
    2: {'A2': 1.880, 'D3': 0,     'D4': 3.267},
    3: {'A2': 1.023, 'D3': 0,     'D4': 2.574},
    4: {'A2': 0.729, 'D3': 0,     'D4': 2.282},
    5: {'A2': 0.577, 'D3': 0,     'D4': 2.114},
    6: {'A2': 0.483, 'D3': 0,     'D4': 2.004},
    7: {'A2': 0.419, 'D3': 0.076, 'D4': 1.924},
    8: {'A2': 0.373, 'D3': 0.136, 'D4': 1.864},
    9: {'A2': 0.337, 'D3': 0.184, 'D4': 1.816},
    10:{'A2': 0.308, 'D3': 0.223, 'D4': 1.777}
}

A2 = constantes[n]['A2']
D3 = constantes[n]['D3']
D4 = constantes[n]['D4']

# Límites X̄
UCLx = Xbar_prom + A2 * Rbar
LCLx = Xbar_prom - A2 * Rbar

# Límites R
UCLR = D4 * Rbar
LCLR = D3 * Rbar

# ------------------- GRAFICAR -------------------

# --- Gráfico X̄ ---
fig1 = go.Figure()
fig1.add_trace(go.Scatter(y=xbar, mode='lines+markers', name='Media de subgrupo'))
fig1.add_hline(y=UCLx, line=dict(color='red', dash='dash'), annotation_text='UCL')
fig1.add_hline(y=Xbar_prom, line=dict(color='green', dash='dot'), annotation_text='CL')
fig1.add_hline(y=LCLx, line=dict(color='red', dash='dash'), annotation_text='LCL')
fig1.update_layout(title='Gráfico de Control X̄', xaxis_title='Subgrupo', yaxis_title='Media')

# --- Gráfico R ---
fig2 = go.Figure()
fig2.add_trace(go.Scatter(y=R, mode='lines+markers', name='Rango de subgrupo'))
fig2.add_hline(y=UCLR, line=dict(color='red', dash='dash'), annotation_text='UCL')
fig2.add_hline(y=Rbar, line=dict(color='green', dash='dot'), annotation_text='CL')
fig2.add_hline(y=LCLR, line=dict(color='red', dash='dash'), annotation_text='LCL')
fig2.update_layout(title='Gráfico de Control R', xaxis_title='Subgrupo', yaxis_title='Rango')

fig1.show()
fig2.show()

# ------------------- RESULTADOS -------------------
print("=== Resultados ===")
print(f"Promedio de medias (X̄): {Xbar_prom:.3f}")
print(f"Promedio de rangos (R̄): {Rbar:.3f}")
print(f"Límites X̄ → LCL={LCLx:.3f}, CL={Xbar_prom:.3f}, UCL={UCLx:.3f}")
print(f"Límites R → LCL={LCLR:.3f}, CL={Rbar:.3f}, UCL={UCLR:.3f}")
