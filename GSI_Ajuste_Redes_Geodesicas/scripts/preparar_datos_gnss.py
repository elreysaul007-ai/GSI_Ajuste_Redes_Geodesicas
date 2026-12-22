"""Datos previos de un ajuste GNSS: semana GPS, dia del ano, zona UTM y URL de efemerides y antenas.

Uso:  python preparar_datos_gnss.py <carpeta_o_archivo_RINEX>        lee las cabeceras (.??o, .??d, .rnx, .crx)
      python preparar_datos_gnss.py --fecha 2024-07-15               solo la fecha
No descarga nada: imprime las URL. Lee solo la cabecera, sin modificar los archivos.
"""
import datetime as dt
import math
import os
import re
import sys

BKG = "https://igs.bkg.bund.de/root_ftp/IGS/products"
NGS = "https://geodesy.noaa.gov/ANTCAL/LoadFile?file="


def fecha_gps(f):
    """(semana GPS, dia de la semana 0=domingo, dia del ano)"""
    n = (f - dt.date(1980, 1, 6)).days
    return n // 7, n % 7, f.timetuple().tm_yday


def url_efemerides(f):
    s, d, doy = fecha_gps(f)
    if s >= 2238:  # el IGS cambio a nombres largos el 27/11/2022
        return [f"{BKG}/{s}/IGS0OPSFIN_{f.year}{doy:03d}0000_01D_15M_ORB.SP3.gz"]
    return [f"{BKG}/orbits/{s}/igs{s}{d}.sp3.Z", f"{BKG}/glo_orbits/{s}/igl{s}{d}.sp3.Z"]


def url_antena(ant):
    """'TRM57971.00     NONE' -> URL del ATX en el NGS (modelo_radomo)."""
    modelo, radomo = ant[:16].strip(), ant[16:20].strip() or "NONE"
    return f"{NGS}{modelo.replace(' ', '_')}_{radomo}.atx"


def geodesicas(x, y, z):
    a, e2 = 6378137.0, 0.00669437999014
    p, lat = math.hypot(x, y), 0.0
    lat = math.atan2(z, p * (1 - e2))
    for _ in range(8):
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        lat = math.atan2(z + e2 * n * math.sin(lat), p)
    return math.degrees(lat), math.degrees(math.atan2(y, x))


def zona(lat, lon):
    return f"{int((lon + 180) // 6) + 1}{'S' if lat < 0 else 'N'}"


def cabecera(ruta):
    d = {"archivo": os.path.basename(ruta)}
    with open(ruta, encoding="latin1") as a:
        for i, l in enumerate(a):
            et, v = l[60:].strip(), l[:60]
            if i == 0 and "RINEX" not in l[60:]:
                return None
            if et == "MARKER NAME":
                d["punto"] = v.strip()
            elif et == "REC # / TYPE / VERS":
                d["receptor"] = f"{v[20:40].strip()} s/n {v[:20].strip()}"
            elif et == "ANT # / TYPE":
                d["antena"], d["ant_serie"] = v[20:40], v[:20].strip()
            elif et == "ANTENNA: DELTA H/E/N":
                d["altura"] = float(v.split()[0])
            elif et == "APPROX POSITION XYZ":
                xyz = [float(q) for q in v.split()[:3]]
                if any(xyz):
                    d["lat"], d["lon"] = geodesicas(*xyz)
            elif et == "INTERVAL":
                d["intervalo"] = float(v.split()[0])
            elif et in ("TIME OF FIRST OBS", "TIME OF LAST OBS"):
                q = v.split()
                d["inicio" if "FIRST" in et else "fin"] = dt.datetime(*map(int, q[:5])) + dt.timedelta(seconds=float(q[5]))
            elif et == "COMMENT" and "PHASECENTER" in v.upper().replace(" ", ""):
                d["aviso"] = f"la cabecera dice '{v.strip()}': comprobar si la altura es al centro de fase o a la base (ARP)"
            elif et == "END OF HEADER":
                return d
    return None


def rinex(ruta):
    if os.path.isfile(ruta):
        yield ruta
        return
    for r, _, fs in os.walk(ruta):
        for f in sorted(fs):
            if re.search(r"\.(\d\d[od]|obs)$|(MO|_O)\.(rnx|crx)$", f, re.I):
                yield os.path.join(r, f)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--fecha":
        fechas, antenas = {dt.date.fromisoformat(sys.argv[2])}, set()
    elif len(sys.argv) == 2:
        hs = [h for h in map(cabecera, rinex(sys.argv[1])) if h]
        if not hs:
            sys.exit("No encontre archivos RINEX de observacion (los .zip, .gz y .Z hay que descomprimirlos).")
        fechas, antenas, zonas = set(), set(), {}
        for h in hs:
            z = zona(h["lat"], h["lon"]) if "lat" in h else "?"
            zonas.setdefault(z, []).append(h.get("punto", "?"))
            ini, fin = h.get("inicio"), h.get("fin")
            print(f"{h.get('punto', '?'):12} {h['archivo']}\n   receptor {h.get('receptor', '?')} | antena {h.get('antena', '?').strip()} "
                  f"| altura {h.get('altura', '?')} m | intervalo {h.get('intervalo', '?')} s | zona {z}\n   {ini} a {fin or '(sin TIME OF LAST OBS)'}")
            if "aviso" in h:
                print("   AVISO:", h["aviso"])
            for q in (ini, fin):
                if q:
                    fechas.add(q.date())
            if h.get("antena", "").strip():
                antenas.add(h["antena"])
        con = [h for h in hs if h.get("inicio") and h.get("fin")]
        if len(con) == len(hs) > 1:
            a, b = max(h["inicio"] for h in con), min(h["fin"] for h in con)
            print(f"\nTraslape comun: {a} a {b} ({b - a})" if b > a else "\nNo hay un tramo comun a todos los archivos (normal si hay varios dias).")
        print("Zonas UTM:", "; ".join(f"{z}: {', '.join(sorted(set(p)))}" for z, p in zonas.items()))
    else:
        sys.exit(__doc__)
    for f in sorted(fechas):
        s, d, doy = fecha_gps(f)
        print(f"\n{f}: semana GPS {s}, dia {d}, DOY {doy:03d}")
        for u in url_efemerides(f):
            print("  ", u)
    if antenas:
        print("\nCalibraciones NGS (si da 404, el nombre del RINEX no es el nombre NGS):")
        for a in sorted(antenas):
            print(f"   {a.strip():22} {url_antena(a)}")


if __name__ == "__main__":
    main()
