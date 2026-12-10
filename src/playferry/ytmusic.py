"""YouTube Music con ytmusicapi (librería no oficial): iniciar sesión, leer tus listas, buscar y crear listas.

El inicio de sesión usa el flujo de Google para dispositivos: la terminal muestra un código,
lo introduces en google.com/device y la terminal detecta sola cuándo has terminado.
"""
import csv
import json
import os
import time
from pathlib import Path

from .lista import Cancion
from .parecido import estado, parecido

from . import CONFIG
SESION_OAUTH = CONFIG / "ytmusic-oauth.json"
SESION = CONFIG / "ytmusic-navegador.json"  # cabeceras del navegador: el método que YouTube Music acepta hoy
CLIENTE_GOOGLE = CONFIG / "google-cliente.json"

COLUMNAS = ["titulo", "artista", "album", "duracion", "estado", "parecido", "yt_titulo", "yt_artista", "video_id"]


# ---------- inicio de sesión ----------

def cliente_google():
    """(client_id, client_secret) del proyecto de Google Cloud, o None si no está configurado."""
    if os.environ.get("PLAYFERRY_GOOGLE_ID") and os.environ.get("PLAYFERRY_GOOGLE_SECRET"):
        return os.environ["PLAYFERRY_GOOGLE_ID"], os.environ["PLAYFERRY_GOOGLE_SECRET"]
    if CLIENTE_GOOGLE.exists():
        datos = json.loads(CLIENTE_GOOGLE.read_text(encoding="utf-8"))
        return datos["client_id"], datos["client_secret"]
    return None


def guardar_cliente_google(client_id, client_secret):
    CONFIG.mkdir(parents=True, exist_ok=True)
    CLIENTE_GOOGLE.write_text(json.dumps({"client_id": client_id.strip(), "client_secret": client_secret.strip()}), encoding="utf-8")


def hay_sesion():
    return SESION_OAUTH.exists() or SESION.exists()


def iniciar_sesion(mostrar_codigo, esperar=time.sleep, credenciales=None):
    """Flujo de dispositivo de Google. mostrar_codigo(url, codigo) enseña el código al usuario."""
    from ytmusicapi import OAuthCredentials
    from ytmusicapi.auth.oauth import RefreshingToken

    if credenciales is None:
        client_id, client_secret = cliente_google()
        credenciales = OAuthCredentials(client_id=client_id, client_secret=client_secret)
    codigo = credenciales.get_code()
    mostrar_codigo(codigo["verification_url"], codigo["user_code"])

    intervalo, limite = codigo.get("interval", 5), time.monotonic() + codigo.get("expires_in", 1800)
    while time.monotonic() < limite:
        esperar(intervalo)
        respuesta = credenciales.token_from_code(codigo["device_code"])
        if "access_token" in respuesta:
            break
        if respuesta.get("error") == "slow_down":
            intervalo += 5
        elif respuesta.get("error") != "authorization_pending":
            raise RuntimeError(f"Google rechazó el inicio de sesión: {respuesta.get('error_description') or respuesta.get('error')}")
    else:
        raise RuntimeError("el código ha caducado sin iniciar sesión. Vuelve a intentarlo.")

    token = RefreshingToken(credentials=credenciales, access_token=respuesta["access_token"],
                            refresh_token=respuesta["refresh_token"], scope=respuesta["scope"],
                            token_type=respuesta["token_type"],
                            expires_in=respuesta.get("refresh_token_expires_in", respuesta["expires_in"]))
    token.update(respuesta)
    CONFIG.mkdir(parents=True, exist_ok=True)
    token.local_cache = SESION_OAUTH  # guarda el token en el archivo y lo mantiene al día cuando se renueva


def cerrar_sesion():
    for f in (SESION_OAUTH, SESION):
        f.unlink(missing_ok=True)


def cliente():
    """Cliente de YouTube Music con tu sesión iniciada."""
    from ytmusicapi import OAuthCredentials, YTMusic
    if SESION.exists():  # primero el navegador: desde 2025 YouTube Music responde 400 a los clientes OAuth propios
        return YTMusic(str(SESION))
    if SESION_OAUTH.exists():
        client_id, client_secret = cliente_google()
        return YTMusic(str(SESION_OAUTH), oauth_credentials=OAuthCredentials(client_id=client_id, client_secret=client_secret))
    raise RuntimeError("no has iniciado sesión en YouTube Music. Ejecuta `playferry` y sigue el asistente.")


def conectar_navegador(archivo_cabeceras):
    guardar_cabeceras(Path(archivo_cabeceras).read_text(encoding="utf-8"))


def guardar_cabeceras(texto):
    """Convierte las cabeceras copiadas de una petición de music.youtube.com en el archivo de sesión."""
    if "cookie" not in texto.lower() or "x-goog-authuser" not in texto.lower():
        raise ValueError("no son las cabeceras de una petición de YouTube Music: falta la cookie o x-goog-authuser. "
                         "Copia las de una petición «browse» de music.youtube.com.")
    from ytmusicapi import setup
    CONFIG.mkdir(parents=True, exist_ok=True)
    setup(filepath=str(SESION), headers_raw=texto)


# ---------- leer tus listas ----------

def mis_listas(yt):
    """[(id, nombre, número de canciones)] de tu biblioteca."""
    return [(l["playlistId"], l["title"], l.get("count") or "?") for l in yt.get_library_playlists(limit=None)
            if l.get("playlistId") not in ("LM", "SE")]  # "Música que me gusta" y "Episodios" no son listas propias


def a_cancion(pista):
    return Cancion(
        titulo=pista.get("title") or "",
        artista=", ".join(a["name"] for a in pista.get("artists") or []),
        album=(pista.get("album") or {}).get("name", ""),
        segundos=pista.get("duration_seconds") or 0,
    )


def canciones_de(yt, lista_id):
    return [a_cancion(p) for p in yt.get_playlist(lista_id, limit=None).get("tracks", []) if p.get("videoId")]


# ---------- buscar ----------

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


def leer_resultados(ruta):
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    if filas and not {"estado", "video_id"} <= filas[0].keys():
        raise ValueError(f"{ruta} no es un resultado de `playferry ytmusic buscar`")
    return filas


# ---------- crear ----------

def elegir(filas, incluir_dudosas=False):
    """Devuelve (video_ids sin repetir y en orden, filas que se quedan fuera)."""
    validos = {"ok", "dudosa"} if incluir_dudosas else {"ok"}
    ids, fuera = [], []
    for f in filas:
        if f["estado"] in validos and f["video_id"]:
            if f["video_id"] not in ids:  # YouTube Music rechaza la lista entera si hay repetidas
                ids.append(f["video_id"])
        else:
            fuera.append(f)
    return ids, fuera


def crear_lista(nombre, ids, descripcion="Creada con PlayFerry", yt=None):
    yt = yt or cliente()
    # shortcut: se envían todas las canciones de una vez; si una lista de cientos falla, habrá que mandarlas por tandas
    respuesta = yt.create_playlist(nombre, descripcion, privacy_status="PRIVATE", video_ids=ids)
    if not isinstance(respuesta, str):
        raise RuntimeError(f"YouTube Music no creó la lista: {respuesta}")
    return respuesta
