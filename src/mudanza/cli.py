"""Punto de entrada del comando `mudanza`."""
import argparse
import sys

from . import __version__
from .lista import escribir_csv, leer_csv, resumen


def analizar(args):
    try:
        datos = resumen(leer_csv(args.archivo))
    except (OSError, ValueError) as e:
        print(f"mudanza: {e}", file=sys.stderr)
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
        print("mudanza: la lista no tiene canciones que se puedan leer. "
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


def main(argv=None):
    # En Windows, sin esto los acentos salen rotos en Git Bash y al redirigir a un archivo
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="mudanza", description="Pasa tus listas de canciones entre plataformas.")
    parser.add_argument("--version", action="version", version=f"mudanza {__version__}")
    ordenes = parser.add_subparsers(dest="orden", required=True)

    p = ordenes.add_parser("analizar", help="muestra un resumen de una lista en CSV")
    p.add_argument("archivo", help="ruta al CSV (columnas: titulo,artista,album,duracion)")
    p.set_defaults(func=analizar)

    p = ordenes.add_parser("importar", help="convierte un CSV de otra herramienta al formato de mudanza")
    p.add_argument("formato", choices=["exportify"], help="herramienta que creó el archivo")
    p.add_argument("archivo", help="CSV descargado")
    p.add_argument("-o", "--salida", default="lista.csv", help="archivo CSV de salida (por defecto: lista.csv)")
    p.set_defaults(func=importar)

    sp = ordenes.add_parser("spotify", help="leer tus listas de Spotify").add_subparsers(dest="accion", required=True)
    sp.add_parser("listas", help="muestra tus listas con su ID").set_defaults(func=spotify_listas)
    p = sp.add_parser("exportar", help="guarda una lista de Spotify en CSV")
    p.add_argument("lista", help="ID o enlace de la lista (lo da `mudanza spotify listas`)")
    p.add_argument("-o", "--salida", default="lista.csv", help="archivo CSV de salida (por defecto: lista.csv)")
    p.set_defaults(func=spotify_exportar)

    yt = ordenes.add_parser("ytmusic", help="pasar listas a YouTube Music").add_subparsers(dest="accion", required=True)
    p = yt.add_parser("buscar", help="busca cada canción del CSV en YouTube Music (no toca tu cuenta)")
    p.add_argument("archivo", help="CSV de mudanza")
    p.add_argument("-o", "--salida", default="encontradas.csv", help="CSV de resultados (por defecto: encontradas.csv)")
    p.set_defaults(func=ytmusic_buscar)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as e:  # errores de red, de Spotify o de permisos: mensaje claro en vez de una traza
        print(f"mudanza: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
