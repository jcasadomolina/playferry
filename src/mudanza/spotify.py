"""Leer listas de Spotify con su API oficial.

El inicio de sesión usa OAuth con PKCE: se abre la página de Spotify en el navegador,
inicias sesión allí y Spotify devuelve un permiso de solo lectura. mudanza nunca ve tu contraseña.
"""
import os
from pathlib import Path

from .lista import Cancion

PERMISOS = "playlist-read-private playlist-read-collaborative"
REDIRECCION = "http://127.0.0.1:8888/callback"  # Spotify ya no acepta "localhost"; tiene que ser 127.0.0.1
CACHE = Path.home() / ".config" / "mudanza" / "spotify-token.json"  # fuera del repo, nunca se sube a git


def conectar():
    """Devuelve un cliente de Spotify con sesión iniciada. Pide iniciar sesión solo la primera vez."""
    import spotipy  # importar aquí para que `mudanza analizar` funcione aunque falte spotipy

    client_id = os.environ.get("SPOTIFY_CLIENT_ID")
    if not client_id:
        raise RuntimeError("falta la variable SPOTIFY_CLIENT_ID. Mira el README, sección Spotify.")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    auth = spotipy.SpotifyPKCE(client_id=client_id, redirect_uri=REDIRECCION, scope=PERMISOS,
                               cache_handler=spotipy.CacheFileHandler(cache_path=str(CACHE)))
    return spotipy.Spotify(auth_manager=auth)


def todas(sp, pagina):
    """Recorre todas las páginas de una respuesta paginada (Spotify devuelve como mucho 50 por página)."""
    while pagina:
        yield from pagina["items"]
        pagina = sp.next(pagina) if pagina.get("next") else None


def mis_listas(sp):
    return [(l["id"], l["name"], (l.get("items") or l.get("tracks") or {}).get("total", "?"))
            for l in todas(sp, sp.current_user_playlists())]


def a_cancion(entrada):
    """Convierte una entrada de la API en Cancion, o None si no es una canción (episodio, archivo local borrado)."""
    pista = entrada.get("item") or entrada.get("track")  # "track" se llamaba antes de febrero de 2026
    if not pista or pista.get("type", "track") != "track":
        return None
    return Cancion(
        titulo=pista["name"],
        artista=", ".join(a["name"] for a in pista["artists"]),
        album=(pista.get("album") or {}).get("name", ""),
        segundos=round(pista["duration_ms"] / 1000),
    )


def canciones_de(sp, lista):
    """Canciones de una lista (ID, URI o enlace). Spotify solo da el contenido de listas tuyas o colaborativas."""
    pagina = sp.playlist_items(lista, additional_types=("track",))
    return [c for c in map(a_cancion, todas(sp, pagina)) if c]
