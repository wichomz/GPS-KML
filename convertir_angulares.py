# Autor: Ivan Mauricio Enriquez
# Conversor de coordenadas angulares a KML (DMS, DDM, DD)

import re
import pandas as pd
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# Conversion de coordenadas

def _to_float(x) -> float:
    
    """Convierte string con coma o punto a float."""
    return float(str(x).strip().replace(",", "."))

def dms_to_dd(deg: int, minu: int, sec: float, sign: int = 1) -> float:
    
    """Convierte grados/min/seg a grados decimales con signo."""
    return sign * (abs(deg) + minu/60.0 + sec/3600.0)

def _parse_compacto(hem: str, num: str) -> float:
    
    """Convierte coordenadas en formato compacto a decimal."""

    num = num.replace(",", ".")
    if "." in num:
        entero, frac = num.split(".", 1)
        sec_frac = float("0." + ''.join(ch for ch in frac if ch.isdigit()))
    else:
        entero, sec_frac = num, 0.0

    entero = ''.join(ch for ch in entero if ch.isdigit())
    if not entero.isdigit() or len(entero) < 4:
        raise ValueError(f"Formato compacto inválido: {hem}{num}")

    deg_digits = len(entero) - 4
    deg = int(entero[:deg_digits]) if deg_digits > 0 else 0
    minu = int(entero[deg_digits:deg_digits+2])
    sec  = int(entero[deg_digits+2:deg_digits+4]) + sec_frac

    dd = deg + minu/60.0 + sec/3600.0
    if hem in ("S", "W"):
        dd = -dd
    return dd

def _parse_block(hem: str, body: str) -> float:
    """Convierte un bloque angular (DMS, DDM o DD) a decimal."""

    body = body.strip().replace("º", " ").replace("°", " ").replace("'", " ").replace('"', " ")
    body = re.sub(r"\s+", " ", body)

    if re.fullmatch(r"\d+[.,]?\d*", body):
        return _parse_compacto(hem, body)


    nums = [_to_float(x) for x in body.replace(",", ".").split() if x.strip()]
    if len(nums) == 3:        # DMS
        dd = nums[0] + nums[1]/60.0 + nums[2]/3600.0
    elif len(nums) == 2:      # DDM
        dd = nums[0] + nums[1]/60.0
    elif len(nums) == 1:      # Decimal con hemisferio
        dd = nums[0]
    else:
        raise ValueError(f"Bloque DMS inválido: {hem} {body}")

    if hem in ("S", "W"):
        dd = -dd
    return dd

def _is_num(tok: str) -> bool:
    if tok is None:
        return False
    t = tok.strip().replace(",", ".")
    try:
        float(t)
        return True
    except Exception:
        return False

def _rebuild_to_prefixed(raw: str):
    """Normaliza coordenadas a formato con hemisferio al inicio."""
    s = str(raw).upper()

    
    trans = {
        "º": " ", "°": " ", "’": " ", "′": " ", "'": " ",
        "”": " ", "″": " ", '"': " ", ";": " "
    }
    for k, v in trans.items():
        s = s.replace(k, v)

    s = re.sub(r"\s+", " ", s).strip()

    toks = s.split()

    lat_trip = None; lat_hem = None
    lon_trip = None; lon_hem = None

    def take_prev_triplet(i):

        if i-3 >= 0 and all(_is_num(toks[j]) for j in (i-3, i-2, i-1)):
            return [toks[i-3], toks[i-2], toks[i-1]]
        return None

    def take_next_triplet(i):

        if i+3 <= len(toks) and all(_is_num(toks[j]) for j in (i+1, i+2, i+3)):
            return [toks[i+1], toks[i+2], toks[i+3]]
        return None


    for i, tk in enumerate(toks):
        if tk in ("N", "S") and (lat_trip is None):

            trip = take_prev_triplet(i) or take_next_triplet(i)
            if trip:
                lat_trip = trip; lat_hem = tk
        elif tk in ("E", "W") and (lon_trip is None):
            trip = take_prev_triplet(i) or take_next_triplet(i)
            if trip:
                lon_trip = trip; lon_hem = tk


    def relax_capture(side="lat"):
        nonlocal lat_trip, lat_hem, lon_trip, lon_hem

        for i, tk in enumerate(toks):
            if side == "lat" and tk in ("N", "S") and lat_trip is None:
                seq = None

                if i+2 < len(toks) and _is_num(toks[i+1]) and _is_num(toks[i+2]):
                    seq = [toks[i+1], toks[i+2], "0"]

                elif i-2 >= 0 and _is_num(toks[i-1]) and _is_num(toks[i-2]):
                    seq = [toks[i-2], toks[i-1], "0"]

                elif i+1 < len(toks) and _is_num(toks[i+1]):
                    seq = [toks[i+1], "0", "0"]
                elif i-1 >= 0 and _is_num(toks[i-1]):
                    seq = [toks[i-1], "0", "0"]
                if seq:
                    lat_trip = seq; lat_hem = tk
            if side == "lon" and tk in ("E", "W") and lon_trip is None:
                seq = None
                if i+2 < len(toks) and _is_num(toks[i+1]) and _is_num(toks[i+2]):
                    seq = [toks[i+1], toks[i+2], "0"]
                elif i-2 >= 0 and _is_num(toks[i-1]) and _is_num(toks[i-2]):
                    seq = [toks[i-2], toks[i-1], "0"]
                elif i+1 < len(toks) and _is_num(toks[i+1]):
                    seq = [toks[i+1], "0", "0"]
                elif i-1 >= 0 and _is_num(toks[i-1]):
                    seq = [toks[i-1], "0", "0"]
                if seq:
                    lon_trip = seq; lon_hem = tk

    if lat_trip is None:
        relax_capture("lat")
    if lon_trip is None:
        relax_capture("lon")

    if lat_trip and lon_trip and lat_hem and lon_hem:
        lat_body = " ".join(lat_trip)
        lon_body = " ".join(lon_trip)
        return True, f"{lat_hem} {lat_body}", f"{lon_hem} {lon_body}"
    return False, None, None






def parse_one(coord_str: str):
    """Convierte una coordenada completa a (lat, lon)."""

    raw = str(coord_str)


    ok, lat_pref, lon_pref = _rebuild_to_prefixed(raw)
    if ok:

        hlat, lat_body = lat_pref.split(" ", 1)
        hlon, lon_body = lon_pref.split(" ", 1)
        return (_parse_block(hlat, lat_body), _parse_block(hlon, lon_body))


    s = raw.upper()
    s = (s.replace("º", " ").replace("°", " ")
           .replace("'", " ").replace("’", " ").replace("′", " ")
           .replace('"', " ").replace("”", " ").replace("″", " "))
    s = re.sub(r"[;]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()

    s_suf = re.sub(r"(\d[\d\s.,]*?)\s*([NS])\b", r"\2 \1", s)
    s_suf = re.sub(r"(\d[\d\s.,]*?)\s*([EW])\b", r"\2 \1", s_suf)

    pat_pref_latlon = re.compile(r"(?:^|\s)([NS])\s*([0-9\s.,]+)\s+([EW])\s*([0-9\s.,]+)(?:\s|$)")
    pat_pref_lonlat = re.compile(r"(?:^|\s)([EW])\s*([0-9\s.,]+)\s+([NS])\s*([0-9\s.,]+)(?:\s|$)")

    m = pat_pref_latlon.search(s_suf)
    if m:
        hlat, lat_body, hlon, lon_body = m.groups()
        return (_parse_block(hlat, lat_body), _parse_block(hlon, lon_body))
    m = pat_pref_lonlat.search(s_suf)
    if m:
        hlon, lon_body, hlat, lat_body = m.groups()
        return (_parse_block(hlat, lat_body), _parse_block(hlon, lon_body))

    m = pat_pref_latlon.search(s)
    if m:
        hlat, lat_body, hlon, lon_body = m.groups()
        return (_parse_block(hlat, lat_body), _parse_block(hlon, lon_body))
    m = pat_pref_lonlat.search(s)
    if m:
        hlon, lon_body, hlat, lat_body = m.groups()
        return (_parse_block(hlat, lat_body), _parse_block(hlon, lon_body))

    raise ValueError(f"No se pudo interpretar la coordenada: {coord_str}")

def parse_row(lat, lon, coord_unica):
    """Procesa coordenadas desde columnas separadas o una sola."""
    if coord_unica and str(coord_unica).strip():
        return parse_one(coord_unica)
    else:
        lat_s = str(lat).upper()
        lon_s = str(lon).upper()
        return parse_one(f"{lat_s} {lon_s}")

def generar_kml_angulares(archivo_excel, archivo_salida, col_lat=None, col_lon=None, col_coord=None, col_nombre=None):
    """FUNCION PARA CREAR EL ARCHIVO KML A PARTIR DEL EXCEL"""

    df = pd.read_excel(archivo_excel)

    cols = {c.strip().upper(): c for c in df.columns}

    col_coord = col_coord or cols.get("CORDENADAS") or cols.get("COORDENADAS")
    if not col_coord:
        for k in ["COORDENADA", "GPS", "COORD", "CORDENADA", "CORDENADAS GPS", "UBICACION", "UBICACIÓN"]:
            if k in cols:
                col_coord = cols[k]; break

    if not col_coord:
        col_lat = col_lat or cols.get("LAT") or cols.get("LATITUD")
        col_lon = col_lon or cols.get("LON") or cols.get("LONG") or cols.get("LONGITUD")
        if not (col_lat and col_lon):
            raise ValueError("No se encontró columna 'COORDENADAS/CORDENADAS' ni pares 'LAT/LON' en el Excel.")

    if not col_nombre:
        for cand in ["NOMBRE", "PUNTO", "NUMERO", "NÚMERO", "ID", "CODIGO", "CÓDIGO"]:
            if cand in cols:
                col_nombre = cols[cand]; break

    kml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<kml xmlns="http://www.opengis.net/kml/2.2">', '<Document>']

    for idx, row in df.iterrows():
        try:
            if col_coord:
                lat, lon = parse_row(None, None, row[col_coord])
            else:
                lat, lon = parse_row(row[col_lat], row[col_lon], None)
        except Exception:

            try:
                if col_coord:
                    txt = str(row[col_coord])
                    txt = re.sub(r"([NS])(\d)", r"\1 \2", txt.upper())
                    txt = re.sub(r"([EW])(\d)", r"\1 \2", txt)
                    lat, lon = parse_one(txt)
                else:
                    lat, lon = parse_one(f"{row.get(col_lat,'')} {row.get(col_lon,'')}")
            except Exception as e2:
                print(f"Fila con error: {e2} | Valor: {row.to_dict()}")
                continue

        name = str(row.get(col_nombre, "")).strip() if col_nombre else ""
        name = name or f"Punto {idx+1}"


        desc = "<![CDATA[<table border='1' style='border-collapse:collapse;'>"
        for c in df.columns:
            val = "" if pd.isna(row[c]) else str(row[c])
            desc += f"<tr><td><b>{c}</b></td><td>{val}</td></tr>"
        desc += "</table>]]>"

        kml.append(f"""
        <Placemark>
            <name>{name}</name>
            <description>{desc}</description>
            <Point><coordinates>{lon},{lat},0</coordinates></Point>
        </Placemark>
        """)

    kml.append('</Document></kml>')
    with open(archivo_salida, "w", encoding="utf-8") as f:
        f.write("".join(kml))

# ESTILOS UI


def setup_styles(root: tk.Misc):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except Exception:
        pass

    primary = "#2563eb"; primary_dark = "#1e40af"
    bg = "#0b1220"; card = "#101827"; text = "#e5e7eb"; subtext = "#94a3b8"
    danger = "#ef4444"; info = "#0ea5e9"; success = "#22c55e"; warning = "#f59e0b"

    root.configure(bg=bg)
    s.configure("TFrame", background=bg)
    s.configure("Card.TFrame", background=card, relief="flat")
    s.configure("Header.TLabel", background=bg, foreground=text, font=("Segoe UI", 16, "bold"))
    s.configure("SubHeader.TLabel", background=bg, foreground=subtext, font=("Segoe UI", 10))
    s.configure("Title.TLabel", background=card, foreground=text, font=("Segoe UI", 11, "bold"))
    s.configure("Body.TLabel", background=card, foreground=subtext, font=("Segoe UI", 9))
    s.configure("Warn.TLabel", background=card, foreground=danger, font=("Segoe UI", 9, "bold"))

    s.configure("Accent.TButton", foreground="white", background=primary, font=("Segoe UI", 10, "bold"), padding=10)
    s.map("Accent.TButton", background=[("active", primary_dark), ("disabled", "#475569")])


    s.configure("Chip.TButton", background=card, foreground=text, font=("Segoe UI", 16, "bold"), padding=(18, 10))
    s.map("Chip.TButton", background=[("active", "#162033")], relief=[("!disabled", "groove")])

    s.configure("Ghost.TButton", foreground=text, background=card, font=("Segoe UI", 9), padding=8)
    s.map("Ghost.TButton", background=[("active", "#162033")])

    s.configure("Path.TEntry", fieldbackground="#0f172a", foreground=text)
    return dict(bg=bg, card=card, text=text, sub=subtext, primary=primary)


def crear_plantilla_excel(ruta_salida: str, columnas=None):
    """
    Crea un Excel vacío con las columnas dadas (en orden).
    Por defecto usa: 'COORDENADAS', 'NOMBRE', 'OBSERVACION'
    """
    if not columnas:
        columnas = ['COORDENADAS', 'NOMBRE', 'OBSERVACION']
    pd.DataFrame(columns=columnas).to_excel(ruta_salida, index=False)

def ventana_angulares(parent: tk.Misc = None):

    win = tk.Toplevel(parent) if parent else tk.Toplevel()
    win.title("Coordenadas angulares (DMS/DDM/DD) → KML")
    win.geometry("1200x900")
    win.minsize(1200, 900)
    win.maxsize(1200, 900)
    win.resizable(False, False)
    setup_styles(win)

    menubar = tk.Menu(win, tearoff=False)
    menu_archivo = tk.Menu(menubar, tearoff=False)


    columnas_plantilla = {"lista": ['COORDENADAS', 'NOMBRE', 'OBSERVACION']}

    def _menu_crear_plantilla_con_chips():
        salida = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Guardar plantilla Excel como…",
            initialfile="plantilla_angulares.xlsx"
        )
        if not salida:
            return
        try:
            crear_plantilla_excel(salida, columnas=columnas_plantilla["lista"])
            messagebox.showinfo("Plantilla creada", f"Se creó la plantilla en:\n{salida}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo crear la plantilla:\n{e}")

    menu_archivo.add_command(label="Crear plantilla Excel…", command=_menu_crear_plantilla_con_chips)
    menu_archivo.add_separator()
    menu_archivo.add_command(label="Cerrar ventana", command=win.destroy)
    menubar.add_cascade(label="Archivo", menu=menu_archivo)

    menu_ayuda = tk.Menu(menubar, tearoff=False)
    menu_ayuda.add_command(label="Instrucciones de uso", command=_mostrar_instrucciones)
    win.config(menu=menubar)


    top = ttk.Frame(win, padding=(18, 16, 18, 8))
    top.pack(fill="x")
    ttk.Label(top, text="Conversor de coordenadas angulares a KML", style="Header.TLabel").pack(anchor="w")
    ttk.Label(
        top,
        text=("Acepta coordenadas con hemisferio antes o después del bloque numérico. Ejemplos válidos:\n"
              "• N 0 48 51.0   W 76 35 45.4\n"
              "• 0°49'27.48148\" N   76°32'2.06408\" W\n"
              "También reconoce DMS compactas (p.ej. N05541,09424 W763253,11) y usa coma o punto decimal."),
        style="SubHeader.TLabel", wraplength=1100
    ).pack(anchor="w", pady=(2, 0))

    layout = ttk.Frame(win, padding=18)
    layout.pack(fill="both", expand=True)
    layout.columnconfigure(0, weight=2)
    layout.columnconfigure(1, weight=1)

    left = ttk.Frame(layout)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
    left.columnconfigure(0, weight=1)


    card_file = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_file.grid(row=0, column=0, sticky="nsew")
    ttk.Label(card_file, text="Archivo Excel", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(card_file, text="Formatos soportados: .xlsx / .xls", style="Body.TLabel").grid(row=1, column=0, sticky="w", pady=(2, 10))
    ruta_excel = tk.StringVar()
    ttk.Entry(card_file, textvariable=ruta_excel, width=56, style="Path.TEntry").grid(row=2, column=0, sticky="we", padx=(0, 8))
    ttk.Button(
        card_file, text="Buscar", style="Ghost.TButton",
        command=lambda: _buscar_archivo(ruta_excel, columnas_plantilla, _render_chips)
    ).grid(row=2, column=1, sticky="e")
    card_file.columnconfigure(0, weight=1)


    card_cols = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_cols.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
    ttk.Label(card_cols, text="Columnas de la plantilla", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))

    chips_frame = ttk.Frame(card_cols, style="Card.TFrame")
    chips_frame.grid(row=1, column=0, sticky="w")

    PROTECTED_COLS = {
        'coordenadas', 'cordenadas',        
        'lat', 'latitud',                   
        'lon', 'long', 'longitud'
    }

    def _open_chip_menu(event, index: int):
        """Despliega menú contextual para Renombrar / Eliminar un chip."""
        try:
            current = columnas_plantilla["lista"][index]
        except IndexError:
            return

        menu = tk.Menu(chips_frame, tearoff=False)
        menu.add_command(label="Renombrar…", command=lambda: _rename_chip(index))

        # Eliminar: bloqueado si es protegida
        if current.strip().lower() in PROTECTED_COLS:
            menu.add_command(label="Eliminar", state="disabled")
        else:
            menu.add_command(label="Eliminar", command=lambda: _delete_chip(index))

        menu.tk_popup(event.x_root, event.y_root)
        menu.grab_release()

    def _rename_chip(index: int):
        """Renombra el chip seleccionado (impide tocar protegidas y duplicados)."""
        try:
            actual = columnas_plantilla["lista"][index]
        except IndexError:
            return

        if actual.strip().lower() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes renombrar la columna protegida «{actual}».")
            return

        nuevo = simpledialog.askstring("Renombrar columna",
                                    f"Nuevo nombre para «{actual}»:",
                                    initialvalue=actual)
        if not nuevo:
            return
        new_clean = nuevo.strip()
        if not new_clean:
            return

        existentes = [c.lower() for c in columnas_plantilla["lista"]]
        if new_clean.lower() in existentes and new_clean.lower() != actual.strip().lower():
            messagebox.showinfo("Columnas de la plantilla", f"«{new_clean}» ya existe.")
            return

        columnas_plantilla["lista"][index] = new_clean
        _render_chips()

    def _delete_chip(index: int):
        """Elimina el chip seleccionado (bloquea protegidas)."""
        try:
            nombre = columnas_plantilla["lista"][index]
        except IndexError:
            return

        if nombre.strip().lower() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes eliminar la columna protegida «{nombre}».")
            return

        if not messagebox.askyesno("Eliminar columna",
                                f"¿Eliminar «{nombre}» de la plantilla?"):
            return

        columnas_plantilla["lista"].pop(index)
        _render_chips()

    def _label_chip(nombre):
        try:
            return str(nombre).capitalize()
        except Exception:
            return str(nombre)

    def _agregar_columna_chip():
        nueva = simpledialog.askstring("Nueva columna", "Nombre de la nueva columna para la plantilla:")
        if not nueva:
            return
        new_clean = nueva.strip()
        if not new_clean:
            return
        low = [c.lower() for c in columnas_plantilla["lista"]]
        if new_clean.lower() in low:
            messagebox.showinfo("Columnas de la plantilla", f"«{new_clean}» ya existe.")
            return
        columnas_plantilla["lista"].append(new_clean)
        _render_chips()

    def _render_chips():

        for w in chips_frame.winfo_children():
            w.destroy()

        cols = columnas_plantilla["lista"]
        max_cols_per_row = 3

        for idx, nombre in enumerate(cols):
            r = idx // max_cols_per_row
            c = idx % max_cols_per_row
            b = ttk.Button(chips_frame, text=_label_chip(nombre), style="Chip.TButton")
            b.grid(row=r, column=c, padx=10, pady=12, sticky="w")
            # Menú contextual (click izq o derecho)
            b.bind("<Button-1>", lambda e, i=idx: _open_chip_menu(e, i))
            b.bind("<Button-3>", lambda e, i=idx: _open_chip_menu(e, i))


        r = len(cols) // max_cols_per_row
        c = len(cols) % max_cols_per_row
        ttk.Button(chips_frame, text="+", style="Chip.TButton", command=_agregar_columna_chip)\
            .grid(row=r, column=c, padx=10, pady=12, sticky="w")

    _render_chips()

    right = ttk.Frame(layout)
    right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
    right.columnconfigure(0, weight=1)

    card_help = ttk.Frame(right, style="Card.TFrame", padding=16)
    card_help.grid(row=0, column=0, sticky="nsew")
    ttk.Label(card_help, text="Instrucciones de uso", style="Title.TLabel")\
        .grid(row=0, column=0, sticky="w", pady=(0, 10))

    pills = ttk.Frame(card_help, style="Card.TFrame")
    pills.grid(row=1, column=0, sticky="w", pady=(0, 8))
    ttk.Label(pills, text="Prefijo o sufijo", style="TagOK.TLabel").pack(side="left", padx=(0, 6))
    ttk.Label(pills, text="DMS/DDM/DD", style="TagInfo.TLabel").pack(side="left", padx=(0, 6))

    pasos = [
        "Puedes escribir LAT y LON con el hemisferio antes (prefijo) o después (sufijo) del bloque numérico.",
        "Estructura DMS: grados (°), minutos (') y segundos (\") — por ejemplo: 0°49'27.48148\" N (lat) y 76°32'2.06408\" W (lon).",
        "También puedes usar espacios en lugar de símbolos: N 0 48 51.0   W 76 35 45.4",
        "Se aceptan formatos DDM (grados y minutos decimales) y DD (grados decimales) con N/S/E/W.",
        "Coma y punto como separador decimal son válidos (ej.: 37,46 = 37.46).",
        "En Excel, usa una sola columna «COORDENADAS/CORDENADAS» o columnas separadas «LAT» y «LON»."
    ]
    for i, p in enumerate(pasos, start=1):
        fila = ttk.Frame(card_help, style="Card.TFrame")
        fila.grid(row=2+i, column=0, sticky="we", pady=(6 if i == 1 else 2, 0))
        num = ttk.Label(fila, text=str(i), style="Title.TLabel"); num.configure(font=("Segoe UI", 10, "bold"))
        num.grid(row=0, column=0, sticky="n", padx=(0, 8))
        ttk.Label(fila, text=p, style="Body.TLabel", wraplength=330, justify="left").grid(row=0, column=1, sticky="w")

    callout = ttk.Frame(card_help, style="Card.TFrame", padding=10)
    callout.grid(row=20, column=0, sticky="we", pady=(12, 0))
    ttk.Label(callout, text="Ejemplos válidos", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ejemplos = (
        "• N 0 48 51.0   W 76 35 45.4\n"
        "• 0°49'27.48148\" N   76°32'2.06408\" W\n"
        "• N0 59 55.6 W76 34 45.1\n"
        "• N05541,09424 W763253,11"
    )
    ttk.Label(callout, text=ejemplos, style="Body.TLabel", wraplength=330, justify="left")\
        .grid(row=1, column=0, sticky="w", pady=(4, 0))


    actions = ttk.Frame(win, padding=(18, 8, 18, 12))
    actions.pack(fill="x")

    def _convertir_click():
        ruta = (ruta_excel.get() or "").strip()
        if not ruta:
            messagebox.showerror("Error", "Debes seleccionar un archivo Excel.")
            return
        salida = filedialog.asksaveasfilename(defaultextension=".kml",
                                              filetypes=[("KML files", "*.kml")],
                                              title="Guardar KML como…")
        if not salida:
            return
        try:
            generar_kml_angulares(ruta, salida)
            messagebox.showinfo("Éxito", f"Archivo KML generado:\n{salida}")
        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error:\n{e}")

    ttk.Button(actions, text="Convertir a KML", style="Accent.TButton", command=_convertir_click).pack(side="left")
    ttk.Button(actions, text="Crear plantilla Excel…", style="Ghost.TButton", command=_menu_crear_plantilla_con_chips)\
        .pack(side="left", padx=(10, 0))
    ttk.Button(actions, text="Cerrar", style="Ghost.TButton", command=win.destroy).pack(side="right")

    _marca_agua(win)
    _centrar_ventana(win)
    return win


def _buscar_archivo(var: tk.StringVar, columnas_plantilla=None, on_update=None):
    
    """Carga archivo y actualiza columnas."""

    archivo = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls"), ("Todos", "*.*")])
    if not archivo:
        return
    var.set(archivo)

    if columnas_plantilla is not None and callable(on_update):
        try:
            dfh = pd.read_excel(archivo, nrows=0)
            headers = [str(c).strip() for c in dfh.columns]
            # Quitar vacíos y duplicados preservando orden
            vistos, headers_clean = set(), []
            for h in headers:
                if not h:
                    continue
                if h not in vistos:
                    headers_clean.append(h)
                    vistos.add(h)
            if headers_clean:
                columnas_plantilla["lista"] = headers_clean[:]  # exactos como vienen
                on_update()
            else:
                messagebox.showwarning("Encabezados no detectados",
                                       "No se detectaron encabezados en la primera fila del Excel. "
                                       "Se mantendrán las columnas actuales de la plantilla.")
        except Exception as e:
            messagebox.showerror("Error al leer columnas", f"No se pudieron leer las cabeceras del Excel:\n{e}\n\n"
                                                          "Las columnas de la plantilla no se modificarán.")

def _mostrar_instrucciones():
    messagebox.showinfo(
        "Instrucciones de uso",
        "1) Abre tu Excel con «Buscar». La app tomará automáticamente sus encabezados y los mostrará en "
        "«Columnas de la plantilla».\n\n"
        "2) Estructura de coordenadas DMS (grados °, minutos ', segundos \") con hemisferio N/S (latitud) y E/W (longitud). "
        "El hemisferio puede ir ANTES (prefijo) o DESPUÉS (sufijo) del bloque numérico.\n\n"
        "   Ejemplos válidos:\n"
        "   • N 0 48 51.0   W 76 35 45.4\n"
        "   • 0°49'27.48148\" N   76°32'2.06408\" W\n"
        "   • N0 59 55.6 W76 34 45.1\n"
        "   • N05541,09424 W763253,11\n\n"
        "3) También se aceptan DDM (grados y minutos decimales) y DD (grados decimales). "
        "Puedes usar coma o punto decimal.\n\n"
        "4) En el Excel, usa una sola columna «COORDENADAS/CORDENADAS» o, alternativamente, columnas separadas «LAT» y «LON».\n\n"
        "5) Pulsa «Convertir a KML» y abre el resultado en Google Earth."
    )

def _marca_agua(parent):
    texto = ("SOLICITA TU LICENCIA AL: 3203976439 24/7\n"
             "HECHO POR IVAN MAURICIO ENRIQUEZ — ALCALDÍA DE VILLAGARZÓN — 2025")
    lbl = ttk.Label(parent, text=texto, style="SubHeader.TLabel", anchor="w", justify="left")
    lbl.pack(side="bottom", anchor="w", padx=10, pady=(0, 10))

def _centrar_ventana(win: tk.Toplevel):
    win.update_idletasks()
    w = win.winfo_width(); h = win.winfo_height()
    sw = win.winfo_screenwidth(); sh = win.winfo_screenheight()
    x = (sw // 2) - (w // 2); y = (sh // 2) - (h // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")

#:)



if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    ventana_angulares(root)
    root.mainloop()
