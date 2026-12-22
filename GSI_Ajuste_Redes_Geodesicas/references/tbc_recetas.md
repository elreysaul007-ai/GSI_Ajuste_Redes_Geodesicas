# Recetas IronPython para TBC (`ejecutar_python`)

Variables del puente: `project`, `wv`, `clr`, `transaccion()`, `comando()`, `recorrer()`. Asignar `result` para devolver datos. Probadas en TBC 5.2.

## Sistema de coordenadas y geoide
```python
import Trimble.Vce.Coordinates.CoordinateSystemDefinition as D
db = D.CSDataBase()
cs = [c for c in db.CSDs if str(c.CoordinateSystem) == 'World wide/UTM' and str(c.Zone) == '19 South'][0]
ge = [g for g in db.Geoids if g.Name == 'EGM 2008 Bolivia'][0]
cont = [o for o in project if o.GetType().Name == 'CSDContainer'][0]
with transaccion() as t:
    cont.ConvertProjectToNewSystem(cs)
    cont.SetGeoid(ge)
    t.Commit()
```

## Importar si `importar_archivo` abre un diálogo
```python
import System
TrimbleOffice.TheOffice.CommandProcessor.DelayCommand("Import", System.Array[object](rutas))
```

## Efemérides precisas (con los SP3 ya importados)
```python
import System
s = [o for o in project if o.GetType().Name == 'ProcessorSettings'][0]
with transaccion() as t:
    s.EphemerisType = System.Enum.Parse(s.EphemerisType.GetType(), 'Precise')
    t.Commit()
result = str(s.EphemerisType)
```

## Puntos de control
```python
import math
from System import DateTime
clr.AddReference('Trimble.Vce.Coordinates')
from Trimble.Vce.Coordinates import Point as TPoint, KeyedIn, CoordSystem, CoordQuality, CoordComponentType
g = lambda d, m, s: -math.radians(d + m / 60.0 + s / 3600.0)      # sur y oeste
control = {'BASE_A': (g(20, 10, 30.12345), g(67, 35, 20.54321), 3700.123)}   # ficticio
pts = dict((p.Name, p) for p in TPoint.GetAllPoints(project))
with transaccion() as t:
    for k, (la, lo, h) in control.items():
        pts[k].AddCoordinate(KeyedIn(CoordSystem.eWGS84, la, lo, CoordQuality.eControl, h, CoordQuality.eControl,
                                     CoordComponentType.eEllipsHeight, DateTime.Now))
    t.Commit()
```
Comprobar con `listar_puntos` que la elevación sea h − N de EGM2008.

## Borrar las líneas control–control
```python
ctrl = ('BASE_A', 'BASE_B', 'BASE_C')
ser = [b.SerialNumber for b in recorrer(wv)
       if b.GetType().Name == 'Baseline' and b.Point1.Name in ctrl and b.Point2.Name in ctrl]
with transaccion() as t:
    for x in ser:
        wv.Remove(x)
    t.Commit()
result = len(ser)
```

## Procesar (dar `timeout_s` de 600)
```python
sel = [o for o in list(project) + list(recorrer(wv)) if o.GetType().Name == 'UserSelection'][0]
sel.Clear()
for o in list(recorrer(wv)):
    if o.GetType().Name == 'Baseline':
        sel.Add(o.SerialNumber)
comando('gnssprocessbaselines')
```
Para empezar de nuevo: `comando('clearprocessingresults')`.

## Leer las líneas
```python
result = []
for b in recorrer(wv):
    if b.GetType().Name == 'Baseline':
        x = list(b.Vectors)[-1]
        result.append((b.Point1.Name, b.Point2.Name, str(b.ProcessStatus), str(x.GPSSolutionType), x.RMS, x.PDOP,
                       x.DeltaXGround, x.DeltaYGround, x.DeltaZGround, x.VarCovarMatrix[0, 0]))
```
Coherencia: ECEF de cada base ± el vector = posición de la CORS según esa base. Comparar contra la media ponderada, en N, E y h.

## Quitar una estación
Solo con el visto bueno del usuario. Borrar primero sus líneas (`wv.Remove(serie)`), luego la ocupación y, en **otra** transacción, el punto:
```python
bk = [o for o in recorrer(wv) if o.GetType().Name == 'StaticState' and str(o.PointID) == 'BASE_C'][0].GetSite()
with transaccion() as t:
    bk.GetSite().Remove(bk.SerialNumber)
    t.Commit()
with transaccion() as t:
    pt.GetSite().Remove(pt.SerialNumber)      # pt: el punto, de TPoint.GetAllPoints(project)
    t.Commit()
```

## Antenas
`StaticState.AntennaInfo`: leer `Name`, `Height` y `AntennaLoadError` (debe ser False).

## Resultado del ajuste
```python
for o in list(project) + list(recorrer(wv)):
    if o.GetType().Name == 'TerraNETResultBlock':
        result = (o.StandardErrorOfUnitWeight, o.ChiSquareTestPassed, o.RedundancyNumber, str(o.UIStatus))
```
Residuales: en `AdjustedVectors`, los campos `m_friendlyName`, `m_residuals_dNEH`, `m_standardized_residuals_dNEH` y `m_sdev_dNEH`.

## Informe oficial de ajuste a PDF
```python
clr.AddReference('Trimble.Vce.UI.GNSS')
from Trimble.Vce.UI.GNSS.Reports import TerraNETAdjustmentReport
comando('report', clr.GetClrType(TerraNETAdjustmentReport))
```
TBC escribe el HTML en `%TEMP%\TBCTemporal\<aleatorio>\`. El cuerpo es el `.html` más grande, no `Rpt*.html`, que es el marco. Pasarlo a PDF:
```
msedge --headless --no-pdf-header-footer --print-to-pdf="2_Informe de ajuste de red.pdf" "<cuerpo>.html"
```

## Guardar
`ejecutar_comando('saveas', [ruta.vce])` la primera vez y `save` después. Otros comandos: `TrimbleOffice.TheOffice.CommandProcessor.CommandList.Keys`.
