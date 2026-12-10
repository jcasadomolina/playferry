"""Iniciar sesión en YouTube Music con tu propio navegador, sin copiar nada a mano.

PlayFerry abre Chrome, Edge, Brave o Chromium en una ventana aparte (con un perfil solo para PlayFerry),
tú inicias sesión en music.youtube.com como siempre y, en cuanto entras, PlayFerry lee la cookie
de sesión por el protocolo de depuración del navegador y cierra la ventana. Nunca ve tu contraseña.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

from . import CONFIG

PERFIL = CONFIG / "navegador"  # perfil aparte: no toca el de tu navegador y recuerda la sesión para la próxima vez
WEB = "https://music.youtube.com"
COOKIE_DE_SESION = "__Secure-3PAPISID"  # aparece al iniciar sesión; ytmusicapi firma las peticiones con ella


def buscar_navegador():
    """Ruta de un navegador basado en Chromium, o None. Firefox no sirve: ya no tiene este protocolo."""
    if sys.platform == "win32":
        rutas = ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe",
                 "BraveSoftware/Brave-Browser/Application/brave.exe", "Chromium/Application/chrome.exe"]
        bases = [os.environ.get(v) for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        return next((os.path.join(b, r) for r in rutas for b in bases if b and os.path.isfile(os.path.join(b, r))), None)
    if sys.platform == "darwin":
        apps = ["Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium"]
        return next((f"/Applications/{a}.app/Contents/MacOS/{a}" for a in apps
                     if os.path.isfile(f"/Applications/{a}.app/Contents/MacOS/{a}")), None)
    nombres = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"]
    return next((shutil.which(n) for n in nombres if shutil.which(n)), None)


def sesion_iniciada(cookies):
    return any(c["name"] == COOKIE_DE_SESION and c["domain"].endswith("youtube.com") for c in cookies)


def cabeceras(cookies):
    """Las cabeceras mínimas que ytmusicapi necesita para una sesión de navegador."""
    from ytmusicapi.helpers import get_authorization

    de_youtube = [c for c in cookies if c["domain"].endswith("youtube.com")]
    cookie = "; ".join(f"{c['name']}={c['value']}" for c in de_youtube)
    sapisid = next(c["value"] for c in de_youtube if c["name"] == COOKIE_DE_SESION)
    # sin "authorization: SAPISIDHASH …" ytmusicapi toma la sesión por OAuth; luego la recalcula en cada petición
    return f"cookie: {cookie}\nx-goog-authuser: 0\nauthorization: {get_authorization(sapisid + ' ' + WEB)}\n"


class NavegadorCerrado(RuntimeError):
    pass


class Navegador:
    """Una ventana del navegador controlada por PlayFerry con el protocolo de depuración. Úsala con `with`."""

    def __init__(self, url, perfil, esperar=time.sleep):
        import websocket

        exe = buscar_navegador()
        if not exe:
            raise RuntimeError("no encuentro Chrome, Edge, Brave ni Chromium en este equipo.")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        perfil.mkdir(parents=True, exist_ok=True)
        self.proceso = subprocess.Popen([exe, f"--remote-debugging-port={puerto}", f"--user-data-dir={perfil}",
                                         "--no-first-run", "--no-default-browser-check", url])
        self.ws, self.sesion, self._id = None, None, 0
        for _ in range(60):  # el navegador tarda unos segundos en abrir el puerto
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/json/version", timeout=1) as r:
                    self.ws = websocket.create_connection(json.load(r)["webSocketDebuggerUrl"], suppress_origin=True)
                return
            except OSError:
                if self.proceso.poll() is not None:
                    raise RuntimeError("el navegador se ha cerrado al abrirlo. Ciérralo si ya estaba abierto con PlayFerry.")
                esperar(0.5)
        self.cerrar()
        raise RuntimeError("no he podido comunicarme con el navegador.")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()

    def enviar(self, metodo, sesion=None, **params):
        import websocket

        self._id += 1
        mensaje = {"id": self._id, "method": metodo, "params": params}
        if sesion:
            mensaje["sessionId"] = sesion
        try:
            self.ws.send(json.dumps(mensaje))
            while True:  # se saltan los avisos que el navegador manda por su cuenta
                respuesta = json.loads(self.ws.recv())
                if respuesta.get("id") == self._id:
                    break
        except (websocket.WebSocketException, OSError):
            raise NavegadorCerrado("has cerrado el navegador antes de terminar.") from None
        if "error" in respuesta:
            raise RuntimeError(f"el navegador respondió: {respuesta['error'].get('message')}")
        return respuesta.get("result", {})

    def evaluar(self, js):
        """Valor de una expresión en la pestaña abierta, o None si la página está cargando o da error."""
        try:
            if not self.sesion:
                pagina = next(t for t in self.enviar("Target.getTargets")["targetInfos"] if t["type"] == "page")
                self.sesion = self.enviar("Target.attachToTarget", targetId=pagina["targetId"], flatten=True)["sessionId"]
            r = self.enviar("Runtime.evaluate", self.sesion, expression=js, returnByValue=True, awaitPromise=True)
        except NavegadorCerrado:
            raise
        except (RuntimeError, StopIteration):  # p. ej. "Execution context was destroyed" al cambiar de página
            return None
        return None if "exceptionDetails" in r else r["result"].get("value")

    def cerrar(self):
        try:
            self.enviar("Browser.close")
        except Exception:
            self.proceso.terminate()


def iniciar_sesion(esperar=time.sleep, limite=600):
    """Abre el navegador en YouTube Music y espera a que inicies sesión. Devuelve las cabeceras de la sesión."""
    with Navegador(WEB, PERFIL, esperar) as nav:
        fin = time.monotonic() + limite
        while time.monotonic() < fin:
            cookies = nav.enviar("Storage.getCookies")["cookies"]
            if sesion_iniciada(cookies):
                return cabeceras(cookies)
            esperar(2)
    raise RuntimeError("han pasado 10 minutos sin iniciar sesión. Vuelve a intentarlo.")
