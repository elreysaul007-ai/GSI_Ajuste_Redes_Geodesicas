# Efemérides, antenas y geoides

`scripts/preparar_datos_gnss.py` calcula las fechas y escribe las URL.

## Efemérides precisas (IGS, servidor BKG)
Raíz: `https://igs.bkg.bund.de/root_ftp/IGS/products`
- Desde la semana GPS 2238: `/<semana>/IGS0OPSFIN_<AAAA><DDD>0000_01D_15M_ORB.SP3.gz`. Las finales tardan unas dos semanas; antes están las rápidas (`IGS0OPSRAP`).
- Semanas anteriores: `/orbits/<semana>/igs<semana><día>.sp3.Z` (GPS) y `/glo_orbits/<semana>/igl<semana><día>.sp3.Z` (GLONASS).
- El producto combinado IGS es **solo GPS**. Con él, GLONASS, Galileo y BeiDou no tienen órbita precisa; decirlo si el usuario espera multiconstelación.
- Descomprimir con `gzip -dk`. Si la descarga da 404, no guardar la respuesta sobre un archivo bueno. Comprobar semana y día en la cabecera del SP3.
- Una sesión que cruza la medianoche UTC (20:00 en Bolivia) necesita los SP3 de los dos días.

## Antenas (NGS)
- `https://geodesy.noaa.gov/ANTCAL/LoadFile?file=<MODELO>_<RADOMO>.atx`, p. ej. `TRM57971.00_NONE.atx`.
- El radomo cambia la calibración: LEIAT504GG con LEIS no es lo mismo que con NONE.
- Usar calibración absoluta en todas las antenas de la red.
- LGO: quitar antes los bloques `START OF FREQ RMS` ([lgo.md](lgo.md)). Infinity: un ATX por conjunto ([infinity.md](infinity.md)).
- Copias en `assets/antenas/`.

### South en TBC
- TBC reconoce la antena por `RINEXName` en `%CommonProgramFiles(x86)%\Trimble\Config\Antenna.ini` (se lee al arrancar). Las calibraciones absolutas salen de `%ProgramData%\Trimble\IGSConfig\ngs_antennas.atx`.
- `SG1Z_K508A` del RINEX corresponde a **STHG1SG1Z-K508A NONE** (Galaxy G1).
- `S82X_K508A` no existe en NGS. Se usa **STHG1S82X_T970A NONE** como sustituta; decirlo en el informe.
- `preparar_antenas_south.py` y `preparar_receptor_sg1z.py` generan los archivos en una carpeta de salida. Respaldar los originales y copiarlos con permiso de administrador. Una actualización de TBC puede revertirlos.
- El RINEX South trae `20120920` como receptor y TBC importa "Unknown". Asignarlo por ocupación: `StaticBlock.Receiver = Receiver('Galaxy G1-S82X', serie)`, en transacción.
- Comprobar: `Antenna.CreateAntennaByRINEXName(nombre)` de `Trimble.Geodetic.Antenna.dll`.

## Geoide EGM2008
- En scripts: `scripts/egm2008_bolivia.npz` cubre Bolivia sin internet. Fuera, pyproj baja la malla (`EPSG:4979` → `EPSG:4326+3855`).
- Orientación: en Bolivia, N va de unos 20 m en el oriente a unos 46 m en el altiplano.
- Borrar `PROJ_LIB`, `PROJ_DATA` y `GDAL_DATA` del entorno del script: PostGIS, QGIS u otros programas dejan un `proj.db` incompatible.

### Instalarlo en TBC
TBC 5.2 no trae EGM2008 para Bolivia ni Perú. `EGM2008Global.ggf`, pese al nombre, cubre solo latitudes 41–82° N.
1. Generar (usa el encabezado de `egm08cl.ggf`, que instala Trimble):
   - Bolivia: `python scripts/crear_ggf_egm2008.py egm08bo.ggf "EGM 2008 Bolivia" -23.5 -9 -70 -57`
   - Perú: `python scripts/crear_ggf_egm2008.py egm08pe.ggf "EGM 2008 Peru" -19 0.5 -82 -68`
2. Copiar a `%ProgramData%\Trimble\GeoData\`, con respaldo previo de `current.csd` y `CoordSystemDatabase.xml`.
3. **Coordinate System Manager** > Modelos de geoide > Añadir: nombre, archivo, EPSG vertical 3855, datum 1027. Guardar con Ctrl+S y reiniciar TBC. TBC lee `current.csd` (binario), no el XML.
4. Comprobar `CSDataBase().FindGeoid('EGM 2008 Bolivia')` y la N de un punto contra pyproj.

Validación: la malla de Bolivia da la misma N que pyproj. La de Perú, contra `egm08cl` de Trimble en los Andes, da RMS de 7 mm y máximo de 8 cm.
N de control en Perú: Lima 23.728, Cusco 46.273, Arequipa 39.701, Piura 11.633, Iquitos 20.435, Tacna 33.672, Puno 45.675.

**Formato GGF**: encabezado de 0x92 bytes, con el nombre en 0x10 (32 caracteres), 6 doubles en 0x30 (latS, latN, lonW, lonE en 0–360, dlat, dlon) y filas y columnas en 0x60 (uint32). Datos float32 de sur a norte y de oeste a este. Al final, 2 doubles con el mínimo y el máximo.

## Factor de escala combinado
`FEC = k · R / (R + h)`, con k el factor UTM del punto, h la altura **elipsoidal** y R el radio medio gaussiano: `R = a·√(1−e²) / (1−e²·sen²φ)`. A 4000 m, usar un radio esférico fijo cambia cerca de 1 ppm.
