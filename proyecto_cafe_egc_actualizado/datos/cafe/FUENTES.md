# Fuentes de `series_cafe.csv` (descargadas el 2026-12-08)

| Columna | Fuente | Tratamiento |
|---|---|---|
| `precio_externo_usd_lb` | FNC, "Precios, área y producción de café" (Excel Diciembre-2026), hoja "3. Precio Ex_Dock Mensual" (centavos de USD por libra). https://federaciondecafeteros.org/wp-content/uploads/2026/09/Precios-area-y-produccion-de-cafe-Diciembre-2026-1.xlsx (la FNC reemplazó el archivo original, que terminaba en `-2026.xlsx`, por este) | Promedio de los meses del año, dividido entre 100 (USD/lb) |
| `trm_promedio` | Superintendencia Financiera, TRM histórica, datos.gov.co (conjunto mcec-87by). https://www.datos.gov.co/resource/mcec-87by.csv | Promedio de todos los días calendario del año (la TRM de fin de semana se repite) |
| `export_cafe_miles_sacos` | FNC, "Exportaciones de Café Colombiano" (Excel Octubre-2026), hoja "1. Total_Volumen" (miles de sacos de 60 kg). https://federaciondecafeteros.org/wp-content/uploads/2026/10/Exportaciones-Octubre-2026.xlsx | Suma de los meses del año |
| `export_cafe_millones_usd` | FNC, mismo Excel, hoja "2. Total_Valor" (millones de USD, valor nominal, información preliminar) | Suma de los meses del año |
| `meses_precio`, `meses_export` | — | Número de meses con dato. **2026 está incompleto** (precio: ene-nov; exportaciones: ene-oct): no compare sus sumas con años completos. |

# `precios_mineros.csv`

Banco Mundial, Commodity Price Data (Pink Sheet), Excel mensual de diciembre 2026, hoja "Monthly Prices":
https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx
Promedio anual de: Brent (USD/barril), carbón de Sudáfrica (USD/t, referencia del mercado atlántico, donde vende Colombia), oro (USD/onza) y café arábica (USD/kg, sirve para contrastar con el precio de la FNC). 2026 tiene 11 meses.

# `tasa_cambio_real.csv`

Tasa de cambio real bilateral con EE. UU. = TRM × CPI EE. UU. / IPC Colombia, promedio anual de datos mensuales, índice 2023 = 100.
- TRM: datos.gov.co (mcec-87by), promedio mensual de días calendario.
- IPC Colombia: DANE, `anex-IPC-Indices-nov2026.xlsx` (base dic. 2018 = 100): https://www.dane.gov.co/files/operaciones/IPC/nov2026/anex-IPC-Indices-nov2026.xlsx
- CPI-U EE. UU. (serie CUUR0000SA0): API pública del BLS. **Octubre de 2025 no existe** (el BLS no lo publicó), por eso 2025 tiene 11 meses; 2026 llega hasta octubre.
- Es una medida bilateral; la medida oficial multilateral es `itcr_banrep.xlsx` (abajo).

# `itcr_banrep.xlsx`

Banco de la República, "Serie histórica - Índice de la tasa de cambio real (ITCR) mensual", descargado a mano de SUAMECA el 2026-12-08 (1986-12 a 2026-10):
https://suameca.banrep.gov.co/estadisticas-economicas/tablasPreconstruidas/?idDashboard=41403
Seis medidas: ITCR_IPP(NT), ITCR_IPC(NT), ITCR_IPP(T), ITCR_IPC(T), ITCR_C, ITCR(FMI). El paso 3 usa **ITCR_IPC(T)** (comercio total, deflactado con IPC) como medida principal. Variación 2023→2025 de los promedios anuales: entre −10,7% (IPP(T)) y −16,9% (ITCR_C).

# `tcr_bis_paises.csv`

Banco de Pagos Internacionales (BIS), "Effective exchange rates", tasas de cambio efectivas **reales**, canasta **amplia** (broad, 64 economías), mensuales, índice 2020 = 100. Colombia, México, Chile, Perú y Brasil, de 2019-01 a 2026-10. Descargado el 2026-12-12 con la API pública SDMX del BIS (conjunto `WS_EER`, clave `M.R.B.CO+MX+CL+PE+BR`):
https://stats.bis.org/api/v1/data/WS_EER/M.R.B.CO+MX+CL+PE+BR/all?startPeriod=2019-01&endPeriod=2026-10&format=csv
Página del tema: https://data.bis.org/topics/EER
- El archivo se guarda tal como lo entrega el BIS (una fila por país y mes; el valor está en `OBS_VALUE`).
- **Sentido del índice:** en el BIS **sube = apreciación**, al revés que el ITCR del Banco de la República. El paso 3 muestra el cambio en los dos sentidos.
- El paso 3 solo descarga si este archivo no existe; para actualizarlo, bórrelo y corra el paso 3 (el BIS revisa sus series, así que las cifras pueden cambiar un poco).
