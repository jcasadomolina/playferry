"""Decidir si una canción de una plataforma es la misma que otra de otra plataforma.

Cada plataforma escribe los títulos a su manera ("Song - remix", "Song (remix) (feat. X)"),
así que comparamos palabras sueltas y no el texto exacto.
"""
import re
import unicodedata

RELLENO = {"feat", "ft", "featuring", "with", "con", "the", "a", "el", "la", "los", "las"}
SEGURA = 0.75   # a partir de aquí la damos por buena
DUDOSA = 0.5    # entre DUDOSA y SEGURA conviene que la revises tú


def palabras(texto):
    """'Lil Nobita (PMP Remix) - remix' -> {'lil', 'nobita', 'pmp', 'remix'}"""
    # "(feat. Nake)" nombra a un artista, no forma parte del título
    texto = re.sub(r"[(\[]\s*(feat|ft|featuring|with|con)\b[^)\]]*[)\]]", " ", texto, flags=re.IGNORECASE)
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return set(re.findall(r"[a-z0-9]+", sin_tildes.lower())) - RELLENO


def parecido(titulo, artistas, segundos, otro_titulo, otros_artistas, otros_segundos):
    """Puntuación de 0 a 1. `artistas` y `otros_artistas` son listas de nombres."""
    a, b = palabras(titulo), palabras(otro_titulo)
    p_titulo = len(a & b) / len(a | b) if a | b else 0

    # Basta con que coincida un artista: unas plataformas ponen al invitado como artista y otras en el título
    nuestros = {" ".join(sorted(palabras(n))) for n in artistas}
    suyos = {" ".join(sorted(palabras(n))) for n in otros_artistas}
    p_artista = 1.0 if nuestros & suyos else 0.0

    # Hasta 3 s de diferencia es la misma grabación; a partir de 30 s, seguro que no
    diferencia = abs(segundos - (otros_segundos or 0))
    p_duracion = max(0.0, min(1.0, (30 - diferencia) / 27))

    return round(0.5 * p_titulo + 0.3 * p_artista + 0.2 * p_duracion, 2)


def estado(puntos):
    return "ok" if puntos >= SEGURA else "dudosa" if puntos >= DUDOSA else "no"
