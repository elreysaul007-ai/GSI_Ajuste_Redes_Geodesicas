"""Genera un GGF de Trimble (EGM2008, 1'x1') para un recuadro, usando pyproj (us_nga_egm08_25).
Uso: python crear_ggf_egm2008.py salida.ggf "EGM 2008 Bolivia" latS latN lonW lonE
Plantilla de encabezado: egm08cl.ggf de %ProgramData%/Trimble/GeoData."""
import os, sys, struct, numpy as np, pyproj
from pyproj import Transformer
out, name, s, n, w, e = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
pyproj.network.set_network_enabled(True)
d = 1/60
nr, nc = int(round((n-s)/d))+1, int(round((e-w)/d))+1
tpl = bytearray(open(os.path.join(os.environ['ProgramData'], 'Trimble/GeoData/egm08cl.ggf'),'rb').read(0x92))
tpl[0x10:0x30] = name.encode('ascii')[:32].ljust(32, b' ')
w360, e360 = w % 360, (w % 360) + (e - w)
tpl[0x30:0x60] = struct.pack('<6d', s, n, w360, e360, d, d)
tpl[0x60:0x68] = struct.pack('<2I', nr, nc)
lat = s + np.arange(nr)*d; lon = w + np.arange(nc)*d
LON, LAT = np.meshgrid(lon, lat)
t = Transformer.from_crs('EPSG:4979', 'EPSG:4326+3855', always_xy=True)
_, _, H = t.transform(LON.ravel(), LAT.ravel(), np.full(LON.size, 100.0))
N = (100.0 - np.asarray(H)).astype('<f4').reshape(nr, nc)
if not np.isfinite(N).all(): sys.exit('pyproj devolvio NaN: falta la malla us_nga_egm08_25')
with open(out, 'wb') as f:
    f.write(tpl); f.write(N.tobytes()); f.write(struct.pack('<2d', float(N.min()), float(N.max())))
print(out, nr, nc, N.min(), N.max())
