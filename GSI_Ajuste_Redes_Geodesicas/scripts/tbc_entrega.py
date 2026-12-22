"""Entrega de un ajuste hecho en Trimble Business Center (una solucion = un marco de referencia).

Uso:  python tbc_entrega.py datos.json [--sin-pdf-monografia]
Escribe en la carpeta "salida" del JSON:
  1_Croquis.pdf            plano y satelital (Esri), con recuadro de detalle si hay puntos muy juntos
  3_Lista de puntos.pdf    E, N, h, H, N geoidal, geodesicas y factor combinado
  3_Lista de puntos.xlsx
  4_Monografia_<punto>.docx y .pdf   una por punto con "monografia"
Los informes 2 (ajuste) y 5 (lineas base) salen de TBC; ver references/tbc.md.
Ejemplo comentado: ejemplos/tbc_datos_ejemplo.json. No ajusta ni inventa datos: lo que falta queda "POR CONFIRMAR".
"""
import json
import math
import os
import sys
import tempfile

import entrega as g  # quita PROJ_LIB y trae geoide, mapas y PDF
from pyproj import Proj, Transformer

FALTA = "POR CONFIRMAR"
NAVY = "1F3864"


def cargar(ruta):
    with open(ruta, encoding="utf-8-sig") as a:
        d = json.load(a)
    zn, sur = int(d["zona"][:-1]), d["zona"][-1].upper() == "S"
    epsg = (32700 if sur else 32600) + zn
    inv, pj = Transformer.from_crs(epsg, 4326, always_xy=True), Proj(epsg)
    d["zona_larga"] = f"{zn} {'SUR' if sur else 'NORTE'}"
    d["_fuera"] = []
    for p in d["puntos"]:
        lon, lat = inv.transform(p["este"], p["norte"])
        if not (math.isfinite(lat) and math.isfinite(lon)):
            sys.exit(f"{p['punto']}: Este/Norte no validos")
        N = g.ondulacion(lat, lon)
        if N is None:
            sys.exit(f"{p['punto']}: no hay EGM2008 en esta zona sin internet")
        if "H" in p and "h" in p and abs(p["h"] - p["H"] - N) > 0.02:
            sys.exit(f"{p['punto']}: h - H = {p['h'] - p['H']:.3f} pero N EGM2008 = {N:.3f}. Revisar el geoide del proyecto de TBC.")
        if "h" not in p:
            p["h"] = p["H"] + N
        p["H"] = p.get("H", p["h"] - N)
        e2 = 0.00669437999014
        R = 6378137 * math.sqrt(1 - e2) / (1 - e2 * math.sin(math.radians(lat)) ** 2)
        p.update(lat=lat, lon=lon, N=p["h"] - p["H"], modelo="EGM2008", control=p.get("clase", "").lower().startswith("control"),
                 fcc=pj.get_factors(lon, lat).meridional_scale * R / (R + p["h"]), fecha_hora=p.get("fecha", d.get("fecha_obs", "")))
        p.setdefault("clase", "Ajustado")
        if int((lon + 180) // 6) + 1 != zn:
            d["_fuera"].append(p["punto"])
    n = {p["punto"] for p in d["puntos"]}
    malas = [li for li in d["lineas"] if not set(li) <= n]
    if malas:
        sys.exit(f"Lineas con puntos que no existen: {malas}")
    return d


# ------------------------------------------------------------------ croquis
def dibujar(ax, d, P, sat, lim, etiquetas=11, zmax=17):
    import matplotlib.patheffects as pe
    halo = [pe.withStroke(linewidth=3, foreground="black")] if sat else None
    if sat:
        f = g.satelital(*lim, zmax=zmax)
        if not f:
            return False
        ax.imshow(f[0], extent=f[1], interpolation="bilinear")
    ax.set_xlim(lim[0], lim[1])
    ax.set_ylim(lim[2], lim[3])
    ax.set_aspect("equal")
    for a, b in d["lineas"]:
        ax.plot(*zip(P[a], P[b]), color="#ffeb3b" if sat else "#d22", lw=1.8 if sat else 1.2, zorder=4, path_effects=halo)
    verde, vistos, ancho = "#39ff6a" if sat else "#0a7d2c", set(), lim[1] - lim[0]
    for p in d["puntos"]:
        x, y = P[p["punto"]]
        if not (lim[0] <= x <= lim[1] and lim[2] <= y <= lim[3]):
            continue
        et = "Control" if p["control"] else "Ajustado"
        est = dict(marker="^", s=130, color=verde, edgecolor="black") if p["control"] else \
            dict(marker="o", s=85, facecolor="white", edgecolor=verde, lw=2.2)
        ax.scatter([x], [y], zorder=5, label="_" if et in vistos else et, **est)
        vistos.add(et)
        cerca = [q for k, q in P.items() if k != p["punto"] and math.dist(q, (x, y)) < ancho * 0.08]
        izq = any(q[0] > x for q in cerca) or x > lim[1] - ancho * 0.22
        ax.annotate(p["punto"], (x, y), xytext=(-9 if izq else 9, 7), textcoords="offset points", fontsize=etiquetas, zorder=6,
                    weight="bold", ha="right" if izq else "left", color="white" if sat else "black", path_effects=halo)
    return True


def croquis(d, pdf):
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    P = {p["punto"]: g.merc(p["lat"], p["lon"]) for p in d["puntos"]}
    xs, ys = zip(*P.values())
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    an, al = max((max(xs) - min(xs)) * 1.3, 600), max((max(ys) - min(ys)) * 1.35, 400)
    an, al = max(an, al * 1.5), max(al, an / 1.5)
    lim = (cx - an / 2, cx + an / 2, cy - al / 2, cy + al / 2)
    # recuadro de detalle: la linea mas corta, si a escala general no se distingue
    corta = min(d["lineas"], key=lambda li: math.dist(P[li[0]], P[li[1]]), default=None)
    detalle = corta if corta and math.dist(P[corta[0]], P[corta[1]]) < an * 0.05 else None
    with PdfPages(pdf) as pp:
        for sat in (False, True):
            fg = g.figura(11.69, 8.27)
            ax = fg.add_axes([0.08, 0.06, 0.89, 0.85])
            if not dibujar(ax, d, P, sat, lim):
                print("AVISO: sin internet, el croquis salio sin la pagina satelital.")
                break
            if detalle:
                a, b = P[detalle[0]], P[detalle[1]]
                r = math.dist(a, b) * 0.85
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                # esquina con menos puntos
                esq = [(0.02, 0.62), (0.62, 0.62), (0.62, 0.05)]
                libre = lambda e: sum(e[0] - .05 < (x - lim[0]) / an < e[0] + .35 and e[1] - .05 < (y - lim[2]) / al < e[1] + .4 for x, y in P.values())
                ex, ey = min(esq, key=libre)
                ins = ax.inset_axes([ex, ey, 0.28, 0.33], zorder=8)
                dibujar(ins, d, P, sat, (mx - r, mx + r, my - r * .8, my + r * .8), 9)
                ins.set_xticks([])
                ins.set_yticks([])
                km = math.dist(a, b) * math.cos(math.radians(g.inv(mx, my)[0])) / 1000
                ins.set_xlabel(f"Detalle {detalle[0]} - {detalle[1]} ({km:.1f} km)", fontsize=8, labelpad=2, backgroundcolor="white")
            ax.xaxis.set_major_locator(MaxNLocator(5))
            ax.yaxis.set_major_locator(MaxNLocator(6))
            import re
            corta_ = lambda v, h: re.sub(r"\.(\d)\d+", r".\1", g.gms(v, h))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: corta_(g.inv(v, cy)[1], "EW")))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: corta_(g.inv(cx, v)[0], "NS")))
            ax.tick_params(labelsize=8)
            ax.grid(ls="--", color="white" if sat else "#999", lw=0.6, alpha=0.6, zorder=3)
            ax.legend(loc="lower left", title="Leyenda", fontsize=9)
            col = "white" if sat else "k"
            ax.annotate("N", xy=(0.975, 0.97), xytext=(0.975, 0.88), xycoords="axes fraction", ha="center", fontsize=12, zorder=9,
                        weight="bold", color=col, arrowprops=dict(arrowstyle="-|>", color=col, lw=2))
            ax.set_title(f"{d['titulo']}   ({d['marco']})\nCroquis de la red - WGS 1984 - "
                         + ("Imagen satelital (Esri World Imagery)" if sat else "Vista en plano"), fontsize=13)
            fg.text(0.99, 0.01, f"{d['institucion']}  ·  Trimble Business Center  ·  {d.get('fecha_obs', '')}", ha="right", fontsize=8, color="#555")
            pp.savefig(fg, dpi=200)


# ------------------------------------------------------------------ lista de puntos
def lista_pdf(d, pdf):
    fg = g.figura(11.69, 8.27)
    fg.text(0.5, 0.93, "Lista de puntos", ha="center", fontsize=18, weight="bold")
    fg.text(0.5, 0.895, f"{d['titulo']}  ·  {d['marco']}", ha="center", fontsize=11)
    fg.text(0.5, 0.868, f"World wide/UTM, WGS 1984, zona {d['zona_larga'].capitalize()}  ·  Geoide EGM2008  ·  Proyecto: {d.get('vce', '')} "
            "(Trimble Business Center)", ha="center", fontsize=9, color="#444")
    cab = ["Punto", "Calidad", "Este (m)", "Norte (m)", "h elips. (m)", "H EGM2008 (m)", "N geoide (m)", "Latitud", "Longitud", "Factor escala comb."]
    filas = [[p["punto"], p["clase"], f"{p['este']:.4f}", f"{p['norte']:.4f}", f"{p['h']:.4f}", f"{p['H']:.4f}", f"{p['N']:.4f}",
              g.gms(p["lat"], "NS"), g.gms(p["lon"], "EW"), f"{p['fcc']:.10f}"] for p in d["puntos"]]
    ax = fg.add_axes([0.03, 0.30, 0.94, 0.54])
    ax.axis("off")
    t = ax.table(cellText=filas, colLabels=cab, loc="upper center", cellLoc="center",
                 colWidths=[.09, .075, .095, .1, .085, .1, .09, .125, .125, .115])
    t.auto_set_font_size(False)
    t.set_fontsize(8)
    t.scale(1, 1.8)
    for (r, _), c in t.get_celld().items():
        if r == 0:
            c.set_facecolor("#" + NAVY)
            c.set_text_props(color="white", weight="bold")
        elif not d["puntos"][r - 1]["control"]:
            c.set_facecolor("#e8f0e0")
    notas = ["Este, Norte y elevación tomados de TBC tras el ajuste de red" + (f" ({d['estadistica']})." if d.get("estadistica") else "."),
             "h elipsoidal = H + N, con N del geoide EGM2008.",
             "Factor de escala combinado = factor de escala UTM × factor de elevación R/(R+h)."]
    if d["_fuera"]:
        notas.append(f"{', '.join(d['_fuera'])}: pertenecen a otra zona UTM; aquí se expresan en la zona {d['zona']} extendida. No usar como UTM oficiales.")
    fg.text(0.03, 0.25, "Notas:", fontsize=9, weight="bold")
    for i, n in enumerate(notas + d.get("notas", [])):
        fg.text(0.03, 0.228 - i * 0.02, "- " + n, fontsize=8)
    fg.text(0.99, 0.01, f"{d['institucion']}  ·  {d.get('fecha', '')}", ha="right", fontsize=8, color="#555")
    fg.savefig(pdf)


def lista_excel(d, xlsx, logo):
    pr = dict(titulo=d["titulo"], zona=d["zona"], zona_larga=d["zona_larga"], marco=d["marco"], software="Trimble Business Center",
              efemerides=d.get("efemerides", ""), antenas=d.get("antenas", ""), institucion=d["institucion"])
    with tempfile.TemporaryDirectory() as td:
        g.excel(pr, d["puntos"], td, logo or "")
        os.replace(os.path.join(td, f"6_Coordenadas_WGS84-UTM-ZONA-{d['zona']}.xlsx"), xlsx)


# ------------------------------------------------------------------ monografia (hoja Carta, plantilla de references/tbc.md)
def monografia(d, p, docx, sat, logos, base):
    from docx import Document
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Emu, Pt, RGBColor
    from PIL import Image
    m, C, L = p["monografia"], WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    v = lambda k: str(m.get(k) or FALTA)
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21.59), Cm(27.94)
    s.top_margin = s.bottom_margin = Cm(1.2)
    s.left_margin = s.right_margin = Cm(1.3)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(8.5)
    st.paragraph_format.space_after = st.paragraph_format.space_before = Pt(0)
    t = doc.add_table(rows=0, cols=6)
    t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
    w = 18.99 / 6

    def fila(*celdas):
        """celdas: (columnas, [(texto, negrita)], centrado, azul)"""
        r, i, out = t.add_row(), 0, []
        for n, tx, centro, azul in celdas:
            c = r.cells[i] if n == 1 else r.cells[i].merge(r.cells[i + n - 1])
            i += n
            c.width, c.vertical_alignment = Cm(w * n), WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pa = c.paragraphs[0]
            pa.alignment = C if centro else L
            pa.paragraph_format.space_before = pa.paragraph_format.space_after = Pt(2)
            for x, neg in tx:
                ru = pa.add_run(x)
                ru.bold = neg
                if azul:
                    ru.font.color.rgb = RGBColor(255, 255, 255)
            if azul:
                sh = OxmlElement("w:shd")
                for k, q in (("val", "clear"), ("color", "auto"), ("fill", NAVY)):
                    sh.set(qn("w:" + k), q)
                c._tc.get_or_add_tcPr().append(sh)
            out.append(c)
        return out

    banda = lambda *tx: fila(*[(6 // len(tx), [(x, True)], True, True) for x in tx])
    par = lambda n, e, x, c=False: (n, [(e + " ", True), (x, False)], c, False)
    tit = lambda n, x: (n, [(x, True)], True, False)
    val = lambda n, x, c=True: (n, [(x, False)], c, False)

    def imagen(c, ruta, ancho, alto, vacio=""):
        if not (ruta and os.path.exists(ruta)):
            c.paragraphs[0].add_run(vacio).font.color.rgb = RGBColor(0x88, 0x88, 0x88)
            return
        with Image.open(ruta) as im:
            e = min(Cm(ancho) / im.width, Cm(alto) / im.height)
            c.paragraphs[0].add_run().add_picture(ruta, Emu(int(im.width * e)), Emu(int(im.height * e)))

    a, b, c = fila((1, [], True, False), (4, [], True, False), (1, [], True, False))
    imagen(a, logos[0], 2.9, 2.0)
    imagen(c, logos[1], 2.9, 2.0)
    ru = b.paragraphs[0].add_run(f'MONOGRAFIA "{p["punto"]}"')
    ru.bold, ru.font.size = True, Pt(16)
    q = b.add_paragraph()
    q.alignment = C
    ru = q.add_run(f"({d['marco']})")
    ru.bold, ru.font.size, ru.font.color.rgb = True, Pt(15), RGBColor(0xE0, 0x20, 0x20)
    banda("INFORMACIÓN ADMINISTRATIVA")
    fila(par(3, "NOMBRE DE LA ESTACION:", m.get("nombre") or p["punto"]), par(3, "FECHA DE INSTALACION:", v("instalacion")))
    fila(par(6, "INSTITUCION U ORGANIZACION RESPONSABLE:", m.get("responsable") or d["institucion"]))
    fila(par(2, "TELEFONO:", v("telefono")), par(2, "EMAIL:", v("email")), par(2, "DIRECCION:", v("direccion")))
    banda("UBICACIÓN ADMINISTRATIVA")
    fila(par(2, "DPTO:", v("dpto")), par(2, "PROV:", v("prov")), par(2, "MPIO:", v("mpio")))
    banda("INFORMACIÓN DE LA OBSERVACIÓN")
    fila(par(2, "DATUM:", "WGS-1984", True), par(2, "ZONA:", d["zona_larga"], True), par(2, "ALT. ANT.:", v("alt_ant"), True))
    fila(tit(2, "COORDENADAS UTM"), tit(2, "COORDENADAS GEOGRAFICAS (GMS/DMS)"), tit(2, "COORDENADAS GEOGRAFICAS (GD/DD)"))
    fila(*[tit(1, x) for x in ("ESTE (X)", "NORTE (Y)", "LATITUD (φ)", "LONGITUD (λ)", "LATITUD (φ)", "LONGITUD (λ)")])
    gd = lambda x: f"{'- ' if x < 0 else ''}{abs(x):.10f}°"
    fila(*[val(1, x) for x in (f"{p['este']:.3f}", f"{p['norte']:.3f}", g.gms(p["lat"], "NS"), g.gms(p["lon"], "EW"), gd(p["lat"]), gd(p["lon"]))])
    fila(tit(2, "ALTURA ELIPSOIDAL:"), val(1, f"{p['h']:.3f}"), tit(2, "ALTURA ORTOMETRICA (EGM2008):"), val(1, f"{p['H']:.3f}"))
    banda("INFORMACIÓN DEL RECEPTOR", "INFORMACIÓN DE LA ANTENA")
    for e, k in (("MARCA:", "marca"), ("MODELO:", "modelo"), ("N° SERIE:", "serie")):
        fila(tit(1, e), val(2, v("rec_" + k), False), tit(1, e), val(2, v("ant_" + k), False))
    banda("FOTOGRAFÍA DE LA ESTACIÓN", "IMG. SATELITAL DE UBICACIÓN")
    a, b = fila((3, [], True, False), (3, [], True, False))
    imagen(a, os.path.join(base, m["foto"]) if m.get("foto") else None, 9.0, 9.0, "Fotografía pendiente")
    imagen(b, sat, 9.0, 9.0, "Imagen pendiente (sin internet)")
    banda("OBSERVACIÓN O COMENTARIO")
    fila(val(6, m.get("comentario") or d.get("comentario", "")))
    doc.add_paragraph().paragraph_format.line_spacing = Pt(1)
    doc.save(docx)
    return [k for k in ("instalacion", "telefono", "email", "direccion", "dpto", "prov", "mpio", "alt_ant", "rec_marca", "rec_modelo", "rec_serie",
                        "ant_marca", "ant_modelo", "ant_serie", "foto") if not m.get(k)]


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    ruta = os.path.abspath(sys.argv[1])
    base, d = os.path.dirname(ruta), cargar(ruta)
    out = os.path.join(base, d["salida"])
    os.makedirs(out, exist_ok=True)
    logos = [os.path.join(base, d[k]) if d.get(k) else g.logo_base(n) for k, n in (("logo_izq", "izquierdo.png"), ("logo_der", "trimble_bc.png"))]
    croquis(d, os.path.join(out, "1_Croquis.pdf"))
    lista_pdf(d, os.path.join(out, "3_Lista de puntos.pdf"))
    lista_excel(d, os.path.join(out, "3_Lista de puntos.xlsx"), logos[0])
    pares = []
    with tempfile.TemporaryDirectory() as td:
        for p in (q for q in d["puntos"] if q.get("monografia")):
            sat = os.path.join(td, "sat.png")
            dx = os.path.join(out, f"4_Monografia_{p['punto']}.docx")
            faltan = monografia(d, p, dx, sat if g.mapa_punto(p, sat) else None, logos, base)
            if faltan:
                print(f"AVISO {p['punto']}: falta {', '.join(faltan)}")
            pares.append((dx, dx[:-5] + ".pdf"))
    if pares and "--sin-pdf-monografia" not in sys.argv:
        for a in g.docx_a_pdf(pares):
            print("AVISO:", a)
    for p in d["puntos"]:
        print(f"{p['punto']:14}{p['clase']:10} E {p['este']:.4f} N {p['norte']:.4f} h {p['h']:.4f} H {p['H']:.4f} Ngeoide {p['N']:.4f} FEC {p['fcc']:.10f}")
    if d["_fuera"]:
        print("AVISO: fuera de la zona", d["zona"] + ":", ", ".join(d["_fuera"]))
    print("Listo:", out)


if __name__ == "__main__":
    main()
