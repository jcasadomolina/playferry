"""Punto de entrada del comando `playferry`."""
import argparse
import sys

from . import __version__
from .lista import escribir_csv, leer_csv, resumen


def analizar(args):
    try:
        datos = resumen(leer_csv(args.archivo))
    except (OSError, ValueError) as e:
        print(f"playferry: {e}", file=sys.stderr)
        return 1
    h, resto = divmod(datos["segundos"], 3600)
    print(f"Canciones: {datos['canciones']}")
    print(f"Duración:  {h} h {resto // 60} min")
    print("Artistas más repetidos:")
    for artista, veces in datos["artistas"]:
        print(f"  {veces:>3}  {artista}")
    if datos["duplicadas"]:
        print("Duplicadas:")
        for d in datos["duplicadas"]:
            print(f"  {d}")
    return 0


def spotify_listas(args):
    from . import spotify
    sp = spotify.conectar()
    for id_, nombre, total in spotify.mis_listas(sp):
        print(f"{id_}  {total:>5}  {nombre}")
    return 0


def spotify_exportar(args):
    from . import spotify
    canciones = spotify.canciones_de(spotify.conectar(), args.lista)
    if not canciones:
        print("playferry: la lista no tiene canciones que se puedan leer. "
              "Spotify solo da el contenido de listas tuyas o colaborativas.", file=sys.stderr)
        return 1
    escribir_csv(canciones, args.salida)
    print(f"Guardadas {len(canciones)} canciones en {args.salida}")
    return 0


def importar(args):
    from .exportify import leer_exportify
    canciones = leer_exportify(args.archivo)
    escribir_csv(canciones, args.salida)
    print(f"Guardadas {len(canciones)} canciones en {args.salida}")
    return 0


def ytmusic_buscar(args):
    from collections import Counter
    from .ytmusic import buscar, escribir_resultados
    filas = buscar(leer_csv(args.archivo))
    escribir_resultados(filas, args.salida)
    cuenta = Counter(f["estado"] for f in filas)
    print(f"\nEncontradas: {cuenta['ok']}   Revisar: {cuenta['dudosa']}   No encontradas: {cuenta['no']}")
    print(f"Resultados en {args.salida}. Revisa las filas 'dudosa' antes de crear la lista.")
    return 0


def ytmusic_conectar(args):
    from .ytmusic import SESION, conectar_navegador
    conectar_navegador(args.cabeceras)
    print(f"Cuenta conectada. Sesión guardada en {SESION}")
    print(f"Ya puedes borrar {args.cabeceras}: contiene tu cookie de Google.")
    return 0


def ytmusic_crear(args):
    from .ytmusic import crear_lista, elegir, leer_resultados
    ids, fuera = elegir(leer_resultados(args.archivo), args.incluir_dudosas)
    if not ids:
        print("playferry: no hay ninguna canción para añadir.", file=sys.stderr)
        return 1
    print(f"Se creará la lista privada «{args.nombre}» con {len(ids)} canciones.")
    if fuera:
        print(f"Se quedan fuera {len(fuera)}:")
        for f in fuera:
            print(f"  {f['estado']:<6} {f['titulo']} — {f['artista']}")
    if not args.si and input("¿Crear la lista? [s/N] ").strip().lower() not in ("s", "si", "sí"):
        print("Cancelado. No se ha cambiado nada en tu cuenta.")
        return 1
    lista = crear_lista(args.nombre, ids)
    print(f"Lista creada: https://music.youtube.com/playlist?list={lista}")
    return 0


def main(argv=None):
    # En Windows, sin esto los acentos salen rotos en Git Bash y al redirigir a un archivo
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="playferry", description="Pasa tus listas de canciones entre plataformas. "
                                     "Sin argumentos abre el asistente interactivo.")
    parser.add_argument("--version", action="version", version=f"playferry {__version__}")
    ordenes = parser.add_subparsers(dest="orden", title="órdenes para scripts")

    p = ordenes.add_parser("analizar", help="muestra un resumen de una lista en CSV")
    p.add_argument("archivo", help="ruta al CSV (columnas: titulo,artista,album,duracion)")
    p.set_defaults(func=analizar)

    p = ordenes.add_parser("importar", help="convierte un CSV de otra herramienta al formato de playferry")
    p.add_argument("formato", choices=["exportify"], help="herramienta que creó el archivo")
    p.add_argument("archivo", help="CSV descargado")
    p.add_argument("-o", "--salida", default="lista.csv", help="archivo CSV de salida (por defecto: lista.csv)")
    p.set_defaults(func=importar)

    sp = ordenes.add_parser("spotify", help="leer tus listas de Spotify").add_subparsers(dest="accion", required=True)
    sp.add_parser("listas", help="muestra tus listas con su ID").set_defaults(func=spotify_listas)
    p = sp.add_parser("exportar", help="guarda una lista de Spotify en CSV")
    p.add_argument("lista", help="ID o enlace de la lista (lo da `playferry spotify listas`)")
    p.add_argument("-o", "--salida", default="lista.csv", help="archivo CSV de salida (por defecto: lista.csv)")
    p.set_defaults(func=spotify_exportar)

    yt = ordenes.add_parser("ytmusic", help="pasar listas a YouTube Music").add_subparsers(dest="accion", required=True)
    p = yt.add_parser("buscar", help="busca cada canción del CSV en YouTube Music (no toca tu cuenta)")
    p.add_argument("archivo", help="CSV de playferry")
    p.add_argument("-o", "--salida", default="encontradas.csv", help="CSV de resultados (por defecto: encontradas.csv)")
    p.set_defaults(func=ytmusic_buscar)
    p = yt.add_parser("conectar", help="método alternativo: conecta tu cuenta con cabeceras copiadas del navegador")
    p.add_argument("cabeceras", help="archivo de texto con las cabeceras (mira el README)")
    p.set_defaults(func=ytmusic_conectar)
    p = yt.add_parser("crear", help="crea una lista privada con las canciones encontradas")
    p.add_argument("archivo", help="CSV de `playferry ytmusic buscar`")
    p.add_argument("-n", "--nombre", required=True, help="nombre de la lista nueva")
    p.add_argument("--incluir-dudosas", action="store_true", help="añade también las canciones 'dudosa'")
    p.add_argument("--si", action="store_true", help="no pide confirmación")
    p.set_defaults(func=ytmusic_crear)

    args = parser.parse_args(argv)
    if args.orden is None:
        if not sys.stdin.isatty():
            parser.print_help()
            return 1
        from .asistente import ejecutar
        return ejecutar()
    try:
        return args.func(args)
    except Exception as e:  # errores de red, de Spotify o de permisos: mensaje claro en vez de una traza
        print(f"playferry: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
