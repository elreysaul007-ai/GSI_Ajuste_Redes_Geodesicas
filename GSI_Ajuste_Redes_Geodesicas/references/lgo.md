# Leica Geo Office 8.4 (MCP leica-lgo)

## Puente
- `estado_lgo`. Si `puente_activo` es falso: en LGO, **Tools > Script Management**, **clic derecho** en "Geospatial Industry CLAUDE" > **Run** (el doble clic solo selecciona). Aceptar el aviso de ActiveX y dejar esa vista abierta.
- Un bucle largo dentro de `ejecutar_vbs` cuelga LGO. Hacer consultas cortas.
- En la API, la **X de grilla es el Norte**.

## 1. Proyecto y datos
- `crear_proyecto` puede devolver E_FAIL aunque el proyecto se haya creado. Comprobarlo con `listar_proyectos`.
- RINEX con `importar_datos_crudos`. El diálogo Import de la ventana falla con "The parameter is incorrect", y los diálogos no aceptan rutas escritas: hay que navegar.
- Renombrar: `Points.Find(id, eLgoPCCurrent)`, luego `.PointId="BM1"` y `.Update`.
- De la cabecera RINEX se toman `MARKER NAME`, `REC # / TYPE`, `ANT # / TYPE` y `ANTENNA: DELTA H/E/N` para las monografías.

## 2. Punto de control
```vb
p.Points.Create("CBMB", eLgoPCControl, eLgoPSCFixedPositionAndHeight, eLgoCSWGS84Geodetic, eLgo3D, eLgoHeightKindEllipsoidal, lat_rad, lon_rad, h, 0.0)
```
La subclase debe ser **Fixed Position and Height** (clase 8, subclase 12); si no, MOVE3 falla. Latitud y longitud en radianes, negativas en Bolivia (las da `verificar_monografia.py`).

## 3. Antenas
- **LGO ignora sin avisar los ATX con bloques `START OF FREQ RMS`.** Quitarlos antes:
  `awk '/START OF FREQ RMS/{s=1} !s{print} /END OF FREQ RMS/{s=0}' original.atx > limpio.atx`
- Importar en dos lugares: **Management > Antennas** y la pestaña **Antennas** del proyecto (clic derecho > Import Antenna). El desplegable del punto solo lista las del proyecto.
- Asignar en GPS-Proc: clic derecho en el punto > Properties > Antenna Type, y **Yes** a aplicarlo a todo el track.
- **Sin ventana**: en una copia del RINEX, escribir en `ANT # / TYPE`, columnas 21–40, el nombre NGS exacto (modelo en 16 caracteres + radomo en 4, p. ej. `TRM41249.00     NONE`). Con la antena ya en Management, LGO la toma al importar.

## 4. Efemérides
Importar el SP3 con `lgo.ImportPreciseEphemeris ruta`. Después `p.DataProcParameter.EphemerisType = eLgoEphemerisPrecise` y `p.DataProcParameter.Update`. LGO 8.4 no procesa BeiDou.

## 5. Líneas base (en la ventana)
- `p.Process` por API no genera resultados. Hacerlo en **GPS-Proc**: clic derecho en la barra del track > Reference (rojo) o Rover (verde). A veces hace falta un clic izquierdo antes.
- Procesar todas las líneas, incluida **BM1–BM2**: sin ella no hay grados de libertad ni cierres.
- Results: revisar "Ephemeris type: Precise" y ambigüedades fijas. Luego clic derecho > **Store**.

## 6. Ajuste (en la ventana; la API 8.4 no ajusta)
- Menú Adjustment, en orden: **Pre-analysis**, **Compute Network**, **Compute Loops**.
- Criterios: F-test aceptado, W-test bajo el valor crítico y cierres revisados en ppm.
- Los informes se escriben en `%TEMP%\~Rpt\N.html`. Copiarlos enseguida, porque LGO los sobrescribe. PDF con Edge: `--headless=new --no-pdf-header-footer --print-to-pdf=...`.
- Coordenadas ajustadas por VBS: `q.Convert eLgoCSWGS84Geodetic` y luego X, Y, Z (rad, rad, h).

Sigue con [entrega.md](entrega.md).
