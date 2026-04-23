# Autor: Ivan Mauricio Enriquez
# Conversor Decimales_kml
import pandas as pd
import json, os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter import colorchooser





COLORES_GRUPOS = {}
CONFIG_KML = {
    "agrupar_por": None,
    "colorear_por": None
}
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "colores_grupos.json")
CONFIG_COLUMNAS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "columnas_default.json")






def cargar_columnas_default(formato):
    try:
        if os.path.exists(CONFIG_COLUMNAS_PATH):
            with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

                configs = data.get(formato, {})

                if isinstance(configs, dict) and configs:


                    activa = configs.get("_activa")

                    if activa and activa in configs:
                        return configs[activa]


                    for k, v in configs.items():
                        if k != "_activa":
                            return v

    except Exception:
        pass

    return None

def obtener_configuraciones(formato):
    try:
        if os.path.exists(CONFIG_COLUMNAS_PATH):
            with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get(formato, {})
    except:
        pass
    return {}



def guardar_configuracion(columnas, formato, nombre):
    try:
        data = {}

        if os.path.exists(CONFIG_COLUMNAS_PATH):
            with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

        if not isinstance(data, dict):
            data = {}

        if formato not in data:
            data[formato] = {}

        data[formato][nombre] = columnas
        data[formato]["_activa"] = nombre  

        with open(CONFIG_COLUMNAS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        messagebox.showinfo("Éxito", f"Configuración '{nombre}' guardada")

    except Exception as e:
        messagebox.showerror("Error", f"No se pudo guardar:\n{e}")






def cargar_colores_guardados():
    global COLORES_GRUPOS, CONFIG_KML

    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)

                if "colores" in data:
                    COLORES_GRUPOS = data["colores"]
                else:
                    COLORES_GRUPOS = data  

                if "config" in data:
                    CONFIG_KML.update(data["config"])

    except Exception:
        COLORES_GRUPOS = {}
    
cargar_colores_guardados()

PALETA_KML = [
    ("Rojo",        "#ff0000"),
    ("Verde oscuro","#005500"),
    ("Naranja",     "#da6d00"),
    ("Amarillo",    "#ffff00"),
    ("Ámbar",       "#ffb700"),
    ("Lila",        "#8a90ff"),
    ("Negro",       "#000000"),
    ("Cyan claro",  "#c9ffff"),
]

def generar_kml_estados(archivo_excel, archivo_salida, tipo_formato):

    df = pd.read_excel(archivo_excel)

    kml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<kml xmlns="http://www.opengis.net/kml/2.2">', '<Document>']
    kml.append("""
    <Style id="bueno">
        <IconStyle><color>ff00ff00</color><scale>1.25</scale>
        <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/ylw-pushpin.png</href></Icon></IconStyle>
    </Style>
    <Style id="malo">
        <IconStyle><color>ff0000ff</color><scale>1.25</scale>
        <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/red-pushpin.png</href></Icon></IconStyle>
    </Style>
    <Style id="mantenimiento">
        <IconStyle><color>ff00ffff</color><scale>1.25</scale>
        <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/ltblu-pushpin.png</href></Icon></IconStyle>
    </Style>
    <Style id="falta_instalar">
        <IconStyle><color>ff800080</color><scale>1.25</scale>
        <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/purple-pushpin.png</href></Icon></IconStyle>
    </Style>
    <Style id="generico">
        <IconStyle><color>ffeb5625</color><scale>1.1</scale>
        <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/blue-pushpin.png</href></Icon></IconStyle>
    </Style>
    """)

    cols_lower = [str(c).strip().lower() for c in df.columns]
    df_lower = df.copy()
    df_lower.columns = cols_lower

    col_grupo = None
    col_color = None

    if CONFIG_KML.get("agrupar_por") and CONFIG_KML["agrupar_por"] != "(Ninguno)":
        col_grupo = CONFIG_KML["agrupar_por"].lower()

    if CONFIG_KML.get("colorear_por"):
        col_color = CONFIG_KML["colorear_por"].lower()

    def _split_latlon_from_string(s):
        """Acepta 'lat,lon' o 'lat lon' (y tolera ';'). Devuelve (lat, lon) o (None, None)."""
        if pd.isna(s):
            return None, None
        text = str(s).strip().replace(";", " ").replace(",", " ").split()
        if len(text) != 2:
            return None, None
        return text[0], text[1]

    def _detect_lat_lon(df_l):
        """Busca columnas de lat/lon separadas: lat, lon, latitude, longitude, latitud, longitud."""
        candidates_lat = ["lat", "latitude", "latitud"]
        candidates_lon = ["lon", "long", "lng", "longitude", "longitud"]
        lat_col = next((c for c in df_l.columns if c in candidates_lat), None)
        lon_col = next((c for c in df_l.columns if c in candidates_lon), None)
        return lat_col, lon_col


    if tipo_formato == "Formato 1 (Lámparas)":
        name_col_candidates = ["no. lampara", "no lampara", "n° lampara", "nro lampara"]
        gps_col_candidates = ["punto gps", "coordenadas", "cordenadas", "cordenadas gps"]
        estado_col_candidates = ["estado", "observacion", "observación"]

        col_nombre = next((c for c in df_lower.columns if c in name_col_candidates), None)
        col_gps = next((c for c in df_lower.columns if c in gps_col_candidates), None)
        col_estado = next((c for c in df_lower.columns if c in estado_col_candidates), None)

        if col_nombre is None or col_gps is None:
            raise ValueError("No se encontraron las columnas mínimas para Plantilla 1: "
                             "‘No. Lampara’ y ‘Punto GPS’ (o equivalentes).")


        if col_grupo and col_grupo in df_lower.columns:
            grupos = df_lower.groupby(col_grupo)
        else:
            grupos = [("Todos", df_lower)]


        if col_color and col_color in df_lower.columns:
            for valor in df_lower[col_color].dropna().unique():
                color_hex = COLORES_GRUPOS.get(str(valor))

                if color_hex:
                    r = color_hex[1:3]; g = color_hex[3:5]; b = color_hex[5:7]
                    kml_color = f"ff{b}{g}{r}"
                    safe_id = str(valor).replace(" ", "_").replace("/", "_")

                    kml.append(f"""
            <Style id="grupo_{safe_id}">
                <IconStyle>
                    <color>{kml_color}</color>
                    <scale>1.2</scale>
                    <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/ylw-pushpin.png</href></Icon>
                </IconStyle>
            </Style>""")

        for nombre_grupo, df_grupo in grupos:
            kml.append(f"<Folder><name>{nombre_grupo}</name>")

            for idx, row in df_grupo.iterrows():
                nombre = str(row[col_nombre]) if pd.notna(row[col_nombre]) else "Sin número"
                lat, lon = _split_latlon_from_string(row[col_gps])
                if not lat or not lon:
                    continue


                descripcion = "<![CDATA[<table border='1' style='border-collapse:collapse;'>"
                for original_name, lower_name in zip(df.columns, df_lower.columns):
                    if lower_name in [col_nombre, col_gps]:
                        continue
                    val = "" if pd.isna(row[lower_name]) else row[lower_name]
                    descripcion += f"<tr><td><b>{original_name}</b></td><td>{val}</td></tr>"
                descripcion += "</table>]]>"


                safe_grupo = str(nombre_grupo).replace(" ", "_").replace("/", "_")

                if col_color and col_color in df_lower.columns:
                    valor_color = str(row[col_color])

                    if valor_color in COLORES_GRUPOS:
                        safe_id = valor_color.replace(" ", "_").replace("/", "_")
                        estilo = f"grupo_{safe_id}"
                    else:
                        estilo = "generico"

                else:
                    estado_txt = str(row[col_estado]).lower().strip() if col_estado and pd.notna(row[col_estado]) else ""

                    if "buena" in estado_txt:
                        estilo = "bueno"
                    elif "dañad" in estado_txt or "malo" in estado_txt:
                        estilo = "malo"
                    elif "manten" in estado_txt:
                        estilo = "mantenimiento"
                    else:
                        estilo = "generico"

                kml.append(f"""
                <Placemark>
                    <name>{nombre}</name>
                    <description>{descripcion}</description>
                    <styleUrl>#{estilo}</styleUrl>
                    <Point><coordinates>{lon},{lat},0</coordinates></Point>
                </Placemark>
                """)
            kml.append("</Folder>")
        

    else:
       
        col_nombre = next((c for c in df_lower.columns if c in ["nombre", "punto", "id", "codigo", "código"]), None)

        col_coord = next((c for c in df_lower.columns if c in ["coordenadas", "cordenadas", "punto gps", "gps"]), None)

        col_lat, col_lon = _detect_lat_lon(df_lower)

        if col_coord is None and (col_lat is None or col_lon is None):
            raise ValueError("Para Plantilla 2 se necesita una columna 'Coordenadas' (lat,lon) "
                             "o columnas separadas LAT/LON (Lat, Lon / Latitud, Longitud).")

        for idx, row in df_lower.iterrows():

            if col_nombre:
                nombre = str(row[col_nombre]) if pd.notna(row[col_nombre]) else f"Punto {idx+1}"
            else:

                first_col = df_lower.columns[0]
                nombre = str(row[first_col]) if pd.notna(row[first_col]) else f"Punto {idx+1}"

            if col_coord:
                lat, lon = _split_latlon_from_string(row[col_coord])
            else:
                lat = str(row[col_lat]) if pd.notna(row[col_lat]) else None
                lon = str(row[col_lon]) if pd.notna(row[col_lon]) else None

            if not lat or not lon:
                continue


            excluir = {col_nombre} if col_nombre else set()
            if col_coord:
                excluir.update({col_coord})
            else:
                excluir.update({col_lat, col_lon})

            descripcion = "<![CDATA[<table border='1' style='border-collapse:collapse;'>"
            for original_name, lower_name in zip(df.columns, df_lower.columns):
                if lower_name in excluir:
                    continue
                val = "" if pd.isna(row[lower_name]) else row[lower_name]
                descripcion += f"<tr><td><b>{original_name}</b></td><td>{val}</td></tr>"
            descripcion += "</table>]]>"

            kml.append(f"""
            <Placemark>
                <name>{nombre}</name>
                <description>{descripcion}</description>
                <styleUrl>#generico</styleUrl>
                <Point><coordinates>{lon},{lat},0</coordinates></Point>
            </Placemark>
            """)

    kml.append("</Document></kml>")
    with open(archivo_salida, "w", encoding="utf-8") as f:
        f.write("".join(kml))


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
    s.configure("Choice.TRadiobutton", background=card, foreground=text, font=("Segoe UI", 10))
    s.configure("Path.TEntry", fieldbackground="#0f172a", foreground=text)

    s.configure("TagInfo.TLabel", background=info, foreground="white", padding=4, font=("Segoe UI", 8, "bold"))
    s.configure("TagOK.TLabel", background=success, foreground="white", padding=4, font=("Segoe UI", 8, "bold"))
    s.configure("TagWarn.TLabel", background=warning, foreground="#0b1220", padding=4, font=("Segoe UI", 8, "bold"))
    return dict(bg=bg, card=card, text=text, sub=subtext, primary=primary)



def ventana_estado(parent: tk.Misc = None):
    agrup_var = tk.StringVar()
    color_var = tk.StringVar()
    win = tk.Toplevel(parent) if parent else tk.Toplevel()
    win.title("Puntos con Estado / GPS decimal → KML")
    win.geometry("1100x700")
    win.minsize(800, 500)
    win.resizable(True, True)
    setup_styles(win)


    main_canvas = tk.Canvas(win, bg="#0b1220", highlightthickness=0)
    main_scrollbar = ttk.Scrollbar(win, orient="vertical", command=main_canvas.yview)
    main_canvas.configure(yscrollcommand=main_scrollbar.set)
    main_scrollbar.pack(side="right", fill="y")
    main_canvas.pack(side="left", fill="both", expand=True)

    scroll_container = ttk.Frame(main_canvas)
    scroll_container.bind(
        "<Configure>",
        lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
    )
    canvas_window = main_canvas.create_window((0, 0), window=scroll_container, anchor="nw")

    def _on_canvas_resize(event):
        main_canvas.itemconfig(canvas_window, width=event.width)
    main_canvas.bind("<Configure>", _on_canvas_resize)

    def _on_mousewheel(event):
        main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    main_canvas.bind_all("<MouseWheel>", _on_mousewheel)

    
    def _crear_plantilla_con_chips():
        ruta = filedialog.asksaveasfilename(defaultextension=".xlsx",
                                            filetypes=[("Excel files", "*.xlsx")],
                                            title="Guardar plantilla Excel como…",
                                            initialfile="plantilla_puntos_estado.xlsx")
        if not ruta:
            return
        try:
            pd.DataFrame(columns=columnas_plantilla["lista"]).to_excel(ruta, index=False)
            messagebox.showinfo("Plantilla creada", f"Plantilla guardada en:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo crear la plantilla:\n{e}")






    def _cargar_config(nombre):
        configs = obtener_configuraciones(tipo_tabla.get())

        if nombre in configs:
            columnas_plantilla["lista"] = configs[nombre]
            config_activa["nombre"] = nombre

            try:
                if os.path.exists(CONFIG_COLUMNAS_PATH):
                    with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                        data = json.load(f)

                    formato = tipo_tabla.get()
                    if formato in data:
                        data[formato]["_activa"] = nombre

                        with open(CONFIG_COLUMNAS_PATH, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2, ensure_ascii=False)
            except:
                pass

            _actualizar_menu_configuraciones()

            _render_chips()

            btn_eliminar_config.pack_forget()
            _mostrar_boton_eliminar()


            actions.update_idletasks()

    def _actualizar_menu_configuraciones():
        menu_config.delete(0, "end")

        configs = obtener_configuraciones(tipo_tabla.get())

        if not configs:
            menu_config.add_command(label="(Sin configuraciones)", state="disabled")
            return

        for nombre in configs:
            if nombre == "_activa":
                continue

            label = nombre


            if nombre == config_activa["nombre"]:
                label = f"✔ {nombre}"

            menu_config.add_command(
                label=label,
                command=lambda n=nombre: _cargar_config(n)
            )




    menubar = tk.Menu(win, tearoff=False)

    menu_archivo = tk.Menu(menubar, tearoff=False)
    menu_archivo.add_command(label="Crear plantilla Excel…", command=_crear_plantilla_con_chips)
    menu_archivo.add_separator()
    menu_archivo.add_command(label="Cerrar ventana", command=win.destroy)
    menubar.add_cascade(label="Archivo", menu=menu_archivo)

    menu_config = tk.Menu(menubar, tearoff=False)
    menubar.add_cascade(label="Configuraciones", menu=menu_config)

    menu_ayuda = tk.Menu(menubar, tearoff=False)
    menu_ayuda.add_command(label="Instrucciones de uso", command=lambda: _mostrar_instrucciones())
    menubar.add_cascade(label="Ayuda", menu=menu_ayuda)

    win.config(menu=menubar)


    tipo_tabla = tk.StringVar(value="Formato 1 (Lámparas)")
    columnas_plantilla = {"lista": _default_cols(tipo_tabla.get())}
    config_activa = {"nombre": None}
    def _cargar_config_activa_inicial():
        try:
            if os.path.exists(CONFIG_COLUMNAS_PATH):
                with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)

                formato = tipo_tabla.get()
                if formato in data:
                    activa = data[formato].get("_activa")

                    if activa and activa in data[formato]:
                        columnas_plantilla["lista"] = data[formato][activa]
                        config_activa["nombre"] = activa
        except:
            pass

    _actualizar_menu_configuraciones()


    top = ttk.Frame(scroll_container, padding=(18, 16, 18, 8))
    top.pack(fill="x")
    ttk.Label(top, text="Conversor de Puntos con Estado / GPS decimal a KML", style="Header.TLabel").pack(anchor="w")
    ttk.Label(
        top,
        text=("• Plantilla 1 (Lámparas): detecta el estado y colorea automáticamente cada punto.\n"
              "• Plantilla 2 (Genérica): convierte cualquier punto con coordenadas decimales (lat,lon o columnas separadas)."),
        style="SubHeader.TLabel",
        wraplength=800
    ).pack(anchor="w", pady=(2, 0))


    layout = ttk.Frame(scroll_container, padding=18)
    layout.pack(fill="both", expand=True)
    layout.columnconfigure(0, weight=2)
    layout.columnconfigure(1, weight=1)

    left = ttk.Frame(layout)
    left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
    left.columnconfigure(0, weight=1)


    card_fmt = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_fmt.grid(row=0, column=0, sticky="nsew")
    ttk.Label(card_fmt, text="Tipo de tabla", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(card_fmt, text="Elige el formato del archivo o de la plantilla a generar.", style="Body.TLabel")\
        .grid(row=1, column=0, sticky="w", pady=(2, 10))
    rb = ttk.Frame(card_fmt, style="Card.TFrame")
    rb.grid(row=2, column=0, sticky="w")

    def _on_change_formato():
        configs = obtener_configuraciones(tipo_tabla.get())
        activa = configs.get("_activa")

        if activa and activa in configs:
            columnas_plantilla["lista"] = configs[activa]
            config_activa["nombre"] = activa
        else:
            columnas_plantilla["lista"] = _default_cols(tipo_tabla.get())
            config_activa["nombre"] = None

        _refresh_protected()
        _render_chips()
        _actualizar_menu_configuraciones()

        if config_activa["nombre"]:
            _mostrar_boton_eliminar()

        actions.update_idletasks()


    ttk.Radiobutton(rb, text="Formato 1 (Lámparas)", value="Formato 1 (Lámparas)",
                    variable=tipo_tabla, style="Choice.TRadiobutton",
                    command=_on_change_formato).pack(side="left", padx=(0, 12))
    ttk.Radiobutton(rb, text="Formato 2 (GPS decimal)", value="Formato 2 (GPS decimal)",
                    variable=tipo_tabla, style="Choice.TRadiobutton",
                    command=_on_change_formato).pack(side="left")


    card_file = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_file.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
    ttk.Label(card_file, text="Archivo Excel", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(card_file, text="Formatos soportados: .xlsx / .xls", style="Body.TLabel")\
        .grid(row=1, column=0, sticky="w", pady=(2, 10))
    ruta_excel = tk.StringVar()
    agrup_var = tk.StringVar(value="(Ninguno)")
    color_var = tk.StringVar(value="Estado")



    ttk.Entry(card_file, textvariable=ruta_excel, width=56, style="Path.TEntry").grid(row=2, column=0, sticky="we", padx=(0, 8))
    ttk.Button(card_file, text="Buscar", style="Ghost.TButton",
               command=lambda: _buscar_archivo(ruta_excel, columnas_plantilla, _render_chips)).grid(row=2, column=1, sticky="e")
    card_file.columnconfigure(0, weight=1)


    card_cols = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_cols.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
    ttk.Label(card_cols, text="Columnas de la plantilla", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))

    chips_frame = ttk.Frame(card_cols, style="Card.TFrame")
    chips_frame.grid(row=1, column=0, sticky="w")

    PROTECTED_COLS = set()

    def _refresh_protected():
        PROTECTED_COLS.clear()
        if "Lámparas" in tipo_tabla.get():
            PROTECTED_COLS.update({"No. Lampara", "Punto GPS"})
        else:
            PROTECTED_COLS.update({"Nombre", "Coordenadas"})

    _refresh_protected()

    def _label_chip(nombre):
        try:
            return str(nombre).strip()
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

    def _open_chip_menu(event, index: int):
        try:
            current = columnas_plantilla["lista"][index]
        except IndexError:
            return
        menu = tk.Menu(chips_frame, tearoff=False)
        menu.add_command(label="Renombrar…", command=lambda: _rename_chip(index))
        if current.strip() in PROTECTED_COLS:
            menu.add_command(label="Eliminar", state="disabled")
        else:
            menu.add_command(label="Eliminar", command=lambda: _delete_chip(index))
        menu.tk_popup(event.x_root, event.y_root)
        menu.grab_release()

    def _rename_chip(index: int):
        try:
            actual = columnas_plantilla["lista"][index]
        except IndexError:
            return
        if actual.strip() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes renombrar la columna protegida «{actual}».")
            return
        nuevo = simpledialog.askstring("Renombrar columna", f"Nuevo nombre para «{actual}»:",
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
        try:
            nombre = columnas_plantilla["lista"][index]
        except IndexError:
            return
        if nombre.strip() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes eliminar la columna protegida «{nombre}».")
            return
        if not messagebox.askyesno("Eliminar columna", f"¿Eliminar «{nombre}» de la plantilla?"):
            return
        columnas_plantilla["lista"].pop(index)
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

            b.bind("<Button-1>", lambda e, i=idx: _open_chip_menu(e, i))
            b.bind("<Button-3>", lambda e, i=idx: _open_chip_menu(e, i))

        r = len(cols) // max_cols_per_row
        c = len(cols) % max_cols_per_row
        ttk.Button(chips_frame, text="+", style="Chip.TButton", command=_agregar_columna_chip)\
            .grid(row=r, column=c, padx=10, pady=12, sticky="w")

    _cargar_config_activa_inicial()
    
    _actualizar_menu_configuraciones()
    _render_chips()


    right = ttk.Frame(layout)
    right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
    right.columnconfigure(0, weight=1)

    card_help = ttk.Frame(right, style="Card.TFrame", padding=16)
    card_help.grid(row=0, column=0, sticky="nsew")
    ttk.Label(card_help, text="Instrucciones de uso", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))

    pills = ttk.Frame(card_help, style="Card.TFrame")
    pills.grid(row=1, column=0, sticky="w", pady=(0, 8))
    ttk.Label(pills, text="Plantilla 1: lámparas", style="TagOK.TLabel").pack(side="left", padx=(0, 6))
    ttk.Label(pills, text="Plantilla 2: GPS decimal", style="TagInfo.TLabel").pack(side="left", padx=(0, 6))
    ttk.Label(pills, text="Chips +", style="TagWarn.TLabel").pack(side="left")

    pasos = [
        "Elige Formato 1 (Lámparas) o Formato 2 (GPS decimal). Al cambiar, las columnas de la plantilla se reinician con valores por defecto.",
        "Abre tu Excel con «Buscar». Se leerán los encabezados y se cargarán automáticamente en «Columnas de la plantilla».",
        "Si deseas, agrega más columnas con el botón «+». Archivo → Crear plantilla Excel guardará un archivo con los chips actuales.",
        "Pulsa «Convertir a KML», elige ruta y abre el resultado en Google Earth."
    ]
    for i, p in enumerate(pasos, start=1):
        fila = ttk.Frame(card_help, style="Card.TFrame")
        fila.grid(row=2+i, column=0, sticky="we", pady=(6 if i == 1 else 2, 0))
        num = ttk.Label(fila, text=str(i), style="Title.TLabel"); num.configure(font=("Segoe UI", 10, "bold"))
        num.grid(row=0, column=0, sticky="n", padx=(0, 8))
        ttk.Label(fila, text=p, style="Body.TLabel", wraplength=280, justify="left").grid(row=0, column=1, sticky="w")

    callout = ttk.Frame(card_help, style="Card.TFrame", padding=10)
    callout.grid(row=20, column=0, sticky="we", pady=(12, 0))
    ttk.Label(callout, text="Notas", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    tips = (
        "• Plantilla 1 colorea automáticamente por ESTADO (BUENA, MALA, MANTENIMIENTO).\n"
        "• Plantilla 2 acepta 'Coordenadas' (lat,lon) (Latitud/Longitud).\n"
        "• La descripción del punto incluye todas las columnas de la fila (excepto nombre y coordenadas)."
    )
    ttk.Label(callout, text=tips, style="Body.TLabel", wraplength=280, justify="left")\
        .grid(row=1, column=0, sticky="w", pady=(4, 0))

    ttk.Button(card_help, text="Grupos", style="Accent.TButton",
           command=lambda: abrir_ventana_grupos(ruta_excel.get()))\
        .grid(row=21, column=0, sticky="w", pady=(10, 0))

    actions = ttk.Frame(scroll_container, padding=(18, 8, 18, 12))
    btn_eliminar_config = ttk.Button(
        actions,
        text="Eliminar configuración de plantilla",
        style="Ghost.TButton",
        command=lambda: _eliminar_configuracion()
    )
    actions.pack(fill="x")

    def _mostrar_boton_eliminar():
        btn_eliminar_config.pack_forget()  

        if config_activa["nombre"]:
            btn_eliminar_config.pack(side="left", padx=(10, 0))
            actions.update_idletasks()

    def _eliminar_configuracion():
        nombre = config_activa["nombre"]

        if not nombre:
            return

        if not messagebox.askyesno("Confirmar", f"¿Eliminar la configuración '{nombre}'?"):
            return

        try:
            if os.path.exists(CONFIG_COLUMNAS_PATH):
                with open(CONFIG_COLUMNAS_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)

                formato = tipo_tabla.get()

                if formato in data and nombre in data[formato]:
                    del data[formato][nombre]


                    if data[formato].get("_activa") == nombre:
                        data[formato]["_activa"] = None

                    with open(CONFIG_COLUMNAS_PATH, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)

            
            config_activa["nombre"] = None
            columnas_plantilla["lista"] = _default_cols(tipo_tabla.get())

            btn_eliminar_config.pack_forget()
            _render_chips()
            _actualizar_menu_configuraciones()

            messagebox.showinfo("Eliminado", "Configuración eliminada correctamente")

        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{e}")

    
    def _guardar_predeterminado():
        nombre = simpledialog.askstring("Guardar configuración", "Escribe el nombre de la configuración:")

        if not nombre:
            return

        guardar_configuracion(columnas_plantilla["lista"], tipo_tabla.get(), nombre)

        config_activa["nombre"] = nombre

        _actualizar_menu_configuraciones()

        btn_eliminar_config.pack_forget()
        _mostrar_boton_eliminar()

    def _reiniciar_predeterminado():
        if not messagebox.askyesno("Confirmar", "¿Restablecer a valores por defecto?"):
            return

        columnas_plantilla["lista"] = _default_cols(tipo_tabla.get())

        config_activa["nombre"] = None
        btn_eliminar_config.pack_forget()

        _render_chips()


    def _convertir_click():
        ruta = (ruta_excel.get() or "").strip()
        if not ruta:
            messagebox.showerror("Error", "Debes seleccionar un archivo Excel")
            return
        salida = filedialog.asksaveasfilename(defaultextension=".kml",
                                              filetypes=[("KML files", "*.kml")],
                                              title="Guardar KML como…")
        if not salida:
            return
        try:

            generar_kml_estados(ruta, salida, tipo_tabla.get())
            messagebox.showinfo("Éxito", f"Archivo KML generado:\n{salida}")
        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error:\n{e}")

    ttk.Button(actions, text="Convertir a KML", style="Accent.TButton", command=_convertir_click).pack(side="left")
    ttk.Button(actions, text="Crear plantilla Excel…", style="Ghost.TButton", command=_crear_plantilla_con_chips)\
        .pack(side="left", padx=(10, 0))
    ttk.Button(actions, text="Cerrar", style="Ghost.TButton", command=win.destroy).pack(side="right")
    ttk.Button(actions, text="Establecer predeterminado",
           style="Ghost.TButton",
           command=_guardar_predeterminado).pack(side="left", padx=(10, 0))

    ttk.Button(actions, text="Reiniciar configuración predeterminada",
           style="Ghost.TButton",
           command=_reiniciar_predeterminado).pack(side="left", padx=(10, 0))
    


    
    if config_activa["nombre"]:
        _mostrar_boton_eliminar()


    _marca_agua(scroll_container)
    _centrar_ventana(win)
    return win

def abrir_ventana_grupos(ruta_excel):
    if not ruta_excel:
        messagebox.showerror("Error", "Primero selecciona un archivo Excel")
        return

    try:
        df = pd.read_excel(ruta_excel)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo leer el archivo:\n{e}")
        return


    df.columns = [str(c).strip() for c in df.columns]

    win = tk.Toplevel()
    win.title("Configurar Grupos")
    win.geometry("520x600")
    win.configure(bg="#0b1220")

    ttk.Label(win, text="Configurar color por grupo",
              font=("Segoe UI", 13, "bold"),
              background="#0b1220", foreground="#e5e7eb").pack(pady=(14, 2))



    config_frame = ttk.Frame(win)
    config_frame.pack(fill="x", padx=14, pady=(0,10))

    ttk.Label(config_frame, text="Agrupar por:",
            background="#0b1220", foreground="#e5e7eb").grid(row=0, column=0, sticky="w")

    agrup_var = tk.StringVar(value=CONFIG_KML.get("agrupar_por") or "(Ninguno)")
    combo_agrup = ttk.Combobox(config_frame, textvariable=agrup_var, state="readonly")
    combo_agrup["values"] = ["(Ninguno)"] + df.columns.tolist()
    combo_agrup.grid(row=1, column=0, padx=(0,10), sticky="we")

    ttk.Label(config_frame, text="Colorear por:",
            background="#0b1220", foreground="#e5e7eb").grid(row=0, column=1, sticky="w")

    color_var = tk.StringVar(value=CONFIG_KML.get("colorear_por") or (df.columns[0] if len(df.columns) > 0 else ""))

    if "Estado" in df.columns:
        color_var.set("Estado")
    combo_color = ttk.Combobox(config_frame, textvariable=color_var, state="readonly")
    combo_color["values"] = df.columns.tolist()
    combo_color.grid(row=1, column=1, sticky="we")


    container = ttk.Frame(win)
    container.pack(fill="both", expand=True, padx=14, pady=4)

    canvas = tk.Canvas(container, bg="#101827", highlightthickness=0)
    scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    scroll_frame = ttk.Frame(canvas)

    scroll_frame.bind("<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    colores_locales = dict(COLORES_GRUPOS)

    def render_grupos():
        for w in scroll_frame.winfo_children():
            w.destroy()

        columna_color = color_var.get()

        if not columna_color or columna_color not in df.columns:
            return

        grupos = df[columna_color].dropna().unique()

        for grupo in grupos:
            fila = ttk.Frame(scroll_frame)
            fila.pack(fill="x", padx=8, pady=6)

            ttk.Label(fila, text=str(grupo), width=22).pack(side="left")

            preview = tk.Label(fila,
                bg=colores_locales.get(str(grupo), "#333333"),
                width=3)
            preview.pack(side="left", padx=5)

            for _, hex_color in PALETA_KML:
                btn = tk.Label(fila, bg=hex_color, width=2, relief="groove")
                btn.pack(side="left", padx=2)

                def click(e, g=grupo, h=hex_color, p=preview):
                    colores_locales[str(g)] = h
                    p.config(bg=h)

                btn.bind("<Button-1>", click)


    def on_change(event=None):
        render_grupos()

    combo_color.bind("<<ComboboxSelected>>", on_change)
    combo_agrup.bind("<<ComboboxSelected>>", on_change)
    render_grupos()
    
    btn_frame = ttk.Frame(win)
    btn_frame.pack(fill="x", padx=14, pady=10)

    def guardar_todo():
        CONFIG_KML["agrupar_por"] = agrup_var.get()
        CONFIG_KML["colorear_por"] = color_var.get()
        guardar_colores(colores_locales, win)

    ttk.Button(btn_frame, text="Guardar colores",
            command=guardar_todo).pack(side="left")

    ttk.Button(btn_frame, text="Cancelar",
               command=win.destroy)\
        .pack(side="right")


def guardar_colores(colores, ventana=None):
    global COLORES_GRUPOS

    colores_str = {str(k): v for k, v in colores.items()}
    COLORES_GRUPOS = colores_str

    data = {
        "config": CONFIG_KML,
        "colores": colores_str
    }

    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        messagebox.showinfo("Éxito", "Configuración guardada correctamente")

    except Exception as e:
        messagebox.showwarning("Advertencia", f"No se pudo guardar:\n{e}")

    if ventana:
        ventana.destroy()

def _default_cols(formato: str):

    if "Lámparas" in formato:
        return ["No. Lampara", "Punto GPS", "Estado", "Contrato", "Fecha de ingreso", "Instalada por", "Observacion"]
    else:

        return ["Nombre", "Coordenadas", "Observacion"]

def _buscar_archivo(var: tk.StringVar, columnas_plantilla=None, on_update=None):

    archivo = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx *.xls"), ("Todos", "*.*")])
    if not archivo:
        return
    var.set(archivo)

    if columnas_plantilla is not None and callable(on_update):
        try:
            head = pd.read_excel(archivo, nrows=0)
            headers = [str(c).strip() for c in head.columns]

            vistos = set()
            ordered = []
            for h in headers:
                if not h or h in vistos:
                    continue
                ordered.append(h)
                vistos.add(h)
            if ordered:
                columnas_plantilla["lista"] = ordered[:]
                on_update()



            else:
                messagebox.showwarning("Encabezados no detectados",
                                       "No se detectaron encabezados en la primera fila del Excel.")

        except Exception as e:
            messagebox.showerror("Error al leer columnas", f"No se pudieron leer las cabeceras del Excel:\n{e}")


def _mostrar_instrucciones():
    messagebox.showinfo(
        "Instrucciones de uso",
        "1) Elige Formato 1 (Lámparas) o Formato 2 (GPS decimal generico). \n\n"
        "2) Abre tu Excel con «Buscar». Se cargarán las columnas del excel en «Columnas de la plantilla».\n\n"
        "3) Opcional: añade más columnas con «+», despues da click sobre «Crear plantilla Excel…» esto guardara un archivo con las columnas que agregaste\n\n"
        "4) Pulsa «Convertir a KML» y abre el resultado en Google Earth."
    )

def _marca_agua(parent):
    texto = ("SOLICITA TU LICENCIA AL: 3203976439 24/7\n"
             "HECHO POR IVAN MAURICIO ENRIQUEZ — ALCALDÍA DE VILLAGARZÓN — 2025")
    lbl = ttk.Label(parent, text=texto, style="SubHeader.TLabel", anchor="w", justify="left")
    lbl.pack(side="bottom", anchor="w", padx=10, pady=(0, 10))

def _centrar_ventana(win: tk.Toplevel):
    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    x, y = (sw // 2) - (w // 2), (sh // 2) - (h // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    ventana_estado(root)
    root.mainloop()
