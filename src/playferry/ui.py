"""Piezas de la interfaz de terminal: colores, tablas y preguntas. Estilo inspirado en Homebrew (==>)."""
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, IntPrompt, Prompt
from rich.table import Table
from rich.text import Text

consola = Console(highlight=False)

LOGO = r"""
       _              __
 _ __ | | __ _ _   _ / _| ___ _ __ _ __ _   _
| '_ \| |/ _` | | | | |_ / _ \ '__| '__| | | |
| |_) | | (_| | |_| |  _|  __/ |  | |  | |_| |
| .__/|_|\__,_|\__, |_|  \___|_|  |_|   \__, |
|_|            |___/                    |___/"""


def banner(version):
    colores = ["#1DB954", "#2fbf71", "#5fc7a0", "#c46a8a", "#e8444f", "#FF0033"]  # verde Spotify -> rojo YouTube
    logo = Text()
    for i, linea in enumerate(LOGO.strip("\n").splitlines()):
        logo.append(linea + "\n", style=f"bold {colores[min(i, len(colores) - 1)]}")
    logo.append(f"Pasa tus listas entre Spotify y YouTube Music · v{version}", style="dim")
    consola.print(Panel(logo, border_style="dim", expand=False, padding=(0, 2)))


def paso(texto):
    consola.print(f"\n[bold blue]==>[/] [bold]{texto}[/]")


def ok(texto):
    consola.print(f"[green]✔[/] {texto}")


def aviso(texto):
    consola.print(f"[yellow]![/] {texto}")


def error(texto):
    consola.print(f"[bold red]✖ Error:[/] {texto}")


def info(texto):
    consola.print(f"  [dim]{texto}[/]")


class SiNo(Confirm):
    """Pregunta de sí o no que acepta s/n y también y/n."""
    choices = ["s", "n"]
    validate_error_message = "[red]Responde s (sí) o n (no)[/]"

    def process_response(self, value):
        value = value.strip().lower()
        if value in ("s", "si", "sí", "y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        from rich.prompt import InvalidResponse
        raise InvalidResponse(self.validate_error_message)


def si_no(pregunta, defecto=True):
    return SiNo.ask(f"[bold]?[/] {pregunta}", default=defecto, console=consola)


def texto(pregunta, defecto=None):
    return Prompt.ask(f"[bold]?[/] {pregunta}", default=defecto, console=consola)


def menu(pregunta, opciones):
    """opciones: lista de (texto, activa). Devuelve el índice elegido (0 = la primera)."""
    for n, (txt, activa) in enumerate(opciones, start=1):
        consola.print(f"  [bold cyan]{n}[/]  {txt}" if activa else f"  [dim]{n}  {txt}[/]")
    return elegir_numero(pregunta, len(opciones)) - 1


class Numero(IntPrompt):
    validate_error_message = "[red]Escribe un número[/]"


def elegir_numero(pregunta, maximo):
    while True:
        n = Numero.ask(f"[bold]?[/] {pregunta} [dim](1-{maximo})[/]", console=consola)
        if 1 <= n <= maximo:
            return n
        consola.print(f"[red]Escribe un número entre 1 y {maximo}[/]")


def duracion(segundos):
    return f"{segundos // 60}:{segundos % 60:02d}"


def tabla_canciones(canciones, titulo=None, maximo=None):
    t = Table(title=titulo, title_justify="left", header_style="bold", border_style="dim")
    t.add_column("#", justify="right", style="dim")
    t.add_column("Canción", overflow="fold")
    t.add_column("Artista", style="cyan", overflow="fold")
    t.add_column("Álbum", style="dim", overflow="fold")
    t.add_column("Dura", justify="right")
    mostradas = canciones if maximo is None else canciones[:maximo]
    for n, c in enumerate(mostradas, start=1):
        t.add_row(str(n), c.titulo, c.artista, c.album, duracion(c.segundos))
    consola.print(t)
    if len(mostradas) < len(canciones):
        info(f"… y {len(canciones) - len(mostradas)} canciones más")
    total = sum(c.segundos for c in canciones)
    info(f"{len(canciones)} canciones · {total // 3600} h {total % 3600 // 60} min")


ESTILO_ESTADO = {"ok": "[green]✔ encontrada[/]", "dudosa": "[yellow]? revisar[/]", "no": "[red]✖ no está[/]"}


def tabla_resultados(filas, solo=None):
    t = Table(header_style="bold", border_style="dim")
    t.add_column("Estado")
    t.add_column("Tu canción", overflow="fold")
    t.add_column("En YouTube Music", style="cyan", overflow="fold")
    t.add_column("Parecido", justify="right")
    for f in filas:
        if solo is None or f["estado"] in solo:
            yt = f"{f['yt_titulo']} — {f['yt_artista']}" if f["video_id"] and f["estado"] != "no" else "—"
            t.add_row(ESTILO_ESTADO[f["estado"]], f"{f['titulo']} — {f['artista']}", yt, f"{float(f['parecido']):.0%}")
    consola.print(t)


def tabla_listas(listas, titulo):
    """listas: lista de (nombre, número de canciones)."""
    t = Table(title=titulo, title_justify="left", header_style="bold", border_style="dim")
    t.add_column("#", justify="right", style="bold cyan")
    t.add_column("Lista", overflow="fold")
    t.add_column("Canciones", justify="right", style="dim")
    for n, (nombre, total) in enumerate(listas, start=1):
        t.add_row(str(n), nombre, str(total))
    consola.print(t)


def recuadro(texto, titulo=None, estilo="blue"):
    consola.print(Panel(texto, title=titulo, border_style=estilo, expand=False, padding=(1, 3)))
