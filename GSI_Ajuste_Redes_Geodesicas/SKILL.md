---
name: GSI_Ajuste_Redes_Geodesicas
description: Procesamiento y ajuste de redes geodésicas GNSS de Geospatial Industry (Bolivia) en Leica Geo Office 8.4 (MCP leica-lgo), Trimble Business Center 5.2 (MCP trimble-tbc) o Leica Infinity 5 (MCP leica-infinity), y generación de la entrega estándar (croquis, pre-análisis, ajuste, cierres, coordenadas WGS84/UTM con EGM2008, Excel con factor combinado, monografías Word/PDF). Úsala SIEMPRE que se hable de RINEX, líneas base, BMs, puntos de control IGM (CBMB, BLPZ, URUS...), antenas calibradas, efemérides precisas, procesar o ajustar una red GNSS, MOVE3, cierres de lazos, chi cuadrado, monografías de BM, altura ortométrica, geoide EGM2008 en TBC, factor de escala combinado, posicionar una CORS, épocas IGM 2010/2024, INRA/SETMIN, redes geodésicas de los municipios de Bolivia, LGO, TBC o Infinity, aunque no se nombre la skill.
---

# GSI · Ajuste de redes geodésicas GNSS

Si existe la carpeta `privado/`, lee también `privado/LEEME.md`: tiene coordenadas de control, rutas de la PC, casos resueltos y logos que no se publican.

Todas las rutas de esta skill son relativas a la carpeta de este SKILL.md. Los scripts funcionan desde cualquier carpeta.

## Qué leer según la tarea
| Tarea | Archivo |
|---|---|
| Ajustar en Leica Geo Office 8.4 | [references/lgo.md](references/lgo.md) |
| Ajustar en Trimble Business Center 5.2 | [references/tbc.md](references/tbc.md) y las recetas de API en [references/tbc_recetas.md](references/tbc_recetas.md) |
| Ajustar en Leica Infinity 5 | [references/infinity.md](references/infinity.md) |
| Control IGM, épocas 2010/2024, INRA | [references/control_epocas_igm.md](references/control_epocas_igm.md) |
| Efemérides, antenas y geoides | [references/efemerides_antenas_geoides.md](references/efemerides_antenas_geoides.md) |
| Carpeta de entrega, monografías, fotos | [references/entrega.md](references/entrega.md) |
| Usar o recopilar redes municipales y del INRA | [references/redes_bolivia.md](references/redes_bolivia.md) |
| Grabar o presentar el proceso en pantalla | [references/presentacion.md](references/presentacion.md) |

Los tres programas ya se usaron de principio a fin. Usa el que pida el usuario; si no lo dice, pregunta cuál tiene abierto.

## Flujo común
1. **Datos previos**: `python scripts/preparar_datos_gnss.py <carpeta RINEX>`. Da semana y día GPS, zona UTM, antena, altura, traslape y las URL de efemérides y calibraciones. La zona UTM sale de la longitud, nunca de la costumbre: al este de 66° O es 20S.
2. **Control**: elegir una sola época y un solo marco. Comprobar cada monografía con `python scripts/verificar_monografia.py` (geodésicas contra ECEF) antes de escribir la coordenada en el programa.
3. **Proyecto**: UTM WGS84 de la zona correcta y geoide EGM2008. Importar RINEX, SP3 y antenas. Mostrar la línea de tiempo y el traslape común.
4. **Antenas y alturas**: revisar una por una contra la cabecera RINEX, la hoja de campo y la monografía. Es la causa más común de un error vertical.
5. **Líneas base**: efemérides precisas y ambigüedades fijas. Contrastar la posición que da cada base antes de ajustar.
6. **Ajuste**: controles fijos en posición y altura elipsoidal. Repetir con el escalar hasta que el factor de referencia sea ≈ 1.00 y la prueba global pase.
7. **Entrega**: con los scripts, solo con coordenadas ajustadas por el programa.

## Reglas
- No inventar coordenadas, series, antenas, alturas, fechas ni calidades. Lo que falta se escribe "POR CONFIRMAR" y se avisa.
- No mezclar épocas (2010 con 2024) ni marcos (IGM con INRA) en una solución. Se entrega una solución por marco.
- La altura ortométrica es EGM2008 (N = h − H). No usar la altura geométrica de las monografías IGM ni EGM96, salvo pedido expreso.
- Un ajuste que pasa la prueba global puede tener un error sistemático (antena, época, control mal copiado). Comparar con un ajuste anterior o con un punto conocido y decir la diferencia.
- Confirmar con el usuario antes de sobrescribir proyectos o resultados.
- Guardar el proyecto apenas termine cada etapa.

## Scripts
| Script | Para qué |
|---|---|
| `preparar_datos_gnss.py` | Lee cabeceras RINEX y arma fechas GPS, zona y URL. No descarga |
| `verificar_monografia.py` | Coordenada de control: geodésicas contra ECEF, UTM, EGM2008 y radianes |
| `entrega.py` | Entrega estándar 1–7 desde `DATOS_PROYECTO.xlsx` (LGO, Infinity o TBC) |
| `tbc_entrega.py` | Entrega de CORS o red ajustada en TBC desde un JSON (`ejemplos/tbc_datos_ejemplo.json`) |
| `crear_ggf_egm2008.py` | Geoide EGM2008 en formato GGF para TBC |
| `preparar_antenas_south.py`, `preparar_receptor_sg1z.py` | Equipos South en la librería de TBC |
| `borrar_persona.py` | Quitar personas de la foto de la estación |

Usar el Python del sistema con las librerías de `requirements.txt`.
