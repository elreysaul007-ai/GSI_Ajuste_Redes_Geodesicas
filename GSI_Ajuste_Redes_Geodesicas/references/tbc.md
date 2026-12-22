# Trimble Business Center 5.2 (MCP trimble-tbc)

`estado_tbc` primero. Si el puente no responde: pestaña **Macros > Geospatial Industry CLAUDE**; se repite al abrir otro proyecto o reiniciar TBC. Código listo para `ejecutar_python` en [tbc_recetas.md](tbc_recetas.md).

## 1. Carpetas
`AJUSTE_<LUGAR>\`, con numeración correlativa y una carpeta por base:
```
1_DATOS_<CORS>/      RINEX del receptor a posicionar
2_DATOS_<BASE1>/     RINEX de la base y su monografía (2010 y 2024)
3_DATOS_<BASE2>/     una carpeta más por cada base
N_EFEMERIDES/        SP3, uno por día
N_ANTENAS/           ATX del NGS
N_PROCESAMIENTO/     un .vce por marco de referencia
N_RESULTADOS/<SOLUCION>/
N_MONOGRAFIA/
```
Si el usuario vacía las carpetas de efemérides, antenas, procesamiento o resultados, se regeneran todas, no solo la que nombró.

## 2. Flujo
1. **Proyecto** métrico, World wide/UTM, zona según la longitud, datum WGS 1984 y geoide EGM2008.
2. **Importar** RINEX. Hatanaka (`.26d`, `.crx`) entra tal cual, sin crx2rnx. Los `.L` de navegación Galileo (RINEX 2) no cargan: no hacen falta con SP3. Importar archivo por archivo; si aparece un diálogo, usar la receta `DelayCommand`.
3. **Línea de tiempo** y traslape común.
4. **Efemérides**: importar los SP3 **y** poner `EphemerisType = Precise`. Solo importarlos no basta.
5. **Antenas**: revisar nombre, altura y `AntennaLoadError` de cada ocupación. TBC ya trae las Zephyr Geodetic y la LEIAT504GG con LEIS. Importar un ATX solo si falta.
6. **Controles**: coordenada Global (lat, lon, h) con calidad Control.
7. **Líneas**: para posicionar una CORS, red **radial**. Se **borran las líneas control–control**; desactivarlas no basta, siguen en el plano.
8. **Procesar**: todas en solución fija. Criterios del estilo: máscara 10°; H 0.050 m + 1 ppm (indicador) y 0.100 m + 1 ppm (falla); V 0.100 m + 1 ppm y 0.200 m + 1 ppm.
9. **Coherencia**: comparar la posición de la CORS que da cada base con la media ponderada. Una base que se aparta varios centímetros suele tener mal la época, la antena o la coordenada. Corregir la causa antes de pensar en quitarla.
10. **Ajustar** (sección 3), **guardar enseguida** y sacar los informes.

## 3. Ajuste
- Abrir el panel con `ejecutar_comando('adjustprojectterranet')`. Controles fijos en **2D y h**, sin marcar e. Las casillas y la pestaña Ponderación no responden a clics en segundo plano: las marca el usuario. El botón para ajustar se llama **"Registrar"**.
- La primera corrida suele dar un factor ≈ 3 y no pasar Chi²: las precisiones de las líneas son optimistas. Poner el **escalar igual al factor** y volver a ajustar hasta 1.00 con Chi² (95 %) aprobado.
- El escalar arregla la ponderación, no un error. Si un residual estandarizado supera |2| o una base no es coherente, buscar la causa antes de escalar.
- **Grados de libertad**: además de las 3 coordenadas de la CORS, TBC resuelve 4 parámetros (2 deflexiones, giro y escala). Red radial: `gl = 3·líneas − 3 − 4`: 3 bases dan 2 y 4 bases dan 5. Con 2 líneas no hay redundancia, así que hacen falta **3 bases como mínimo**.

## 4. Zonas UTM
Un punto fuera de la zona del proyecto sale en zona **extendida**. Sirve para el ajuste, pero no se entrega como UTM oficial; se da en su propia zona. Ahí el factor combinado de TBC puede diferir unas 15 ppm del calculado.

## 5. Resultados
| Archivo | Origen |
|---|---|
| `1_Croquis.pdf` | `scripts/tbc_entrega.py` |
| `2_Informe de ajuste de red.pdf` | TBC, por macro (receta "informe oficial") |
| `3_Lista de puntos.pdf` y `.xlsx` | `scripts/tbc_entrega.py` |
| `4_Monografia_<PUNTO>.docx` y `.pdf` | `scripts/tbc_entrega.py` |
| `5_Informe de procesamiento de lineas base.pdf` | TBC, `gnssprocessreport`; lo exporta el usuario desde el visor (Exportar > PDF) |

Copiar `ejemplos/tbc_datos_ejemplo.json` a la carpeta del trabajo (`salida`, `foto` y logos son relativos a ese archivo), llenarlo con las E, N y elevación de `listar_puntos` y ejecutar `python scripts/tbc_entrega.py datos.json`. El script se detiene si h − H no cuadra con EGM2008 (más de 2 cm), lo que delata un geoide equivocado. Su factor combinado coincide con el de TBC a 0.001 ppm dentro de la zona.

**Monografía**: hoja Carta, logo GSI a la izquierda, título `MONOGRAFIA "<ESTACION>"` y debajo, en rojo, el marco: `(IGM MARGEN ROC "EPOCA 2010")`, `(IGM MARGEN ROC "EPOCA 2024")` o `(SETMIN - INRA)`. Bandas azul marino con texto blanco. Una por solución.

## 6. Lo que rompe el puente
- `ReportViewer.LocalReport.Render('PDF')`: cuelga y cierra TBC.
- Leer todas las propiedades de un objeto con `GetValue`, o reflejar `Transform`/`ResultCoordinate`. Listar primero los nombres y leer solo los necesarios.
- `open_application` de computer-use sobre TBC. La pantalla completa sale negra: usar `app_screenshot`.
- TBC reabre el último guardado tras un cierre: sin guardar se pierden proceso y ajuste.
