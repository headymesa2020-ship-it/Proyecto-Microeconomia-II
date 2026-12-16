# %% [markdown]
# # Semana 13 · Paso 0 (versión CAFÉ): descargar y preparar los datos externos
#
# Microeconomía II · UNAL · 2026-II
#
# Descarga de internet los datos que NO vienen con el kit y los resume por año en `datos/cafe/`:
#
# | Archivo que produce | Fuente |
# |---|---|
# | `series_cafe.csv` | FNC: precio externo del café (USD/lb), exportaciones (sacos y USD); TRM de datos.gov.co |
# | `precios_mineros.csv` | Banco Mundial (Pink Sheet): Brent, carbón, oro, café arábica |
# | `tasa_cambio_real.csv` | TRM × CPI de EE. UU. (BLS) / IPC de Colombia (DANE) |
#
# El ITCR del Banco de la República (`datos/cafe/itcr_banrep.xlsx`) NO se puede descargar con un
# programa (SUAMECA es una aplicación web): viene incluido; para actualizarlo, descárguelo a mano de
# https://suameca.banrep.gov.co/estadisticas-economicas/tablasPreconstruidas/?idDashboard=41403
#
# **NO HACE FALTA CORRER ESTE PASO.** Los tres CSV ya vienen incluidos en `datos/cafe/` y con ellos
# se obtienen las cifras del trabajo. Basta con correr los pasos 1, 2 y 3.
#
# **Protección de los datos incluidos.** Si un CSV ya existe, el script NO lo reemplaza: pregunta
# primero y solo lo sobrescribe si usted escribe "si". Razón: las cifras de la FNC son
# preliminares y cambian cada mes; si se reemplazaran solas, el profesor obtendría en su
# computador números distintos a los del trabajo. Si el script corre sin consola (sin
# poder preguntar), se toma la respuesta como "no" y se conservan los archivos.
#
# **Si una descarga falla** (sin internet, o la entidad cambió el enlace del archivo), el script lo
# avisa y deja el CSV que ya existe en `datos/cafe/`, así que los pasos 1-3 siguen funcionando.
# Los enlaces de la FNC, del Banco Mundial y del DANE cambian cada mes: si fallan, busque el
# archivo nuevo en las páginas indicadas en `datos/cafe/FUENTES.md` y pegue aquí el enlace.

# %% Librerías y rutas
from __future__ import annotations

import json
import urllib.request
from datetime import datetime
from pathlib import Path

import openpyxl
import pandas as pd

pd.set_option("display.width", 160)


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
    raise FileNotFoundError("No encuentro la carpeta 'datos'.")


DATOS = carpeta_datos()
CAFE = DATOS / "cafe"
DESCARGAS = CAFE / "descargas"
DESCARGAS.mkdir(parents=True, exist_ok=True)
DESDE = 2019

# %% Enlaces (actualícelos si cambian)
# La FNC cambió el archivo de precios: el enlace viejo (terminaba en "-2026.xlsx") ya no existe
URL_FNC_PRECIOS = ("https://federaciondecafeteros.org/wp-content/uploads/2026/09/"
                   "Precios-area-y-produccion-de-cafe-Diciembre-2026-1.xlsx")
URL_FNC_EXPORT = ("https://federaciondecafeteros.org/wp-content/uploads/2026/10/"
                  "Exportaciones-Octubre-2026.xlsx")
URL_TRM = ("https://www.datos.gov.co/resource/mcec-87by.csv?$select=valor,vigenciadesde,vigenciahasta"
           f"&$where=vigenciadesde>=%27{DESDE}-01-01T00:00:00%27&$order=vigenciadesde&$limit=50000")
URL_BM = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
          "CMO-Historical-Data-Monthly.xlsx")
URL_IPC_COL = "https://www.dane.gov.co/files/operaciones/IPC/nov2026/anex-IPC-Indices-nov2026.xlsx"
URL_BLS = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
SERIE_CPI_US = "CUUR0000SA0"


# %% Utilidades
def descargar(url: str, nombre: str, datos_post: dict | None = None) -> Path:
    """Descarga `url` a datos/cafe/descargas/<nombre>. Lanza error si falla."""
    destino = DESCARGAS / nombre
    cuerpo = json.dumps(datos_post).encode() if datos_post else None
    req = urllib.request.Request(url, data=cuerpo, headers={"User-Agent": "Mozilla/5.0",
                                                             "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        destino.write_bytes(r.read())
    print(f"  descargado: {nombre} ({destino.stat().st_size / 1024:.0f} KB)")
    return destino


def mensual_fnc(ruta: Path, hoja: str) -> pd.Series:
    """Hojas mensuales de la FNC: en cada fila, una fecha seguida de su valor."""
    out = {}
    for f in openpyxl.load_workbook(ruta, read_only=True, data_only=True)[hoja].iter_rows(values_only=True):
        i = next((k for k, x in enumerate(f) if isinstance(x, datetime)), None)
        if i is not None and i + 1 < len(f) and isinstance(f[i + 1], (int, float)):
            out[pd.Timestamp(f[i])] = f[i + 1]
    s = pd.Series(out).sort_index()
    return s[s.index.year >= DESDE]


def trm_diaria(ruta: Path) -> pd.Series:
    """La TRM viene por periodos de vigencia (el viernes vale hasta el lunes): la pasamos a días."""
    t = pd.read_csv(ruta, parse_dates=["vigenciadesde", "vigenciahasta"])
    dias = {}
    for _, r in t.iterrows():
        for d in pd.date_range(r.vigenciadesde, r.vigenciahasta):
            dias[d] = r.valor
    return pd.Series(dias).sort_index()


def por_anio(s: pd.Series, como: str) -> pd.Series:
    g = s.groupby(s.index.year)
    return g.mean() if como == "promedio" else g.sum()


def puedo_sobrescribir(archivo: str) -> bool:
    """Decide si se puede crear o reemplazar datos/cafe/<archivo>.
    - Si el archivo NO existe: sí (no hay nada que perder).
    - Si ya existe: le pregunta al usuario y solo sigue si escribe "si"."""
    ruta = CAFE / archivo                              # ruta completa del archivo, p. ej. datos/cafe/series_cafe.csv
    if not ruta.exists():                              # el archivo no está: se puede descargar sin preguntar
        return True
    print(f"  datos/cafe/{archivo} ya existe (son los datos incluidos con el trabajo).")
    try:
        # input() muestra la pregunta en la consola y espera lo que escriba el usuario
        respuesta = input(f"  ¿Desea reemplazarlo con datos nuevos de internet? Escriba 'si' para confirmar: ")
    except EOFError:                                   # no hay consola para preguntar (p. ej., corrido en segundo plano)
        respuesta = ""                                 # lo tomamos como un "no"
    # .strip() quita espacios y .lower() pasa a minúsculas, así "SI", " si " o "sí" valen igual
    return respuesta.strip().lower() in ("si", "sí", "s")


def paso(nombre: str, funcion, archivo: str):
    """Corre una parte de la descarga, pero solo si `archivo` no existe o el usuario lo autoriza."""
    print(f"\n[{nombre}]")
    if not puedo_sobrescribir(archivo):                # el usuario no autorizó: no se descarga nada
        print(f"  Se conserva datos/cafe/{archivo} sin cambios.")
        return                                         # termina aquí este paso y sigue con el siguiente
    try:
        funcion()
    except Exception as err:  # sin internet o enlace roto: se conserva el CSV anterior
        print(f"  NO SE PUDO ACTUALIZAR ({type(err).__name__}: {err}).")
        print("  Se conserva el archivo que ya está en datos/cafe/ (ver FUENTES.md).")


# %% 1. Café: precio externo, exportaciones y TRM  ->  series_cafe.csv
def preparar_series_cafe():
    precios = descargar(URL_FNC_PRECIOS, "fnc_precios.xlsx")
    expo = descargar(URL_FNC_EXPORT, "fnc_exportaciones.xlsx")
    trm = descargar(URL_TRM, "trm.csv")
    p = mensual_fnc(precios, "3. Precio Ex_Dock Mensual")       # centavos de USD por libra
    vol = mensual_fnc(expo, "1. Total_Volumen")                 # miles de sacos de 60 kg
    val = mensual_fnc(expo, "2. Total_Valor")                   # millones de USD
    df = pd.DataFrame({
        "precio_externo_usd_lb": por_anio(p, "promedio") / 100,
        "trm_promedio": por_anio(trm_diaria(trm), "promedio"),
        "export_cafe_miles_sacos": por_anio(vol, "suma"),
        "export_cafe_millones_usd": por_anio(val, "suma"),
        "meses_precio": p.groupby(p.index.year).size(),
        "meses_export": vol.groupby(vol.index.year).size(),
    }).loc[DESDE:]
    df.index.name = "anio"
    df.round(3).to_csv(CAFE / "series_cafe.csv")
    print(df.round(2))


# %% 2. Precios mineros (Banco Mundial)  ->  precios_mineros.csv
def preparar_precios_mineros():
    ruta = descargar(URL_BM, "bm_cmo_mensual.xlsx")
    filas = list(openpyxl.load_workbook(ruta, read_only=True, data_only=True)["Monthly Prices"].iter_rows(values_only=True))
    enc = [str(x or "") for x in filas[4]]
    buscar = {"brent_usd_barril": "Crude oil, Brent", "carbon_sudafrica_usd_t": "Coal, South African",
              "oro_usd_onza": "Gold", "cafe_arabica_usd_kg": "Coffee, Arabica"}
    cols = {k: next(j for j, h in enumerate(enc) if h.startswith(v)) for k, v in buscar.items()}
    reg = []
    for f in filas[6:]:
        if f[0] and str(f[0])[:4].isdigit() and int(str(f[0])[:4]) >= DESDE:
            reg.append({"anio": int(str(f[0])[:4]),
                        **{k: f[j] if isinstance(f[j], (int, float)) else None for k, j in cols.items()}})
    df = pd.DataFrame(reg)
    anual = df.groupby("anio").mean()
    anual["meses"] = df.groupby("anio").size()
    anual.round(3).to_csv(CAFE / "precios_mineros.csv")
    print(anual.round(2))


# %% 3. Tasa de cambio real bilateral con EE. UU.  ->  tasa_cambio_real.csv
def ipc_colombia(ruta: Path) -> pd.Series:
    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
             "Septiembre", "Octubre", "Noviembre", "Diciembre"]
    filas = list(openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    i_enc = next(i for i, f in enumerate(filas) if f[0] == "Mes")
    enc = filas[i_enc]
    out = {}
    for f in filas[i_enc + 1:i_enc + 13]:
        m = meses.index(str(f[0]).strip()) + 1
        for j, y in enumerate(enc[1:], start=1):
            if y and isinstance(f[j], (int, float)):
                out[pd.Timestamp(int(y), m, 1)] = f[j]
    return pd.Series(out).sort_index()


def cpi_eeuu() -> pd.Series:
    """API pública del BLS: máximo 10 años por consulta sin clave, así que se pide por tramos."""
    out = {}
    hoy = datetime.now().year
    for ini in range(DESDE, hoy + 1, 5):
        ruta = descargar(URL_BLS, f"bls_cpi_{ini}.json",
                         {"seriesid": [SERIE_CPI_US], "startyear": str(ini), "endyear": str(min(ini + 4, hoy))})
        for d in json.loads(ruta.read_text())["Results"]["series"][0]["data"]:
            if d["period"].startswith("M") and d["period"] != "M13" and d["value"].replace(".", "").isdigit():
                out[pd.Timestamp(int(d["year"]), int(d["period"][1:]), 1)] = float(d["value"])
    return pd.Series(out).sort_index()


def preparar_tasa_cambio_real():
    ruta_trm = DESCARGAS / "trm.csv"
    if not ruta_trm.exists():
        descargar(URL_TRM, "trm.csv")
    trm = trm_diaria(ruta_trm)
    trm_m = trm.groupby(trm.index.to_period("M")).mean()
    trm_m.index = trm_m.index.to_timestamp()
    col = ipc_colombia(descargar(URL_IPC_COL, "dane_ipc.xlsx"))
    df = pd.DataFrame({"trm": trm_m, "ipc_col": col, "cpi_us": cpi_eeuu()}).dropna()
    df = df[df.index.year >= DESDE]
    df["tcr"] = df.trm * df.cpi_us / df.ipc_col
    anual = df.groupby(df.index.year).mean()
    anual["meses"] = df.groupby(df.index.year).size()
    anual["tcr_indice_2023_100"] = 100 * anual.tcr / anual.loc[2023, "tcr"]
    anual.index.name = "anio"
    anual[["trm", "ipc_col", "cpi_us", "tcr_indice_2023_100", "meses"]].round(3).to_csv(CAFE / "tasa_cambio_real.csv")
    print(anual.round(1))


# %% Correr todo
# Cada paso dice qué archivo produce, para revisar antes si ya existe (ver puedo_sobrescribir)
paso("1/3 Café (FNC) y TRM", preparar_series_cafe, "series_cafe.csv")
paso("2/3 Precios mineros (Banco Mundial)", preparar_precios_mineros, "precios_mineros.csv")
paso("3/3 Tasa de cambio real bilateral", preparar_tasa_cambio_real, "tasa_cambio_real.csv")
falta = [f for f in ["series_cafe.csv", "precios_mineros.csv", "tasa_cambio_real.csv", "itcr_banrep.xlsx"]
         if not (CAFE / f).exists()]
print("\nListo." if not falta else f"\nOJO, faltan en datos/cafe/: {falta}")
