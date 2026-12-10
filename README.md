<div align="center">

<img src="docs/logo.svg" alt="PlayFerry" width="120">

# PlayFerry

**Pasa tus listas de canciones de Spotify a YouTube Music, desde una ventana o desde la terminal.**

[![Versión](https://img.shields.io/badge/versión-0.5.0-ff6a3d?style=flat-square)](pyproject.toml)
[![Licencia](https://img.shields.io/badge/licencia-MIT-24205a?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![rich](https://img.shields.io/badge/rich-terminal-ffb238?style=flat-square)](https://github.com/Textualize/rich)
[![ytmusicapi](https://img.shields.io/badge/ytmusicapi-1.12+-FF0033?style=flat-square&logo=youtubemusic&logoColor=white)](https://github.com/sigma67/ytmusicapi)

[Qué hace](#qué-hace) • [Instalar](#instalar) • [Usar](#usar) • [Cómo funciona](#cómo-funciona-por-dentro) • [Estructura](#estructura)

</div>

```
==> Paso 2 de 4 · Buscar las canciones en YouTube Music
✔ Encontradas 45 · por revisar 0 · no están 0
? ¿Crear la lista privada «Mi lista» con 42 canciones? [s/n] (s):
✔ Lista creada: https://music.youtube.com/playlist?list=...
```

> [!TIP]
> No hace falta Spotify Premium. Lo único que harás fuera de la terminal es iniciar sesión en el navegador.

## Qué hace

- **Un asistente que te guía**: preguntas de sí o no (`s/n`, también vale `y/n`) y tablas con tus listas y canciones en cada paso.
- **Spotify → YouTube Music**: PlayFerry maneja [Exportify](https://exportify.app) por ti en una ventana aparte: inicias sesión en Spotify una vez, eliges la lista en PlayFerry y él la exporta, busca cada canción y crea la lista privada en tu cuenta. No tienes que descargar ni buscar ningún archivo.
- **Decide si es la misma canción** comparando título, artista y duración. Las dudosas te las enseña para que decidas tú.
- **Inicio de sesión de un clic**: PlayFerry abre tu Chrome, Edge o Brave en una ventana aparte, inicias sesión en YouTube Music como siempre y la ventana se cierra sola. PlayFerry nunca ve tu contraseña.
- **Ver y guardar tus listas** de YouTube Music en CSV.
- **YouTube Music → Spotify** aparece en el menú, pero no está disponible: Spotify exige Premium al dueño de la app para crear listas.

## Instalar

Necesitas [git](https://git-scm.com/downloads) y [Python 3.10 o superior](https://www.python.org/downloads/).

| Sistema | Órdenes |
|---|---|
| Linux, macOS o Git Bash | `git clone https://github.com/jcasadomolina/playferry && cd playferry && bash install.sh` |
| Windows (PowerShell) | `git clone https://github.com/jcasadomolina/playferry; cd playferry; powershell -ExecutionPolicy Bypass -File install.ps1` |

El instalador crea un entorno de Python solo para PlayFerry, añade el acceso directo a la ventana y te pregunta si añade el comando al PATH.
Para actualizar, haz `git pull` en la carpeta y vuelve a ejecutar el instalador.

## Usar

### Con ventana

Abre **PlayFerry** desde el menú Inicio (Windows) o el menú de aplicaciones (Linux), o escribe `playferry-gui`.

| Zona | Qué muestra |
|---|---|
| Arriba a la derecha | Tus cuentas: Spotify (vía Exportify) y YouTube Music, conectada o no, con su botón. |
| Pestaña «Spotify → YouTube Music» | Los 3 pasos, tu lista y el estado de cada canción: ✔ encontrada, ? revisar, ✖ no está. |
| Pestaña «Mis listas de YouTube Music» | Tus listas y sus canciones; puedes guardarlas en CSV. |
| Barra inferior | Qué está haciendo PlayFerry en cada momento, con barra de progreso. |

> [!NOTE]
> En Linux la ventana necesita Tkinter: `sudo apt install python3-tk` (Debian/Ubuntu) o `sudo dnf install python3-tkinter` (Fedora).
> El instalador lo comprueba y te avisa.

### Con la terminal

```bash
playferry
```

| Opción del menú | Qué hace |
|---|---|
| Spotify → YouTube Music | Exportas la lista con Exportify, PlayFerry busca las canciones, inicias sesión con un código y crea la lista. |
| YouTube Music → Spotify | No disponible. Ofrece guardar tu lista de YouTube Music en CSV. |
| Ver mis listas de YouTube Music | Muestra tus listas y sus canciones, y permite guardarlas en CSV. |
| Cerrar sesión | Borra la sesión de YouTube Music de tu equipo. |

Todo lo que hace el asistente también se puede hacer con órdenes sueltas, útiles para scripts:

```bash
playferry importar exportify "Mi lista.csv" -o mi-lista.csv
playferry analizar mi-lista.csv
playferry ytmusic buscar mi-lista.csv -o encontradas.csv
playferry ytmusic crear encontradas.csv --nombre "Mi lista"
```

`playferry --help` muestra todas las opciones.

## Seguridad

- Las sesiones y credenciales se guardan en `~/.config/playferry/`, nunca dentro del repositorio.
- PlayFerry solo pide permiso para gestionar tu cuenta de YouTube; las listas que crea son privadas.
- Para iniciar sesión, PlayFerry usa un perfil de navegador propio (`~/.config/playferry/navegador`) y abre su puerto de depuración solo en `127.0.0.1` mientras dura el inicio de sesión.
- Si no tienes Chrome, Edge, Brave ni Chromium, la ventana te guía para copiar las cabeceras de una petición de music.youtube.com. Incluyen tu cookie de sesión y valen como una contraseña: pégalas solo en PlayFerry, nunca en chats, issues ni repositorios. Al leerlas, PlayFerry vacía el portapapeles.
- Si las has compartido por error, cierra la sesión de YouTube en el navegador para invalidarlas.

## Cómo funciona por dentro

**Arquitectura.** El asistente lee el CSV que Exportify deja en tu carpeta de Descargas, el cliente de YouTube Music
busca cada canción por HTTPS y el comparador elige el mejor resultado. Para crear la lista, el cliente inicia sesión con Google.

[![Arquitectura](docs/diagramas/arquitectura.png)](docs/diagramas/arquitectura.html)

**Un traspaso, paso a paso.** La búsqueda no necesita sesión, así que PlayFerry busca primero y solo te pide iniciar sesión
al final. Mientras introduces el código en tu navegador, pregunta a Google cada 5 segundos si ya has dado permiso.

[![Secuencia de un traspaso](docs/diagramas/secuencia.png)](docs/diagramas/secuencia.html)

**¿Es la misma canción?** De cada resultado se puntúa el título (palabras en común, sin tildes ni `feat.`), el artista
(basta con que coincida uno) y la duración. El mejor se añade si llega a 0,75; entre 0,5 y 0,75 te lo pregunta.

[![Comparador](docs/diagramas/parecido.png)](docs/diagramas/parecido.html)

### Por qué no se lee Spotify directamente

Desde febrero de 2026, Spotify solo deja usar su API a apps cuyo dueño tiene Premium, con un máximo de 5 usuarios.
Por eso PlayFerry usa Exportify, que tiene su propia app autorizada. El código para la API oficial sigue disponible
(`playferry spotify listas`) por si tienes Premium; necesita la variable `SPOTIFY_CLIENT_ID` de una app creada en
<https://developer.spotify.com/dashboard> con la dirección de retorno `http://127.0.0.1:8888/callback`.

### Google Cloud (opcional)

> [!WARNING]
> Desde agosto de 2025, YouTube Music responde «HTTP 400: Request contains an invalid argument» a los inicios de sesión con un
> cliente OAuth propio ([ytmusicapi #813](https://github.com/sigma67/ytmusicapi/issues/813)). Por eso PlayFerry inicia sesión
> con tu navegador. El código de Google se mantiene como opción por si Google lo vuelve a permitir.

El inicio de sesión de YouTube Music necesita un proyecto de Google Cloud. Se crea una vez y es gratis:

1. En <https://console.cloud.google.com> crea un proyecto.
2. En *APIs y servicios → Biblioteca*, activa **YouTube Data API v3**.
3. En *Google Auth Platform*, elige **Externo** y en **Usuarios de prueba** añade cada cuenta que vaya a usar PlayFerry.
4. En *Credenciales → ID de cliente de OAuth*, elige **TV y dispositivos de entrada limitada**.
5. La primera vez, el asistente pide el **Client ID** y el **Client secret** y los guarda en
   `~/.config/playferry/google-cliente.json`. También se pueden dar con `PLAYFERRY_GOOGLE_ID` y `PLAYFERRY_GOOGLE_SECRET`.

En modo de prueba, Google admite hasta 100 usuarios y la sesión caduca a los 7 días; PlayFerry lo detecta y vuelve a mostrar el código.

## Estructura

| Archivo | Para qué sirve |
|---|---|
| `src/playferry/gui.py` | La ventana, con Tkinter (incluido en Python) |
| `src/playferry/asistente.py` | El asistente interactivo de la terminal |
| `src/playferry/ui.py` | Colores, tablas y preguntas, con [rich](https://github.com/Textualize/rich) |
| `src/playferry/exportify.py` | Manejar Exportify (leer tus listas y exportar una) y leer sus CSV |
| `src/playferry/navegador.py` | Abrir tu navegador para iniciar sesión y recoger la sesión |
| `src/playferry/ytmusic.py` | Iniciar sesión, buscar y crear listas en YouTube Music |
| `src/playferry/parecido.py` | Decidir si dos canciones son la misma |
| `src/playferry/spotify.py` | API oficial de Spotify (necesita Premium) |
| `src/playferry/cli.py` | Órdenes de terminal |
| `install.sh`, `install.ps1` | Instaladores |
| `docs/diagramas/` | Los diagramas de este README, en HTML y PNG |

## Desarrollo

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests
```

## Cómo se ha hecho

PlayFerry es un proyecto de aprendizaje de José Antonio Casado Molina, desarrollado paso a paso con ayuda de IA
([Claude Code](https://claude.com/claude-code)): desde el primer comando `analizar` hasta el asistente, los instaladores y estos diagramas.

## Licencia

[MIT](LICENSE)
