import tkinter as tk
from tkinter import ttk, messagebox
import os, hashlib, requests
import threading, time

 
def abrir_ventana_utm():
    from convertir_utm import ventana_utm
    ventana_utm()

def abrir_ventana_estado():
    from puntos_estado import ventana_estado
    ventana_estado()

def abrir_ventana_angulares():
    from convertir_angulares import ventana_angulares
    ventana_angulares()

def abrir_ventana_kml_a_dwg():
    from kml_a_dwg import ventana_kml_a_dwg
    ventana_kml_a_dwg()



#########################################################################################################################################################################
#ESTA PARTE SE HIZO DE ESTA MANERA POR QUE NO CUENTO CON SERVIDOR PARA CREAR UNA VALIDACION DE TOKEN REALES.
#DESCARGA UN ARCHIVO JSON CON TODOS LOS USUARIOS Y CONTRASEÑAS Y VALIDA SI LOS DATOS INGRESADOS SE ENCUENTRAN EN ESA BASE
#COMO EL PROGRAMA POR EL MOMENTO SOLO SE ESTA USANDO POR UNAS PERSONAS EN ESPECIFICO NO HE TENIDO PROBLEMAS, PERO NO ESTA BIEN PARA SACAR LA VERSION FINAL
#########################################################################################################################################################################

LICENSE_URL = "https://drive.google.com/uc?export=download&id=1d5Lg4xi7EnFvSH_xT4IbNZN8J4NciujM"
TOKEN_PATH = os.path.join(os.getenv('APPDATA'), "gps_kml_token.dat")

def guardar_token(usuario: str):
    token = hashlib.sha256(usuario.encode()).hexdigest()
    os.makedirs(os.path.dirname(TOKEN_PATH), exist_ok=True)
    with open(TOKEN_PATH, "w", encoding="utf-8") as f:
        f.write(f"{usuario}|{token}")

def cargar_token():
    if not os.path.exists(TOKEN_PATH):
        return None, None
    try:
        with open(TOKEN_PATH, "r", encoding="utf-8") as f:
            data = f.read().strip().split("|")
            if len(data) == 2:
                return data[0], data[1]
    except Exception:
        pass
    return None, None

def borrar_token():
    try:
        if os.path.exists(TOKEN_PATH):
            os.remove(TOKEN_PATH)
    except Exception:
        pass

def validar_licencia(usuario: str, password: str=None, token: str=None):

    try:
        r = requests.get(LICENSE_URL, timeout=10)
        r.raise_for_status()
        data = r.json()
        for u in data.get("usuarios", []):
            if u.get("usuario") == usuario and u.get("activo"):
                if password and u.get("password") == password:
                    return True
                if token and hashlib.sha256(usuario.encode()).hexdigest() == token:
                    return True
        return False
    except requests.RequestException:
        return None  
    
#########################################################################################################################################################################





def setup_styles(root: tk.Tk):
    
    s = ttk.Style(root)
    try:
        s.theme_use("clam")
    except Exception:
        pass


    primary = "#2563eb"     
    primary_dark = "#1e40af"
    bg = "#0b1220"
    card = "#101827"
    text = "#e5e7eb"
    subtext = "#94a3b8"
    accent = "#22c55e"

    root.configure(bg=bg)

    s.configure("TFrame", background=bg)
    s.configure("Card.TFrame", background=card, relief="flat")
    s.configure("Header.TLabel", background=bg, foreground=text, font=("Segoe UI", 18, "bold"))
    s.configure("SubHeader.TLabel", background=bg, foreground=subtext, font=("Segoe UI", 10))
    s.configure("Title.TLabel", background=card, foreground=text, font=("Segoe UI", 12, "bold"))
    s.configure("Body.TLabel", background=card, foreground=subtext, font=("Segoe UI", 9))

    s.configure("Accent.TButton",
                foreground="white",
                background=primary,
                font=("Segoe UI", 10, "bold"),
                padding=10)
    s.map("Accent.TButton",
          background=[("active", primary_dark), ("disabled", "#64748b")])

    s.configure("Ghost.TButton",
                foreground=text,
                background=card,
                font=("Segoe UI", 9),
                padding=8)
    s.map("Ghost.TButton",
          background=[("active", "#162033")])


    s.configure("Tag.TLabel", background="#0ea5e9", foreground="white", font=("Segoe UI", 8, "bold"), padding=3)
    s.configure("TagOK.TLabel", background="#16a34a", foreground="white", font=("Segoe UI", 8, "bold"), padding=3)
    s.configure("TagInfo.TLabel", background="#0ea5e9", foreground="white", font=("Segoe UI", 8, "bold"), padding=3)
    s.configure("TagWarn.TLabel", background="#f59e0b", foreground="white", font=("Segoe UI", 8, "bold"), padding=3)

    return dict(color_bg=bg, color_card=card, color_text=text, color_sub=subtext,
                color_primary=primary, color_accent=accent)



class FeatureCard(ttk.Frame):
    def __init__(self, master, title, subtitle, button_text, command, icon_char="📍"):
        super().__init__(master, style="Card.TFrame", padding=14)
        self.columnconfigure(0, weight=1)


        icon = ttk.Label(self, text=icon_char, style="Title.TLabel", font=("Segoe UI Emoji", 24))
        icon.grid(row=0, column=0, sticky="w")


        lbl_title = ttk.Label(self, text=title, style="Title.TLabel")
        lbl_title.grid(row=1, column=0, sticky="w", pady=(6, 0))


        lbl_sub = ttk.Label(self, text=subtitle, style="Body.TLabel", wraplength=320)
        lbl_sub.grid(row=2, column=0, sticky="w", pady=(2, 10))


        btn = ttk.Button(self, text=button_text, style="Accent.TButton", command=command)
        btn.grid(row=3, column=0, sticky="we")

        self.bind("<Enter>", lambda e: self.configure(cursor="hand2"))
        self.bind("<Leave>", lambda e: self.configure(cursor=""))


def marca_agua(parent):
    texto = (
        "SOLICITA TU LICENCIA AL: 3203976439 24/7\n"
        "HECHO POR IVAN MAURICIO ENRIQUEZ\n"
        "ALCALDIA DE VILLAGARZON\n"
        "2025"
    )
    lbl = ttk.Label(parent, text=texto, style="SubHeader.TLabel", anchor="w", justify="left")
    lbl.pack(side="bottom", anchor="w", padx=8, pady=(6, 8))

class SplashScreen(tk.Tk):
    def __init__(self, message="Cargando módulos…"):
        super().__init__()
        self.overrideredirect(True)  
        self.attributes("-topmost", True)
        self.configure(bg="#0b1220")

       
        w, h = 380, 170
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        frame = ttk.Frame(self, padding=18)
        frame.pack(fill="both", expand=True)
        setup_styles(self)  

        ttk.Label(frame, text="GPS-KML está iniciando…", style="Header.TLabel").pack(anchor="w")
        ttk.Label(frame, text=message, style="SubHeader.TLabel").pack(anchor="w", pady=(0, 12))

        self.pb = ttk.Progressbar(frame, mode="indeterminate", length=300)
        self.pb.pack(fill="x")
        self.pb.start(12) 


        ttk.Label(frame, text="© 2025 Alcaldía de Villagarzón", style="SubHeader.TLabel").pack(anchor="e", pady=(12,0))

class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        palette = setup_styles(self)
        self.title("Login - GPS-KML")
        self.geometry("500x700")
        self.resizable(False, False)

        container = ttk.Frame(self, padding=18)
        container.pack(fill="both", expand=True)


        ttk.Label(container, text="Bienvenido 👋", style="Header.TLabel").pack(anchor="w")
        ttk.Label(container, text="Inicia sesión para continuar.", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 14))

        card = ttk.Frame(container, style="Card.TFrame", padding=18)
        card.pack(fill="x")

        ttk.Label(card, text="Usuario", style="Body.TLabel").pack(anchor="w")
        self.usuario = ttk.Entry(card)
        self.usuario.pack(fill="x", pady=(2, 10))

        ttk.Label(card, text="Contraseña", style="Body.TLabel").pack(anchor="w")
        self.password = ttk.Entry(card, show="*")
        self.password.pack(fill="x", pady=(2, 8))

        self.msg = ttk.Label(card, text="", style="Body.TLabel", foreground="#fca5a5")
        self.msg.pack(anchor="w", pady=(4, 0))

        actions = ttk.Frame(card, style="Card.TFrame")
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Iniciar sesión", style="Accent.TButton", command=self.try_login).pack(fill="x")

        ttk.Button(actions, text="Reintentar conexión", style="Ghost.TButton", command=self.try_login).pack(fill="x", pady=(8, 0))


        marca_agua(self)

        self.after(50, self.autologin)

    def autologin(self):
        usuario, token = cargar_token()
        if usuario and token:
            estado = validar_licencia(usuario, token=token)
            if estado:
                self.open_main(usuario)
            elif estado is None:
                self.msg.config(text="Sin conexión. Intenta nuevamente.")
            else:
                borrar_token()
                self.msg.config(text="Licencia inválida o desactivada.")

    def try_login(self):
        usr = (self.usuario.get() or "").strip()
        pwd = (self.password.get() or "").strip()
        if not usr or not pwd:
            self.msg.config(text="Completa usuario y contraseña.")
            return
        estado = validar_licencia(usr, password=pwd)
        if estado is None:
            self.msg.config(text="No se pudo conectar con el servidor.")
            return
        if estado:
            guardar_token(usr)
            self.open_main(usr)
        else:
            self.msg.config(text="Usuario o licencia inválidos.")

    def open_main(self, usuario):
        self.destroy()
        MainWindow(usuario).mainloop()

class MainWindow(tk.Tk):
    def __init__(self, usuario: str):
        super().__init__()
        palette = setup_styles(self)
        self.title(f"GPS-KML • {usuario}")
        self.geometry("1200x1000")
        self.resizable(False, False)
        self.minsize(1200, 1000)


        top = ttk.Frame(self, padding=(18, 16, 18, 8))
        top.pack(fill="x")
        ttk.Label(top, text="Software Integrado GPS-KML", style="Header.TLabel").pack(anchor="w")
        ttk.Label(top, text="Convierte, organiza y genera KML con un clic.", style="SubHeader.TLabel").pack(anchor="w")


        layout = ttk.Frame(self, padding=18)
        layout.pack(fill="both", expand=True)
        layout.columnconfigure(0, weight=2)  
        layout.columnconfigure(1, weight=1)  


        grid = ttk.Frame(layout)
        grid.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        grid.columnconfigure((0, 1), weight=1)

        cards = [
            dict(title="Planas UTM → KML",
                 subtitle="Convierte Norte/Este (MAGNA-SIRGAS) a WGS84 y genera KML.",
                 button="Abrir conversor UTM",
                 cmd=abrir_ventana_utm, icon="🧭"),
            dict(title="Puntos GPS Decimal → KML",
                 subtitle="Convierte puntos Lat/Lon decimales o columna 'lat,lon'.",
                 button="Abrir generador de estados",
                 cmd=abrir_ventana_estado, icon="📌"),
            dict(title="Angulares (DMS/DDM) → KML",
                 subtitle="Acepta DMS, DDM y DD con N/S/E/W (prefijo o sufijo).",
                 button="Abrir conversor angulares",
                 cmd=abrir_ventana_angulares, icon="🛰️"),
            dict(title="KML → DWG (DXF)",
                 subtitle="Reproyecta a UTM para conservar la escala en CAD.",
                 button="Abrir KML → DWG",
                 cmd=abrir_ventana_kml_a_dwg, icon="📐"),
        ]

        r, c = 0, 0
        for i, cfg in enumerate(cards):
            card = FeatureCard(grid, cfg["title"], cfg["subtitle"],
                               cfg["button"], cfg["cmd"], icon_char=cfg["icon"])
            card.grid(row=r, column=c, sticky="nsew", padx=10, pady=10)
            grid.rowconfigure(r, weight=1)
            c += 1
            if c > 1:
                c = 0; r += 1

  
        right = ttk.Frame(layout)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)

        card_help = ttk.Frame(right, style="Card.TFrame", padding=16)
        card_help.grid(row=0, column=0, sticky="nsew")

        ttk.Label(card_help, text="Instrucciones de uso", style="Title.TLabel")\
            .grid(row=0, column=0, sticky="w", pady=(0, 10))


        pills = ttk.Frame(card_help, style="Card.TFrame")
        pills.grid(row=1, column=0, sticky="w", pady=(0, 8))
        ttk.Label(pills, text="UTM (3115/3116/3117)", style="TagOK.TLabel").pack(side="left", padx=(0, 6))
        ttk.Label(pills, text="GPS decimal", style="TagInfo.TLabel").pack(side="left", padx=(0, 6))
        ttk.Label(pills, text="DMS / DDM / DD", style="TagWarn.TLabel").pack(side="left")


        pasos = [
            "Elige el módulo según tu archivo: UTM (Norte/Este), GPS decimal (lat,lon) o Angulares (DMS/DDM/DD).",
            "Abre tu Excel/KML con «Buscar» en cada módulo. Las columnas se detectan automáticamente cuando aplica.",
            "Revisa y ajusta las columnas/chips si es necesario; puedes crear una plantilla desde el menú Archivo.",
            "Convierte y abre el KML/DXF en Google Earth o tu CAD."
        ]
        for i, p in enumerate(pasos, start=1):
            fila = ttk.Frame(card_help, style="Card.TFrame")
            fila.grid(row=1+i, column=0, sticky="we", pady=(6 if i == 1 else 2, 0))
            num = ttk.Label(fila, text=str(i), style="Title.TLabel")
            num.configure(font=("Segoe UI", 10, "bold"))
            num.grid(row=0, column=0, sticky="n", padx=(0, 8))
            ttk.Label(fila, text=p, style="Body.TLabel", wraplength=340, justify="left")\
                .grid(row=0, column=1, sticky="w")


        box_utm = ttk.Frame(card_help, style="Card.TFrame", padding=10)
        box_utm.grid(row=20, column=0, sticky="we", pady=(12, 0))
        ttk.Label(box_utm, text="UTM (Planas) — ¿Cuándo usar?", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(box_utm, text=(
            "Usa este módulo si tu Excel tiene columnas «punto, norte, este, cota». "
            "Selecciona la zona MAGNA-SIRGAS: 3115 (Oeste), 3116 (Central) o 3117 (Este)."
        ), style="Body.TLabel", wraplength=340, justify="left").grid(row=1, column=0, sticky="w")


        box_dec = ttk.Frame(card_help, style="Card.TFrame", padding=10)
        box_dec.grid(row=21, column=0, sticky="we", pady=(12, 0))
        ttk.Label(box_dec, text="GPS Decimal — ¿Cómo luce?", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(box_dec, text=(
            "Ejemplos válidos: «1.23456, -76.54321» (una columna con lat,lon) "
            "o columnas separadas «Lat» y «Lon». Ideal para datos de GPS en grados decimales."
        ), style="Body.TLabel", wraplength=340, justify="left").grid(row=1, column=0, sticky="w")


        box_ang = ttk.Frame(card_help, style="Card.TFrame", padding=10)
        box_ang.grid(row=22, column=0, sticky="we", pady=(12, 0))
        ttk.Label(box_ang, text="Angulares — DMS / DDM / DD", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(box_ang, text=(
            "Acepta hemisferio como prefijo o sufijo.\n"
            "• DMS con espacios:  N 0 48 51.0   W 76 35 45.4\n"
            "• DMS con símbolos:  0°49'27.48148\" N   76°32'2.06408\" W\n"
            "• DMS compacto:      N05541,09424   W763253,11\n"
            "• DDM:               N 0 59.926     W 76 34.752\n"
            "• DD (decimales):    N 0.9987       W 76.5700"
        ), style="Body.TLabel", wraplength=340, justify="left").grid(row=1, column=0, sticky="w")


        box_dwg = ttk.Frame(card_help, style="Card.TFrame", padding=10)
        box_dwg.grid(row=23, column=0, sticky="we", pady=(12, 0))
        ttk.Label(box_dwg, text="KML → DWG (DXF) — Escala correcta", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(box_dwg, text=(
            "El conversor reproyecta WGS84 a UTM (metros) para conservar escala en CAD. "
            "Puedes forzar el EPSG o dejar auto-detección por el primer punto."
        ), style="Body.TLabel", wraplength=340, justify="left").grid(row=1, column=0, sticky="w")

        bottom = ttk.Frame(self, padding=(18, 0, 18, 8))
        bottom.pack(fill="x")
        lbl_user = ttk.Label(bottom, text=f"Conectado como: {usuario}", style="SubHeader.TLabel")
        lbl_user.pack(side="left")
        ttk.Button(bottom, text="Cerrar sesión", style="Ghost.TButton", command=self.logout).pack(side="right")


        marca_agua(self)


        self.config(menu=self._build_menu())

    def _build_menu(self):
        m = tk.Menu(self, tearoff=False)
        m_archivo = tk.Menu(m, tearoff=False)
        m_archivo.add_command(label="Cerrar sesión", command=self.logout)
        m_archivo.add_separator()
        m_archivo.add_command(label="Salir", command=self.quit)

        m_herr = tk.Menu(m, tearoff=False)
        m_herr.add_command(label="Planas UTM → KML", command=abrir_ventana_utm)
        m_herr.add_command(label="Puntos GPS con estado → KML", command=abrir_ventana_estado)
        m_herr.add_command(label="Angulares (DMS/DDM) → KML", command=abrir_ventana_angulares)
        m_herr.add_command(label="KML → DWG (DXF)", command=abrir_ventana_kml_a_dwg)

        m_ayuda = tk.Menu(m, tearoff=False)
        m_ayuda.add_command(label="Acerca de…", command=self._about)

        m.add_cascade(label="Archivo", menu=m_archivo)
        m.add_cascade(label="Herramientas", menu=m_herr)
        m.add_cascade(label="Ayuda", menu=m_ayuda)
        return m

    def _about(self):
        messagebox.showinfo(
            "Acerca de",
            "GPS-KML — Panel moderno\n"
            "© 2025 Alcaldía de Villagarzón — Desarrollado por Ivan Mauricio Enriquez"
        )

    def logout(self):
        borrar_token()
        self.destroy()
        LoginWindow().mainloop()








if __name__ == "__main__":

    splash = SplashScreen("Preparando entorno…")
    
    def boot():
        try:
           
            time.sleep(0.15)

            
            usuario, token = cargar_token()

            
            estado = None
            if usuario and token:
                try:
                    estado = validar_licencia(usuario, token=token)
                except Exception:
                    estado = None


            def abrir_app():
                try:
                    splash.destroy()
                except Exception:
                    pass

                if usuario and token and estado is True:
                    MainWindow(usuario).mainloop()
                else:

                    LoginWindow().mainloop()

            splash.after(0, abrir_app)

        except Exception:

            def fallback():
                try:
                    splash.destroy()
                except Exception:
                    pass
                LoginWindow().mainloop()
            splash.after(0, fallback)

    threading.Thread(target=boot, daemon=True).start()
    splash.mainloop()
