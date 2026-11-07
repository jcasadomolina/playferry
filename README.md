# mudanza

Herramienta de terminal para analizar listas de canciones y pasarlas de una plataforma de música a otra.

## Estado

- [x] Etapa 1: `mudanza analizar lista.csv`
- [x] Etapa 2: leer listas de Spotify
- [x] Etapa 3a: buscar las canciones en YouTube Music
- [ ] Etapa 3b: crear la lista en tu cuenta de YouTube Music
- [ ] Etapa 4: publicar en GitHub

## Instalar (desarrollo)

```bash
python -m pip install -e .
mudanza analizar ejemplos/lista.csv
```

## Spotify sin Premium (Exportify)

1. Entra en <https://exportify.app>, inicia sesión con Spotify y pulsa **Export** junto a la lista.
2. Convierte el archivo descargado al formato de mudanza:

   ```bash
   mudanza importar exportify "Mi lista.csv" -o mi-lista.csv
   mudanza analizar mi-lista.csv
   ```

## Buscar en YouTube Music

```bash
mudanza ytmusic buscar mi-lista.csv -o encontradas.csv
```

No necesita iniciar sesión. Cada canción queda marcada como `ok` (segura), `dudosa` (revísala) o `no` (no encontrada).
Abre `encontradas.csv`, borra las filas que no quieras pasar y guárdalo: será la entrada para crear la lista.

## Spotify con la API oficial (requiere Premium)

Necesitas una cuenta **Premium** (Spotify lo exige desde 2026 para las apps en modo desarrollo).

1. Entra en <https://developer.spotify.com/dashboard> y pulsa **Create app**.
2. En *Redirect URIs* pon exactamente `http://127.0.0.1:8888/callback` y marca **Web API**.
3. Copia el **Client ID** (no hace falta el Client secret) y añádelo a `~/.bashrc`:

   ```bash
   export SPOTIFY_CLIENT_ID="pega-aquí-tu-client-id"
   ```

4. Abre una terminal nueva y prueba:

   ```bash
   mudanza spotify listas
   mudanza spotify exportar <ID> -o mi-lista.csv
   mudanza analizar mi-lista.csv
   ```

La primera vez se abre el navegador para que inicies sesión en Spotify. El permiso se guarda en `~/.config/mudanza/spotify-token.json`, fuera del repositorio.

Límite de Spotify: solo se puede leer el contenido de listas **tuyas o colaborativas**. Para una lista de otra persona, guárdala como lista propia primero.

## Probar

```bash
python -m unittest discover -s tests
```
