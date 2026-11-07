"""Leer una lista de canciones desde CSV y calcular un resumen."""
import csv
from collections import Counter
from dataclasses import dataclass


@dataclass
class Cancion:
    titulo: str
    artista: str
    album: str
    segundos: int


def leer_csv(ruta):
    """Devuelve la lista de Cancion de un CSV con columnas titulo,artista,album,duracion (m:ss)."""
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        lector = csv.DictReader(f)
        faltan = {"titulo", "artista", "album", "duracion"} - set(lector.fieldnames or [])
        if faltan:
            raise ValueError(f"al CSV le faltan columnas: {', '.join(sorted(faltan))}")
        canciones = []
        for n, fila in enumerate(lector, start=2):  # la fila 1 es la cabecera
            try:
                minutos, segundos = fila["duracion"].split(":")
                total = int(minutos) * 60 + int(segundos)
            except ValueError:
                raise ValueError(f"fila {n}: duración '{fila['duracion']}' no tiene el formato m:ss") from None
            canciones.append(Cancion(fila["titulo"].strip(), fila["artista"].strip(), fila["album"].strip(), total))
        return canciones


def escribir_csv(canciones, ruta):
    """Guarda las canciones en el mismo formato que lee leer_csv."""
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(["titulo", "artista", "album", "duracion"])
        for c in canciones:
            escritor.writerow([c.titulo, c.artista, c.album, f"{c.segundos // 60}:{c.segundos % 60:02d}"])


def clave(c):
    """Dos canciones son la misma si coinciden título y artista, sin mirar mayúsculas."""
    return (c.titulo.casefold(), c.artista.casefold())


def resumen(canciones):
    vistas = Counter(clave(c) for c in canciones)
    return {
        "canciones": len(canciones),
        "segundos": sum(c.segundos for c in canciones),
        "artistas": Counter(c.artista for c in canciones).most_common(5),
        "duplicadas": sorted({c.titulo + " — " + c.artista for c in canciones if vistas[clave(c)] > 1}),
    }
