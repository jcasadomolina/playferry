#!/usr/bin/env bash
# Instalador de PlayFerry (Linux, macOS y Git Bash en Windows).
# Crea un entorno de Python propio y deja el comando `playferry` disponible en tu terminal.
set -euo pipefail

REPO="https://github.com/jcasadomolina/playferry"
DESTINO="${PLAYFERRY_HOME:-$HOME/.local/share/playferry}"
ENLACES="$HOME/.local/bin"

if [[ -t 1 ]]; then azul=$'\e[1;34m' verde=$'\e[32m' rojo=$'\e[1;31m' negrita=$'\e[1m' fin=$'\e[0m'
else azul="" verde="" rojo="" negrita="" fin=""; fi
paso()     { printf '%s==>%s %s%s%s\n' "$azul" "$fin" "$negrita" "$*" "$fin"; }
ok()       { printf '%s✔%s %s\n' "$verde" "$fin" "$*"; }
falla()    { printf '%sError:%s %s\n' "$rojo" "$fin" "$*" >&2; exit 1; }
pregunta() { local r; read -r -p "? $1 [s/n] " r </dev/tty; [[ $r =~ ^[sSyY] ]]; }

# 1. El código: la carpeta de este script si es el repo clonado; si no (p. ej. con curl), se clona
aqui="$(cd "$(dirname "${BASH_SOURCE[0]:-.}")" 2>/dev/null && pwd || true)"
if [[ -f "$aqui/pyproject.toml" ]] && grep -q '^name = "playferry"' "$aqui/pyproject.toml"; then
  codigo="$aqui"
else
  command -v git >/dev/null || falla "necesitas git: https://git-scm.com/downloads"
  codigo="$DESTINO/codigo"
  paso "Descargando PlayFerry"
  if [[ -d "$codigo/.git" ]]; then git -C "$codigo" pull -q; else git clone -q --depth 1 "$REPO" "$codigo"; fi
fi

# 2. Python 3.10 o superior
paso "Buscando Python 3.10 o superior"
py=""
for candidato in python3 python py; do
  if command -v "$candidato" >/dev/null && "$candidato" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    py="$candidato"; break
  fi
done
[[ -n "$py" ]] || falla "no encuentro Python 3.10+. Instálalo desde https://www.python.org/downloads/"
ok "$("$py" --version)"

# 3. Entorno propio, para no mezclar las librerías de PlayFerry con las de tu sistema
paso "Instalando en $DESTINO"
"$py" -m venv "$DESTINO/venv"
bin="$DESTINO/venv/bin"
[[ -d "$bin" ]] || bin="$DESTINO/venv/Scripts"   # así se llama en Windows
"$bin/python" -m pip install -q --disable-pip-version-check "$codigo"
ok "$("$bin/playferry" --version) instalado"

# 4. El comando `playferry` en una carpeta del PATH
mkdir -p "$ENLACES"
printf '#!/usr/bin/env bash\nexec "%s/playferry" "$@"\n' "$bin" > "$ENLACES/playferry"
chmod +x "$ENLACES/playferry"
printf '#!/usr/bin/env bash
exec "%s/playferry-gui" "$@"
' "$bin" > "$ENLACES/playferry-gui"
chmod +x "$ENLACES/playferry-gui"

# 5. La ventana: necesita Tkinter (en Debian/Ubuntu viene aparte, en el paquete python3-tk)
if "$bin/python" -c 'import tkinter' 2>/dev/null; then
  if [[ "$(uname -s)" == Linux ]]; then  # acceso directo en el menú de aplicaciones
    apps="$HOME/.local/share/applications"; mkdir -p "$apps"
    printf '[Desktop Entry]
Type=Application
Name=PlayFerry
Comment=Pasa tus listas de Spotify a YouTube Music
Exec=%s/playferry-gui
Icon=%s
Categories=AudioVideo;Audio;
Terminal=false
'       "$bin" "$("$bin/python" -c 'import playferry, pathlib; print(pathlib.Path(playferry.__file__).with_name("logo.png"))')" > "$apps/playferry.desktop"
    ok "PlayFerry añadido al menú de aplicaciones"
  fi
else
  printf 'Para la ventana gráfica instala Tkinter (p. ej. %ssudo apt install python3-tk%s). La terminal funciona igual.
' "$negrita" "$fin"
fi
case ":$PATH:" in
  *":$ENLACES:"*) ;;
  *)
    rc="$HOME/.bashrc"; [[ "${SHELL:-}" == */zsh ]] && rc="$HOME/.zshrc"
    if pregunta "¿Añado $ENLACES a tu PATH (en $rc) para usar playferry desde cualquier terminal?"; then
      printf '\nexport PATH="%s:$PATH"\n' "$ENLACES" >> "$rc"
      ok "Añadido. Abre una terminal nueva para que surta efecto."
    else
      printf 'Puedes ejecutarlo con: %s/playferry\n' "$ENLACES"
    fi ;;
esac

paso "Listo"
printf 'Escribe %splayferry%s para empezar.\n' "$negrita" "$fin"
