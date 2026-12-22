# Entrega

## Formato estándar (LGO e Infinity)
1. `1_Croquis.pdf`: página en plano y página satelital Esri. No usar el croquis impreso desde LGO.
2. `2_PreAnalisis.pdf`
3. `3_Ajuste_De_Red.pdf`
4. `4_Cierres.pdf`
5. `5_Coordenadas_Geodesicas_WGS84.pdf`, con H ortométrica.
6. `6_Coordenadas_WGS84-UTM-ZONA-<zona>` en `.pdf`, `.txt` y `.xlsx`. El Excel lleva logo y **Factor de Escala Combinado**, sin columna de calidad.
7. `7_Monografia_<BM>.docx` y `.pdf`, en 1 hoja.

Solo esos archivos: sin fotos sueltas ni auxiliares. En TBC se usa el orden de [tbc.md](tbc.md).

## Generarla
```
python scripts/entrega.py nuevo <carpeta>      crea carpetas 1 a 9 y DATOS_PROYECTO.xlsx
python scripts/entrega.py generar <carpeta>    escribe 9_RESULTADOS
```
- Llenar `DATOS_PROYECTO.xlsx` (hojas PROYECTO, PUNTOS y LINEAS) con las coordenadas **ajustadas** y cerrarlo.
- Si se dan geodésicas y UTM, comprueba que coincidan a 1 cm. Rechaza puntos fuera de zona.
- Fotos en `7_FOTOS\<Punto>.jpg`; logos en `8_LOGOS` (`izquierdo.png` y `derecho.png`).
- Los informes 2, 3 y 4 vienen del programa de ajuste. Transmitir al usuario todos los avisos.

El MCP gsi-entrega hace lo mismo por herramientas.

## Monografía
- Logo de Geospatial Industry a la izquierda. A la derecha, el escudo o logo que corresponda al cliente.
- Lleva marco y época, UTM, geodésicas, h, H EGM2008 y N; receptor y antena desde el RINEX, la calibración y la etiqueta; foto e imagen satelital.
- Teléfono, email, dirección y fecha de instalación se piden al usuario. No copiarlos de otra monografía.
- **Foto**: real, de esa estación y sin personas. La antena visible debe ser la declarada. Una foto de catálogo no va en una entrega oficial; si el usuario la pide, se rotula "Imagen referencial".
- `borrar_persona.py`: `fill(im, mask, pick)` rellena con parches de textura limpia. Tomar las fuentes a la misma altura y sacar de la máscara las patas del trípode. Usarlo para retirar a quien pasa, no para alterar la estación.

## Antes de entregar
- [ ] Zona UTM según la longitud y época rotulada.
- [ ] h − H = N de EGM2008 en todos los puntos.
- [ ] Antena y altura iguales en RINEX, programa y monografía.
- [ ] Prueba global aprobada y residuales revisados.
- [ ] Comparación con un ajuste previo o un punto conocido, si existe.
- [ ] PDF abiertos y mirados: 1 hoja, logo, foto, textos sin cortar.
- [ ] Sin datos de otro cliente.

## Word y Excel
- Los DOCX se pasan a PDF con Word instalado. Si el Excel está abierto, Windows impide sobrescribirlo: pedir que lo cierren.
- openpyxl pierde imágenes al recargar un libro: generar de nuevo en vez de editar.
