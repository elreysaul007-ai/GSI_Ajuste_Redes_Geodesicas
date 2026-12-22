"""Comprueba una coordenada de control antes de cargarla: geodesicas contra ECEF de la misma monografia.

Uso:  python verificar_monografia.py "20 10 30.12345 S" "67 35 20.54321 W" 3700.123 2284682.82665 -5540047.79734 -2187171.41680   (datos ficticios)
Escribe tambien la UTM, la altura EGM2008 y lat/lon en radianes (lo que piden las API de LGO y TBC).
"""
import math
import os
import sys

for v in ("PROJ_LIB", "PROJ_DATA", "GDAL_DATA"):
    os.environ.pop(v, None)
from pyproj import Transformer  # noqa: E402

from entrega import angulo, ondulacion  # noqa: E402


def main():
    if len(sys.argv) not in (4, 7):
        sys.exit(__doc__)
    lat, lon = angulo(sys.argv[1], "Latitud", 90), angulo(sys.argv[2], "Longitud", 180)
    h, *xyz = (float(v.replace(",", ".")) for v in sys.argv[3:])
    z = int((lon + 180) // 6) + 1
    e, n = Transformer.from_crs(4326, (32700 if lat < 0 else 32600) + z, always_xy=True).transform(lon, lat)
    N = ondulacion(lat, lon)
    print(f"Zona {z}{'S' if lat < 0 else 'N'}   E {e:.4f}   N {n:.4f}   h {h:.4f}")
    print(f"EGM2008: N {N:.4f}   H {h - N:.4f}" if N is not None else "EGM2008: sin datos en esta zona")
    print(f"Radianes: lat {math.radians(lat)!r}   lon {math.radians(lon)!r}")
    if xyz:
        c = Transformer.from_crs(4979, 4978, always_xy=True).transform(lon, lat, h)
        d = math.dist(c, xyz)
        print(f"Diferencia geodesicas - ECEF: {d * 1000:.1f} mm ->", "COINCIDE" if d < 0.003 else "NO COINCIDE: revisar digitos, signos o epoca")
        sys.exit(0 if d < 0.003 else 1)


if __name__ == "__main__":
    main()
