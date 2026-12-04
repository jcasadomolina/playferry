import tempfile
import unittest
from pathlib import Path

from playferry.lista import Cancion, escribir_csv, leer_csv
from playferry.spotify import a_cancion, todas


def entrada(nombre, clave="item", tipo="track"):
    return {clave: {"type": tipo, "name": nombre, "duration_ms": 150400,
                    "artists": [{"name": "Rosalía"}, {"name": "J Balvin"}], "album": {"name": "Single"}}}


class TestSpotify(unittest.TestCase):
    def test_convierte_formato_2026_y_antiguo(self):
        esperado = Cancion("Con altura", "Rosalía, J Balvin", "Single", 150)
        self.assertEqual(a_cancion(entrada("Con altura")), esperado)
        self.assertEqual(a_cancion(entrada("Con altura", clave="track")), esperado)

    def test_ignora_episodios_y_pistas_borradas(self):
        self.assertIsNone(a_cancion(entrada("Un pódcast", tipo="episode")))
        self.assertIsNone(a_cancion({"item": None}))

    def test_recorre_todas_las_paginas(self):
        pagina2 = {"items": [3], "next": None}

        class Falso:
            def next(self, pagina):
                return pagina2

        self.assertEqual(list(todas(Falso(), {"items": [1, 2], "next": "url"})), [1, 2, 3])

    def test_csv_ida_y_vuelta(self):
        canciones = [Cancion("Con altura", "Rosalía, J Balvin", "Single", 150), Cancion("A, b", "C", "D", 65)]
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.csv"
            escribir_csv(canciones, ruta)
            self.assertEqual(leer_csv(ruta), canciones)


if __name__ == "__main__":
    unittest.main()
