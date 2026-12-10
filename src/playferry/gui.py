"""Ventana de PlayFerry (Tkinter, incluido con Python). Se abre con `playferry-gui`.

Las tareas lentas (buscar, iniciar sesión, crear la lista) van en un hilo aparte; el hilo
solo deja mensajes en una cola y la ventana los recoge cada 100 ms, porque Tkinter no
admite que otro hilo toque la interfaz.
"""
import queue
import re
import shutil
import sys
import tempfile
import threading
import time
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__, exportify, navegador, ytmusic
from .lista import escribir_csv

FONDO, TINTA, SUAVE, CORAL, AMBAR, CREMA = "#f7f2ea", "#24205a", "#6c6880", "#ff6a3d", "#ffb238", "#f5e6c8"
ESTADOS = {"ok": ("✔ Encontrada", "#1f8a4c"), "dudosa": ("? Revisar", "#b7791f"), "no": ("✖ No está", "#c0392b"),
           None: ("· Pendiente", SUAVE)}


def contar(filas):
    return {e: sum(f["estado"] == e for f in filas) for e in ("ok", "dudosa", "no")}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PlayFerry")
        self.geometry("960x640")
        self.minsize(820, 540)
        self.configure(bg=FONDO)
        self.cola = queue.Queue()
        self.ocupado = False
        self.canciones, self.filas, self.yt, self.listas = [], [], None, []
        self._estilo()
        self._logo()
        self._cabecera()
        self._pestanas()
        self._barra_estado()
        self._botones()
        self.after(100, self._leer_cola)
        self.after(200, self._al_abrir)

    # ---------- aspecto ----------

    def _estilo(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=FONDO, foreground=TINTA, font=("Segoe UI", 10))
        s.configure("TFrame", background=FONDO)
        s.configure("TLabel", background=FONDO, foreground=TINTA)
        s.configure("Titulo.TLabel", font=("Segoe UI Semibold", 18))
        s.configure("Suave.TLabel", foreground=SUAVE)
        s.configure("Cuenta.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        s.configure("Cuenta.TLabel", background="#ffffff")
        s.configure("TButton", padding=(14, 6), background="#ffffff", bordercolor="#d9d2c5", relief="flat")
        s.map("TButton", background=[("active", CREMA), ("disabled", "#eee9e0")])
        s.configure("Principal.TButton", background=CORAL, foreground="#ffffff", bordercolor=CORAL,
                    font=("Segoe UI Semibold", 10))
        s.map("Principal.TButton", background=[("active", "#e85a2f"), ("disabled", "#f3b9a6")])
        s.configure("TNotebook", background=FONDO, borderwidth=0)
        s.configure("TNotebook.Tab", padding=(16, 6), background=FONDO, borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", "#ffffff")])
        s.configure("Treeview", rowheight=26, fieldbackground="#ffffff", background="#ffffff", borderwidth=0)
        s.configure("Treeview.Heading", background=CREMA, relief="flat", font=("Segoe UI Semibold", 9))
        s.configure("Horizontal.TProgressbar", background=CORAL, troughcolor=CREMA, bordercolor=CREMA)

    def _logo(self):
        try:
            self.icono = tk.PhotoImage(file=str(Path(__file__).with_name("logo.png")))
            self.iconphoto(True, self.icono)
            if sys.platform == "win32":  # el .ico trae tamaños pequeños nítidos para la barra de tareas
                self.iconbitmap(default=str(Path(__file__).with_name("logo.ico")))
            self.logo = self.icono.subsample(6)
        except tk.TclError:  # sin el PNG la ventana funciona igual
            self.logo = None

    def _cabecera(self):
        c = ttk.Frame(self, padding=(20, 16, 20, 8))
        c.pack(fill="x")
        if self.logo:
            ttk.Label(c, image=self.logo).pack(side="left", padx=(0, 10))
        ttk.Label(c, text="PlayFerry", style="Titulo.TLabel").pack(side="left")
        ttk.Label(c, text=f"v{__version__}", style="Suave.TLabel").pack(side="left", padx=8, pady=(8, 0))

        self.cuenta_yt = self._cuenta(c, "YouTube Music", "Comprobando…", "Conectar", self.conectar)
        self._cuenta(c, "Spotify", "Vía Exportify, sin Premium", "Ver mis listas", self.descargar)

    def _cuenta(self, padre, nombre, estado, boton, accion):
        f = ttk.Frame(padre, style="Cuenta.TFrame", padding=(10, 6))
        f.pack(side="right", padx=(8, 0))
        ttk.Label(f, text=nombre, style="Cuenta.TLabel", font=("Segoe UI Semibold", 9)).grid(row=0, column=0, sticky="w")
        etiqueta = ttk.Label(f, text=estado, style="Cuenta.TLabel", foreground=SUAVE, font=("Segoe UI", 9))
        etiqueta.grid(row=1, column=0, sticky="w")
        b = ttk.Button(f, text=boton, command=accion, padding=(8, 2))
        b.grid(row=0, column=1, rowspan=2, padx=(10, 0))
        return etiqueta, b

    def _pestanas(self):
        n = ttk.Notebook(self)
        n.pack(fill="both", expand=True, padx=20)
        n.add(self._pestana_pasar(n), text="  Spotify → YouTube Music  ")
        n.add(self._pestana_listas(n), text="  Mis listas de YouTube Music  ")

    def _tabla(self, padre, columnas):
        """columnas: [(clave, título, ancho)]. Devuelve el Treeview con su barra de desplazamiento."""
        marco = ttk.Frame(padre)
        t = ttk.Treeview(marco, columns=[c for c, _, _ in columnas], show="headings", selectmode="browse")
        for clave, titulo, ancho in columnas:
            t.heading(clave, text=titulo, anchor="w")
            t.column(clave, width=ancho, stretch=ancho > 100, anchor="w")
        barra = ttk.Scrollbar(marco, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=barra.set)
        t.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        for estado, (_, color) in ESTADOS.items():
            t.tag_configure(str(estado), foreground=color)
        return marco, t

    def _pestana_pasar(self, padre):
        p = ttk.Frame(padre, padding=14)
        arriba = ttk.Frame(p)
        arriba.pack(fill="x")
        self.pasos = ttk.Label(arriba, style="Suave.TLabel")
        self.pasos.pack(side="left")
        self.b_archivo = ttk.Button(arriba, text="Elegir archivo…", command=self.elegir_archivo)
        self.b_archivo.pack(side="right")
        self.b_descargar = ttk.Button(arriba, text="Mis listas de Spotify", command=self.descargar)
        self.b_descargar.pack(side="right", padx=6)

        self.titulo_lista = ttk.Label(p, text="Ninguna lista cargada", font=("Segoe UI Semibold", 12))
        self.titulo_lista.pack(anchor="w", pady=(12, 6))
        marco, self.t_canciones = self._tabla(p, [("estado", "Estado", 110), ("cancion", "Canción", 240),
                                                   ("artista", "Artista", 170), ("yt", "En YouTube Music", 240),
                                                   ("parecido", "Parecido", 70)])
        marco.pack(fill="both", expand=True)

        abajo = ttk.Frame(p, padding=(0, 10, 0, 0))
        abajo.pack(fill="x")
        self.incluir = tk.BooleanVar(value=False)
        ttk.Checkbutton(abajo, text="Añadir también las de «Revisar»", variable=self.incluir,
                        command=self._actualizar_pasos).pack(side="left")
        self.b_crear = ttk.Button(abajo, text="Crear lista en YouTube Music", style="Principal.TButton", command=self.crear)
        self.b_crear.pack(side="right")
        self.nombre = tk.StringVar()
        ttk.Entry(abajo, textvariable=self.nombre, width=28).pack(side="right", padx=6)
        ttk.Label(abajo, text="Nombre:").pack(side="right")
        self.b_buscar = ttk.Button(abajo, text="Buscar canciones", style="Principal.TButton", command=self.buscar)
        self.b_buscar.pack(side="right", padx=(0, 16))
        self._actualizar_pasos()
        return p

    def _pestana_listas(self, padre):
        p = ttk.Frame(padre, padding=14)
        arriba = ttk.Frame(p)
        arriba.pack(fill="x", pady=(0, 8))
        ttk.Label(arriba, text="Elige una lista para ver sus canciones.", style="Suave.TLabel").pack(side="left")
        self.b_guardar = ttk.Button(arriba, text="Guardar en CSV", command=self.guardar_csv)
        self.b_guardar.pack(side="right")
        self.b_actualizar = ttk.Button(arriba, text="Actualizar", command=self.cargar_listas)
        self.b_actualizar.pack(side="right", padx=6)

        cuerpo = ttk.Frame(p)
        cuerpo.pack(fill="both", expand=True)
        izq, self.t_listas = self._tabla(cuerpo, [("nombre", "Lista", 220), ("total", "Canciones", 80)])
        izq.pack(side="left", fill="y")
        der, self.t_de_lista = self._tabla(cuerpo, [("cancion", "Canción", 260), ("artista", "Artista", 200),
                                                    ("dura", "Dura", 60)])
        der.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.t_listas.bind("<<TreeviewSelect>>", lambda _: self.ver_lista())
        self.canciones_lista = []
        return p

    def _barra_estado(self):
        b = ttk.Frame(self, padding=(20, 8, 20, 12))
        b.pack(fill="x")
        self.estado = ttk.Label(b, text="Listo.")
        self.estado.pack(side="left")
        self.progreso = ttk.Progressbar(b, length=220, mode="determinate")
        self.progreso.pack(side="right")

    def _centrar(self, v):
        v.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - v.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - v.winfo_reqheight()) // 3
        v.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    # ---------- estado y tareas en segundo plano ----------

    def avisar(self, texto, progreso=None):
        """Texto de la barra de estado. progreso: None (nada), "girando" o (hecho, total)."""
        self.estado.configure(text=texto)
        if progreso == "girando":
            self.progreso.configure(mode="indeterminate")
            self.progreso.start(12)
        else:
            self.progreso.stop()
            self.progreso.configure(mode="determinate", maximum=progreso[1] if progreso else 1,
                                    value=progreso[0] if progreso else 0)

    def tarea(self, texto, trabajo, al_terminar):
        """Ejecuta trabajo() en otro hilo y luego al_terminar(resultado) en la ventana."""
        if self.ocupado:
            return
        self.ocupado = True
        self._botones()
        self.avisar(texto, "girando")

        def hilo():
            try:
                self.cola.put(("fin", al_terminar, trabajo()))
            except Exception as e:  # red, permisos, archivos: se muestra y la ventana sigue viva
                self.cola.put(("error", None, e))
        threading.Thread(target=hilo, daemon=True).start()

    def _leer_cola(self):
        while not self.cola.empty():
            tipo, funcion, dato = self.cola.get()
            if tipo == "llamar":  # el hilo pide que la ventana haga algo (avisar, enseñar el código…)
                funcion(*dato)
                continue
            self.ocupado = False
            self._botones()
            if tipo == "error":
                self.avisar(f"Error: {dato}")
                messagebox.showerror("PlayFerry", str(dato), parent=self)
            else:
                funcion(dato)
        self.after(100, self._leer_cola)

    def desde_hilo(self, funcion, *args):
        self.cola.put(("llamar", funcion, args))

    def _botones(self):
        normal = "disabled" if self.ocupado else "normal"
        for b in (self.b_archivo, self.b_descargar, self.b_actualizar, self.cuenta_yt[1]):
            b.configure(state=normal)
        self.b_buscar.configure(state="normal" if self.canciones and not self.ocupado else "disabled")
        self.b_crear.configure(state="normal" if self.filas and not self.ocupado else "disabled")
        self.b_guardar.configure(state="normal" if self.canciones_lista and not self.ocupado else "disabled")

    def _actualizar_pasos(self):
        hecho = 3 if self.filas else 2 if self.canciones else 1
        nombres = ["1 · Elige tu lista de Spotify", "2 · Busca en YouTube Music", "3 · Crea la lista"]
        self.pasos.configure(text="     ".join(("▸ " if i + 1 == hecho else "   ") + n for i, n in enumerate(nombres)))
        if hasattr(self, "b_guardar"):  # durante la construcción aún no existen todos los botones
            self._botones()

    # ---------- cuenta de YouTube Music ----------

    def _al_abrir(self):
        recientes = exportify.exportaciones(exportify.carpeta_descargas(), desde=time.time() - 86400)
        if recientes:
            self.cargar_lista(recientes[0])
            self.avisar(f"He cargado tu última descarga de Exportify: {recientes[0].name}")
        if not ytmusic.hay_sesion():
            self._sesion(False)
            return

        def comprobar():
            try:
                yt = ytmusic.cliente()
                return yt, ytmusic.mis_listas(yt)
            except Exception:  # caducada, revocada o sin red: no se borra nada, «Conectar» la sustituye
                return None
        self.tarea("Comprobando tu sesión de YouTube Music…", comprobar, self._conectado)

    def _sesion(self, conectado):
        etiqueta, boton = self.cuenta_yt
        etiqueta.configure(text="● Conectada" if conectado else "○ Sin conectar",
                           foreground="#1f8a4c" if conectado else SUAVE)
        boton.configure(text="Cerrar sesión" if conectado else "Conectar",
                        command=self.desconectar if conectado else self.conectar)

    def _conectado(self, resultado):
        if resultado is None:
            self._sesion(False)
            self.avisar("No he podido usar tu sesión de YouTube Music (caducada o sin conexión). Pulsa «Conectar».")
            return
        self.yt, self.listas = resultado
        self._sesion(True)
        self._mostrar_listas()
        self.avisar(f"Sesión de YouTube Music activa · {len(self.listas)} listas.")

    def conectar(self, despues=None):
        """Abre tu navegador en YouTube Music y recoge la sesión en cuanto inicias sesión."""
        if not navegador.buscar_navegador():
            self.conectar_manual(despues)
            return

        def trabajo():
            ytmusic.guardar_cabeceras(navegador.iniciar_sesion())
            yt = ytmusic.cliente()
            return yt, ytmusic.mis_listas(yt)
        self.tarea("Inicia sesión en YouTube Music en la ventana del navegador que se ha abierto. Se cerrará sola.",
                   trabajo, lambda r: (self._conectado(r), despues and despues()))

    def conectar_manual(self, despues=None):
        """Sin Chrome ni Edge: copiar a mano las cabeceras de una petición de YouTube Music."""
        v = tk.Toplevel(self, bg=FONDO, padx=26, pady=20)
        v.title("Conectar YouTube Music")
        v.transient(self)
        v.resizable(False, False)
        ttk.Label(v, text="Conecta tu cuenta desde el navegador", font=("Segoe UI Semibold", 13)).pack(anchor="w")
        pasos = ("1.  Abre music.youtube.com con tu cuenta (botón de abajo).\n"
                 "2.  Pulsa F12, ve a la pestaña «Red» (Network) y escribe  browse  en el filtro.\n"
                 "3.  En YouTube Music, entra en «Biblioteca»: aparecerá una petición «browse».\n"
                 "4.  Clic derecho sobre ella → Copiar → «Copiar encabezados de solicitud».\n"
                 "5.  Vuelve aquí y pulsa «Leer del portapapeles».")
        ttk.Label(v, text=pasos, justify="left").pack(anchor="w", pady=(10, 10))
        ttk.Label(v, text="⚠  Esas cabeceras valen como tu contraseña: no las pegues en ningún otro sitio.\n"
                          "    PlayFerry las guarda solo en este equipo y vacía el portapapeles al leerlas.",
                  foreground="#b7791f", justify="left").pack(anchor="w")
        botones = ttk.Frame(v, padding=(0, 16, 0, 0))
        botones.pack(fill="x")

        def leer():
            try:
                texto = self.clipboard_get()
            except tk.TclError:
                texto = ""
            self.clipboard_clear()  # que la cookie no se quede en el portapapeles
            v.destroy()

            def trabajo():
                try:
                    ytmusic.guardar_cabeceras(texto)
                    yt = ytmusic.cliente()
                    return yt, ytmusic.mis_listas(yt)
                except Exception:
                    ytmusic.SESION.unlink(missing_ok=True)  # cabeceras que no sirven no se guardan
                    raise
            self.tarea("Comprobando tu cuenta de YouTube Music…", trabajo,
                       lambda r: (self._conectado(r), despues and despues()))

        ttk.Button(botones, text="Abrir YouTube Music", command=lambda: webbrowser.open("https://music.youtube.com")
                   ).pack(side="left")
        ttk.Button(botones, text="Leer del portapapeles", style="Principal.TButton", command=leer).pack(side="right")
        ttk.Button(botones, text="Código de Google (puede fallar)", command=lambda: (v.destroy(), self.conectar_codigo(despues))
                   ).pack(side="right", padx=6)
        self._centrar(v)

    def conectar_codigo(self, despues=None):
        if ytmusic.cliente_google() is None and not self._pedir_google():
            return
        ventana, cancelado = {}, threading.Event()

        def esperar(segundos):  # cerrar la ventana del código corta la espera
            if cancelado.wait(segundos):
                raise RuntimeError("has cancelado el inicio de sesión.")

        def trabajo():
            ytmusic.iniciar_sesion(lambda url, codigo: self.desde_hilo(self._ventana_codigo, url, codigo, ventana, cancelado),
                                   esperar=esperar)
            yt = ytmusic.cliente()
            return yt, ytmusic.mis_listas(yt)

        def listo(resultado):
            if ventana.get("v") and ventana["v"].winfo_exists():
                ventana["v"].destroy()
            self._conectado(resultado)
            if despues:
                despues()
        self.tarea("Pidiendo un código a Google…", trabajo, listo)

    def _ventana_codigo(self, url, codigo, ventana, cancelado):
        v = tk.Toplevel(self, bg=FONDO, padx=28, pady=22)
        v.title("Conectar YouTube Music")
        v.protocol("WM_DELETE_WINDOW", lambda: (cancelado.set(), v.destroy()))
        v.transient(self)
        v.resizable(False, False)
        ventana["v"] = v
        ttk.Label(v, text="Abre esta página e introduce el código:").pack()
        ttk.Label(v, text=url, foreground="#3b5bb5", cursor="hand2").pack(pady=(2, 10))
        ttk.Label(v, text=codigo, font=("Consolas", 26, "bold"), background=CREMA, padding=(18, 8)).pack()
        botones = ttk.Frame(v, padding=(0, 14, 0, 0))
        botones.pack()

        def copiar():
            self.clipboard_clear()
            self.clipboard_append(codigo)
        ttk.Button(botones, text="Copiar código", command=copiar).pack(side="left", padx=4)
        ttk.Button(botones, text="Abrir la página", style="Principal.TButton",
                   command=lambda: webbrowser.open(url)).pack(side="left", padx=4)
        ttk.Label(v, text="Esta ventana se cerrará sola cuando inicies sesión.", style="Suave.TLabel").pack(pady=(12, 0))
        copiar()
        self._centrar(v)
        webbrowser.open(url)
        self.avisar("Esperando a que inicies sesión en el navegador… (el código ya está copiado)", "girando")

    def _pedir_google(self):
        """Pide el Client ID y el secret de Google Cloud. Devuelve True si se han guardado."""
        v = tk.Toplevel(self, bg=FONDO, padx=24, pady=20)
        v.title("Configuración inicial")
        v.transient(self)
        v.grab_set()
        ttk.Label(v, text="PlayFerry necesita el Client ID y el Client secret de un proyecto de Google Cloud.\n"
                          "Solo se pide una vez. El README explica cómo crearlos.", justify="left").grid(columnspan=2, sticky="w")
        cid, secreto, guardado = tk.StringVar(), tk.StringVar(), tk.BooleanVar(value=False)
        for fila, (texto, var, oculto) in enumerate([("Client ID", cid, ""), ("Client secret", secreto, "•")], start=1):
            ttk.Label(v, text=texto).grid(row=fila, column=0, sticky="w", pady=(10, 0))
            ttk.Entry(v, textvariable=var, width=48, show=oculto).grid(row=fila, column=1, pady=(10, 0), padx=(8, 0))

        def guardar():
            if cid.get().strip() and secreto.get().strip():
                ytmusic.guardar_cliente_google(cid.get(), secreto.get())
                guardado.set(True)
                v.destroy()
        ttk.Button(v, text="Guardar", style="Principal.TButton", command=guardar).grid(row=3, column=1, sticky="e", pady=(14, 0))
        self._centrar(v)
        self.wait_window(v)
        return guardado.get()

    def desconectar(self):
        if messagebox.askyesno("PlayFerry", "¿Cerrar la sesión de YouTube Music en este equipo?", parent=self):
            ytmusic.cerrar_sesion()
            self.yt, self.listas = None, []
            self._sesion(False)
            self._mostrar_listas()
            self.avisar("Sesión cerrada.")

    # ---------- Spotify -> YouTube Music ----------

    def abrir_exportify(self):
        webbrowser.open(exportify.WEB)

    def descargar(self):
        """Abre Exportify en una ventana aparte, lee tus listas de Spotify y te deja elegir una aquí."""
        if not navegador.buscar_navegador():
            self.descargar_manual()
            return
        self.tarea("Abriendo Exportify… Si te lo pide, pulsa «Comenzar» (Get Started) e inicia sesión en Spotify.",
                   exportify.listas_spotify, self._elegir_spotify)

    def _elegir_spotify(self, listas):
        if not listas:
            self.avisar("Exportify no muestra ninguna lista en tu cuenta de Spotify.")
            return
        self.avisar(f"Tienes {len(listas)} listas en Spotify. Elige cuál pasar.")
        v = tk.Toplevel(self, bg=FONDO, padx=20, pady=16)
        v.title("Tus listas de Spotify")
        v.transient(self)
        ttk.Label(v, text="¿Qué lista quieres pasar a YouTube Music?", font=("Segoe UI Semibold", 12)).pack(anchor="w")
        marco, tabla = self._tabla(v, [("nombre", "Lista", 320), ("total", "Canciones", 90)])
        tabla.configure(height=12)
        marco.pack(fill="both", expand=True, pady=10)
        for uri, nombre, total in listas:
            tabla.insert("", "end", iid=uri, values=(nombre, total))

        def usar(_=None):
            if not tabla.selection():
                return
            uri, nombre = tabla.selection()[0], tabla.item(tabla.selection()[0], "values")[0]
            v.destroy()
            carpeta = Path(tempfile.mkdtemp(prefix="playferry-"))  # el CSV es solo de paso: se borra al leerlo

            def listo(ruta):
                self.cargar_lista(ruta, nombre)
                shutil.rmtree(carpeta, ignore_errors=True)
            self.tarea(f"Exportify está preparando «{nombre}»…", lambda: exportify.exportar(uri, carpeta), listo)
        tabla.bind("<Double-1>", usar)
        ttk.Button(v, text="Pasar esta lista", style="Principal.TButton", command=usar).pack(anchor="e")
        self._centrar(v)

    def descargar_manual(self):
        carpeta, desde = exportify.carpeta_descargas(), time.time() - 2
        self.abrir_exportify()
        self.tarea(f"Esperando la lista en {carpeta}… En Exportify, inicia sesión y pulsa «Export».",
                   lambda: exportify.esperar_exportacion(carpeta, desde), self._descargada)

    def _descargada(self, ruta):
        if ruta is None:
            self.avisar("No ha llegado ninguna lista en 10 minutos. Vuelve a intentarlo.")
        else:
            self.cargar_lista(ruta)

    def elegir_archivo(self):
        ruta = filedialog.askopenfilename(parent=self, title="Lista de Exportify", initialdir=exportify.carpeta_descargas(),
                                          filetypes=[("CSV de Exportify", "*.csv")])
        if ruta:
            self.cargar_lista(Path(ruta))

    def cargar_lista(self, ruta, nombre=None):
        try:
            self.canciones = exportify.leer_exportify(ruta)
        except (OSError, ValueError) as e:
            messagebox.showerror("PlayFerry", f"No puedo leer {ruta.name}: {e}", parent=self)
            return
        self.filas = []
        nombre = nombre or ruta.stem
        self.nombre.set(nombre)
        self.titulo_lista.configure(text=f"{nombre} · {len(self.canciones)} canciones")
        self.t_canciones.delete(*self.t_canciones.get_children())
        for c in self.canciones:
            self.t_canciones.insert("", "end", values=(ESTADOS[None][0], c.titulo, c.artista, "", ""), tags=("None",))
        self._actualizar_pasos()
        self.avisar(f"Lista cargada: {len(self.canciones)} canciones. Pulsa «Buscar canciones».")

    def buscar(self):
        filas_tabla = self.t_canciones.get_children()

        def una(texto):  # ytmusic.buscar avisa tras cada canción con "[n/total] …"
            n, total = map(int, re.match(r"\[(\d+)/(\d+)\]", texto).groups())
            self.desde_hilo(self._fila_buscada, n, total, filas_tabla[n - 1])

        def trabajo():
            return ytmusic.buscar(self.canciones, aviso=una)
        self.tarea("Buscando en YouTube Music…", trabajo, self._buscadas)

    def _fila_buscada(self, n, total, iid):
        self.avisar(f"Buscando en YouTube Music… {n} de {total}", (n, total))
        self.t_canciones.item(iid, values=("…", *self.t_canciones.item(iid, "values")[1:]))

    def _buscadas(self, filas):
        self.filas = filas
        for iid, f in zip(self.t_canciones.get_children(), filas):
            yt = f"{f['yt_titulo']} — {f['yt_artista']}" if f["video_id"] and f["estado"] != "no" else "—"
            self.t_canciones.item(iid, values=(ESTADOS[f["estado"]][0], f["titulo"], f["artista"], yt,
                                               f"{float(f['parecido']):.0%}"), tags=(f["estado"],))
        c = contar(filas)
        self._actualizar_pasos()
        self.avisar(f"Encontradas {c['ok']} · por revisar {c['dudosa']} · no están {c['no']}", (1, 1))

    def crear(self):
        if not self.yt:
            if messagebox.askyesno("PlayFerry", "Para crear la lista hay que conectar tu cuenta de YouTube Music. ¿Conectar ahora?",
                                   parent=self):
                self.conectar(despues=self.crear)
            return
        ids, _ = ytmusic.elegir(self.filas, self.incluir.get())
        nombre = self.nombre.get().strip() or "Mi lista"
        if not ids:
            messagebox.showwarning("PlayFerry", "No hay ninguna canción encontrada para añadir.", parent=self)
            return
        aviso = "\n\nYa tienes una lista con ese nombre; se creará otra." if any(n == nombre for _, n, _ in self.listas) else ""
        if not messagebox.askyesno("PlayFerry", f"¿Crear la lista privada «{nombre}» con {len(ids)} canciones?{aviso}", parent=self):
            return
        self.tarea(f"Creando «{nombre}»…", lambda: ytmusic.crear_lista(nombre, ids, yt=self.yt), self._creada)

    def _creada(self, lista_id):
        enlace = f"https://music.youtube.com/playlist?list={lista_id}"
        self.avisar("Lista creada en YouTube Music.", (1, 1))
        self.cargar_listas()
        if messagebox.askyesno("PlayFerry", "Lista creada. ¿La abro en el navegador?", parent=self):
            webbrowser.open(enlace)

    # ---------- mis listas ----------

    def cargar_listas(self):
        if not self.yt:
            self.conectar()
            return
        self.tarea("Leyendo tus listas…", lambda: (self.yt, ytmusic.mis_listas(self.yt)), self._conectado)

    def _mostrar_listas(self):
        self.t_listas.delete(*self.t_listas.get_children())
        self.t_de_lista.delete(*self.t_de_lista.get_children())
        self.canciones_lista = []
        for lista_id, nombre, total in self.listas:
            self.t_listas.insert("", "end", iid=lista_id, values=(nombre, total))
        self._botones()

    def ver_lista(self):
        seleccion = self.t_listas.selection()
        if not seleccion or self.ocupado:
            return
        nombre = self.t_listas.item(seleccion[0], "values")[0]
        self.tarea(f"Leyendo «{nombre}»…", lambda: ytmusic.canciones_de(self.yt, seleccion[0]),
                   lambda canciones: self._mostrar_de_lista(nombre, canciones))

    def _mostrar_de_lista(self, nombre, canciones):
        self.canciones_lista, self.nombre_lista = canciones, nombre
        self.t_de_lista.delete(*self.t_de_lista.get_children())
        for c in canciones:
            self.t_de_lista.insert("", "end", values=(c.titulo, c.artista, f"{c.segundos // 60}:{c.segundos % 60:02d}"))
        self._botones()
        self.avisar(f"«{nombre}» · {len(canciones)} canciones.")

    def guardar_csv(self):
        ruta = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialdir=exportify.carpeta_descargas(),
                                            initialfile=re.sub(r'[<>:"/\\|?*]', "_", self.nombre_lista) + ".csv")
        if ruta:
            escribir_csv(self.canciones_lista, ruta)
            self.avisar(f"Guardada en {ruta}")


def main():
    if sys.platform == "win32":  # sin esto Windows agrupa la ventana con Python y enseña su icono en la barra de tareas
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PlayFerry")
    App().mainloop()
