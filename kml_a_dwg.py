# Autor: Ivan Mauricio Enriquez
# Conversor KML_DWG

#NOTA: ESTA PARTE DEL PROYECTO AUN TIENE ERRORES AL ESCALAR LOS PUNTOS GPS Y PASARLOS A AUTOCAD, SIGUE EN DESARROLLO


import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import xml.etree.ElementTree as ET
import ezdxf
from pyproj import Transformer

def setup_styles(root: tk.Misc):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except Exception:
        pass
    primary = "#2563eb"; primary_dark = "#1e40af"
    bg = "#0b1220"; card = "#101827"; text = "#e5e7eb"; subtext = "#94a3b8"
    root.configure(bg=bg)
    s.configure("TFrame", background=bg)
    s.configure("Card.TFrame", background=card)
    s.configure("Header.TLabel", background=bg, foreground=text, font=("Segoe UI", 16, "bold"))
    s.configure("SubHeader.TLabel", background=bg, foreground=subtext, font=("Segoe UI", 10))
    s.configure("Title.TLabel", background=card, foreground=text, font=("Segoe UI", 11, "bold"))
    s.configure("Body.TLabel", background=card, foreground=subtext, font=("Segoe UI", 9))
    s.configure("Accent.TButton", foreground="white", background=primary, font=("Segoe UI", 10, "bold"), padding=10)
    s.map("Accent.TButton", background=[("active", primary_dark), ("disabled", "#475569")])
    s.configure("Ghost.TButton", foreground=text, background=card, font=("Segoe UI", 9), padding=8)
    s.map("Ghost.TButton", background=[("active", "#162033")])

def _parse_kml_coords(coord_text: str):

    pts = []
    if not coord_text:
        return pts
    for raw in coord_text.strip().split():
        parts = raw.split(",")
        if len(parts) >= 2:
            try:
                lon = float(parts[0]); lat = float(parts[1])
                pts.append((lon, lat))
            except ValueError:
                continue
    return pts

def _iter_placemarks(root, ns):

    for pm in root.findall(".//kml:Placemark", ns):
        name = pm.findtext("kml:name", default="", namespaces=ns) or ""
        # MultiGeometry
        for geom in pm.findall(".//kml:MultiGeometry", ns):
            yield from _iter_geometries(geom, name, ns)
        
        yield from _iter_geometries(pm, name, ns)

def _iter_geometries(node, name, ns):

    for point in node.findall(".//kml:Point", ns):
        coords = point.findtext(".//kml:coordinates", default="", namespaces=ns)
        pts = _parse_kml_coords(coords)
        if pts:
            yield ("POINTS", name, pts)

    for line in node.findall(".//kml:LineString", ns):
        coords = line.findtext(".//kml:coordinates", default="", namespaces=ns)
        pts = _parse_kml_coords(coords)
        if len(pts) >= 2:
            yield ("LINES", name, pts)

    for poly in node.findall(".//kml:Polygon", ns):
        outer = poly.find(".//kml:outerBoundaryIs/kml:LinearRing/kml:coordinates", ns)
        inners = poly.findall(".//kml:innerBoundaryIs/kml:LinearRing/kml:coordinates", ns)
        outer_pts = _parse_kml_coords(outer.text or "") if outer is not None else []
        inner_rings = [_parse_kml_coords(r.text or "") for r in inners] if inners else []
        if len(outer_pts) >= 3:
            yield ("POLY", name, (outer_pts, inner_rings))

def _auto_epsg_for_lonlat(lon, lat):
    
    zone = int((lon + 180) // 6) + 1
    north = lat >= 0
    return 32600 + zone if north else 32700 + zone  # 326xx = UTM Norte, 327xx = UTM Sur

def _find_first_lonlat(root, ns):
   
    for kind, _name, data in _iter_placemarks(root, ns):
        if kind == "POLY":
            outer, _inners = data
            if outer:
                lon, lat = outer[0]
                return lon, lat
        else:
            pts = data
            if pts:
                lon, lat = pts[0]
                return lon, lat
    return None

def kml_to_dxf(kml_path: str, dxf_path: str,
               label_points: bool = False,
               project_to_utm: bool = True,
               epsg_override: int | None = None):

    ns = {"kml": "http://www.opengis.net/kml/2.2"}
    tree = ET.parse(kml_path)
    root = tree.getroot()


    transformer = None
    if project_to_utm:
        first = _find_first_lonlat(root, ns)
        if first:
            auto_epsg = _auto_epsg_for_lonlat(*first)
        else:
            auto_epsg = 32618  
        epsg = epsg_override or auto_epsg
        transformer = Transformer.from_crs(4326, epsg, always_xy=True)

    def _xy(lon, lat):
        if transformer:
            x, y = transformer.transform(lon, lat)
            return x, y
        return lon, lat


    doc = ezdxf.new(setup="R2010")
    msp = doc.modelspace()

    doc.header["$INSUNITS"] = 6


    for name, color in [("KML_POINTS", 3), ("KML_LINES", 5), ("KML_POLYS", 1), ("KML_HOLES", 2), ("KML_LABELS", 7)]:
        if name not in doc.layers:
            doc.layers.add(name, color=color)


    for kind, name, data in _iter_placemarks(root, ns):
        if kind == "POINTS":
            for lon, lat in data:
                x, y = _xy(lon, lat)
                msp.add_point((x, y), dxfattribs={"layer": "KML_POINTS"})
                if label_points and name:
                    # Colocar el texto por inserción directa 
                    txt = msp.add_text(name, dxfattribs={"layer": "KML_LABELS", "height": 2.5})
                    try:
                        # Algunas versiones tienen set_pos
                        txt.set_pos((x, y))
                    except AttributeError:
                        # Universal y seguro:
                        txt.dxf.insert = (x, y)
        elif kind == "LINES":
            pts_xy = [_xy(lon, lat) for lon, lat in data]
            if len(pts_xy) >= 2:
                msp.add_lwpolyline(pts_xy, dxfattribs={"layer": "KML_LINES"})
        elif kind == "POLY":
            outer, inners = data
            ring_xy = [_xy(lon, lat) for lon, lat in outer]
            if ring_xy[0] != ring_xy[-1]:
                ring_xy.append(ring_xy[0])
            msp.add_lwpolyline(ring_xy, dxfattribs={"layer": "KML_POLYS", "closed": True})
            
            for inner in inners:
                if len(inner) >= 3:
                    ring_in = [_xy(lon, lat) for lon, lat in inner]
                    if ring_in[0] != ring_in[-1]:
                        ring_in.append(ring_in[0])
                    msp.add_lwpolyline(ring_in, dxfattribs={"layer": "KML_HOLES", "closed": True})

    doc.saveas(dxf_path)

def ventana_kml_a_dwg(parent: tk.Misc = None):
    win = tk.Toplevel(parent) if parent else tk.Toplevel()
    win.title("KML → DWG (DXF compatible)")
    win.geometry("920x540")
    win.resizable(False, False)
    setup_styles(win)


    top = ttk.Frame(win, padding=(18, 16, 18, 8))
    top.pack(fill="x")
    ttk.Label(top, text="Conversor KML → DWG (DXF)", style="Header.TLabel").pack(anchor="w")
    ttk.Label(
        top,
        text=("Reproyecta WGS84 (grados) a UTM (metros) para conservar la escala en CAD. "
              "Puedes fijar el EPSG manualmente o dejar auto-detección por el primer punto."),
        style="SubHeader.TLabel"
    ).pack(anchor="w")

    body = ttk.Frame(win, padding=18)
    body.pack(fill="both", expand=True)
    body.columnconfigure(0, weight=1)

    card = ttk.Frame(body, style="Card.TFrame", padding=16)
    card.grid(row=0, column=0, sticky="nsew")
    card.columnconfigure(1, weight=1)

    ttk.Label(card, text="Archivo KML de entrada", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 4))
    in_path = tk.StringVar()
    ttk.Entry(card, textvariable=in_path).grid(row=1, column=0, columnspan=2, sticky="we")
    ttk.Button(card, text="Buscar…", style="Ghost.TButton",
               command=lambda: _pick_kml(in_path)).grid(row=1, column=2, padx=(8, 0))

    ttk.Label(card, text="Salida (DXF)", style="Title.TLabel").grid(row=2, column=0, sticky="w", pady=(12, 4))
    out_path = tk.StringVar()
    ttk.Entry(card, textvariable=out_path).grid(row=3, column=0, columnspan=2, sticky="we")
    ttk.Button(card, text="Guardar como…", style="Ghost.TButton",
               command=lambda: _pick_dxf(out_path)).grid(row=3, column=2, padx=(8, 0))


    opts = ttk.Frame(card, style="Card.TFrame")
    opts.grid(row=4, column=0, columnspan=3, sticky="we", pady=(12, 0))

    var_label = tk.BooleanVar(value=True)
    ttk.Checkbutton(opts, text="Etiquetar puntos con el nombre del Placemark", variable=var_label).pack(anchor="w", pady=(0, 4))

    var_proj = tk.BooleanVar(value=True)
    ttk.Checkbutton(opts, text="Proyectar a UTM (metros) para mantener escala", variable=var_proj).pack(anchor="w")

    epsg_var = tk.StringVar()
    row_epsg = ttk.Frame(opts, style="Card.TFrame")
    row_epsg.pack(fill="x", pady=(6, 0))
    ttk.Label(row_epsg, text="EPSG (opcional, ej. 32618 / 32718):", style="Body.TLabel").pack(side="left")
    ttk.Entry(row_epsg, textvariable=epsg_var, width=12).pack(side="left", padx=(6, 0))


    actions = ttk.Frame(win, padding=(18, 8, 18, 12))
    actions.pack(fill="x")

    def _convert():
        kml = (in_path.get() or "").strip()
        dxf = (out_path.get() or "").strip()
        if not kml:
            messagebox.showerror("Error", "Seleccione un archivo KML.")
            return
        if not dxf:
            messagebox.showerror("Error", "Elija la ruta de salida DXF.")
            return

        epsg = None
        epsg_txt = epsg_var.get().strip()
        if epsg_txt:
            try:
                epsg = int(epsg_txt)
            except Exception:
                messagebox.showwarning("EPSG inválido", "Ingrese un EPSG numérico válido (ej. 32618 o 32718). Se usará auto-detección.")
                epsg = None
        try:
            kml_to_dxf(kml, dxf,
                       label_points=var_label.get(),
                       project_to_utm=var_proj.get(),
                       epsg_override=epsg)
            messagebox.showinfo("Listo", f"DXF creado:\n{dxf}\n\n"
                                         f"Unidades: {'metros (UTM)' if var_proj.get() else 'grados (WGS84)'}\n"
                                         f"Ábrelo en AutoCAD/BricsCAD; puedes guardar como DWG.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo convertir:\n{e}")

    ttk.Button(actions, text="Convertir", style="Accent.TButton", command=_convert).pack(side="left")
    ttk.Button(actions, text="Cerrar", style="Ghost.TButton", command=win.destroy).pack(side="right")
    return win

def _pick_kml(var: tk.StringVar):
    p = filedialog.askopenfilename(filetypes=[("KML", "*.kml"), ("Todos", "*.*")])
    if p:
        var.set(p)

def _pick_dxf(var: tk.StringVar):
    p = filedialog.asksaveasfilename(defaultextension=".dxf", filetypes=[("DXF", "*.dxf")],
                                     initialfile="salida.dxf", title="Guardar DXF como…")
    if p:
        var.set(p)
