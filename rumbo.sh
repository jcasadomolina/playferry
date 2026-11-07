# rumbo: marcadores de carpetas para bash
RUMBO_FILE="${RUMBO_FILE:-$HOME/.rumbo}"
RUMBO_COLOR="${RUMBO_COLOR:-1}"

rumbo() {
  local cmd="${1:-ayuda}" name="$2" path c="" r=""
  [[ $RUMBO_COLOR == 1 && -t 1 ]] && c=$'\e[36m' r=$'\e[0m'
  touch "$RUMBO_FILE" || return 1
  case "$cmd" in
    marca|m)
      [[ -z $name ]] && name="${PWD##*/}"
      [[ $name =~ ^[A-Za-z0-9_-]+$ ]] || { echo "rumbo: nombre no válido: '$name' (usa letras, números, _ y -)" >&2; return 1; }
      grep -v "^$name=" "$RUMBO_FILE" > "$RUMBO_FILE.tmp"; mv "$RUMBO_FILE.tmp" "$RUMBO_FILE"
      printf '%s=%s\n' "$name" "$PWD" >> "$RUMBO_FILE"
      echo "marcada ${c}$name${r} → $PWD" ;;
    ir|i)
      path=$(grep -m1 "^$name=" "$RUMBO_FILE" | cut -d= -f2-)
      [[ -n $path ]] || { echo "rumbo: no hay ninguna marca llamada '$name'. Mira: rumbo lista" >&2; return 1; }
      cd "$path" || return 1 ;;
    lista|l)
      [[ -s $RUMBO_FILE ]] || { echo "Sin marcas todavía. Crea una con: rumbo marca <nombre>"; return 0; }
      while IFS='=' read -r n p; do printf '%s%-14s%s %s\n' "$c" "$n" "$r" "$p"; done < "$RUMBO_FILE" ;;
    borra|b)
      grep -q "^$name=" "$RUMBO_FILE" || { echo "rumbo: no hay ninguna marca llamada '$name'" >&2; return 1; }
      grep -v "^$name=" "$RUMBO_FILE" > "$RUMBO_FILE.tmp"; mv "$RUMBO_FILE.tmp" "$RUMBO_FILE"
      echo "borrada $name" ;;
    ayuda|h|-h|--help)
      echo "uso: rumbo <orden> [nombre]
  marca [nombre]  guarda la carpeta actual (por defecto, con su nombre)
  ir <nombre>     salta a la carpeta guardada
  lista           muestra todas las marcas
  borra <nombre>  elimina una marca
  ayuda           muestra esta ayuda" ;;
    *) echo "rumbo: orden desconocida '$cmd'. Prueba: rumbo ayuda" >&2; return 1 ;;
  esac
}

_rumbo_complete() {
  local cur="${COMP_WORDS[COMP_CWORD]}"
  if (( COMP_CWORD == 1 )); then
    COMPREPLY=($(compgen -W "marca ir lista borra ayuda" -- "$cur"))
  elif [[ ${COMP_WORDS[1]} =~ ^(ir|i|borra|b)$ ]]; then
    COMPREPLY=($(compgen -W "$(cut -d= -f1 "$RUMBO_FILE" 2>/dev/null)" -- "$cur"))
  fi
}
complete -F _rumbo_complete rumbo
