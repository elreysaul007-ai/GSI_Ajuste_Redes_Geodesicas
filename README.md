# GSI · Ajuste de redes geodésicas GNSS

Skill de Claude para procesar y ajustar redes geodésicas GNSS en Bolivia y generar la entrega completa: croquis, coordenadas, factor de escala combinado y monografías. Reúne la experiencia de **Geospatial Industry** con tres programas:

- Leica Geo Office 8.4
- Trimble Business Center 5.2
- Leica Infinity 5

## Qué incluye

| Carpeta | Contenido |
|---|---|
| `SKILL.md` | Flujo común, reglas y guía de lectura |
| `references/` | Guía por programa, recetas de API para TBC, épocas IGM 2010/2024, INRA, efemérides, antenas, geoides y entrega |
| `scripts/` | Lectura de cabeceras RINEX, comprobación de monografías, generación de la entrega y geoide EGM2008 para TBC |
| `assets/` | Logo y calibraciones de antena del NGS |
| `ejemplos/` | Archivo de datos ficticio para probar |

## Instalación (Windows, PowerShell)

```powershell
Copy-Item -Recurse .\GSI_Ajuste_Redes_Geodesicas "$env:USERPROFILE\.claude\skills\"
pip install -r .\GSI_Ajuste_Redes_Geodesicas\requirements.txt
```

Si ya la tienes instalada, usa `Copy-Item -Recurse -Force`: actualiza los archivos y conserva tu carpeta `privado/`. Abre una sesión nueva de Claude Code después de copiar.

## Prueba rápida

```powershell
cd GSI_Ajuste_Redes_Geodesicas
python scripts\tbc_entrega.py ejemplos\tbc_datos_ejemplo.json
```

Escribe croquis, lista de puntos y monografía en `ejemplos\resultado_ejemplo`. Los datos son ficticios.

## Requisitos

- Windows y Python 3.10 o superior.
- Microsoft Word, para pasar las monografías a PDF, y Microsoft Edge o Chrome para los demás PDF.
- Internet para la imagen satelital. EGM2008 funciona sin internet en Bolivia.
- Licencia propia de LGO, TBC o Infinity.
- Los servidores MCP `leica-lgo`, `trimble-tbc`, `leica-infinity` y `gsi-entrega` **no están en este repositorio**. Sin ellos, las guías y los scripts sirven, pero Claude no puede manejar los programas en vivo.

## Datos privados

Crea `GSI_Ajuste_Redes_Geodesicas/privado/` para lo que no debe publicarse: coordenadas de control, datos de clientes y logos (`privado/logos/izquierdo.png`, `derecho.png`, `trimble_bc.png`). La skill la lee si existe y `.gitignore` la excluye. El repositorio no trae coordenadas de control: pídelas al IGM.

## Aviso

Los scripts no ajustan redes: dan formato a coordenadas ajustadas por el programa. El profesional responsable debe revisar los resultados.

Leica Geo Office e Infinity son marcas de Leica Geosystems, y Trimble Business Center, de Trimble. Este proyecto no está afiliado a ellas. Las calibraciones de antena provienen del National Geodetic Survey (NOAA). El logo de Geospatial Industry pertenece a la empresa.

## Contacto

Geospatial Industry · Bolivia · WhatsApp +591 69416051
