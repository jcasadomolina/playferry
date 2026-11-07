"""Punto de entrada del comando `mudanza`."""
import argparse
import sys

from . import __version__
from .lista import leer_csv, resumen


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

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
