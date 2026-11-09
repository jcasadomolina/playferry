# mudanza

Pasa tus listas de canciones de Spotify a YouTube Music desde la terminal, con un asistente que te guía paso a paso.

```
==> Paso 2 de 4 · Buscar las canciones en YouTube Music
✔ Encontradas 45 · por revisar 0 · no están 0
? ¿Crear la lista privada «Mi lista» con 42 canciones? [s/n] (s):
✔ Lista creada: https://music.youtube.com/playlist?list=...
```

## Instalar

Necesitas [git](https://git-scm.com/downloads) y [Python 3.10 o superior](https://www.python.org/downloads/).

**Linux, macOS o Git Bash (Windows)**

```bash
git clone https://github.com/jcasadomolina/mudanza
cd mudanza
bash install.sh
```

**Windows (cmd o PowerShell)**

```bash
git clone https://github.com/jcasadomolina/mudanza
cd mudanza
powershell -ExecutionPolicy Bypass -File install.ps1
```

El instalador crea un entorno de Python solo para mudanza y te pregunta si añade el comando al PATH.
Para actualizar: `git pull` dentro de la carpeta y vuelve a ejecutar el instalador.

## Usar

```bash
mudanza
```

El asistente te pregunta qué quieres hacer y te enseña tus listas y canciones en cada paso:

| Opción | Qué hace |
|---|---|
| Spotify → YouTube Music | Abre Exportify para descargar tu lista de Spotify, detecta el archivo solo, busca cada canción en YouTube Music y crea la lista en tu cuenta. |
| YouTube Music → Spotify | No disponible: Spotify exige Premium al dueño de la app para crear listas. Ofrece guardar tu lista de YouTube Music en CSV. |
| Ver mis listas de YouTube Music | Muestra tus listas y sus canciones, y permite guardarlas en CSV. |

Lo único que harás fuera de la terminal es iniciar sesión en el navegador:

- **Spotify**: en [Exportify](https://exportify.app), una web gratuita, y pulsar *Export* en la lista.
- **YouTube Music**: la terminal muestra un código; lo introduces en google.com/device con tu cuenta. Solo la primera vez.

Las sesiones se guardan en `~/.config/mudanza/`, nunca dentro del repositorio.

## Por qué no se lee Spotify directamente

Desde febrero de 2026, Spotify solo deja usar su API a apps cuyo dueño tiene Premium, con un máximo de 5 usuarios.
Por eso mudanza usa Exportify, que tiene su propia app autorizada. El código para la API oficial sigue disponible
(`mudanza spotify listas`) por si tienes Premium; necesita la variable `SPOTIFY_CLIENT_ID` de una app creada en
<https://developer.spotify.com/dashboard> con la dirección de retorno `http://127.0.0.1:8888/callback`.

## Google Cloud (solo quien mantiene mudanza)

El inicio de sesión de YouTube Music necesita un proyecto de Google Cloud. Se crea una vez y es gratis:

1. En <https://console.cloud.google.com> crea un proyecto llamado `mudanza`.
2. En *APIs y servicios → Biblioteca*, activa **YouTube Data API v3**.
3. En *Google Auth Platform* (pantalla de consentimiento), elige **Externo**, pon un nombre y tu correo,
   y en **Usuarios de prueba** añade tu cuenta y la de cada persona que vaya a usar mudanza.
4. En *Credenciales → Crear credenciales → ID de cliente de OAuth*, elige **TV y dispositivos de entrada limitada**.
5. Copia el **Client ID** y el **Client secret**. La primera vez que alguien use mudanza, el asistente se los pide
   y los guarda en `~/.config/mudanza/google-cliente.json`. También se pueden dar con las variables
   `MUDANZA_GOOGLE_ID` y `MUDANZA_GOOGLE_SECRET`.

Mientras la app de Google esté en modo de prueba, admite hasta 100 usuarios de prueba y la sesión caduca a los 7 días:
mudanza lo detecta y vuelve a mostrar el código.

## Órdenes para scripts

Todo lo que hace el asistente también se puede hacer con órdenes sueltas:

```bash
mudanza importar exportify "Mi lista.csv" -o mi-lista.csv
mudanza analizar mi-lista.csv
mudanza ytmusic buscar mi-lista.csv -o encontradas.csv
mudanza ytmusic crear encontradas.csv --nombre "Mi lista"
```

`mudanza --help` muestra todas las opciones.

## Desarrollo

```bash
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests
```

| Archivo | Para qué sirve |
|---|---|
| `src/mudanza/asistente.py` | El asistente interactivo |
| `src/mudanza/ui.py` | Colores, tablas y preguntas (con [rich](https://github.com/Textualize/rich)) |
| `src/mudanza/exportify.py` | Leer y detectar los CSV de Exportify |
| `src/mudanza/ytmusic.py` | Iniciar sesión, leer, buscar y crear listas en YouTube Music |
| `src/mudanza/parecido.py` | Decidir si dos canciones son la misma |
| `src/mudanza/cli.py` | Órdenes de terminal |
| `install.sh`, `install.ps1` | Instaladores |

Licencia MIT.
