"""Asistente interactivo: lo que se abre al escribir `playferry` sin nada más."""
import re
import time
import webbrowser

from rich.progress import BarColumn, MofNCompleteColumn, Progress, SpinnerColumn, TextColumn

from . import __version__, exportify, navegador, ui, ytmusic
from .lista import escribir_csv

consola = ui.consola


def ejecutar():
    ui.banner(__version__)
    acciones = [
        ("Spotify  →  YouTube Music", True, spotify_a_youtube),
        ("YouTube Music  →  Spotify  (Spotify exige Premium al dueño de la app)", False, youtube_a_spotify),
        ("Ver mis listas de YouTube Music", True, ver_listas_youtube),
        ("Cerrar sesión de YouTube Music", True, cerrar_sesion),
        ("Salir", True, None),
    ]
    try:
        while True:
            ui.paso("¿Qué quieres hacer?")
            n = ui.menu("Elige una opción", [(texto, activa) for texto, activa, _ in acciones])
            accion = acciones[n][2]
            if accion is None:
                break
            try:
                accion()
            except KeyboardInterrupt:
                consola.print()
                ui.aviso("Cancelado. Vuelves al menú.")
            except Exception as e:  # red, permisos, archivos: se explica y se vuelve al menú
                ui.error(str(e))
    except (KeyboardInterrupt, EOFError):
        consola.print()
    consola.print("\n[dim]Hasta pronto.[/]")
    return 0


# ---------- Spotify -> YouTube Music ----------

def spotify_a_youtube():
    ui.paso("Paso 1 de 4 · Tu lista de Spotify")
    ruta = obtener_exportacion()
    if not ruta:
        return
    canciones = exportify.leer_exportify(ruta)
    nombre = ruta.stem
    mostrar_canciones(canciones, nombre)
    if not ui.si_no("¿Es esta la lista que quieres pasar a YouTube Music?"):
        return

    ui.paso("Paso 2 de 4 · Buscar las canciones en YouTube Music")
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), BarColumn(), MofNCompleteColumn(),
                  console=consola, transient=True) as barra:
        tarea = barra.add_task("Buscando", total=len(canciones))
        filas = ytmusic.buscar(canciones, aviso=lambda _: barra.advance(tarea))  # buscar no necesita sesión
    cuenta = {e: sum(f["estado"] == e for f in filas) for e in ("ok", "dudosa", "no")}
    ui.ok(f"Encontradas [bold green]{cuenta['ok']}[/] · por revisar [bold yellow]{cuenta['dudosa']}[/] · "
          f"no están [bold red]{cuenta['no']}[/]")
    if cuenta["dudosa"] or cuenta["no"]:
        ui.tabla_resultados(filas, solo={"dudosa", "no"})
    incluir = bool(cuenta["dudosa"]) and ui.si_no(f"¿Añadir también las {cuenta['dudosa']} canciones por revisar?", defecto=False)
    if ui.si_no("¿Quieres ver todas las coincidencias?", defecto=False):
        ui.tabla_resultados(filas)

    ids, _ = ytmusic.elegir(filas, incluir)
    if not ids:
        ui.error("no hay ninguna canción para añadir.")
        return

    ui.paso("Paso 3 de 4 · Conectar con tu cuenta de YouTube Music")
    yt = sesion_youtube()
    with consola.status("Leyendo tus listas de YouTube Music…"):
        listas = ytmusic.mis_listas(yt)
    if listas:
        ui.tabla_listas([(n, t) for _, n, t in listas], "Tus listas en YouTube Music")

    ui.paso("Paso 4 de 4 · Crear la lista")
    repetidas = sum(f["estado"] in ({"ok", "dudosa"} if incluir else {"ok"}) for f in filas) - len(ids)
    if repetidas:
        ui.info(f"{repetidas} canciones estaban repetidas en tu lista; se añaden una sola vez.")
    nuevo = ui.texto("Nombre de la nueva lista", nombre)
    if any(n == nuevo for _, n, _ in listas):
        ui.aviso(f"Ya tienes una lista llamada «{nuevo}». Se creará otra con el mismo nombre.")
    if not ui.si_no(f"¿Crear la lista privada «{nuevo}» con {len(ids)} canciones?"):
        ui.aviso("No se ha cambiado nada en tu cuenta.")
        return
    with consola.status("Creando la lista…"):
        lista_id = ytmusic.crear_lista(nuevo, ids, yt=yt)
    enlace = f"https://music.youtube.com/playlist?list={lista_id}"
    ui.ok(f"Lista creada: [link={enlace}]{enlace}[/link]")
    if ui.si_no("¿La abro en el navegador?"):
        webbrowser.open(enlace)


def obtener_exportacion():
    """Elige un CSV de Exportify reciente o guía para descargar uno nuevo. Devuelve su ruta o None."""
    carpeta = exportify.carpeta_descargas()
    recientes = exportify.exportaciones(carpeta, desde=time.time() - 7 * 86400)[:8]
    if recientes:
        ui.info(f"He encontrado listas de Spotify descargadas en {carpeta}:")
        opciones = [(f"{p.stem}  [dim]{time.strftime('%d/%m %H:%M', time.localtime(p.stat().st_mtime))}[/]", True) for p in recientes]
        n = ui.menu("¿Cuál quieres usar?", opciones + [("Descargar otra lista de Spotify", True)])
        if n < len(recientes):
            return recientes[n]

    ui.recuadro(f"Spotify solo deja leer listas a apps con Premium, así que usamos [bold]Exportify[/],\n"
                f"una web gratuita que descarga tus listas.\n\n"
                f"  1. Inicia sesión con tu cuenta de Spotify.\n"
                f"  2. Pulsa [bold]Export[/] junto a la lista que quieras pasar.\n\n"
                f"Yo detectaré el archivo en cuanto llegue a [cyan]{carpeta}[/].", titulo="Exportify")
    if ui.si_no("¿Abro Exportify en el navegador?"):
        webbrowser.open(exportify.WEB)
    else:
        ui.info(f"Ábrelo tú en {exportify.WEB}")
    inicio = time.time() - 2
    with consola.status("Esperando a que descargues la lista… [dim](Ctrl+C para cancelar)[/]"):
        ruta = exportify.esperar_exportacion(carpeta, inicio)
    if ruta is None:
        ui.error(f"no ha llegado ningún archivo de Exportify a {carpeta} en 10 minutos.")
        return None
    ui.ok(f"Recibida: [bold]{ruta.name}[/]")
    return ruta


# ---------- YouTube Music -> Spotify ----------

def youtube_a_spotify():
    ui.recuadro("Desde febrero de 2026, Spotify solo permite usar su API a apps cuyo dueño tiene Premium.\n"
                "Sin ella no se pueden crear listas en Spotify desde PlayFerry.\n\n"
                "Lo que sí puedo hacer es guardar tu lista de YouTube Music en un CSV,\n"
                "para que no la pierdas y puedas importarla cuando sea posible.", titulo="No disponible", estilo="yellow")
    if ui.si_no("¿Quieres ver tus listas de YouTube Music y guardar una?"):
        ver_listas_youtube()


# ---------- ver listas ----------

def ver_listas_youtube():
    yt = sesion_youtube()
    with consola.status("Leyendo tus listas…"):
        listas = ytmusic.mis_listas(yt)
    if not listas:
        ui.aviso("No tienes listas en tu biblioteca de YouTube Music.")
        return
    ui.tabla_listas([(n, t) for _, n, t in listas], "Tus listas en YouTube Music")
    lista_id, nombre, _ = listas[ui.elegir_numero("¿Qué lista quieres ver?", len(listas)) - 1]
    with consola.status(f"Leyendo «{nombre}»…"):
        canciones = ytmusic.canciones_de(yt, lista_id)
    mostrar_canciones(canciones, nombre)
    if canciones and ui.si_no("¿Guardarla en un archivo CSV?", defecto=False):
        ruta = exportify.carpeta_descargas() / (re.sub(r'[<>:"/\\|?*]', "_", nombre) + ".csv")
        escribir_csv(canciones, ruta)
        ui.ok(f"Guardada en {ruta}")


def mostrar_canciones(canciones, nombre):
    ui.tabla_canciones(canciones, titulo=f"[bold]{nombre}[/]", maximo=25)
    if len(canciones) > 25 and ui.si_no("¿Ver todas las canciones?", defecto=False):
        ui.tabla_canciones(canciones, titulo=f"[bold]{nombre}[/]")


# ---------- sesión de YouTube Music ----------

def sesion_youtube():
    """Devuelve un cliente con sesión iniciada; si no la hay, guía el inicio de sesión."""
    if ytmusic.hay_sesion():
        try:
            yt = ytmusic.cliente()
            with consola.status("Comprobando tu sesión…"):
                yt.get_library_playlists(limit=1)
            ui.ok("Sesión de YouTube Music activa.")
            return yt
        except Exception:
            ui.aviso("Tu sesión de YouTube Music ha caducado. Hay que volver a iniciarla.")
            ytmusic.cerrar_sesion()

    if navegador.buscar_navegador():
        ui.recuadro("Voy a abrir tu navegador en YouTube Music, en una ventana aparte.\n"
                    "Inicia sesión con tu cuenta como siempre: la ventana se cerrará sola al terminar.",
                    titulo="Iniciar sesión en YouTube Music")
        with consola.status("Esperando a que inicies sesión en el navegador… [dim](Ctrl+C para cancelar)[/]"):
            ytmusic.guardar_cabeceras(navegador.iniciar_sesion())
        ui.ok("Sesión iniciada. No tendrás que repetirlo la próxima vez.")
        return ytmusic.cliente()

    if ytmusic.cliente_google() is None:  # sin Chrome ni Edge: código de Google (YouTube Music puede rechazarlo)
        configurar_google()

    def mostrar_codigo(url, codigo):
        ui.recuadro(f"Abre [bold cyan]{url}[/] e introduce este código:\n\n"
                    f"        [bold reverse] {codigo} [/]\n\n"
                    f"Después inicia sesión con tu cuenta de YouTube Music y acepta los permisos.",
                    titulo="Iniciar sesión en YouTube Music")
        webbrowser.open(url)

    with consola.status("Esperando a que inicies sesión en el navegador… [dim](Ctrl+C para cancelar)[/]"):
        ytmusic.iniciar_sesion(mostrar_codigo)
    ui.ok("Sesión iniciada. No tendrás que repetirlo la próxima vez.")
    return ytmusic.cliente()


def configurar_google():
    ui.recuadro("Para iniciar sesión en YouTube Music, PlayFerry necesita el [bold]Client ID[/] y el\n"
                "[bold]Client secret[/] de un proyecto de Google Cloud. Solo se pide una vez.\n\n"
                "Si alguien te ha pasado PlayFerry, pídeselos. Si eres quien lo mantiene,\n"
                "el README explica cómo crearlos (sección «Google Cloud»).", titulo="Configuración inicial", estilo="yellow")
    client_id = ui.texto("Client ID")
    from rich.prompt import Prompt
    client_secret = Prompt.ask("[bold]?[/] Client secret [dim](no se mostrará al escribir)[/]", password=True, console=consola)
    ytmusic.guardar_cliente_google(client_id, client_secret)
    ui.ok(f"Guardado en {ytmusic.CLIENTE_GOOGLE}")


def cerrar_sesion():
    if not ytmusic.hay_sesion():
        ui.info("No había ninguna sesión iniciada.")
    elif ui.si_no("¿Cerrar la sesión de YouTube Music en este equipo?", defecto=False):
        ytmusic.cerrar_sesion()
        ui.ok("Sesión cerrada.")
