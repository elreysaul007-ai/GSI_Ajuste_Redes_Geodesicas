# Leica Infinity 5 (MCP leica-infinity)

Infinity no tiene API local. El proceso se hace en su ventana y el MCP lee proyectos, informes y RINEX.

## Manejo de la ventana
- Solo acepta clics reales: computer-use con control completo. La captura de pantalla completa sale negra: usar `app_screenshot` de la ventana y `app_release` antes de cada clic. Convertir las coordenadas de la captura a las de pantalla (factor 0.7583 en un monitor de 1920; calcularlo en otros).
- Los diálogos de archivo no aceptan rutas escritas ni muestran carpetas ocultas (ProgramData). Dejar los archivos en una carpeta visible.
- Tras cada paso, comprobar con `puntos_proyecto`, que lee el `.iprj` abierto.

## Flujo
1. `analizar_rinex`: estación, antena, altura, duración y zona. Calcular la zona con la longitud antes de proponerla.
2. **Proyecto nuevo**: sale con sistema de coordenadas **None** y ángulos en **gons**. Asignar UTM WGS84 y poner grados.
3. **Importar** RINEX y SP3 (Import). Mostrar la línea de tiempo.
4. **Renombrar**: Inspector > Features > Point Id > **Apply**.
5. **Antenas**: GNSS Manager > Import > Antennas. Cada conjunto admite **un solo .atx**: unir las antenas en un archivo y marcar *Create Calibration Set*. El conjunto NGS 20 Absolute ya trae muchas.
6. **Control**: Inspector > GNSS > Intervals > icono *Assign Control Point*. Luego el lápiz de *WGS84 Position*, escribir con el formato `20 10 30.12345 S`, **Apply**.
7. **Processing > GNSS > Data**: Ephemeris = **Precise** y el conjunto de calibración.
8. **Procesar**: seleccionar los intervalos > GNSS > **Auto > Process > Store**. Auto calcula todas las líneas, también BM1–BM2.
9. **Ajustar**: si dice *Not enough observations available*, en GNSS > Observations hacer clic derecho > **Adjustment > Use**, y en Adjustments > Coordinate System elegir **WGS 84** (viene en local).
10. **Informes**: con Report Manager abierto, el HTML está en `%TEMP%\<guid>.html`. Copiarlo antes de cerrar y pasarlo a PDF con Edge.
11. **Cierres**: si Infinity no da el informe, calcular el lazo sumando los vectores ECEF y dar el error en mm y ppm. Indicar que es cálculo propio.
12. **Entrega**: `scripts/entrega.py` o el MCP gsi-entrega. Los informes van como `2_`, `3_` y `4_`.

## Alturas de antena
Los RINEX de algunos equipos (CHC i50, p. ej. "HUACE ANT PHASECENTER") pueden traer la altura al centro de fase y no al ARP. En un caso, las alturas ajustadas salieron unos 15 cm por encima de un ajuste anterior y la causa quedó sin aclarar. Si aparece ese texto, contrastar con la hoja de campo (altura, tipo de medida y punto de referencia) y avisar antes de entregar.
