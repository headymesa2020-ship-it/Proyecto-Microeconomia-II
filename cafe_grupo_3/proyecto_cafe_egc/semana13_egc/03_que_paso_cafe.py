# %% [markdown]
# # Semana 13 · Paso 3 (versión CAFÉ): ¿qué predijo el modelo y qué pasó en Colombia?
#
# Microeconomía II · UNAL · 2026-II · Prof. Hernando Hernández Lasso
# Adaptación del kit: bonanza cafetera 2023-2025 y "enfermedad holandesa".
#
# **Datos.**
# - DANE, PIB por el enfoque de la producción, series encadenadas de volumen, año de referencia
#   2015 (`anex-ProduccionConstantes-IIItrim2026.xlsx`, **Cuadro 3**: 61 actividades, trae el café
#   por separado: 003 cultivo y 029 elaboración de productos de café):
#   https://www.dane.gov.co/index.php/estadisticas-por-tema/cuentas-nacionales/cuentas-nacionales-trimestrales/pib-informacion-tecnica
# - Precio externo del café, exportaciones de café y TRM: `datos/cafe/series_cafe.csv`
#   (lo produce el paso 0; ya viene incluido).
#
# **Cómo comparar.** Igual que en el kit: crecimiento de cada sector MENOS el de toda la economía.
# Advertencia técnica: las series encadenadas no son aditivas; sumar o restar sectores es una aproximación.

# %% Librerías y rutas
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 14)
import openpyxl
import matplotlib.pyplot as plt


def carpeta_datos() -> Path:
    try:
        inicio = [Path(__file__).resolve().parent]
    except NameError:
        inicio = []
    inicio.append(Path.cwd())
    for base in inicio:
        for p in [base, *base.parents]:
            if (p / "datos").is_dir():
                return p / "datos"
    raise FileNotFoundError("No encuentro la carpeta 'datos'. Abra la carpeta 'Laboratorio' en Positron.")


DATOS = carpeta_datos()
FIGURAS = DATOS.parent / "figuras"
FIGURAS.mkdir(exist_ok=True)
ANIO_INI, ANIO_FIN = "2023", "2025"      # mismos años que el choque del paso 2

# %% Leer el PIB trimestral por actividad (Cuadro 3) y sumarlo por años
def pib_cuadro3(ruta: Path, trimestres=("I", "II", "III", "IV")) -> pd.DataFrame:
    """Suma, para cada año, los trimestres pedidos. Solo deja años que tienen todos esos trimestres.
    Índice: letra de la sección (p. ej. 'A'), código de la división (p. ej. '003') o el nombre del total."""
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    filas = [list(r) for r in wb["Cuadro 3"].iter_rows(values_only=True)]
    anios, actual = [], None
    for y, q in zip(filas[11], filas[12]):
        if y is not None and str(y).strip()[:4].isdigit():
            actual = str(y).strip()[:4]
        anios.append(actual if q in trimestres else None)
    datos = {}
    for f in filas[14:]:
        concepto = str(f[3]).strip() if f[3] is not None else ""
        clave = str(f[2] or f[1] or "").strip() or concepto
        serie = {}
        for i, v in enumerate(f):
            if anios[i] and isinstance(v, (int, float)):
                serie.setdefault(anios[i], []).append(v)
        datos[clave] = {a: sum(v) for a, v in serie.items() if len(v) == len(trimestres)}
        if concepto == "Producto Interno Bruto":
            break
    return pd.DataFrame(datos).T


def sectores_modelo(pib: pd.DataFrame) -> pd.DataFrame:
    """Agrupa las actividades del DANE en los 5 sectores del modelo."""
    cafe = pib.loc["003"] + pib.loc["029"]
    agro = pib.loc["A"] - pib.loc["003"]
    mina = pib.loc["B"]
    ind = pib.loc[["C01", "C02", "C03", "C04", "C05", "C06"]].sum() - pib.loc["029"]  # la industria viene en 6 grupos
    total = pib.loc["Valor agregado bruto"]
    return pd.DataFrame({
        "AGRO": agro, "CAFE": cafe, "MIN": mina, "IND": ind,
        "SERV": total - agro - cafe - mina - ind,
        "OTROS TRANSABLES": agro + mina + ind,
        "TOTAL": total,
        "café cultivo (003)": pib.loc["003"], "café elaboración (029)": pib.loc["029"],
    })


RUTA_PIB = DATOS / "dane_pib" / "anex-ProduccionConstantes-IIItrim2026.xlsx"
anual = sectores_modelo(pib_cuadro3(RUTA_PIB))                          # años completos
ene_sep = sectores_modelo(pib_cuadro3(RUTA_PIB, ("I", "II", "III")))    # enero-septiembre (incluye 2026)
print("Valor agregado real, años completos (miles de millones de 2015):")
print(anual.loc["2019":].round(0))

# %% Crecimiento año por año (para ver la historia completa)
tabla = (100 * anual.pct_change()).loc["2020":].round(1)
tabla.loc["2026 (ene-sep)"] = (100 * (ene_sep.loc["2026"] / ene_sep.loc["2025"] - 1)).round(1)
print("Crecimiento real anual (%):")
print(tabla)

# %% [markdown]
# ## Crecimiento acumulado durante la bonanza

# %% Crecimiento acumulado y relativo
def relativo(df: pd.DataFrame, ini: str, fin: str) -> pd.Series:
    crec = 100 * (df.loc[fin] / df.loc[ini] - 1)
    return crec.drop("TOTAL") - crec["TOTAL"]


crec_acum = pd.DataFrame({
    f"crecimiento {ANIO_INI}-{ANIO_FIN} (%)": 100 * (anual.loc[ANIO_FIN] / anual.loc[ANIO_INI] - 1),
    f"relativo {ANIO_INI}-{ANIO_FIN} (pp)": relativo(anual, ANIO_INI, ANIO_FIN),
    "relativo 2023-2026 ene-sep (pp)": relativo(ene_sep, "2023", "2026"),
}).round(1)
print(crec_acum)

# %% [markdown]
# ## Precio, tasa de cambio y exportaciones (si ya llenó `datos/cafe/series_cafe.csv`)

# %% Series del café
ruta_cafe = DATOS / "cafe" / "series_cafe.csv"
cafe = pd.read_csv(ruta_cafe, index_col="anio") if ruta_cafe.exists() else pd.DataFrame()
cafe = cafe.dropna(how="all")
if cafe.empty:
    print("Aún no hay datos en datos/cafe/series_cafe.csv (precio externo, TRM, exportaciones).")
else:
    print(cafe)
    print("\nVariación anual (%)  [OJO: 2026 incompleto; las sumas de exportaciones no son comparables]:")
    print((100 * cafe.drop(columns=[c for c in cafe.columns if c.startswith("meses")]).pct_change()).round(1))


# %% [markdown]
# ## Modelo frente a datos (escenarios A a E)
#
# Para comparar lo mismo con lo mismo, a cada sector del modelo le restamos el cambio del PIB real
# del modelo, igual que con los datos del DANE (sector menos total, en puntos porcentuales, pp).

# %% Comparación
def modelo_relativo(sufijo: str) -> pd.Series:
    res = pd.read_csv(DATOS / f"resultado_modelo_cafe{sufijo}.csv", index_col=0, encoding="utf-8-sig")
    pib_m = pd.read_csv(DATOS / f"resumen_modelo_cafe{sufijo}.csv", index_col=0, encoding="utf-8-sig").iloc[:, 0]
    return res["producción real"] - pib_m["PIB real (valor agregado a precios base)"]


def resumen_modelo(sufijo: str) -> pd.Series:
    return pd.read_csv(DATOS / f"resumen_modelo_cafe{sufijo}.csv", index_col=0, encoding="utf-8-sig").iloc[:, 0]


def resultado_modelo(sufijo: str) -> pd.DataFrame:
    return pd.read_csv(DATOS / f"resultado_modelo_cafe{sufijo}.csv", index_col=0, encoding="utf-8-sig")


MODELOS = {
    "A. café flexible": "",
    "B. café fijo": "_fija",
    "C. café calibrado": "_intermedia",
    "D. café (C) + minería": "_conjunto",
    "E. D + entrada de capitales": "_capitales",
}
SECTORES = ["AGRO", "CAFE", "MIN", "IND", "SERV", "OTROS TRANSABLES"]
DANE = f"DANE {ANIO_INI}-{ANIO_FIN}"
comp = pd.DataFrame({nombre: modelo_relativo(suf) for nombre, suf in MODELOS.items()})
comp[DANE] = crec_acum[f"relativo {ANIO_INI}-{ANIO_FIN} (pp)"]
comp = comp.loc[SECTORES].round(1)


def acierto(modelo: pd.Series, dato: pd.Series) -> np.ndarray:
    """'sí' si el signo coincide; 'n.a.' si el modelo da 0 por construcción (p. ej., café fijo)."""
    return np.where(modelo.abs() < 0.05, "n.a.", np.where(np.sign(modelo) == np.sign(dato), "sí", "NO"))


for nombre in MODELOS:
    comp[f"¿acertó? ({nombre[0]})"] = acierto(comp[nombre], comp[DANE])
for nombre in MODELOS:
    comp[f"distancia ({nombre[0]}) pp"] = (comp[nombre] - comp[DANE]).round(1)
print(comp)
comp.to_csv(DATOS / "comparacion_modelo_datos_cafe.csv", encoding="utf-8-sig")

# %% [markdown]
# ## La tasa de cambio real: modelo frente a datos
#
# En el modelo, `e` es la tasa de cambio REAL (el numerario es el IPC). La medida principal en los
# datos es el ITCR_IPC(T) del Banco de la República (comercio total, deflactado con IPC). Si baja,
# el peso se apreció en términos reales. También mostramos la bilateral con EE. UU. y el ITCR_IPP(T).

# %% Tasa de cambio real
tcr = pd.read_csv(DATOS / "cafe" / "tasa_cambio_real.csv", index_col="anio")["tcr_indice_2023_100"]
tcr_comp = pd.Series({nombre: resumen_modelo(suf).iloc[0] for nombre, suf in MODELOS.items()})
tcr_comp[f"Datos {ANIO_INI}-{ANIO_FIN} (bilateral EE. UU.)"] = 100 * (tcr[int(ANIO_FIN)] / tcr[int(ANIO_INI)] - 1)


# ITCR oficial del Banco de la República (multilateral). Descargado de SUAMECA:
# https://suameca.banrep.gov.co/estadisticas-economicas/tablasPreconstruidas/?idDashboard=41403
def itcr_banrep(ruta: Path) -> pd.DataFrame:
    from datetime import datetime
    filas = list(openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    enc = [str(x).strip() for x in filas[5]]
    datos = [f for f in filas[6:] if isinstance(f[0], datetime)]
    df = pd.DataFrame([[v if isinstance(v, (int, float)) else np.nan for v in f[1:len(enc)]] for f in datos],
                      index=pd.DatetimeIndex([f[0] for f in datos]), columns=enc[1:]).sort_index()
    return df.groupby(df.index.year).mean()


itcr = itcr_banrep(DATOS / "cafe" / "itcr_banrep.xlsx")
for medida in ["ITCR_IPC(T)", "ITCR_IPP(T)"]:
    tcr_comp[f"Datos {ANIO_INI}-{ANIO_FIN} (BanRep {medida})"] = \
        100 * (itcr.loc[int(ANIO_FIN), medida] / itcr.loc[int(ANIO_INI), medida] - 1)
ITCR_INI = itcr.loc[int(ANIO_INI), "ITCR_IPC(T)"]
ITCR_FIN = itcr.loc[int(ANIO_FIN), "ITCR_IPC(T)"]
tcr_dato = tcr_comp[f"Datos {ANIO_INI}-{ANIO_FIN} (BanRep ITCR_IPC(T))"]   # medida principal

print("Cambio de la tasa de cambio real (%), negativo = apreciación:")
print(tcr_comp.round(2))
print(f"\nITCR_IPC(T): {ITCR_INI:.1f} en {ANIO_INI} -> {ITCR_FIN:.1f} en {ANIO_FIN}")
print(f"Fracción de la apreciación observada que explica D (café + minería): "
      f"{100 * tcr_comp['D. café (C) + minería'] / tcr_dato:.0f}%")
print(f"Fracción que explica el café solo (escenario C): {100 * tcr_comp['C. café calibrado'] / tcr_dato:.0f}%")
print(f"Brecha cambiaria del escenario D: {tcr_comp['D. café (C) + minería'] - tcr_dato:.2f} pp")

# %% [markdown]
# ## Tasa de cambio real de Colombia frente a otros países de la región (BIS)
#
# Si la apreciación fuera regional (p. ej., debilidad global del dólar), los vecinos también se
# habrían apreciado. OJO: en el BIS, SUBE = apreciación (al revés que el ITCR del Banco y que `e`).

# %% Comparación con otros países
ruta_bis = DATOS / "cafe" / "tcr_bis_paises.csv"
if not ruta_bis.exists():
    try:   # solo descarga si el archivo no está (ver datos/cafe/FUENTES.md)
        url = ("https://stats.bis.org/api/v1/data/WS_EER/M.R.B.CO+MX+CL+PE+BR/all"
               "?startPeriod=2019-01&endPeriod=2026-10&format=csv")
        pd.read_csv(url).to_csv(ruta_bis, index=False)
    except Exception as err:
        print("No se pudo descargar el BIS:", err)
tcr_paises = pd.DataFrame()
if ruta_bis.exists():
    bis = pd.read_csv(ruta_bis)
    bis["anio"] = bis["TIME_PERIOD"].str[:4]
    prom = bis.groupby(["REF_AREA", "anio"])["OBS_VALUE"].mean().unstack()
    nombres_pais = {"CO": "Colombia", "MX": "México", "CL": "Chile", "PE": "Perú", "BR": "Brasil"}
    tcr_paises = pd.DataFrame({
        f"promedio {ANIO_INI}": prom[ANIO_INI],
        f"promedio {ANIO_FIN}": prom[ANIO_FIN],
        f"cambio índice BIS {ANIO_INI}-{ANIO_FIN} (%, + = apreciación)": 100 * (prom[ANIO_FIN] / prom[ANIO_INI] - 1),
        f"cambio en el sentido del modelo (%, - = apreciación)": 100 * (prom[ANIO_INI] / prom[ANIO_FIN] - 1),
    }).rename(index=nombres_pais).loc[list(nombres_pais.values())]
    otros = tcr_paises.drop("Colombia")
    tcr_paises.loc["Promedio de los otros 4"] = [np.nan, np.nan, otros.iloc[:, 2].mean(), otros.iloc[:, 3].mean()]
    tcr_paises["¿se apreció?"] = np.where(tcr_paises.iloc[:, 3] < 0, "sí", "no")
    tcr_paises = tcr_paises.round(1)
    print(tcr_paises)
    tcr_paises.to_csv(DATOS / "tcr_paises_2023_2025.csv", encoding="utf-8-sig")

# %% [markdown]
# ## Tablas del documento
#
# Cada tabla y cifra del documento sale de aquí. Se guardan en `tablas/` (una tabla por archivo,
# con los nombres del documento) y se imprimen en la consola.

# %% Tablas del documento
TABLAS = DATOS.parent / "tablas"
TABLAS.mkdir(exist_ok=True)
NOMBRES = {"AGRO": "Agropecuario", "CAFE": "Café", "MIN": "Minería", "IND": "Industria sin café",
           "SERV": "Servicios", "OTROS TRANSABLES": "Otros transables"}
valor_agregado_cafe = crec_acum.loc["CAFE"]
total_economia = 100 * (anual.loc[ANIO_FIN, "TOTAL"] / anual.loc[ANIO_INI, "TOTAL"] - 1)

# Cifras observadas (sección Resultados, primer párrafo, y sección 4.1)
p_ini, p_fin = cafe.loc[int(ANIO_INI), "precio_externo_usd_lb"], cafe.loc[int(ANIO_FIN), "precio_externo_usd_lb"]
x_ini, x_fin = cafe.loc[int(ANIO_INI), "export_cafe_miles_sacos"], cafe.loc[int(ANIO_FIN), "export_cafe_miles_sacos"]
observados = pd.DataFrame([
    ["Precio externo del café FNC (USD/lb)", p_ini, p_fin, 100 * (p_fin / p_ini - 1), "FNC"],
    ["Exportaciones de café (millones de sacos)", x_ini / 1000, x_fin / 1000, 100 * (x_fin / x_ini - 1), "FNC"],
    ["ITCR_IPC(T) (índice)", ITCR_INI, ITCR_FIN, tcr_dato, "Banco de la República"],
    ["Valor agregado real total (%)", np.nan, np.nan, total_economia, "DANE"],
    ["Valor agregado real café 003+029 (%)", np.nan, np.nan, valor_agregado_cafe.iloc[0], "DANE"],
    ["Café relativo al total (pp)", np.nan, np.nan, valor_agregado_cafe.iloc[1], "DANE"],
    ["Minería relativa al total (pp)", np.nan, np.nan, crec_acum.loc["MIN"].iloc[1], "DANE"],
], columns=["Indicador", ANIO_INI, ANIO_FIN, "Variación", "Fuente"]).set_index("Indicador")
observados[[ANIO_INI, ANIO_FIN]] = observados[[ANIO_INI, ANIO_FIN]].round(3)
observados["Variación"] = observados["Variación"].round(1)

# Escenarios A-E: cifras agregadas (secciones 4.1, 4.2 y 5)
agregados = pd.DataFrame({
    nombre: {
        "Tasa de cambio real (%)": resumen_modelo(suf)["tasa de cambio real (e)"],
        "Precio SERV / transables (%)": resumen_modelo(suf)["precio relativo SERV/transables"],
        "PIB real (%)": resumen_modelo(suf)["PIB real (valor agregado a precios base)"],
        "Bienestar / gasto interno real (%)": resumen_modelo(suf)["gasto interno real (bienestar)"],
        "Producción de café (%, absoluto)": resultado_modelo(suf).loc["CAFE", "producción real"],
        "Producción de café (pp, relativo)": comp.loc["CAFE", nombre],
        "Producción otros transables (%, absoluto)": resultado_modelo(suf).loc["OTROS TRANSABLES", "producción real"],
        "Producción otros transables (pp, relativo)": comp.loc["OTROS TRANSABLES", nombre],
        "Empleo otros transables (%)": resultado_modelo(suf).loc["OTROS TRANSABLES", "empleo"],
    } for nombre, suf in MODELOS.items()
}).round(2)

# Choques por separado (sección 4.2)
choques = pd.read_csv(DATOS / "choques_cafe_mineria.csv", index_col=0, encoding="utf-8-sig")

# Tabla 1: Escenario D frente al DANE
tabla1 = pd.DataFrame({"Modelo D (pp)": comp["D. café (C) + minería"], "DANE (pp)": comp[DANE]})
tabla1 = tabla1.rename(index=NOMBRES)

# Tabla 2: robustez C frente a C'
calib = pd.read_csv(DATOS / "calibracion_theta_cafe.csv", index_col=0, encoding="utf-8-sig")
tabla2 = calib.loc[["θ café", "tasa de cambio real (e)", "OTROS TRANSABLES"]].copy()
tabla2.index = ["Parámetro de ajuste cafetero (θ)", "Tasa de cambio real (%)", "Producción de otros transables (%)"]
tabla2.columns = ["Escenario C (PIB DANE)", "Escenario C' (Exportaciones FNC)"]

# Producción y empleo por sector en el escenario C (lo que el documento llama "empleo")
empleo_c = resultado_modelo("_intermedia")[["producción real", "empleo"]].rename(index=NOMBRES)

# Escenario E (sección 5)
esc_e = pd.read_csv(DATOS / "escenario_E_capitales.csv", index_col=0, encoding="utf-8-sig").iloc[:, 0]
tabla_e = pd.concat([esc_e, pd.Series({
    "tasa de cambio real del modelo E (%)": tcr_comp["E. D + entrada de capitales"],
    "otros transables, modelo E (pp, relativo)": comp.loc["OTROS TRANSABLES", "E. D + entrada de capitales"],
    "otros transables, DANE (pp, relativo)": comp.loc["OTROS TRANSABLES", DANE],
    "industria sin café, modelo E (pp, relativo)": comp.loc["IND", "E. D + entrada de capitales"],
    "industria sin café, DANE (pp, relativo)": comp.loc["IND", DANE],
}).round(2)]).to_frame("escenario E")

# Tasa de cambio: modelo frente a datos
tabla_tcr = tcr_comp.round(2).to_frame("cambio (%), negativo = apreciación")

salidas = {
    "cifras_observadas_2023_2025": observados,
    "escenarios_agregados_A_a_E": agregados,
    "choques_cafe_mineria_por_separado": choques,
    "tabla1_escenario_D_vs_DANE": tabla1,
    "tabla2_robustez_C_vs_Cprima": tabla2,
    "produccion_empleo_escenario_C": empleo_c,
    "escenario_E_capitales": tabla_e,
    "tasa_cambio_modelo_vs_datos": tabla_tcr,
}
if not tcr_paises.empty:
    salidas["tcr_colombia_vs_paises_BIS"] = tcr_paises
for nombre, t in salidas.items():
    t.to_csv(TABLAS / f"{nombre}.csv", encoding="utf-8-sig")
    print(f"\n=== {nombre} ===")
    print(t.to_string())
print("\nTablas guardadas en", TABLAS)

# %% [markdown]
# ## Gráficas (en `figuras/`)

# %% Gráfica 1: sectores, modelo frente al DANE (sin CAFE: su escala tapa a los demás)
def estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#555555", linewidth=0.8)


def etiquetar(ax, barras, fmt="{:+.1f}"):
    for b in barras:
        v = b.get_height()
        ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, v),
                    xytext=(0, 3 if v >= 0 else -11), textcoords="offset points",
                    ha="center", fontsize=7, color="#222222")


orden = ["AGRO", "MIN", "IND", "SERV", "OTROS TRANSABLES"]
nombres = {"AGRO": "Agro\n(sin café)", "MIN": "Minería", "IND": "Industria\n(sin café)",
           "SERV": "Servicios y\nconstrucción", "OTROS TRANSABLES": "Otros\ntransables"}
cols = ["C. café calibrado", "D. café (C) + minería", "E. D + entrada de capitales", DANE]
etiquetas = ["C: solo café (calibrado)", "D: café + petróleo y carbón", "E: D + entrada de capitales",
             f"DANE: lo que pasó {ANIO_INI}-{ANIO_FIN}"]
colores = ["#8FB3E0", "#2A5FA8", "#B0B0B0", "#007D4A"]
g = comp.loc[orden, cols]
x = np.arange(len(g))
ancho = 0.2
fig, ax = plt.subplots(figsize=(10, 4.8), dpi=200)
for k in range(len(cols)):
    etiquetar(ax, ax.bar(x + (k - 1.5) * (ancho + 0.01), g.iloc[:, k], ancho, color=colores[k], label=etiquetas[k]))
estilo(ax)
ax.set_xticks(x, [nombres[s] for s in orden])
ax.set_ylabel("Crecimiento del sector\nmenos el de toda la economía (pp)")
ax.set_ylim(g.min().min() - 4, g.max().max() + 4)
ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4)
fig.tight_layout()
fig.savefig(FIGURAS / "s13_cafe_modelo_vs_datos.png")
plt.close(fig)

# %% Gráfica 2: tasa de cambio real, escenarios frente al ITCR
etq = {"A. café flexible": "A\nflexible", "B. café fijo": "B\nfijo", "C. café calibrado": "C\ncalibrado",
       "D. café (C) + minería": "D\ncafé+minería", "E. D + entrada de capitales": "E\nD+capitales",
       f"Datos {ANIO_INI}-{ANIO_FIN} (BanRep ITCR_IPC(T))": "ITCR\nBanRep"}
serie = tcr_comp[list(etq)]
fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
col = ["#8FB3E0"] * 3 + ["#2A5FA8", "#B0B0B0", "#007D4A"]
etiquetar(ax, ax.bar(range(len(serie)), serie.values, 0.6, color=col), "{:+.2f}")
estilo(ax)
ax.set_xticks(range(len(serie)), list(etq.values()))
ax.set_ylabel(f"Cambio de la tasa de cambio real\n{ANIO_INI}-{ANIO_FIN} (%, negativo = apreciación)")
ax.set_ylim(serie.min() - 2, 1.5)
fig.tight_layout()
fig.savefig(FIGURAS / "s13_cafe_escenarios_vs_datos.png")
plt.close(fig)

# %% Gráfica 3: tasa de cambio real de Colombia y la región (BIS, índice 2023 = 100)
if ruta_bis.exists():
    mensual = bis.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE")
    mensual.index = pd.PeriodIndex(mensual.index, freq="M").to_timestamp()
    mensual = mensual.loc["2022-01":]
    mensual = 100 * mensual / mensual.loc[ANIO_INI].mean()
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=200)
    for pais, c in {"CO": "#C0392B", "MX": "#2A5FA8", "CL": "#8FB3E0", "PE": "#007D4A", "BR": "#B0B0B0"}.items():
        ax.plot(mensual.index, mensual[pais], color=c, linewidth=2.2 if pais == "CO" else 1.2,
                label=nombres_pais[pais])
    ax.axvspan(pd.Timestamp(f"{ANIO_INI}-01-01"), pd.Timestamp(f"{ANIO_FIN}-12-31"), color="#f2f2f2", zorder=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.set_ylabel(f"Tasa de cambio real efectiva (BIS)\npromedio {ANIO_INI} = 100, sube = apreciación")
    ax.legend(frameon=False, fontsize=8, ncol=5, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.savefig(FIGURAS / "s13_tcr_paises.png")
    plt.close(fig)
print("Figuras guardadas en", FIGURAS)

# %% [markdown]
# ## Para discutir
#
# 1. **Tamaño.** El café es ~1% del valor agregado y ~6% de las exportaciones (MCS 2021). Aun con
#    un alza fuerte del precio, ¿alcanza para mover la tasa de cambio real de todo el país?
# 2. **¿Respondió la oferta?** El valor agregado del café creció mucho menos que el precio: por eso
#    el escenario C (θ pequeño) describe mejor el corto plazo que A.
# 3. **Otros choques al mismo tiempo.** D incluye la caída del petróleo y del carbón, que DEPRECIA el
#    peso y compensa parte del efecto del café. E muestra que una entrada de capitales podría igualar
#    el ITCR, pero a costa de una contracción sectorial mucho mayor que la observada.
# 4. **¿Fue algo regional?** La comparación con el BIS muestra si los vecinos también se apreciaron.
