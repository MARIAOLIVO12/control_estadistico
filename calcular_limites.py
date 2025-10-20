import pandas as pd
import numpy as np

# --- CONFIGURACIÓN ---
archivo = "datos_proceso.csv"   # Debe estar en la misma carpeta
columna = "Mediciones"
n = 5  # tamaño del subgrupo

# --- LECTURA Y CÁLCULOS ---
df = pd.read_csv(archivo)
subgrupos = [df[columna][i:i + n] for i in range(0, len(df), n)]

medias = [g.mean() for g in subgrupos]
rangos = [g.max() - g.min() for g in subgrupos]

Xb = np.mean(medias)
Rb = np.mean(rangos)

A2, D3, D4 = 0.577, 0, 2.115  # constantes para n=5
UCLx, LCLx = Xb + A2 * Rb, Xb - A2 * Rb
UCLr, LCLr = D4 * Rb, D3 * Rb

print("=== GRÁFICO X̄ ===")
print(f"Media del proceso (CL): {Xb:.3f}")
print(f"Rango promedio (R̄): {Rb:.3f}")
print(f"UCLx = {UCLx:.3f}")
print(f"LCLx = {LCLx:.3f}")

print("\n=== GRÁFICO R ===")
print(f"UCLr = {UCLr:.3f}")
print(f"LCLr = {LCLr:.3f}")

# --- DETECCIÓN DE PUNTOS FUERA DE CONTROL ---
fuera_x = [i+1 for i, m in enumerate(medias) if m > UCLx or m < LCLx]
fuera_r = [i+1 for i, r in enumerate(rangos) if r > UCLr or r < LCLr]

print("\nSubgrupos fuera de control (X̄):", fuera_x if fuera_x else "Ninguno")
print("Subgrupos fuera de control (R):", fuera_r if fuera_r else "Ninguno")
