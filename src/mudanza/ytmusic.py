"""Buscar canciones en YouTube Music con ytmusicapi (librería no oficial).

Buscar no necesita iniciar sesión. Crear listas sí (llegará en la etapa 3b).
"""
import csv

from .parecido import estado, parecido

COLUMNAS = ["titulo", "artista", "album", "duracion", "estado", "parecido", "yt_titulo", "yt_artista", "video_id"]


def mejor_resultado(cancion, resultados):
    """Devuelve (puntos, resultado) del resultado más parecido, o (0, None) si no hay ninguno."""
    nuestros = [n.strip() for n in cancion.artista.split(",")]
    mejor = (0, None)
    for r in resultados:
        suyos = [a["name"] for a in r.get("artists") or []]
        puntos = parecido(cancion.titulo, nuestros, cancion.segundos, r.get("title", ""), suyos, r.get("duration_seconds"))
        if puntos > mejor[0]:
            mejor = (puntos, r)
    return mejor


def buscar(canciones, yt=None, aviso=print):
    """Busca cada canción y devuelve una fila por canción con el mejor resultado y su estado."""
    if yt is None:
        from ytmusicapi import YTMusic
        yt = YTMusic()
    filas = []
    for n, c in enumerate(canciones, start=1):
        puntos, r = mejor_resultado(c, yt.search(f"{c.titulo} {c.artista}", filter="songs", limit=5))
        filas.append({
            "titulo": c.titulo, "artista": c.artista, "album": c.album,
            "duracion": f"{c.segundos // 60}:{c.segundos % 60:02d}",
            "estado": estado(puntos), "parecido": puntos,
            "yt_titulo": r["title"] if r else "", "yt_artista": ", ".join(a["name"] for a in r["artists"]) if r else "",
            "video_id": r["videoId"] if r else "",
        })
        aviso(f"[{n}/{len(canciones)}] {filas[-1]['estado']:<6} {c.titulo} — {c.artista}")
    return filas


def escribir_resultados(filas, ruta):
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)
