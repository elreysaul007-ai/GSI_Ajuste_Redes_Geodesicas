"""Generador de la entrega de un ajuste de red GNSS (formato Geospatial Industry).

Uso:  python entrega.py nuevo <carpeta>     crea carpetas 1 a 9 y DATOS_PROYECTO.xlsx
      python entrega.py generar <carpeta>   escribe la entrega en 9_RESULTADOS

Lee DATOS_PROYECTO.xlsx y escribe en 9_RESULTADOS: croquis, coordenadas (PDF, TXT, XLSX) y monografias
(DOCX y PDF). No ajusta la red: las coordenadas deben venir del ajuste hecho en LGO, TBC o Infinity.
"""
import concurrent.futures
import glob
import html as htm
import io
import math
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
import winreg
from datetime import date, datetime

for _v in ("PROJ_LIB", "PROJ_DATA", "GDAL_DATA"):
    os.environ.pop(_v, None)  # evita el proj.db de otros programas

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from pyproj import Proj, Transformer, network

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)


def logo_base(nombre):
    """Logo propio en privado/logos si existe; si no, el de assets/logos. None si no hay ninguno."""
    for d in ("privado", "assets"):
        x = os.path.join(SKILL, d, "logos", nombre)
        if os.path.exists(x):
            return x
    return None


CARPETAS = ["1_DATOS_CONTROL", "2_DATOS_BM", "3_MONOGRAFIAS_CONTROL", "4_EFEMERIDES", "5_ANTENAS",
            "6_PROCESAMIENTO", "7_FOTOS", "8_LOGOS", "9_RESULTADOS"]
CAMPOS = [  # clave, etiqueta, ayuda
    ("proyecto", "Proyecto", "Nombre corto, p. ej. RED_COLEGIO"),
    ("titulo", "Titulo", "Nombre completo de la red"),
    ("institucion", "Institucion responsable", "Aparece en las monografias"),
    ("telefono", "Telefono", ""),
    ("zona", "Zona UTM", "19S, 20S, 21S..."),
    ("marco", "Marco de referencia", 'p. ej. IGM MARGEN ROC "EPOCA 2010"'),
    ("software", "Software de ajuste", "p. ej. LEICA GEO OFFICE 8.4 / MOVE3"),
    ("efemerides", "Efemerides", "p. ej. precisas IGS"),
    ("antenas", "Calibracion de antenas", "p. ej. NGS"),
    ("fecha", "Fecha del informe", "dd/mm/aaaa"),
]
COLUMNAS = [
    ("punto", "Punto"), ("clase", "Clase"), ("fecha_hora", "Fecha/Hora ajuste"), ("lat", "Latitud"),
    ("lon", "Longitud"), ("este", "Este (m)"), ("norte", "Norte (m)"), ("h", "Alt. elipsoidal (m)"),
    ("H", "Alt. ortometrica (m) [opcional]"), ("calidad", "Desv. est. pos+alt (m)"), ("monografia", "Monografia (SI/NO)"),
    ("instalacion", "Fecha de instalacion"), ("medicion", "Fecha de medicion"), ("dpto", "Departamento"),
    ("prov", "Provincia"), ("mpio", "Municipio"), ("alt_ant", "Altura de antena (m)"),
    ("rec_marca", "Receptor marca"), ("rec_modelo", "Receptor modelo"), ("rec_serie", "Receptor serie"),
    ("ant_marca", "Antena marca"), ("ant_modelo", "Antena modelo (NGS)"), ("ant_serie", "Antena serie"),
    ("comentario", "Comentario [opcional]"),
]
AZUL = "1F3864"


# ------------------------------------------------------------------ proyecto y datos
def crear_proyecto(carpeta):
    """Crea el arbol de carpetas, los logos y DATOS_PROYECTO.xlsx. No sobrescribe nada."""
    for c in CARPETAS:
        os.makedirs(os.path.join(carpeta, c), exist_ok=True)
    for a in ("izquierdo.png", "derecho.png"):
        d = os.path.join(carpeta, "8_LOGOS", a)
        if not os.path.exists(d) and logo_base(a):
            shutil.copy2(logo_base(a), d)
    x = os.path.join(carpeta, "DATOS_PROYECTO.xlsx")
    if not os.path.exists(x):
        escribir_datos(carpeta, {"proyecto": os.path.basename(os.path.normpath(carpeta)),
                                 "fecha": date.today().strftime("%d/%m/%Y")}, [], [])
    return x


def escribir_datos(carpeta, proyecto, puntos, lineas):
    wb = Workbook()

    def encabezar(ws, textos):
        for i, t in enumerate(textos, 1):
            c = ws.cell(1, i, t)
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=AZUL)
            c.alignment = Alignment(wrap_text=True, vertical="center")
            ws.column_dimensions[c.column_letter].width = 19
        ws.freeze_panes = "B2"

    ws = wb.active
    ws.title = "PROYECTO"
    encabezar(ws, ["Campo", "Valor", "Ayuda"])
    for i, (k, et, ay) in enumerate(CAMPOS, 2):
        ws.cell(i, 1, et).font = Font(bold=True)
        ws.cell(i, 2, proyecto.get(k))
        ws.cell(i, 3, ay).font = Font(italic=True, color="808080")
    for c, w in (("A", 28), ("B", 48), ("C", 45)):
        ws.column_dimensions[c].width = w
    ws = wb.create_sheet("PUNTOS")
    encabezar(ws, [c for _, c in COLUMNAS])
    for r, p in enumerate(puntos, 2):
        for i, (k, _) in enumerate(COLUMNAS, 1):
            ws.cell(r, i, p.get(k))
    for lista, col in (('"Control,Ajustado"', "B"), ('"SI,NO"', "K")):
        dv = DataValidation(type="list", formula1=lista, allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}500")
    ws = wb.create_sheet("LINEAS")
    encabezar(ws, ["Desde", "Hasta"])
    for r, (a, b) in enumerate(lineas, 2):
        ws.cell(r, 1, a)
        ws.cell(r, 2, b)
    ws = wb.create_sheet("AYUDA")
    for i, t in enumerate([
            "Escribe las coordenadas AJUSTADAS por LGO, TBC o Infinity; este archivo no ajusta nada.",
            "Da Latitud/Longitud o Este/Norte. Si das ambas, se comprueba que coincidan.",
            "Latitud/Longitud: grados decimales (-17.4934676434) o GMS (17°29'36.48352\" S).",
            "Altura ortometrica vacia: se calcula con EGM2008 (sin internet solo en Bolivia).",
            "Fotos: 7_FOTOS\\<Punto>.jpg (o .png). Logos: reemplaza 8_LOGOS\\izquierdo.png y derecho.png.",
            "Guarda y cierra este archivo antes de generar la entrega."], 1):
        ws.cell(i, 1, t)
    ws.column_dimensions["A"].width = 100
    wb.save(os.path.join(carpeta, "DATOS_PROYECTO.xlsx"))


def texto(v):
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y" if (v.hour, v.minute, v.second) == (0, 0, 0) else "%d/%m/%Y %H:%M:%S")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def numero(v, que):
    if texto(v) == "":
        return None
    try:
        r = float(v) if isinstance(v, (int, float)) else float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError(f"{que}: '{v}' no es un numero") from None
    if not math.isfinite(r):
        raise ValueError(f"{que}: valor no valido")
    return r


def angulo(v, que, maximo):
    """Grados decimales o GMS con hemisferio (S, W u O son negativos)."""
    if texto(v) == "":
        return None
    if isinstance(v, (int, float)):
        g = float(v)
    else:
        s = str(v).strip().upper().replace(",", ".")
        p = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
        if not 1 <= len(p) <= 3:
            raise ValueError(f"{que}: no entiendo '{v}'")
        p += [0, 0]
        if p[1] >= 60 or p[2] >= 60:
            raise ValueError(f"{que}: minutos o segundos fuera de rango en '{v}'")
        g = p[0] + p[1] / 60 + p[2] / 3600
        if s.startswith("-") or re.search(r"(?<![A-Z])(S|W|O|SUR|OESTE)(?![A-Z])", s):
            g = -g
    if abs(g) > maximo:
        raise ValueError(f"{que}: {g} fuera de rango")
    return g


def gms(g, hem):
    t = round(abs(g) * 3600, 5)
    d, r = divmod(t, 3600)
    m, s = divmod(round(r, 5), 60)
    return f"{int(d)}°{int(m):02d}'{s:08.5f}\" {hem[0] if g >= 0 else hem[1]}"


def ondulacion(lat, lon):
    """N de EGM2008 (m): malla 2.5' incluida para Bolivia; fuera de ella, red de PROJ. None si no hay."""
    g = np.load(os.path.join(HERE, "egm2008_bolivia.npz"))
    N, paso = g["N"], float(g["paso"])
    y, x = (lat - float(g["lat0"])) / paso, (lon - float(g["lon0"])) / paso
    i, j = math.floor(y), math.floor(x)
    if 0 <= i < N.shape[0] - 1 and 0 <= j < N.shape[1] - 1:
        a, b = y - i, x - j
        return float((1 - a) * ((1 - b) * N[i, j] + b * N[i, j + 1]) + a * ((1 - b) * N[i + 1, j] + b * N[i + 1, j + 1]))
    try:
        network.set_network_enabled(True)
        t = Transformer.from_crs("EPSG:4979", "EPSG:4326+3855", always_xy=True, only_best=True)
        H = t.transform(lon, lat, 0.0, errcheck=True)[2]
        return -H if math.isfinite(H) else None
    except Exception:
        return None


def leer_datos(carpeta):
    x = os.path.join(carpeta, "DATOS_PROYECTO.xlsx")
    if not os.path.exists(x):
        raise ValueError(f"No existe {x}. Crea primero el proyecto.")
    wb = load_workbook(x, data_only=True)
    avisos, errores = [], []
    et = {e: k for k, e, _ in CAMPOS}
    pr = {k: "" for k, _, _ in CAMPOS}
    for r in wb["PROYECTO"].iter_rows(min_row=2, values_only=True):
        if r[0] in et:
            pr[et[r[0]]] = texto(r[1])
    m = re.fullmatch(r"(\d{1,2})\s*([NS])", pr["zona"].upper())
    if not m or not 1 <= int(m[1]) <= 60:
        raise ValueError("Hoja PROYECTO: escribe la Zona UTM, por ejemplo 19S.")
    zn, sur = int(m[1]), m[2] == "S"
    pr["zona"], pr["zona_larga"] = f"{zn}{m[2]}", f"{zn} {'SUR' if sur else 'NORTE'}"
    pr["proyecto"] = pr["proyecto"] or os.path.basename(os.path.normpath(carpeta))
    pr["titulo"] = pr["titulo"] or pr["proyecto"]
    epsg = (32700 if sur else 32600) + zn
    ida, pj = Transformer.from_crs(4326, epsg, always_xy=True), Proj(f"EPSG:{epsg}")
    ws = wb["PUNTOS"]
    cols = {c: k for k, c in COLUMNAS}
    cab = [cols.get(c.value) for c in ws[1]]
    puntos, ids = [], set()
    for fila, r in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
        d = {k: v for k, v in zip(cab, r) if k}
        pid = texto(d.get("punto"))
        if not pid:
            if any(v is not None for v in r):
                errores.append(f"PUNTOS fila {fila}: falta el nombre del punto")
            continue
        try:
            if pid.upper() in ids:
                raise ValueError("punto repetido")
            ids.add(pid.upper())
            if re.search(r'[\\/:*?"<>|]', pid):
                raise ValueError('el nombre no puede llevar \\ / : * ? " < > |')
            lat, lon = angulo(d.get("lat"), "Latitud", 90), angulo(d.get("lon"), "Longitud", 180)
            e, n = numero(d.get("este"), "Este"), numero(d.get("norte"), "Norte")
            h, H = numero(d.get("h"), "Altura elipsoidal"), numero(d.get("H"), "Altura ortometrica")
            if h is None:
                raise ValueError("falta la altura elipsoidal")
            if lat is not None and lon is not None:
                e2, n2 = ida.transform(lon, lat)
                if e is not None and n is not None and not math.hypot(e - e2, n - n2) <= 0.01:
                    raise ValueError(f"Este/Norte no coincide con Latitud/Longitud (difieren {math.hypot(e - e2, n - n2):.3f} m; "
                                     "revisa zona, signos o que no esten invertidos)")
                e, n = e2, n2
            elif e is not None and n is not None:
                lon, lat = ida.transform(e, n, direction="INVERSE")
            else:
                raise ValueError("faltan coordenadas (Latitud/Longitud o Este/Norte)")
            if not (math.isfinite(lat) and math.isfinite(lon) and math.isfinite(e)):
                raise ValueError("coordenadas fuera de rango")
            if abs(lon - (zn * 6 - 183)) > 4 or (lat < 0) != sur:
                raise ValueError(f"cae fuera de la zona {pr['zona']} (lat {lat:.5f}, lon {lon:.5f})")
            modelo = "EGM2008"
            if H is None:
                N = ondulacion(lat, lon)
                H = None if N is None else h - N
                if N is None:
                    avisos.append(f"{pid}: sin altura ortometrica (EGM2008 no disponible sin internet en esta zona).")
            else:
                N, modelo = h - H, "Indicado por el usuario"
                avisos.append(f"{pid}: se uso la altura ortometrica escrita en el Excel, no la de EGM2008.")
            k = pj.get_factors(lon, lat).meridional_scale
            e2_ = 0.00669437999014
            R = 6378137 * math.sqrt(1 - e2_) / (1 - e2_ * math.sin(math.radians(lat)) ** 2)  # radio medio gaussiano
            p = {c: texto(d.get(c)) for c, _ in COLUMNAS}
            clase = p["clase"] or "Ajustado"
            p.update(punto=pid, lat=lat, lon=lon, este=e, norte=n, h=h, H=H, N=N, modelo=modelo, fcc=k * R / (R + h),
                     control=clase.lower().startswith(("control", "fij")), clase=clase,
                     calidad=numero(d.get("calidad"), "Desv. est."))
            p["monografia"] = p["monografia"].upper().startswith("S") if p["monografia"] else not p["control"]
            puntos.append(p)
        except ValueError as ex:
            errores.append(f"PUNTOS fila {fila} ({pid}): {ex}")
    nombres = {p["punto"].upper(): p["punto"] for p in puntos}
    lineas = []
    for fila, r in enumerate(wb["LINEAS"].iter_rows(min_row=2, max_col=2, values_only=True), 2):
        a, b = texto(r[0]).upper(), texto(r[1]).upper()
        if not a and not b:
            continue
        if a in nombres and b in nombres:
            lineas.append((nombres[a], nombres[b]))
        elif not errores:
            errores.append(f"LINEAS fila {fila}: {a or '?'} - {b or '?'} no esta en PUNTOS")
    if not puntos and not errores:
        errores.append("La hoja PUNTOS esta vacia.")
    if errores:
        raise ValueError("Corrige DATOS_PROYECTO.xlsx:\n- " + "\n- ".join(errores))
    if not any(p["control"] for p in puntos):
        avisos.append("No hay ningun punto de clase Control.")
    return pr, puntos, lineas, avisos


def f(v, dec):
    return "" if v is None else f"{v:.{dec}f}"


# ------------------------------------------------------------------ PDF
def edge():
    disco = os.environ.get("SystemDrive", "C:")
    # Claude y Codex arrancan los MCP con pocas variables de entorno: mejor el registro y rutas fijas
    for n, e in (("msedge.exe", r"Microsoft\Edge\Application\msedge.exe"), ("chrome.exe", r"Google\Chrome\Application\chrome.exe")):
        rutas = [os.path.join(p, e) for p in (disco + r"\Program Files (x86)", disco + r"\Program Files", os.environ.get("LOCALAPPDATA", ""))]
        for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                rutas.insert(0, winreg.QueryValue(raiz, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + n).strip('"'))
            except OSError:
                pass
        for x in rutas:
            if os.path.exists(x):
                return x
    raise RuntimeError("No encuentro Microsoft Edge ni Chrome para crear los PDF.")


def html_a_pdf(ruta_html, pdf):
    tmp = tempfile.mkdtemp(prefix="gsi_")
    try:
        sal = os.path.join(tmp, "s.pdf")
        subprocess.run([edge(), "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={tmp}\\perfil",
                        "--no-pdf-header-footer", f"--print-to-pdf={sal}",
                        "file:" + urllib.request.pathname2url(os.path.abspath(ruta_html))],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=90)
        if not os.path.exists(sal):
            raise RuntimeError(f"Edge no pudo crear {os.path.basename(pdf)}")
        shutil.copyfile(sal, pdf)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def docx_a_pdf(pares):
    """Convierte con Word (misma maquetacion). Devuelve avisos."""
    try:
        import pythoncom
        import win32com.client
        pythoncom.CoInitialize()
        w = win32com.client.DispatchEx("Word.Application")
    except Exception:
        return ["No hay Microsoft Word: las monografias quedaron solo en DOCX (abrelas y exportalas a PDF)."]
    av = []
    try:
        w.Visible, w.DisplayAlerts = False, 0
        for dx, pdf in pares:
            d = w.Documents.Open(os.path.abspath(dx), ReadOnly=True, AddToRecentFiles=False)
            if d.ComputeStatistics(2) > 1:
                av.append(f"{os.path.basename(dx)} ocupa mas de 1 hoja: acorta textos.")
            d.ExportAsFixedFormat(os.path.abspath(pdf), 17)
            d.Close(False)
    except Exception as ex:
        av.append(f"Word no pudo exportar las monografias a PDF: {ex}")
    finally:
        w.Quit()
    return av


# ------------------------------------------------------------------ coordenadas
def coordenadas(pr, puntos, out):
    base = os.path.join(out, f"6_Coordenadas_WGS84-UTM-ZONA-{pr['zona']}")
    with open(base + ".txt", "w", encoding="utf-8-sig", newline="\r\n") as t:
        t.write("Punto\tClase\tFecha/Hora\tEste\tNorte\tAlt. Elipsoidal\tAlt. Ortometrica\tOndulacion N\tDesv. Est. Pos+Alt\n")
        for p in puntos:
            t.write("\t".join([p["punto"], p["clase"], p["fecha_hora"], f(p["este"], 4), f(p["norte"], 4), f(p["h"], 4),
                               f(p["H"], 4), f(p["N"], 4), f(p["calidad"], 4)]) + "\n")
    css = ("@page{size:letter landscape;margin:12mm}body{font-family:Arial;font-size:11px}h2{font-size:14px;margin:0}"
           ".s{color:#444;margin:4px 0 14px}table{border-collapse:collapse;width:100%}th{background:#1F3864;color:#fff;"
           "border:1px solid #999;padding:4px;text-align:left}td{border:1px solid #bbb;padding:4px}"
           "td.n{text-align:right;font-family:Consolas,monospace}.p{margin-top:18px;color:#666;font-size:10px}")
    pie = " · ".join(x for x in (pr["institucion"], pr["software"] and "Ajuste " + pr["software"],
                                 "Modelo geoidal EGM2008" if all(p["modelo"] == "EGM2008" for p in puntos) else "",
                                 pr["fecha"]) if x)

    def tabla(sistema, cab, filas, pdf):
        e = htm.escape
        h = (f"<html><head><meta charset='utf-8'><style>{css}</style></head><body><h2>Puntos del proyecto: {e(pr['proyecto'])}"
             f" &nbsp; (Sistema: {sistema}, unidades: m)</h2><div class='s'>{e(pr['titulo'])}</div><table><tr>"
             + "".join(f"<th>{c}</th>" for c in cab) + "</tr>"
             + "".join("<tr>" + "".join(f"<td{' class=n' if i > 2 else ''}>{e(v)}</td>" for i, v in enumerate(r)) + "</tr>" for r in filas)
             + f"</table><div class='p'>{e(pie)}</div></body></html>")
        with tempfile.TemporaryDirectory() as td:
            hp = os.path.join(td, "t.html")
            with open(hp, "w", encoding="utf-8") as a:
                a.write(h)
            html_a_pdf(hp, pdf)

    ini = lambda p: [p["punto"], p["clase"], p["fecha_hora"]]
    cab = ["Punto", "Clase", "Fecha/Hora"]
    tabla("WGS 1984 geodésicas", cab + ["Latitud", "Longitud", "Alt. Elipsoidal", "Alt. Ortométrica"],
          [ini(p) + [gms(p["lat"], "NS"), gms(p["lon"], "EW"), f(p["h"], 4), f(p["H"], 4)] for p in puntos],
          os.path.join(out, "5_Coordenadas_Geodesicas_WGS84.pdf"))
    tabla(f"WGS-84 UTM zona {pr['zona']}", cab + ["Este", "Norte", "Alt. Elipsoidal", "Alt. Ortométrica", "Ondulación N"],
          [ini(p) + [f(p[c], 4) for c in ("este", "norte", "h", "H", "N")] for p in puntos], base + ".pdf")


def excel(pr, puntos, out, logo):
    from openpyxl.drawing.image import Image as XI
    wb = Workbook()
    ws = wb.active
    ws.title = "Coordenadas"
    ws.sheet_view.showGridLines = False
    ws["D1"], ws["D1"].font = f"COORDENADAS AJUSTADAS · {pr['titulo'].upper()}", Font(bold=True, size=15, color=AZUL)
    ws["D2"] = " · ".join(x for x in (f"WGS 84 / UTM zona {pr['zona_larga'].lower()}", pr["marco"], pr["software"]) if x)
    ws["D2"].font = Font(size=10, color="595959")
    ws.row_dimensions[1].height, ws.row_dimensions[2].height = 38, 24
    if os.path.exists(logo):
        im = XI(logo)
        im.width, im.height = im.width * 78 / im.height, 78
        ws.add_image(im, "A1")
    lado = Side(style="thin", color="BFBFBF")
    borde = Border(left=lado, right=lado, top=lado, bottom=lado)
    cab = [("Punto", 12), ("Clase", 12), ("Fecha/Hora", 20), ("Este (m)", 15), ("Norte (m)", 16), ("Alt. Elipsoidal (m)", 18),
           ("Alt. Ortométrica (m)", 20), ("Ondulación N (m)", 17), ("Factor de Escala Combinado", 28)]
    for i, (t, w) in enumerate(cab, 1):
        c = ws.cell(4, i, t)
        c.font, c.fill, c.border = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=AZUL), borde
        c.alignment = Alignment(horizontal="center")
        ws.column_dimensions[c.column_letter].width = w
    for r, p in enumerate(puntos, 5):
        vals = [p["punto"], p["clase"], p["fecha_hora"]]
        vals += [None if p[c] is None else round(p[c], 4) for c in ("este", "norte", "h", "H", "N")] + [round(p["fcc"], 8)]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v)
            c.border, c.font = borde, Font(bold=i == 1)
            if i > 3:
                c.number_format = "0.00000000" if i == 9 else "0.0000"
            if r % 2 == 0:
                c.fill = PatternFill("solid", fgColor="DDEBF7")
    ctrl = ", ".join(p["punto"] for p in puntos if p["control"])
    notas = " · ".join(x for x in (ctrl and "Control: " + ctrl, pr["efemerides"] and "Efemérides: " + pr["efemerides"],
                                   pr["antenas"] and "Antenas: " + pr["antenas"], pr["institucion"]) if x)
    for r, t in enumerate((notas, "Factor combinado = factor de escala UTM (k) × factor de elevación R/(R+h). Distancia de cuadrícula "
                                  "= distancia horizontal medida con estación total × factor combinado."), len(puntos) + 6):
        ws.cell(r, 1, t).font = Font(size=9, color="595959")
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(os.path.join(out, f"6_Coordenadas_WGS84-UTM-ZONA-{pr['zona']}.xlsx"))


# ------------------------------------------------------------------ mapas
RT = 6378137.0


def merc(lat, lon):
    return RT * math.radians(lon), RT * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def inv(x, y):
    return math.degrees(2 * math.atan(math.exp(y / RT)) - math.pi / 2), math.degrees(x / RT)


def satelital(x0, x1, y0, y1, zmax=17):
    """Mosaico Esri World Imagery en Web Mercator: (imagen, extent) o None sin internet."""
    from PIL import Image
    L = math.pi * RT
    for z in range(zmax, 0, -1):
        n = 2 ** z
        a, b = int((x0 + L) / (2 * L) * n), int((x1 + L) / (2 * L) * n)
        c, d = int((L - y1) / (2 * L) * n), int((L - y0) / (2 * L) * n)
        if (b - a + 1) * (d - c + 1) <= 42:
            break
    url = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{}/{}/{}"

    def baja(t):
        rq = urllib.request.Request(url.format(z, t[1], t[0]), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(rq, timeout=12) as r:
            return t, Image.open(io.BytesIO(r.read())).convert("RGB")
    try:
        im = Image.new("RGB", ((b - a + 1) * 256, (d - c + 1) * 256))
        with concurrent.futures.ThreadPoolExecutor(6) as ex:
            for (tx, ty), t in ex.map(baja, [(i, j) for i in range(a, b + 1) for j in range(c, d + 1)]):
                im.paste(t, ((tx - a) * 256, (ty - c) * 256))
    except Exception:
        return None
    u = 2 * L / n
    return im, (a * u - L, (b + 1) * u - L, L - (d + 1) * u, L - c * u)


def figura(w, h):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    fg = Figure(figsize=(w, h))
    FigureCanvasAgg(fg)
    return fg


def mapa_punto(p, png):
    x, y = merc(p["lat"], p["lon"])
    s = 1 / math.cos(math.radians(p["lat"]))
    dx, dy = 420 * s, 365 * s
    r = satelital(x - dx, x + dx, y - dy, y + dy)
    if not r:
        return False
    fg = figura(4.6, 4.0)
    ax = fg.add_axes([0, 0, 1, 1])
    ax.imshow(r[0], extent=r[1], interpolation="bilinear")
    ax.set_xlim(x - dx, x + dx)
    ax.set_ylim(y - dy, y + dy)
    ax.set_aspect("auto")
    ax.axis("off")
    ax.scatter([x], [y], marker="v", s=260, color="#e3201b", edgecolor="white", lw=1.5, zorder=5)
    ax.annotate(p["punto"], (x, y), xytext=(0, 16), textcoords="offset points", ha="center", color="#e3201b", fontsize=14,
                weight="bold", zorder=6, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.text(0.01, 0.01, "Esri World Imagery", transform=ax.transAxes, fontsize=6, color="white")
    fg.savefig(png, dpi=150)
    return True


def croquis(pr, puntos, lineas, pdf):
    import matplotlib.patheffects as pe
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    P = {p["punto"]: merc(p["lat"], p["lon"]) for p in puntos}
    xs, ys = [v[0] for v in P.values()], [v[1] for v in P.values()]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    an, al = max((max(xs) - min(xs)) * 1.35, 600), max((max(ys) - min(ys)) * 1.45, 400)
    an, al = max(an, al * 1.45), max(al, an / 1.45)
    lim = (cx - an / 2, cx + an / 2, cy - al / 2, cy + al / 2)
    with PdfPages(pdf) as pp:
        for sat in (False, True):
            fondo = satelital(*lim) if sat else None
            if sat and not fondo:
                return ["Sin internet: el croquis salio sin la pagina satelital."]
            fg = figura(11.69, 8.27)
            ax = fg.add_subplot()
            halo = [pe.withStroke(linewidth=3, foreground="black")] if sat else None
            if sat:
                ax.imshow(fondo[0], extent=fondo[1], interpolation="bilinear")
                ax.text(0.995, 0.005, "Esri World Imagery", transform=ax.transAxes, fontsize=6, color="white", ha="right")
            ax.set_xlim(lim[0], lim[1])
            ax.set_ylim(lim[2], lim[3])
            ax.set_aspect("equal")
            for a, b in lineas:
                ax.plot(*zip(P[a], P[b]), color="#ffeb3b" if sat else "#d22", lw=1.8 if sat else 1.2, zorder=4, path_effects=halo)
            verde, vistos = "#39ff6a" if sat else "#0a7d2c", set()
            for p in puntos:
                x, y = P[p["punto"]]
                et = "Control" if p["control"] else "Ajustado"
                est = dict(marker="^", s=140, color=verde, edgecolor="black") if p["control"] else \
                    dict(marker="o", s=80, facecolor="white", edgecolor=verde, lw=2.2)
                ax.scatter([x], [y], zorder=5, label="_" if et in vistos else et, **est)
                vistos.add(et)
                # si hay un vecino encima, la etiqueta va abajo
                abajo = any(q[1] > y and math.dist(q, (x, y)) < an * 0.06 for k, q in P.items() if k != p["punto"])
                ax.annotate(p["punto"], (x, y), xytext=(9, -17 if abajo else 7), textcoords="offset points", fontsize=11,
                            weight="bold", zorder=6, color="white" if sat else "black", path_effects=halo)
            ax.xaxis.set_major_locator(MaxNLocator(5))
            ax.yaxis.set_major_locator(MaxNLocator(6))
            corta = lambda g, hh: re.sub(r"\.(\d)\d+", r".\1", gms(g, hh))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: corta(inv(v, cy)[1], "EW")))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: corta(inv(cx, v)[0], "NS")))
            ax.tick_params(labelsize=8)
            ax.grid(ls="--", color="white" if sat else "#999", lw=0.6, alpha=0.6 if sat else 1, zorder=3)
            ax.legend(loc="lower left", title="Leyenda", fontsize=9)
            col = "white" if sat else "k"
            ax.annotate("N", xy=(0.97, 0.95), xytext=(0.97, 0.86), xycoords="axes fraction", ha="center", fontsize=12,
                        weight="bold", color=col, path_effects=halo, arrowprops=dict(arrowstyle="-|>", color=col, lw=2))
            ax.set_title(f"{pr['titulo']}\nCroquis de la red geodésica - WGS 1984 - "
                         + ("Imagen satelital" if sat else "Vista en plano"), fontsize=13)
            fg.text(0.99, 0.01, " · ".join(x for x in (pr["institucion"], pr["fecha"]) if x), ha="right", fontsize=8, color="#555")
            fg.tight_layout()
            pp.savefig(fg, dpi=200)
    return []


# ------------------------------------------------------------------ monografias
def comentario(pr, p, puntos):
    if p["comentario"]:
        return p["comentario"]
    ctrl = ", ".join(q["punto"] for q in puntos if q["control"])
    t = "COORDENADAS DEL PUNTO DE CONTROL" if p["control"] else "COORDENADAS OBTENIDAS POR AJUSTE DE RED GNSS"
    if not p["control"]:
        t += f" ({pr['software']})" if pr["software"] else ""
        t += f" A PARTIR DE {ctrl}" if ctrl else ""
    t += f", REFERIDAS AL MARCO {pr['marco']}." if pr["marco"] else "."
    if p["calidad"]:
        t += f" DESVIACIÓN ESTÁNDAR POSICIÓN + ALTURA: {p['calidad']:.4f} m."
    return t


def monografia(pr, p, puntos, logos, foto, sat, destino):
    from docx import Document
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Emu, Mm, Pt, RGBColor
    from PIL import Image, ImageOps
    ANCHO = 31.9  # mm por columna
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Mm(215.9), Mm(279.4)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Mm(12)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(8.5)
    st.paragraph_format.space_after = st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.line_spacing = 1
    t = d.add_table(0, 6)
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    for c in t.columns:
        c.width = Mm(ANCHO)

    def fila(celdas, alto=5.2):
        """celdas: (columnas, [(texto, negrita)] o ruta de imagen, opciones)"""
        r = t.add_row()
        r.height = Mm(alto)
        i = 0
        for n, cont, o in celdas:
            c = r.cells[i] if n == 1 else r.cells[i].merge(r.cells[i + n - 1])
            c.width = Mm(ANCHO * n)
            i += n
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            pa = c.paragraphs[0]
            if o.get("centro", True):
                pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if o.get("azul"):
                sh = OxmlElement("w:shd")
                for k, v in (("val", "clear"), ("color", "auto"), ("fill", "0B2A5B")):
                    sh.set(qn("w:" + k), v)
                c._tc.get_or_add_tcPr().append(sh)
            if o.get("img"):
                if not (cont and os.path.exists(cont)):
                    pa.add_run(o.get("vacio", "")).font.color.rgb = RGBColor(0x88, 0x88, 0x88)
                    continue
                im = ImageOps.exif_transpose(Image.open(cont))  # respeta la orientacion del celular
                im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                im.thumbnail((1100, 1100))
                b = io.BytesIO()
                im.save(b, "PNG") if im.mode == "RGBA" else im.save(b, "JPEG", quality=88)
                b.seek(0)
                e = min(Mm(ANCHO * n - 5) / im.width, Mm(alto - 3) / im.height)
                pa.add_run().add_picture(b, Emu(int(im.width * e)), Emu(int(im.height * e)))
                continue
            for k, (tx, neg) in enumerate(cont):
                if o.get("titulo") and k:
                    pa = c.add_paragraph()
                    pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
                ru = pa.add_run(tx)
                ru.bold = neg
                if o.get("azul"):
                    ru.font.color.rgb = RGBColor(255, 255, 255)
                if o.get("titulo"):
                    ru.font.size = Pt(13 if k else 16)
                    if k:
                        ru.font.color.rgb = RGBColor(0xFF, 0x66, 0)

    def par(n, et, v, centro=False):
        return n, [(et + " ", True), (v, False)], {"centro": centro}

    def b(n, tx, neg=True, centro=True):
        return n, [(tx, neg)], {"centro": centro}

    def h(*tx):
        fila([(6 // len(tx), [(x, True)], {"azul": True}) for x in tx])

    fila([(1, logos[0], {"img": True}),
          (4, [(f'MONOGRAFIA "{p["punto"]}"', True)] + ([(f"({pr['marco']})", True)] if pr["marco"] else []), {"titulo": True}),
          (1, logos[1], {"img": True})], 34)
    h("INFORMACIÓN ADMINISTRATIVA")
    fila([par(3, "NOMBRE DE LA ESTACION:", p["punto"]), par(3, "FECHA DE INSTALACION:", p["instalacion"])])
    fila([par(6, "INSTITUCION U ORGANIZACION RESPONSABLE:", pr["institucion"])])
    fila([par(2, "TELEFONO:", pr["telefono"]), par(2, "PROYECTO:", pr["proyecto"]), par(2, "FECHA DE MEDICION:", p["medicion"])])
    h("UBICACIÓN ADMINISTRATIVA")
    fila([par(2, "DPTO:", p["dpto"]), par(2, "PROV:", p["prov"]), par(2, "MPIO:", p["mpio"])])
    h("INFORMACIÓN DE LA OBSERVACIÓN")
    fila([par(2, "DATUM:", "WGS-1984", True), par(2, "ZONA:", pr["zona_larga"], True), par(2, "ALT. ANT.:", p["alt_ant"], True)])
    fila([b(2, "COORDENADAS UTM"), b(2, "COORD. GEOGRAFICAS (GMS/DMS)"), b(2, "COORD. GEOGRAFICAS (GD/DD)")])
    fila([b(1, x) for x in ("ESTE (X)", "NORTE (Y)", "LATITUD (φ)", "LONGITUD (λ)", "LATITUD (φ)", "LONGITUD (λ)")])
    fila([b(1, x, False) for x in (f(p["este"], 3), f(p["norte"], 3), gms(p["lat"], "NS"), gms(p["lon"], "EW"),
                                   f"{p['lat']:.10f}°", f"{p['lon']:.10f}°")])
    fila([b(2, "ALTURA ELIPSOIDAL:"), b(1, f(p["h"], 3), False), b(2, "ALTURA ORTOMETRICA:"), b(1, f(p["H"], 3) or "—", False)])
    fila([b(2, "MODELO GEOIDAL:"), b(1, p["modelo"] if p["H"] is not None else "—", False), b(2, "ONDULACIÓN GEOIDAL (N):"),
          b(1, f(p["N"], 3) or "—", False)])
    h("INFORMACIÓN DEL RECEPTOR", "INFORMACIÓN DE LA ANTENA")
    for et, k in (("MARCA:", "marca"), ("MODELO:", "modelo"), ("N° SERIE:", "serie")):
        fila([b(1, et), b(2, p["rec_" + k], False, False), b(1, et), b(2, p["ant_" + k], False, False)])
    h("FOTOGRAFÍA DE LA ESTACIÓN", "IMG. SATELITAL DE UBICACIÓN")
    fila([(3, foto, {"img": True, "vacio": "Fotografía pendiente"}),
          (3, sat, {"img": True, "vacio": "Imagen pendiente (sin internet)"})], 82)
    h("OBSERVACIÓN O COMENTARIO")
    fila([b(6, comentario(pr, p, puntos), False)], 12)
    d.add_paragraph().paragraph_format.line_spacing = Pt(1)  # parrafo final obligatorio, sin ocupar otra hoja
    d.save(destino)


# ------------------------------------------------------------------ reportes de LGO
REPORTES = [("2_PreAnalisis.pdf", r"Pre-?\s*Analysis|Pre-?\s*an[aá]lisis"),
            ("3_Ajuste_De_Red.pdf", r"Network\s+Adjustment|Ajuste\s+de\s+red"),
            ("4_Cierres.pdf", r"Loops\s+and\s+Misclosures|Cierres")]


def leer_html(ruta):
    with open(ruta, "rb") as a:
        b = a.read()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16", "replace")
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def reportes_lgo(carpeta, origen=""):
    """Convierte los informes MOVE3 (HTML) mas recientes de LGO en 2_, 3_ y 4_ .pdf."""
    out = os.path.join(carpeta, "9_RESULTADOS")
    os.makedirs(out, exist_ok=True)
    origen = origen or os.path.join(tempfile.gettempdir(), "~Rpt")
    hechos = {}
    for r in sorted(glob.glob(os.path.join(glob.escape(origen), "*.htm*")), key=os.path.getmtime, reverse=True):
        t = re.sub(r"<(style|script|title).*?</\1>|<!--.*?-->|<[^>]+>", " ", leer_html(r), flags=re.S | re.I)
        t = re.sub(r"\s+", " ", htm.unescape(t)).strip()[:400]
        for pdf, patron in REPORTES:
            if re.search(patron, t[:60], re.I):  # el titulo es lo primero del informe
                if pdf not in hechos:
                    html_a_pdf(r, os.path.join(out, pdf))
                    m = re.search(r"Project name:\s*(\S+)", t)
                    hechos[pdf] = {"origen": r, "proyecto_lgo": m[1] if m else "?",
                                   "fecha": datetime.fromtimestamp(os.path.getmtime(r)).strftime("%d/%m/%Y %H:%M")}
                break
    return {"convertidos": hechos, "faltan": [p for p, _ in REPORTES if p not in hechos], "carpeta_buscada": origen}


# ------------------------------------------------------------------ todo
def generar(carpeta):
    carpeta = os.path.abspath(carpeta)
    pr, puntos, lineas, avisos = leer_datos(carpeta)
    out = os.path.join(carpeta, "9_RESULTADOS")
    os.makedirs(out, exist_ok=True)
    logos = [os.path.join(carpeta, "8_LOGOS", x) for x in ("izquierdo.png", "derecho.png")]
    coordenadas(pr, puntos, out)
    excel(pr, puntos, out, logos[0])
    avisos += croquis(pr, puntos, lineas, os.path.join(out, "1_Croquis.pdf"))
    if not lineas:
        avisos.append("Hoja LINEAS vacia: el croquis salio sin lineas base.")
    pares = []
    with tempfile.TemporaryDirectory() as td:
        for p in (q for q in puntos if q["monografia"]):
            fotos = [os.path.join(carpeta, "7_FOTOS", f"{p['punto']}.{e}") for e in ("jpg", "jpeg", "png")]
            foto = next((x for x in fotos if os.path.exists(x)), None)
            if not foto:
                avisos.append(f"{p['punto']}: falta la foto 7_FOTOS\\{p['punto']}.jpg")
            png = os.path.join(td, f"{len(pares)}.png")
            if not mapa_punto(p, png):
                avisos.append(f"{p['punto']}: sin imagen satelital (no hay internet).")
            dx = os.path.join(out, f"7_Monografia_{p['punto']}.docx")
            monografia(pr, p, puntos, logos, foto, png, dx)
            pares.append((dx, dx[:-5] + ".pdf"))
        if pares:
            avisos += docx_a_pdf(pares)
    for x, _ in REPORTES:
        if not os.path.exists(os.path.join(out, x)):
            avisos.append(f"Falta {x}: es un informe del programa de ajuste.")
    return {"resultados": out, "archivos": sorted(os.listdir(out)), "avisos": avisos}


if __name__ == "__main__":
    import sys
    try:
        modo, ruta = sys.argv[1], sys.argv[2].strip().strip('"')
        if modo == "nuevo":
            print("Proyecto creado. Llena:", crear_proyecto(ruta))
        else:
            res = generar(ruta)
            print("Archivos en", res["resultados"])
            for x in res["archivos"]:
                print("  ", x)
            for x in res["avisos"]:
                print("AVISO:", x)
    except PermissionError as ex:
        sys.exit(f"ERROR: cierra este archivo y repite: {ex.filename}")
    except (ValueError, RuntimeError) as ex:
        sys.exit(f"ERROR: {ex}")
