from pathlib import Path

__version__ = "0.4.0"

# Sesiones y credenciales: fuera del repositorio, nunca se suben a git
CONFIG = Path.home() / ".config" / "playferry"

_ANTIGUA = Path.home() / ".config" / "mudanza"  # nombre anterior de la herramienta
if _ANTIGUA.is_dir() and not CONFIG.exists():
    _ANTIGUA.rename(CONFIG)  # conserva las sesiones ya iniciadas
