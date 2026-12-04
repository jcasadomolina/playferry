import tempfile
import unittest
from pathlib import Path

from playferry.cli import main
from playferry.lista import leer_csv, resumen

EJEMPLO = Path(__file__).parent.parent / "ejemplos" / "lista.csv"


class TestLista(unittest.TestCase):
    def test_resumen_del_ejemplo(self):
        datos = resumen(leer_csv(EJEMPLO))
        self.assertEqual(datos["canciones"], 7)
        self.assertEqual(datos["segundos"], 150 + 193 + 226 + 296 + 150 + 263 + 346)
        self.assertEqual(datos["artistas"][0], ("Rosalía", 3))
        self.assertEqual(datos["duplicadas"], ["Malamente — Rosalía"])

    def test_duracion_mal_escrita(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "mala.csv"
            ruta.write_text("titulo,artista,album,duracion\nA,B,C,tres minutos\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "fila 2"):
                leer_csv(ruta)

    def test_comando_devuelve_error_si_no_existe(self):
        self.assertEqual(main(["analizar", "no-existe.csv"]), 1)


if __name__ == "__main__":
    unittest.main()
