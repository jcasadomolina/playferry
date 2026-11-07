# mudanza

Herramienta de terminal para analizar listas de canciones y pasarlas de una plataforma de música a otra.

## Estado

- [x] Etapa 1: `mudanza analizar lista.csv`
- [ ] Etapa 2: leer listas de Spotify
- [ ] Etapa 3: buscar canciones y crear la lista en YouTube Music
- [ ] Etapa 4: publicar en GitHub

## Instalar (desarrollo)

```bash
python -m pip install -e .
mudanza analizar ejemplos/lista.csv
```

## Probar

```bash
python -m unittest discover -s tests
```
