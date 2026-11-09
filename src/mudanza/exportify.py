"""Leer los CSV que descarga Exportify (https://exportify.app) desde Spotify."""
import csv
import time
from pathlib import Path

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
