"""Leer los CSV que descarga Exportify (https://exportify.app) desde Spotify."""
import csv

from .lista import Cancion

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
