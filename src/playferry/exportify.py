"""Leer los CSV que descarga Exportify (https://exportify.app) desde Spotify."""
import csv
import json
import time
from pathlib import Path

from . import CONFIG
from .lista import Cancion

WEB = "https://exportify.app"


def carpeta_descargas():
    for nombre in ("Downloads", "Descargas"):
        if (Path.home() / nombre).is_dir():
            return Path.home() / nombre
    return Path.home()


def es_exportify(ruta):
    try:
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            filas = [fila for _, fila in zip(range(2), csv.reader(f))]
    except (OSError, UnicodeDecodeError):
        return False
    # cabecera en inglés, o en otro idioma pero con la URI de Spotify en la primera columna
    return bool(filas) and ("Track URI" in filas[0] or (len(filas) > 1 and filas[1][:1] and filas[1][0].startswith("spotify:")))


def exportaciones(carpeta, desde=0.0):
    """CSV de Exportify en la carpeta, del más nuevo al más viejo, modificados después de `desde`."""
    archivos = [p for p in carpeta.glob("*.csv") if p.stat().st_mtime > desde and es_exportify(p)]
    return sorted(archivos, key=lambda p: p.stat().st_mtime, reverse=True)


def esperar_exportacion(carpeta, desde, limite=600, esperar=time.sleep):
    """Espera a que aparezca en la carpeta un CSV de Exportify nuevo. Devuelve su ruta o None."""
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        nuevos = exportaciones(carpeta, desde)
        if nuevos:
            esperar(1)  # deja que el navegador termine de escribir el archivo
            return nuevos[0]
        esperar(2)
    return None

# Columnas de Exportify en inglés, y su posición por si la web las escribe traducidas a otro idioma
COLUMNAS = {"titulo": ("Track Name", 1), "artista": ("Artist Name(s)", 3),
            "album": ("Album Name", 5), "ms": ("Track Duration (ms)", 12)}


def leer_exportify(ruta):
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        filas = list(csv.reader(f))
    if not filas:
        raise ValueError("el archivo está vacío")
    cabecera, filas = filas[0], filas[1:]
    pos = {campo: cabecera.index(nombre) if nombre in cabecera else n for campo, (nombre, n) in COLUMNAS.items()}

    canciones = []
    for num, fila in enumerate(filas, start=2):
        if not any(fila):
            continue
        try:
            ms = int(fila[pos["ms"]])
        except (IndexError, ValueError):
            raise ValueError(f"fila {num}: no parece un CSV de Exportify (no encuentro la duración en milisegundos)") from None
        canciones.append(Cancion(
            titulo=fila[pos["titulo"]],
            artista=fila[pos["artista"]].replace("\\,", ","),  # Exportify escapa así las comas dentro de un nombre
            album=fila[pos["album"]],
            segundos=round(ms / 1000),
        ))
    return canciones


# ---------- manejar Exportify desde PlayFerry ----------
# Exportify hace todo con Spotify en tu navegador (su propia app, sin Premium). PlayFerry solo hace los clics
# que harías tú: leer la tabla de listas y pulsar «Export». Depende de cómo pinta Exportify su tabla (2026):
# 20 listas por página, la 2.ª columna enlaza a spotify:playlist:…, cada fila tiene su botón y el paginador
# tiene a[aria-label=Next].

PERFIL = CONFIG / "navegador-spotify"
FILAS_JS = """[...document.querySelectorAll('table tbody tr')].map(tr => {
  const a = tr.querySelector('td:nth-child(2) a'), c = tr.querySelectorAll('td');
  return a ? {uri: a.getAttribute('href'), nombre: a.textContent.trim(), total: c[3] ? c[3].textContent.trim() : ''} : null;
}).filter(Boolean)"""
SIGUIENTE_JS = """(() => { const a = document.querySelector('a.page-link[aria-label=Next]');
  if (!a || a.parentElement.classList.contains('disabled')) return false; a.click(); return true; })()"""
EXPORTAR_JS = """(uri => { for (const tr of document.querySelectorAll('table tbody tr')) {
  const a = tr.querySelector('td:nth-child(2) a');
  if (a && a.getAttribute('href') === uri) { tr.querySelector('button').click(); return true; } } return false; })(%s)"""


def _filas(nav, esperar, limite, distintas_de=None):
    """Espera a que la tabla tenga filas (y, tras cambiar de página, que sean otras). None si se agota el tiempo."""
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        filas = nav.evaluar(FILAS_JS)
        if filas and filas != distintas_de:
            return filas
        esperar(1)
    return None


def _paginas(nav, esperar):
    """Recorre las páginas de la tabla de Exportify. El primero espera a que inicies sesión."""
    filas = _filas(nav, esperar, 600)
    if filas is None:
        raise RuntimeError("han pasado 10 minutos sin ver tus listas. Pulsa «Comenzar» (Get Started) en Exportify e inicia sesión.")
    while filas:
        yield filas
        filas = _filas(nav, esperar, 30, distintas_de=filas) if nav.evaluar(SIGUIENTE_JS) else None


def numero(texto):
    digitos = "".join(c for c in texto.split()[0] if c.isdigit()) if texto.strip() else ""
    return int(digitos) if digitos else 0


def listas_spotify(esperar=time.sleep):
    """[(uri, nombre, canciones)] de tu cuenta de Spotify, leídas de la tabla de Exportify."""
    from .navegador import Navegador

    listas = {}
    with Navegador(WEB, PERFIL, esperar) as nav:
        for filas in _paginas(nav, esperar):
            for f in filas:
                listas.setdefault(f["uri"], (f["uri"], f["nombre"], numero(f["total"])))
    return list(listas.values())


def exportar(uri, carpeta, esperar=time.sleep, limite=600):
    """Pide a Exportify el CSV de una lista y lo descarga en `carpeta`. Devuelve su ruta."""
    from .navegador import Navegador

    with Navegador(WEB, PERFIL, esperar) as nav:
        nav.enviar("Browser.setDownloadBehavior", behavior="allow", downloadPath=str(carpeta))
        inicio = time.time() - 2
        for _ in _paginas(nav, esperar):
            if nav.evaluar(EXPORTAR_JS % json.dumps(uri)):
                break
        else:
            raise RuntimeError("no encuentro esa lista en Exportify.")
        ruta = esperar_exportacion(carpeta, inicio, limite, esperar)
    if ruta is None:
        raise RuntimeError("Exportify no ha terminado de exportar la lista a tiempo.")
    return ruta
