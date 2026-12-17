# %% [markdown]
# # Semana 13 · Paso 2 (versión CAFÉ): ¿la bonanza cafetera produjo "enfermedad holandesa"?
#
# Microeconomía II · UNAL · 2026-II · Prof. Hernando Hernández Lasso
# Adaptación del kit: 5 sectores (AGRO, CAFE, MIN, IND, SERV), MCS 2021, sube el precio mundial del café.
#
# **Enfermedad holandesa (Corden y Neary, 1982).** Un auge en un sector exportador produce:
# - *Efecto gasto*: entran más dólares, la tasa de cambio real se aprecia (baja `e`) y sube el
#   precio de los no transables (SERV) frente a los transables.
# - *Efecto movimiento de recursos*: el sector en auge atrae trabajo de los demás sectores.
# Hay "enfermedad" si los OTROS transables (AGRO, MIN, IND) pierden producción y empleo.
#
# **La receta de un EGC (Shoven y Whalley; Monsalve, sec. 9.5):**
# 1. Hacer una pregunta (¿qué pasa si el precio internacional del café sube?).
# 2. Escoger una teoría ya probada (el equilibrio general walrasiano del curso).
# 3. Elegir formas funcionales (Cobb-Douglas y Leontief: las más sencillas).
# 4. **Calibrar**: escoger los parámetros para que el modelo reproduzca EXACTAMENTE la MCS.
# 5. Correr el experimento: cambiar un parámetro y volver a buscar el equilibrio.
#
# **El modelo en palabras (una economía pequeña y abierta):**
# - Cinco sectores. AGRO, CAFE, MIN e IND venden a precios internacionales (en dólares) por la tasa
#   de cambio `e`. SERV no se comercia: su precio `P_SERV` lo fija la oferta y la demanda internas.
# - Cada sector produce con insumos en proporciones fijas (Leontief, la matriz del DANE) y con
#   valor agregado Cobb-Douglas de trabajo y capital.
# - El trabajo se mueve entre sectores; el capital está "pegado" a su sector (corto plazo, 2-3 años).
#   Para pensar el largo plazo, cambie a mano `Kbar` (p. ej., menos capital en MIN, más en IND).
# - Un solo agente, la "demanda interna" (hogares + gobierno + inversión), recibe salarios,
#   ganancias, impuestos y el ahorro externo, y lo gasta en proporciones fijas (Cobb-Douglas).
#   Ojo: por el teorema SMD (semana 10) sabemos que este "agente representativo" es un supuesto heroico.
# - El ahorro externo (en dólares) está fijo: si suben las exportaciones de café, la tasa
#   de cambio real debe bajar (apreciación) hasta que más importaciones o menos exportaciones de
#   otros bienes absorban los dólares adicionales.
# - Numerario: el índice de precios al consumidor (IPC) vale 1. Así, `e` es la tasa de cambio REAL
#   y `w` es el salario REAL.
#
# **Incógnitas:** `e`, `w` y `P_SERV`. **Ecuaciones:** mercado de trabajo, mercado de SERV y IPC = 1.
# El mercado de divisas se cumple solo: es la ley de Walras.

# %% Librerías y datos
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 12)
from scipy.optimize import brentq, root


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
ANIO_MCS = 2021          # la foto más reciente de la economía antes de la bonanza 2024-2026
mcs = pd.read_csv(DATOS / f"mcs_agregada_cafe_{ANIO_MCS}.csv", index_col=0, encoding="utf-8-sig")
S = ["AGRO", "CAFE", "MIN", "IND", "SERV"]
TRANSABLE = {"AGRO": True, "CAFE": True, "MIN": True, "IND": True, "SERV": False}
OTROS_T = ["AGRO", "MIN", "IND"]            # los "otros transables" donde buscamos la enfermedad
NT = [s for s in S if not TRANSABLE[s]]     # sectores no transables
print((mcs / 1000).round(1))

# %% [markdown]
# ## 1. Calibración: los parámetros salen de la MCS
#
# Truco de la calibración: medimos las cantidades en "unidades de un peso del año base", así que
# todos los precios del año base valen 1. Con Cobb-Douglas, cada parámetro es una participación
# que se lee directamente en la matriz.

# %% Calibración
def calibrar(mcs: pd.DataFrame) -> dict:
    X = mcs.loc[S].sum(axis=1)                       # producción = suma de la fila
    Z = mcs.loc[S, S]
    W = mcs.loc["Trabajo", S]
    K = mcs.loc["Capital", S]
    VA = W + K
    p = {
        "a": Z.div(X, axis=1),                       # a[r, s]: insumo r por peso de producción de s
        "m": mcs.loc["Resto del mundo", S] / X,      # insumo importado por peso de producción
        "v": VA / X,                                 # valor agregado por peso de producción
        "tp": mcs.loc["Impuestos", S] / X,           # impuestos netos a la producción
        "alfa": W / VA,                              # participación del trabajo en el valor agregado
        "Kbar": K.copy(),                            # dotación de capital de cada sector
        "Lbar": W.sum(),                             # dotación total de trabajo
    }
    p["A"] = VA / (W ** p["alfa"] * K ** (1 - p["alfa"]))   # productividad total de los factores
    gasto_dom = mcs.loc[S, "Demanda interna"]
    gasto_imp = mcs.loc["Resto del mundo", "Demanda interna"]
    tc = mcs.loc["Impuestos", "Demanda interna"] / (gasto_dom.sum() + gasto_imp)
    total = mcs.loc[:, "Demanda interna"].sum()
    p["beta"] = pd.concat([gasto_dom, pd.Series({"IMP": gasto_imp})]) * (1 + tc) / total
    p["tc"] = pd.Series(tc, index=p["beta"].index)                     # IVA y otros impuestos al consumo
    # Ahorro externo (en dólares del año base). Sumamos los impuestos a las exportaciones, que el
    # modelo no separa, para que el ingreso de la demanda interna cuadre con la MCS.
    p["F"] = mcs.loc["Demanda interna", "Resto del mundo"] + mcs.loc["Impuestos", "Resto del mundo"]
    p["E_nt"] = mcs.loc[NT, "Resto del mundo"]                          # exportaciones de no transables (fijas)
    p["pw"] = pd.Series(1.0, index=S + ["IMP"])                         # precios internacionales (año base = 1)
    p["X0"], p["VA0"] = X, VA
    p["L0"] = W.copy()                                                  # empleo inicial (con w = 1, L = W)
    p["L_fijo"] = []                                                    # sectores cuyo empleo NO se mueve
    p["theta"] = pd.Series(1.0, index=S)                                # velocidad de ajuste del empleo (1 = completa)
    return p


base = calibrar(mcs)
print("Participación del trabajo en el valor agregado:\n", base["alfa"].round(3))
print("Participaciones del gasto interno (beta):\n", base["beta"].round(3))


# %% [markdown]
# ## 2. El equilibrio: dado (e, w, P_SERV), calculamos todo lo demás
#
# 1. Precios: transables = e × precio mundial; SERV = P_SERV; importados = e.
# 2. Precio del valor agregado (lo que le queda al sector tras pagar insumos e impuestos):
#    `PVA_s = [P_s (1 - tp_s) - Σ_r a_rs P_r - m_s e] / v_s`
# 3. Cada sector contrata trabajo hasta que el valor del producto marginal iguala el salario:
#    `L_s = K_s (α_s A_s PVA_s / w)^(1/(1-α_s))`
# 4. Producción, ingresos y demandas. Revisamos si los mercados se vacían.

# %% Funciones del modelo
def resolver_sector(p, PVA, w):
    """Empleo, valor agregado y pagos al capital de cada sector (capital fijo en su sector)."""
    a, A, K = p["alfa"], p["A"], p["Kbar"]
    PVA = PVA.clip(lower=1e-9)
    L = K * (a * A * PVA / w) ** (1 / (1 - a))       # demanda de trabajo: w = PVA * PMgL
    # Ajuste parcial: cada sector recorre solo una fracción θ (en logaritmos) del camino hacia el
    # empleo deseado. θ = 1: ajuste completo (el kit); θ = 0: empleo fijo (p. ej., café: los
    # árboles nuevos tardan 2 años en producir). Así L = L0 · (L_deseado / L0)^θ.
    theta = p["theta"].copy()
    for s in p["L_fijo"]:
        theta[s] = 0.0
    L = p["L0"] * (L / p["L0"]) ** theta
    VA = A * L ** a * K ** (1 - a)
    rK = PVA * VA - w * L                             # lo que queda para el capital (y la tierra)
    return L, VA, rK


def equilibrio(p: dict, x: np.ndarray, salario_fijo: float | None = None, detalle: bool = False):
    """x = [log e, log w, log P_SERV]. Devuelve los residuos (o el detalle de la economía)."""
    e, w = np.exp(x[0]), np.exp(x[1])
    if salario_fijo is not None:
        w = salario_fijo
    P = pd.Series({s: e * p["pw"][s] for s in S if TRANSABLE[s]})
    for j, s in enumerate(NT):
        P[s] = np.exp(x[2 + j])
    P = P[S]
    P_imp = e * p["pw"]["IMP"]
    costo_insumos = p["a"].mul(P, axis=0).sum(axis=0) + p["m"] * P_imp
    PVA = (P * (1 - p["tp"]) - costo_insumos) / p["v"]
    L, VA, rK = resolver_sector(p, PVA, w)
    X = VA / p["v"]
    # Ingreso de la demanda interna
    Y0 = w * L.sum() + rK.sum() + (p["tp"] * P * X).sum() + e * p["F"]
    Pc = pd.concat([P, pd.Series({"IMP": P_imp})])
    tc = p["tc"]
    Y = Y0 / (1 - (p["beta"] * tc / (1 + tc)).sum())
    C = p["beta"] * Y / (Pc * (1 + tc))
    demanda_intermedia = p["a"].mul(X, axis=1).sum(axis=1)
    exportaciones = X - demanda_intermedia - C[S]
    ipc = np.exp((p["beta"] * np.log(Pc * (1 + tc) / (1 + base["tc"]))).sum())
    residuos = [np.log(ipc)]
    for s in NT:
        residuos.append((X[s] - demanda_intermedia[s] - C[s] - p["E_nt"][s]) / p["X0"][s])
    if salario_fijo is None:
        residuos.append((L.sum() - p["Lbar"]) / p["Lbar"])
    if not detalle:
        return np.array(residuos)
    return {"e": e, "w": w, "P": P, "PVA": PVA, "L": L, "VA": VA, "X": X, "rK": rK, "Y": Y,
            "C": C, "export": exportaciones, "ipc": ipc, "residuos": residuos,
            "desempleo": 1 - L.sum() / p["Lbar"],
            "importaciones": (p["m"] * X).sum() + C["IMP"]}


def resolver(p: dict, salario_fijo: float | None = None) -> dict:
    """Busca (e, w, P_SERV) que vacían los mercados. Empieza en el equilibrio inicial (todo = 1)."""
    if salario_fijo is None:
        f = lambda x: equilibrio(p, x)
        armar = lambda z: z
        z0 = np.zeros(2 + len(NT))
    else:
        armar = lambda z: np.concatenate([[z[0], np.log(salario_fijo)], z[1:]])
        f = lambda z: equilibrio(p, armar(z), salario_fijo=salario_fijo)
        z0 = np.zeros(1 + len(NT))
    z = z0
    if np.max(np.abs(f(z0))) > 1e-10:                 # si no estamos ya en el equilibrio, buscarlo
        for metodo in ("hybr", "lm"):
            sol = root(f, z0, method=metodo, tol=1e-12)
            if np.max(np.abs(f(sol.x))) < 1e-8:
                z = sol.x
                break
        else:
            raise RuntimeError("No encontré el equilibrio: pruebe un choque más pequeño.")
    return equilibrio(p, armar(z), salario_fijo=salario_fijo, detalle=True)


# %% [markdown]
# ## 3. Prueba de réplica: el modelo sin choques debe reproducir la MCS
#
# Si la calibración está bien, el equilibrio inicial tiene todos los precios en 1 y las
# cantidades iguales a las de la matriz. Es la "prueba de humo" de todo modelo EGC.

# %% Réplica
eq0 = resolver(base)
print(f"e = {eq0['e']:.6f}, w = {eq0['w']:.6f}, P_SERV = {eq0['P']['SERV']:.6f}")
print("Producción modelo vs. MCS:")
print(pd.DataFrame({"modelo": eq0["X"], "MCS": base["X0"]}).round(1))
assert np.allclose(eq0["X"], base["X0"], rtol=1e-6), "La réplica falló: revise la calibración"

# %% [markdown]
# ## 4. El experimento: sube el precio internacional del café
#
# **Tamaño del choque.** Es el cambio porcentual del precio externo del café colombiano
# (en DÓLARES, no en pesos: la tasa de cambio la calcula el modelo) entre el año previo a la
# bonanza y el año del auge. Fuentes:
# - Federación Nacional de Cafeteros, estadísticas históricas (precio externo de los suaves
#   colombianos, USD/libra; exportaciones en sacos y en dólares):
#   https://federaciondecafeteros.org/wp/estadisticas-cafeteras/
# - Organización Internacional del Café (OIC/ICO), precio indicativo "Colombian Milds".
# - Tasa de cambio (TRM promedio anual): Banco de la República.
#
# Llene `datos/cafe/series_cafe.csv` con esos datos: si la columna `precio_externo_usd_lb`
# tiene los dos años, el script calcula el choque solo. Si no, usa `CHOQUE_POR_DEFECTO`.
# Aproximación honesta (igual que en el kit): usamos la estructura de 2021 como foto de la
# economía y le aplicamos el cambio de precios ocurrido entre ANIO_INI y ANIO_FIN.

# %% Tamaño del choque (edite aquí)
ANIO_INI, ANIO_FIN = 2023, 2025
CHOQUE_POR_DEFECTO = 0.70      # +70%: VALOR PROVISIONAL, reemplácelo con los datos de la FNC


def choque_desde_datos() -> float:
    ruta = DATOS / "cafe" / "series_cafe.csv"
    if ruta.exists():
        serie = pd.read_csv(ruta, index_col="anio")["precio_externo_usd_lb"].dropna()
        if ANIO_INI in serie.index and ANIO_FIN in serie.index:
            ch = serie[ANIO_FIN] / serie[ANIO_INI] - 1
            print(f"Choque calculado con {ruta.name}: precio externo {ANIO_INI}->{ANIO_FIN} = {100 * ch:+.1f}%")
            return ch
    print(f"OJO: no encontré precios en datos/cafe/series_cafe.csv; uso el valor provisional "
          f"{100 * CHOQUE_POR_DEFECTO:+.0f}%")
    return CHOQUE_POR_DEFECTO


CHOQUE = choque_desde_datos()

# %% Escenarios (edite aquí para su proyecto)
def escenario(**cambios) -> dict:
    """Copia los parámetros base y aplica cambios. Ejemplo: escenario(pw={'MIN': 0.55})."""
    p = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in base.items()}
    for clave, valor in cambios.items():
        if isinstance(valor, dict):
            for k2, v2 in valor.items():
                p[clave][k2] = v2
        else:
            p[clave] = valor
    return p


def comparar(eq1: dict, eq0: dict = eq0) -> pd.DataFrame:
    """Cambios porcentuales frente al equilibrio inicial."""
    pct = lambda a, b: 100 * (a / b - 1)
    filas = {}
    for s in S:
        filas[s] = {
            "producción real": pct(eq1["VA"][s], eq0["VA"][s]),
            "empleo": pct(eq1["L"][s], eq0["L"][s]),
            "renta del capital": pct(eq1["rK"][s] / eq1["ipc"], eq0["rK"][s]),
            "exportaciones netas (valor real)": pct(eq1["export"][s] * eq1["P"][s] / eq1["ipc"],
                                                    eq0["export"][s] * eq0["P"][s])
            if abs(eq0["export"][s]) > 1 else np.nan,
        }
    # Los otros transables juntos: aquí es donde se ve (o no) la enfermedad holandesa
    o = OTROS_T
    filas["OTROS TRANSABLES"] = {
        "producción real": pct(eq1["VA"][o].sum(), eq0["VA"][o].sum()),
        "empleo": pct(eq1["L"][o].sum(), eq0["L"][o].sum()),
        "renta del capital": pct(eq1["rK"][o].sum() / eq1["ipc"], eq0["rK"][o].sum()),
        "exportaciones netas (valor real)": pct((eq1["export"][o] * eq1["P"][o]).sum() / eq1["ipc"],
                                                (eq0["export"][o] * eq0["P"][o]).sum()),
    }
    return pd.DataFrame(filas).T.round(2)


def resumen(eq1: dict, eq0: dict = eq0) -> pd.Series:
    pct = lambda a, b: 100 * (a / b - 1)
    pib0 = eq0["VA"].sum()
    return pd.Series({
        "tasa de cambio real (e)": pct(eq1["e"], eq0["e"]),
        "precio relativo SERV/transables": pct(eq1["P"]["SERV"] / eq1["e"], eq0["P"]["SERV"] / eq0["e"]),
        "salario real": pct(eq1["w"], eq0["w"]),
        "PIB real (valor agregado a precios base)": pct(eq1["VA"].sum(), pib0),
        "gasto interno real (bienestar)": pct(eq1["Y"] / eq1["ipc"], eq0["Y"] / eq0["ipc"]),
        "importaciones (volumen)": pct(eq1["importaciones"], eq0["importaciones"]),
        "desempleo (puntos)": 100 * eq1["desempleo"],
    }).round(2)


# **Dos supuestos sobre la oferta de café** (las dos son cotas razonables):
# - **A. Oferta flexible (libro de texto):** el café contrata todo el trabajo que quiera al salario
#   de mercado. Ojo: como el 42% de los insumos del sector CAFE es café (el grano que compran las
#   trilladoras), el margen de valor agregado se dispara y el empleo cafetero crece muchísimo.
#   Es una COTA SUPERIOR del efecto movimiento de recursos.
# - **B. Oferta fija (corto plazo realista):** un cafetal nuevo tarda unos 2 años en producir;
#   el empleo y la producción de café no cambian, el alza de precio es pura renta para
#   caficultores y trilladores. Solo opera el efecto gasto.

# %% Correr los dos escenarios
eq1 = resolver(escenario(pw={"CAFE": 1 + CHOQUE}))                        # A. oferta flexible
eq1f = resolver(escenario(pw={"CAFE": 1 + CHOQUE}, L_fijo=["CAFE"]))      # B. oferta fija
for nombre, eq in [("A. OFERTA DE CAFÉ FLEXIBLE", eq1), ("B. OFERTA DE CAFÉ FIJA", eq1f)]:
    print(f"\n=== CHOQUE: precio internacional del café {100 * CHOQUE:+.0f}% · {nombre} ===")
    print(resumen(eq).to_string())
    print(comparar(eq))

# %% [markdown]
# ### C. Escenario intermedio calibrado con los datos (el resultado principal)
#
# A y B son extremos: en A el café crece ~170% y en B 0%. En los datos del DANE (paso 3), el
# valor agregado real del café creció 10,4 puntos MÁS que toda la economía entre 2023 y 2025.
# Escogemos la velocidad de ajuste del empleo cafetero θ (entre 0 = B y 1 = A) para que el
# modelo reproduzca exactamente ese crecimiento relativo. Es otra calibración: igual que con la
# MCS, un parámetro que no observamos se escoge para que el modelo replique un dato que sí vemos.
#
# **¿Por qué A no sirve? Las toneladas exportadas lo muestran.** Un cafetal no se amplía de un año
# a otro. Según la FNC (`datos/cafe/series_cafe.csv`), las exportaciones pasaron de 10,58 a 13,14
# millones de sacos entre 2023 y 2025 (+24%). El caso A predice +175% y el B, 0%: la realidad está
# mucho más cerca de la oferta casi fija. Por eso necesitamos el escenario C (paso 3, sección
# "¿Oferta flexible o fija?").
#
# **¿Con qué dato calibramos θ: PIB del DANE o exportaciones?** Comparando lo mismo con lo mismo
# (crecimiento del café MENOS el de toda la economía, +4,2%): el PIB del DANE da +10,4 pp
# (14,6% absoluto) y las exportaciones +20,0 pp (24,2% absoluto). Usamos el PIB del DANE, por
# tres razones:
# 1. **Es el mismo concepto que el modelo.** CAFE en el modelo es valor agregado real de cultivo +
#    trilla (actividades 003 + 029 del DANE). Las exportaciones son ventas, no producción.
# 2. **El volumen exportado puede crecer sin que crezca la producción:** (a) se venden inventarios
#    acumulados (si en 2023 se retuvo grano esperando mejores precios, la base queda baja y
#    2025 sale alto); (b) se exporta grano que antes se vendía en el país, y el consumo interno se
#    cubre con café importado más barato; (c) cambia el momento en que se registra cada embarque.
#    Todo eso infla el +24% frente a lo que de verdad se produjo.
# 3. **Es conservador.** Con los +20,0 pp de las exportaciones el café se mueve más (θ mayor) y
#    los otros transables caen más. Al usar el +10,4 no exageramos la enfermedad. Abajo mostramos los dos para comparar.

# %% Calibrar θ del café
CAFE_DATOS_PP = 10.4   # DANE: crecimiento real CAFE menos el del valor agregado total, 2023-2025 (paso 3)


def crecimiento_relativo_cafe(eq) -> float:
    return 100 * (eq["VA"]["CAFE"] / eq0["VA"]["CAFE"] - 1) - 100 * (eq["VA"].sum() / eq0["VA"].sum() - 1)


def brecha(theta: float) -> float:
    eq = resolver(escenario(pw={"CAFE": 1 + CHOQUE}, theta={"CAFE": theta}))
    return crecimiento_relativo_cafe(eq) - CAFE_DATOS_PP


THETA_CAFE = brentq(brecha, 0.0, 1.0, xtol=1e-8)
eq1c = resolver(escenario(pw={"CAFE": 1 + CHOQUE}, theta={"CAFE": THETA_CAFE}))
print(f"\nθ del café calibrado = {THETA_CAFE:.3f} (el empleo cafetero recorre "
      f"{100 * THETA_CAFE:.0f}% del ajuste deseado, en logaritmos)")
print(f"\n=== CHOQUE: precio internacional del café {100 * CHOQUE:+.0f}% · C. INTERMEDIO CALIBRADO ===")
print(resumen(eq1c).to_string())
print(comparar(eq1c))


# %% Robustez: θ calibrado con las exportaciones en volumen (sacos) en lugar del PIB del DANE
# Para comparar lo mismo con lo mismo, a las exportaciones también les restamos el crecimiento
# de toda la economía (valor agregado total del DANE), igual que con el +10,4 pp.
ECONOMIA_DANE_PCT = 4.2   # DANE: crecimiento real del valor agregado total, 2023-2025 (paso 3)


def crecimiento_export_sacos() -> float:
    sacos = pd.read_csv(DATOS / "cafe" / "series_cafe.csv", index_col="anio")["export_cafe_miles_sacos"]
    return 100 * (sacos[ANIO_FIN] / sacos[ANIO_INI] - 1)


EXPORT_SACOS_PCT = crecimiento_export_sacos()                 # absoluto (%)
EXPORT_SACOS_PP = EXPORT_SACOS_PCT - ECONOMIA_DANE_PCT        # relativo al total (pp), como CAFE_DATOS_PP


def brecha_export(theta: float) -> float:
    eq = resolver(escenario(pw={"CAFE": 1 + CHOQUE}, theta={"CAFE": theta}))
    return crecimiento_relativo_cafe(eq) - EXPORT_SACOS_PP


THETA_EXPORT = brentq(brecha_export, 0.0, 1.0, xtol=1e-8)
eq1x = resolver(escenario(pw={"CAFE": 1 + CHOQUE}, theta={"CAFE": THETA_EXPORT}))
calib_theta = pd.DataFrame({
    f"C. con PIB DANE (+{CAFE_DATOS_PP} pp)": {"θ café": THETA_CAFE, **resumen(eq1c).iloc[:1].to_dict(),
                                               **comparar(eq1c)["producción real"].to_dict()},
    f"C'. con exportaciones (+{EXPORT_SACOS_PP:.1f} pp)": {"θ café": THETA_EXPORT, **resumen(eq1x).iloc[:1].to_dict(),
                                                           **comparar(eq1x)["producción real"].to_dict()},
}).round(3)
print(f"\nExportaciones de café en sacos {ANIO_INI}-{ANIO_FIN}: {EXPORT_SACOS_PCT:+.1f}% absoluto; "
      f"menos el {ECONOMIA_DANE_PCT}% de toda la economía = {EXPORT_SACOS_PP:+.1f} pp relativo")
print("Calibración de θ: PIB del DANE (principal) frente a exportaciones (robustez)")
print(calib_theta)

# %% [markdown]
# ## 5. ¿Hubo enfermedad holandesa? Los tres síntomas
#
# 1. Apreciación real: `e` baja.
# 2. Los no transables se encarecen frente a los transables: sube P_SERV / e.
# 3. Los otros transables (AGRO, MIN, IND) pierden producción y empleo.

# %% Diagnóstico
def diagnostico(eq) -> pd.Series:
    r, c = resumen(eq), comparar(eq)
    return pd.Series({
        "1. tasa de cambio real (%)": r["tasa de cambio real (e)"],
        "2. precio SERV / transables (%)": r["precio relativo SERV/transables"],
        "3a. producción otros transables (%)": c.loc["OTROS TRANSABLES", "producción real"],
        "3b. empleo otros transables (%)": c.loc["OTROS TRANSABLES", "empleo"],
    })


sintomas = pd.DataFrame({"A. oferta flexible": diagnostico(eq1), "B. oferta fija": diagnostico(eq1f),
                         "C. intermedio calibrado": diagnostico(eq1c)})
signo_malo = pd.Series([-1, 1, -1, -1], index=sintomas.index)          # signo que indica "enfermedad"
for col in list(sintomas.columns):
    sintomas[f"¿síntoma? ({col[0]})"] = np.where(np.sign(sintomas[col]) == signo_malo, "sí", "no")
print(sintomas)

# %% [markdown]
# ## 6. Descomposición de Corden y Neary: efecto gasto vs. movimiento de recursos
#
# *Efecto gasto puro*: le regalamos al país los dólares extra de la bonanza (más ahorro externo
# `F`) SIN subir el precio del café. Así nadie tiene incentivo a irse al sector cafetero,
# pero el país gasta más. El resto (choque completo menos efecto gasto) es el *efecto
# movimiento de recursos* (el café, más rentable, atrae trabajo).
#
# La ganancia inesperada en dólares del año base es (aprox.) choque × exportaciones de café.

# %% Descomposición
ganancia = CHOQUE * mcs.loc["CAFE", "Resto del mundo"]
eq_gasto = resolver(escenario(F=base["F"] + ganancia))
total = comparar(eq1)[["producción real", "empleo"]]
gasto = comparar(eq_gasto)[["producción real", "empleo"]]
descomp = pd.concat({"total": total, "efecto gasto": gasto, "movimiento de recursos": total - gasto}, axis=1)
print(f"Ganancia inesperada: {ganancia / 1000:.1f} billones de pesos de 2021")
print(descomp.round(2))
print("tasa de cambio real: total", resumen(eq1).iloc[0], "| solo efecto gasto", resumen(eq_gasto).iloc[0])

# %% [markdown]
# ## 7. ¿Qué tan sensible es la respuesta? (el precio del café es muy volátil)

# %% Sensibilidad al tamaño del choque
filas = {}
for alza in [0.25, 0.50, 0.75, 1.00, 1.50]:
    eq = resolver(escenario(pw={"CAFE": 1 + alza}))
    r = resumen(eq)
    c = comparar(eq)["producción real"]
    eqf = resolver(escenario(pw={"CAFE": 1 + alza}, L_fijo=["CAFE"]))
    filas[f"+{int(alza * 100)}%"] = {"e real": r.iloc[0], "SERV/transables": r.iloc[1],
                                     "salario real": r.iloc[2],
                                     **{s: c[s] for s in S}, "OTROS TRANSABLES": c["OTROS TRANSABLES"],
                                     "bienestar": r.iloc[4],
                                     "e real (fija)": resumen(eqf).iloc[0],
                                     "OTROS T. (fija)": comparar(eqf).loc["OTROS TRANSABLES", "producción real"]}
sens = pd.DataFrame(filas).T.round(2)
print(sens)

# %% [markdown]
# ## 8. Para comparar: el mismo choque en un sector grande
#
# El café pesa ~1% del valor agregado y ~6% de las exportaciones. Si el mismo +X% le
# pasara al petróleo (MIN, ~32% de las exportaciones), ¿cuánto más fuerte sería la enfermedad?

# %% Comparación con un choque minero del mismo tamaño
eq_min = resolver(escenario(pw={"MIN": 1 + CHOQUE}))
print(pd.DataFrame({"CAFÉ (flexible)": resumen(eq1), "CAFÉ (fija)": resumen(eq1f), "MIN (mismo %)": resumen(eq_min)}))

# %% [markdown]
# ## 9. El otro choque de 2023-2025: bajaron el petróleo y el carbón
#
# Entre 2023 y 2025 no solo subió el café: el Brent y el carbón bajaron. En los datos, la
# minería cayó 14 puntos frente al total. Para no culpar al café de lo que hizo el petróleo,
# corremos los dos choques por separado y juntos.
#
# Precio de MIN = promedio de los precios en dólares del Brent y del carbón (Banco Mundial,
# Pink Sheet, `datos/cafe/precios_mineros.csv`), ponderados por lo que exporta cada actividad
# minera en la MCS 2021 (Cuadro 5): petróleo y gas (018) 41.442; carbón (017) 18.630; otros
# minerales y apoyo (019-022) 1.101 miles de millones, a los que dejamos el precio constante.

# %% Choque minero desde los datos
PESOS_MIN = {"brent_usd_barril": 41442.0, "carbon_sudafrica_usd_t": 18630.3}
OTROS_MIN = 562.9 + 427.6 + 110.4


def choque_minero() -> float:
    pr = pd.read_csv(DATOS / "cafe" / "precios_mineros.csv", index_col="anio")
    total = sum(PESOS_MIN.values()) + OTROS_MIN
    ch = sum(w * (pr.loc[ANIO_FIN, k] / pr.loc[ANIO_INI, k] - 1) for k, w in PESOS_MIN.items()) / total
    for k in PESOS_MIN:
        print(f"  {k}: {100 * (pr.loc[ANIO_FIN, k] / pr.loc[ANIO_INI, k] - 1):+.1f}%")
    return ch


CHOQUE_MIN = choque_minero()
print(f"Choque de precio de MIN {ANIO_INI}->{ANIO_FIN}: {100 * CHOQUE_MIN:+.1f}%")

theta_c = {"CAFE": THETA_CAFE}
eq_solo_min = resolver(escenario(pw={"MIN": 1 + CHOQUE_MIN}, theta=theta_c))
eq_conjunto = resolver(escenario(pw={"CAFE": 1 + CHOQUE, "MIN": 1 + CHOQUE_MIN}, theta=theta_c))
tabla_choques = pd.DataFrame({
    "solo café (C)": diagnostico(eq1c),
    "solo minería": diagnostico(eq_solo_min),
    "café + minería": diagnostico(eq_conjunto),
})
print(tabla_choques.round(2))
print("\nProducción real por sector (%):")
print(pd.DataFrame({"solo café (C)": comparar(eq1c)["producción real"],
                    "solo minería": comparar(eq_solo_min)["producción real"],
                    "café + minería": comparar(eq_conjunto)["producción real"]}))

# %% [markdown]
# ## 9b. Escenario E: café + minería + entrada de capitales
#
# **La pregunta.** Con café y minería (escenario D), el modelo explica muy poco de la apreciación
# real que midió el Banco de la República entre 2023 y 2025 (ITCR_IPC(T): −13,1 %). Una
# explicación posible es la entrada de capitales (inversión extranjera, compras de TES, remesas,
# endeudamiento externo). En el modelo, todo eso es más ahorro externo `F`: más dólares que
# entran sin que el país exporte más.
#
# **El experimento.** Partimos del escenario D (los mismos choques de café y minería, con el θ
# del escenario C) y subimos `F` hasta que la tasa de cambio real del modelo caiga EXACTAMENTE
# lo mismo que el ITCR_IPC(T). Es la misma técnica del escenario C: se escoge un número que no
# observamos (cuántos dólares entraron) para que el modelo reproduzca un dato que sí vemos (la
# apreciación). Para buscar ese número usamos `brentq`, igual que con θ.
#
# **La prueba.** El ajuste se hace SOLO con la tasa de cambio. Si después la industria se
# rezaga en el modelo tanto como en los datos (−5,1 pp), la entrada de capitales sería una
# buena explicación de la brecha. Eso se revisa en el paso 3.

# %% Escenario E: calibrar la entrada de capitales con el ITCR del Banco de la República
import openpyxl                     # librería para leer archivos de Excel (.xlsx)
from datetime import datetime       # tipo de dato "fecha": sirve para reconocer las filas con datos


def itcr_anual(ruta: Path, medida: str = "ITCR_IPC(T)") -> pd.Series:
    """Lee el Excel del ITCR (Banco de la República) y devuelve el promedio de cada año.
    Es la misma lectura que hace el paso 3, para que los dos pasos usen la misma cifra."""
    hoja = openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0]  # primera hoja del Excel
    filas = list(hoja.iter_rows(values_only=True))     # todas las filas, como listas de valores
    encabezados = [str(x).strip() for x in filas[5]]   # la fila 6 del Excel tiene los nombres de las columnas
    col = encabezados.index(medida)                    # posición de la columna que buscamos
    # Nos quedamos con las filas cuya primera celda es una fecha y que tienen un número en la columna
    datos = {f[0]: f[col] for f in filas[6:]
             if isinstance(f[0], datetime) and isinstance(f[col], (int, float))}
    serie = pd.Series(datos)                           # serie mensual: fecha -> valor del índice
    return serie.groupby(serie.index.year).mean()      # promedio de los meses de cada año


itcr_e = itcr_anual(DATOS / "cafe" / "itcr_banrep.xlsx")
# Cambio porcentual del ITCR entre los dos años del choque. En el ITCR del Banco, BAJAR = apreciación,
# igual que la `e` del modelo, así que las dos cifras se pueden comparar directamente.
TCR_OBJETIVO = 100 * (itcr_e[ANIO_FIN] / itcr_e[ANIO_INI] - 1)
print(f"Objetivo: ITCR_IPC(T) del Banco de la República {ANIO_INI}->{ANIO_FIN} = {TCR_OBJETIVO:+.1f}%")


def escenario_capitales(F: float) -> dict:
    """Escenario D (café + minería, θ del café de C) con un ahorro externo F escogido por nosotros."""
    return escenario(pw={"CAFE": 1 + CHOQUE, "MIN": 1 + CHOQUE_MIN}, theta=theta_c, F=F)


def brecha_tcr(F: float) -> float:
    """Diferencia entre el cambio de `e` en el modelo y el del ITCR. brentq busca el F que la vuelve 0.
    (Calculamos el cambio sin redondear, para que brentq encuentre el valor exacto.)"""
    eq = resolver(escenario_capitales(F))
    return 100 * (eq["e"] / eq0["e"] - 1) - TCR_OBJETIVO


# brentq necesita dos valores de F con brechas de signo contrario: uno donde el modelo se aprecia
# MENOS que los datos (F base = escenario D) y otro donde se aprecia MÁS. Para encontrar el segundo,
# empezamos sumando a F el 5% del PIB y duplicamos la suma hasta que la brecha cambie de signo.
PIB_MCS = base["VA0"].sum()                            # PIB del año base (valor agregado total de la MCS)
F_bajo = base["F"]
extra = 0.05 * PIB_MCS
while brecha_tcr(base["F"] + extra) > 0:               # > 0: todavía se aprecia menos que en los datos
    extra *= 2
F_alto = base["F"] + extra
F_CAPITALES = brentq(brecha_tcr, F_bajo, F_alto, xtol=1e-6)   # el F que reproduce el −13,1%
eq_capitales = resolver(escenario_capitales(F_CAPITALES))

DELTA_F = F_CAPITALES - base["F"]                      # entrada adicional de capitales
print(f"Ahorro externo base (MCS {ANIO_MCS}): {base['F'] / 1000:.1f} billones de pesos de {ANIO_MCS}")
print(f"Ahorro externo que reproduce el ITCR: {F_CAPITALES / 1000:.1f} billones "
      f"(+{DELTA_F / 1000:.1f} billones = {100 * DELTA_F / PIB_MCS:.1f}% del PIB del año base)")
print(f"\n=== E. CAFÉ + MINERÍA + ENTRADA DE CAPITALES ===")
print(resumen(eq_capitales).to_string())
print(comparar(eq_capitales))
print("\nSíntomas de enfermedad holandesa: D (sin capitales) frente a E (con capitales)")
print(pd.DataFrame({"D. café + minería": diagnostico(eq_conjunto),
                    "E. D + entrada de capitales": diagnostico(eq_capitales)}).round(2))

# %% [markdown]
# ## 10. Extensiones posibles para el trabajo
#
# | Idea | Cómo escribirla |
# |---|---|
# | Mal clima / roya: la producción de café cae a la vez que sube el precio | `escenario(pw={"CAFE": 1 + CHOQUE}, A={"CAFE": base["A"]["CAFE"] * 0.9})` |
# | Largo plazo: el capital se mueve hacia el café | cambie a mano `Kbar` (más en CAFE, menos en IND/AGRO) |

# %% Guardar resultados para el paso 3
comparar(eq1).to_csv(DATOS / "resultado_modelo_cafe.csv", encoding="utf-8-sig")
resumen(eq1).to_csv(DATOS / "resumen_modelo_cafe.csv", encoding="utf-8-sig")
comparar(eq1f).to_csv(DATOS / "resultado_modelo_cafe_fija.csv", encoding="utf-8-sig")
resumen(eq1f).to_csv(DATOS / "resumen_modelo_cafe_fija.csv", encoding="utf-8-sig")
for sufijo, eq in [("_intermedia", eq1c), ("_conjunto", eq_conjunto), ("_solo_min", eq_solo_min)]:
    comparar(eq).to_csv(DATOS / f"resultado_modelo_cafe{sufijo}.csv", encoding="utf-8-sig")
    resumen(eq).to_csv(DATOS / f"resumen_modelo_cafe{sufijo}.csv", encoding="utf-8-sig")
# Escenario E (entrada de capitales): mismo formato que los demás, para que el paso 3 lo lea igual
comparar(eq_capitales).to_csv(DATOS / "resultado_modelo_cafe_capitales.csv", encoding="utf-8-sig")
resumen(eq_capitales).to_csv(DATOS / "resumen_modelo_cafe_capitales.csv", encoding="utf-8-sig")
# Cifras del escenario E que cita el documento (sección "Brecha y explicación"), en billones de pesos de 2021
pd.Series({
    "ahorro externo base (billones)": round(base["F"] / 1000, 1),
    "ahorro externo que reproduce el ITCR (billones)": round(F_CAPITALES / 1000, 1),
    "entrada adicional de capitales (billones)": round(DELTA_F / 1000, 1),
    "entrada adicional (% del PIB del año base)": round(100 * DELTA_F / PIB_MCS, 1),
    "ITCR objetivo 2023-2025 (%)": round(TCR_OBJETIVO, 2),
}, name="escenario E").to_csv(DATOS / "escenario_E_capitales.csv", encoding="utf-8-sig")
tabla_choques.to_csv(DATOS / "choques_cafe_mineria.csv", encoding="utf-8-sig")
calib_theta.to_csv(DATOS / "calibracion_theta_cafe.csv", encoding="utf-8-sig")
sintomas.to_csv(DATOS / "sintomas_enfermedad_holandesa.csv", encoding="utf-8-sig")
sens.to_csv(DATOS / "sensibilidad_modelo_cafe.csv", encoding="utf-8-sig")
descomp.to_csv(DATOS / "descomposicion_modelo_cafe.csv", encoding="utf-8-sig")
