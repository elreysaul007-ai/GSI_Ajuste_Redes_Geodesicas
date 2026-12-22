# Redes geodésicas de Bolivia

Reglas para usar una red municipal como control o para recopilar redes.

## Antes de usar un punto como control
1. **Marco**: IGM (MARGEN/SIRGAS) o INRA (SETMIN). El INRA va siempre en carpeta y archivos aparte, con sufijo `_INRA`.
2. **Época**: si la fuente no la dice, preguntar o tratarla como desconocida. No transformar entre épocas.
3. **Coherencia**: UTM contra geodésicas y ECEF, y h − H entre 20 y 55 m.
4. **Calidad**: *A* = con monografía o informe de ajuste. *B* = de listados, mapas o archivos sin respaldo; sirve para ubicar, **no como control**.
5. **Estado físico**: confirmar en campo que el hito existe y no se movió.

## Errores frecuentes en las fuentes
- Grados, minutos y segundos leídos como grados decimales: corren el punto hasta decenas de kilómetros (57 km en una capa nacional del INRA).
- Zona rotulada 19 cuando es 20, o al revés. Decidir por la longitud.
- Este y Norte invertidos; coma decimal perdida.
- PSAD56 rotulado como WGS84: diferencia de unos cientos de metros.
- El mismo hito con dos nombres, o el mismo nombre en dos municipios. Comparar por distancia, no solo por nombre.
- Coordenadas aproximadas de la red pasiva tomadas de mapas: rotularlas como aproximadas.

## Recopilar
- Buscar también dentro de geodatabases (`.gdb`), proyectos de TBC y PDF, por contenido y no solo por nombre de archivo.
- Una carpeta por municipio, con XLSX, KML y SHP, y un consolidado GeoJSON con: punto, municipio, marco, época, zona, E, N, h, H, calidad y fuente.
- Guardar la fuente de cada punto. Ante valores distintos, conservar ambos y señalarlo; no promediar.
- Los puntos de trabajos privados no se publican sin permiso del cliente.
