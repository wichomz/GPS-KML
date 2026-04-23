# Autor: Ivan Mauricio Enriquez
# Conversor UTM a KML
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import pandas as pd

try:
    from pyproj import Transformer
except Exception:
    Transformer = None


#ESTILOS 



def setup_styles(root: tk.Misc):
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except Exception:
        pass

    # Paleta
    primary = "#2563eb"     
    primary_dark = "#1e40af"
    bg = "#0b1220"
    card = "#101827"
    text = "#e5e7eb"
    subtext = "#94a3b8"
    danger = "#ef4444"
    info = "#0ea5e9"
    success = "#22c55e"
    warning = "#f59e0b"

    root.configure(bg=bg)
    s.configure("TFrame", background=bg)
    s.configure("Card.TFrame", background=card, relief="flat")
    s.configure("Header.TLabel", background=bg, foreground=text, font=("Segoe UI", 16, "bold"))
    s.configure("SubHeader.TLabel", background=bg, foreground=subtext, font=("Segoe UI", 10))
    s.configure("Title.TLabel", background=card, foreground=text, font=("Segoe UI", 11, "bold"))
    s.configure("Body.TLabel", background=card, foreground=subtext, font=("Segoe UI", 9))
    s.configure("Warn.TLabel", background=card, foreground=danger, font=("Segoe UI", 9, "bold"))

    s.configure("Accent.TButton",
                foreground="white",
                background=primary,
                font=("Segoe UI", 10, "bold"),
                padding=10)
    s.map("Accent.TButton",
          background=[("active", primary_dark), ("disabled", "#475569")])

    s.configure("Chip.TButton",
                background=card, foreground=text,
                font=("Segoe UI", 16, "bold"),
                padding=(18, 10))
    s.map("Chip.TButton",
          background=[("active", "#162033")],
          relief=[("!disabled", "groove")])

    s.configure("Ghost.TButton",
                foreground=text,
                background=card,
                font=("Segoe UI", 9),
                padding=8)
    s.map("Ghost.TButton",
          background=[("active", "#162033")])

    s.configure("Choice.TRadiobutton",
                background=card,
                foreground=text,
                font=("Segoe UI", 10))

    s.configure("Path.TEntry", fieldbackground="#0f172a", foreground=text)


    s.configure("TagInfo.TLabel", background=info, foreground="white", padding=4, font=("Segoe UI", 8, "bold"))
    s.configure("TagOK.TLabel", background=success, foreground="white", padding=4, font=("Segoe UI", 8, "bold"))
    s.configure("TagWarn.TLabel", background=warning, foreground="#0b1220", padding=4, font=("Segoe UI", 8, "bold"))
    return dict(bg=bg, card=card, text=text, sub=subtext, primary=primary)



def generar_kml(archivo_excel, archivo_salida, epsg_entrada, columnas_extra=None):

    if Transformer is None:
        raise RuntimeError("No se encontró 'pyproj'. Instálalo (pip install pyproj).")

    df_full = pd.read_excel(archivo_excel)
    original_headers = [str(c).strip() for c in df_full.columns]


    df = df_full.copy()
    df.columns = [c.strip().lower() for c in df.columns]


    requeridas = ['punto', 'norte', 'este', 'cota']
    for col in requeridas:
        if col not in df.columns:
            raise ValueError(f"No se encontró la columna obligatoria '{col}' en el Excel.")

    label_map = {c.strip().lower(): oh for c, oh in zip(df_full.columns, original_headers)}

    bloqueadas = {'punto', 'norte', 'este', 'cota'}

    desc_cols = [c for c in df.columns if c not in bloqueadas]

    transformer = Transformer.from_crs(epsg_entrada, "EPSG:4326", always_xy=True)

    kml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<kml xmlns="http://www.opengis.net/kml/2.2">', '<Document>']
    kml.append("""
    <Style id="punto">
        <IconStyle>
            <Icon><href>http://maps.google.com/mapfiles/kml/pushpin/blue-pushpin.png</href></Icon>
        </IconStyle>
    </Style>
    """)

    for _, fila in df.iterrows():
        nombre = str(fila['punto'])
        try:
            este = _to_float(fila['este'])
            norte = _to_float(fila['norte'])
            cota_valor = fila['cota']
            lon, lat = transformer.transform(este, norte)
        except Exception as e:
            print(f"Error en coordenadas del punto {nombre}: {e}")
            continue


        descripcion = "<![CDATA[<table border='1' style='border-collapse:collapse;'>"
        descripcion += f"<tr><td><b>Norte</b></td><td>{fila['norte']}</td></tr>"
        descripcion += f"<tr><td><b>Este</b></td><td>{fila['este']}</td></tr>"
        descripcion += f"<tr><td><b>Cota</b></td><td>{cota_valor}</td></tr>"

        for col in desc_cols:
            etiqueta = label_map.get(col, col)
            val = fila[col]

            val = "" if pd.isna(val) else val
            descripcion += f"<tr><td><b>{etiqueta}</b></td><td>{val}</td></tr>"

        descripcion += "</table>]]>"

        kml.append(f"""
        <Placemark>
            <name>{nombre}</name>
            <description>{descripcion}</description>
            <styleUrl>#punto</styleUrl>
            <Point><coordinates>{lon},{lat},0</coordinates></Point>
        </Placemark>
        """)

    kml.append('</Document></kml>')
    with open(archivo_salida, 'w', encoding='utf-8') as f:
        f.write(''.join(kml))

def crear_plantilla_excel(ruta_salida: str, columnas=None):

    if columnas is None or not columnas:
        columnas = ['punto', 'norte', 'este', 'cota', 'descripcion', 'observaciones']
    df = pd.DataFrame(columns=columnas)
    df.to_excel(ruta_salida, index=False)


def _to_float(val):

    s = str(val).strip().replace(" ", "")
    if s.count(",") == 1 and s.count(".") >= 1 and s.rfind(",") > s.rfind("."):
        s = s.replace(".", "")
    if s.count(".") == 1 and s.count(",") >= 1 and s.rfind(".") > s.rfind(","):
        s = s.replace(",", "")
    s = s.replace(",", ".")
    return float(s)



def ventana_utm(parent: tk.Misc = None):

    win = tk.Toplevel(parent) if parent else tk.Toplevel()
    win.title("Planas UTM → KML (MAGNA-SIRGAS)")
    win.geometry("1200x1000")
    win.minsize(1200, 1000)
    win.maxsize(1200, 1000)
    win.resizable(False, False)
    setup_styles(win)

    # SUPERIOR
    menubar = tk.Menu(win, tearoff=False)
    menu_archivo = tk.Menu(menubar, tearoff=False)

    columnas_plantilla = {"lista": ['punto', 'norte', 'este', 'cota', 'descripcion', 'observaciones']}
    PROTECTED_COLS = {'punto', 'norte', 'este', 'cota'}

    def _menu_crear_plantilla_con_chips():
        salida = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            title="Guardar plantilla Excel como…",
            initialfile="plantilla_utm.xlsx"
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
    menu_ayuda.add_command(label="Formato requerido", command=_mostrar_formato)
    menu_ayuda.add_command(label="Instrucciones de uso", command=_mostrar_instrucciones)
    menubar.add_cascade(label="Ayuda", menu=menu_ayuda)
    win.config(menu=menubar)


    top = ttk.Frame(win, padding=(18, 16, 18, 8))
    top.pack(fill="x")
    ttk.Label(top, text="Conversor Norte/Este (UTM) a KML", style="Header.TLabel").pack(anchor="w")
    ttk.Label(
        top,
        text=("Usa un Excel con columnas: punto, norte, este, cota (obligatorias) y, opcionalmente, "
              "descripcion, observaciones. Puedes diseñar tu plantilla con más columnas usando «Columnas de la plantilla»."),
        style="SubHeader.TLabel",
        wraplength=940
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
        card_file,
        text="Buscar",
        style="Ghost.TButton",
        command=lambda: _buscar_archivo(ruta_excel, columnas_plantilla, _render_chips)
    ).grid(row=2, column=1, sticky="e")
    card_file.columnconfigure(0, weight=1)


    card_epsg = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_epsg.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
    ttk.Label(card_epsg, text="Zona MAGNA-SIRGAS", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(card_epsg, text="Elige la zona del sistema MAGNA-SIRGAS para tu archivo (Colombia):",
              style="Body.TLabel").grid(row=1, column=0, sticky="w", pady=(2, 10))
    zona = tk.StringVar(value="EPSG:3116") 
    radios = ttk.Frame(card_epsg, style="Card.TFrame")
    radios.grid(row=2, column=0, sticky="w")
    ttk.Radiobutton(radios, text="Oeste (EPSG:3115)", value="EPSG:3115",
                    variable=zona, style="Choice.TRadiobutton").pack(side="left", padx=(0, 14))
    ttk.Radiobutton(radios, text="Central (EPSG:3116)", value="EPSG:3116",
                    variable=zona, style="Choice.TRadiobutton").pack(side="left", padx=(0, 14))
    ttk.Radiobutton(radios, text="Este (EPSG:3117)", value="EPSG:3117",
                    variable=zona, style="Choice.TRadiobutton").pack(side="left")


    card_cols = ttk.Frame(left, style="Card.TFrame", padding=16)
    card_cols.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
    ttk.Label(card_cols, text="Columnas de la plantilla", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))

    chips_frame = ttk.Frame(card_cols, style="Card.TFrame")
    chips_frame.grid(row=1, column=0, sticky="w")

    def _label_chip(nombre):

        try:
            return str(nombre).strip().capitalize()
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


            b.bind("<Button-1>", lambda e, i=idx: _open_chip_menu(e, i))
            b.bind("<Button-3>", lambda e, i=idx: _open_chip_menu(e, i))

        r = len(cols) // max_cols_per_row
        c = len(cols) % max_cols_per_row
        add_btn = ttk.Button(chips_frame, text="+", style="Chip.TButton", command=_agregar_columna_chip)
        add_btn.grid(row=r, column=c, padx=10, pady=12, sticky="w")


    def _open_chip_menu(event, index: int):

        try:
            current = columnas_plantilla["lista"][index]
        except IndexError:
            return

        menu = tk.Menu(chips_frame, tearoff=False)

        menu.add_command(label="Renombrar…", command=lambda: _rename_chip(index))

        if current.strip().lower() in PROTECTED_COLS:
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

        if actual.strip().lower() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes renombrar la columna obligatoria «{actual}».")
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
            messagebox.showinfo("Columnas de la plantilla",
                                f"«{new_clean}» ya existe.")
            return

        columnas_plantilla["lista"][index] = new_clean
        _render_chips()


    def _delete_chip(index: int):
        """Elimina el chip seleccionado (bloquea columnas obligatorias)."""
        try:
            nombre = columnas_plantilla["lista"][index]
        except IndexError:
            return

        if nombre.strip().lower() in PROTECTED_COLS:
            messagebox.showwarning("Acción no permitida",
                                f"No puedes eliminar la columna obligatoria «{nombre}».")
            return


        if not messagebox.askyesno("Eliminar columna",
                                f"¿Eliminar «{nombre}» de la plantilla?"):
            return

        columnas_plantilla["lista"].pop(index)
        _render_chips()
    _render_chips()



    right = ttk.Frame(layout)
    right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
    right.columnconfigure(0, weight=1)

    card_help = ttk.Frame(right, style="Card.TFrame", padding=16)
    card_help.grid(row=0, column=0, sticky="nsew")
    ttk.Label(card_help, text="Instrucciones de uso", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))

    pills = ttk.Frame(card_help, style="Card.TFrame")
    pills.grid(row=1, column=0, sticky="w", pady=(0, 8))
    ttk.Label(pills, text="Plantilla auto desde Excel", style="TagOK.TLabel").pack(side="left", padx=(0, 6))
    ttk.Label(pills, text="Editable con +", style="TagInfo.TLabel").pack(side="left", padx=(0, 6))

    pasos = [
        "Abre tu archivo Excel dando click en el boton «Buscar». La app leerá las columnas y las cargará en «Columnas de la plantilla».",
        "Selecciona la zona MAGNA-SIRGAS: 3115 (Oeste), 3116 (Central), 3117 (Este).",
        "Si quieres agregar más columnas, dale click sobre «+». Despues en el boton «crear plantilla excel» que esta situado en la parte inferior, esto guardara un archivo excel con las columnas que has seleccionado.",
        "Haz clic en «Convertir a KML» que esta en la parte inferior, guarda el archivo y ábrelo en Google Earth para revisar."
    ]
    for i, p in enumerate(pasos, start=1):
        fila = ttk.Frame(card_help, style="Card.TFrame")
        fila.grid(row=2+i, column=0, sticky="we", pady=(6 if i == 1 else 2, 0))
        num = ttk.Label(fila, text=str(i), style="Title.TLabel"); num.configure(font=("Segoe UI", 10, "bold"))
        num.grid(row=0, column=0, sticky="n", padx=(0, 8))
        ttk.Label(fila, text=p, style="Body.TLabel", wraplength=300, justify="left").grid(row=0, column=1, sticky="w")

    callout = ttk.Frame(card_help, style="Card.TFrame", padding=10)
    callout.grid(row=20, column=0, sticky="we", pady=(12, 0))
    ttk.Label(callout, text="Notas", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    tips = (
        "• Para convertir, el Excel debe tener al menos: punto, norte, este, cota (el programa detectara las decimales por « , » o « . »).\n"
        "• Los cuadros de la «seccion columnas de la plantilla» muestran los encabezados exactamente como vienen en tu Excel (así se guardara la plantilla que crees y el archivo kml que generes).\n"
        
    )
    ttk.Label(callout, text=tips, style="Body.TLabel", wraplength=300, justify="left").grid(row=1, column=0, sticky="w", pady=(4, 0))


    actions = ttk.Frame(win, padding=(18, 8, 18, 12))
    actions.pack(fill="x")

    def _convertir_click():
        ruta = (ruta_excel.get() or "").strip()
        if not ruta:
            messagebox.showerror("Error", "Debes seleccionar un archivo Excel.")
            return

        salida = filedialog.asksaveasfilename(
            defaultextension=".kml",
            filetypes=[("KML files", "*.kml")],
            title="Guardar KML como…"
        )
        if not salida:
            return

        try:
            generar_kml(ruta, salida, zona.get())
            messagebox.showinfo("Éxito", f"Archivo KML generado:\n{salida}")
        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error:\n{e}")

    ttk.Button(actions, text="Convertir a KML", style="Accent.TButton",
               command=_convertir_click).pack(side="left")
    ttk.Button(actions, text="Crear plantilla Excel…", style="Ghost.TButton",
               command=_menu_crear_plantilla_con_chips).pack(side="left", padx=(10, 0))
    ttk.Button(actions, text="Cerrar", style="Ghost.TButton",
               command=win.destroy).pack(side="right")

    _marca_agua(win)
    _centrar_ventana(win)
    return win


def _buscar_archivo(var: tk.StringVar, columnas_plantilla=None, on_update=None):

    archivo = filedialog.askopenfilename(
        filetypes=[("Excel files", "*.xlsx *.xls"), ("Todos", "*.*")]
    )
    if not archivo:
        return

    var.set(archivo)

    if columnas_plantilla is not None and callable(on_update):
        try:
            dfh = pd.read_excel(archivo, nrows=0)
            headers = [str(c).strip() for c in dfh.columns]

            vistos = set()
            headers_clean = []
            for h in headers:
                if not h:
                    continue
                if h not in vistos:
                    headers_clean.append(h)
                    vistos.add(h)
            if headers_clean:
                columnas_plantilla["lista"] = headers_clean[:]  
                on_update()
            else:
                messagebox.showwarning("Encabezados no detectados",
                                       "No se detectaron encabezados en la primera fila del Excel. "
                                       "Se mantendrán las columnas actuales de la plantilla.")
        except Exception as e:
            messagebox.showerror("Error al leer columnas", f"No se pudieron leer las cabeceras del Excel:\n{e}\n\n"
                                                          "Las columnas de la plantilla no se modificarán.")

def _mostrar_formato():
    messagebox.showinfo(
        "Formato requerido",
        "Estructura mínima del Excel (encabezados en la fila 1):\n\n"
        "• punto (texto)  • norte (número)  • este (número)  • cota (número)\n"
        "• descripcion (texto, opcional)  • observaciones (texto, opcional)\n\n"
        "Notas:\n- Puedes usar mayúsculas/minúsculas como quieras; la app las reconoce.\n"
        "- Usa punto o coma decimal (sin separador de miles) en norte/este/cota.\n"
        "- La zona MAGNA-SIRGAS debe coincidir (3115=Oeste, 3116=Central, 3117=Este)."
    )

def _mostrar_instrucciones():
    messagebox.showinfo(
        "Instrucciones de uso",
        "1) Abre tu Excel con «Buscar». La app tomará automáticamente sus encabezados y los mostrará en "
        "«Columnas de la plantilla».\n\n"
        "2) Si quieres sumar campos, usa el botón «+». Con Archivo → Crear plantilla Excel podrás exportar "
        "una plantilla nueva con esos encabezados.\n\n"
        "3) Elige la zona MAGNA-SIRGAS (3115/3116/3117) y pulsa «Convertir a KML». "
        "Abre el resultado en Google Earth."
    )

def _marca_agua(parent):
    texto = ("SOLICITA TU LICENCIA AL: 3203976439 24/7\n"
             "HECHO POR IVAN MAURICIO ENRIQUEZ — ALCALDÍA DE VILLAGARZÓN — 2025")
    lbl = ttk.Label(parent, text=texto, style="SubHeader.TLabel", anchor="w", justify="left")
    lbl.pack(side="bottom", anchor="w", padx=10, pady=(0, 10))

def _centrar_ventana(win: tk.Toplevel):
    win.update_idletasks()
    w = win.winfo_width()
    h = win.winfo_height()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw // 2) - (w // 2)
    y = (sh // 2) - (h // 2)
    win.geometry(f"{w}x{h}+{x}+{y}")

#:)


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    ventana_utm(root)
    root.mainloop()
