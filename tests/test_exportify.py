import tempfile
import unittest
from pathlib import Path

from playferry.exportify import leer_exportify
from playferry.lista import Cancion

EJEMPLO = Path(__file__).parent.parent / "ejemplos" / "exportify.csv"


class TestExportify(unittest.TestCase):
    def test_lee_el_ejemplo(self):
        canciones = leer_exportify(EJEMPLO)
        self.assertEqual(len(canciones), 3)
        self.assertEqual(canciones[0], Cancion("Con altura", "Rosalía, J Balvin", "Con altura", 162))
        self.assertEqual(canciones[2].artista, "Crosby, Stills & Nash")

    def test_cabecera_traducida_usa_la_posicion(self):
        texto = EJEMPLO.read_text(encoding="utf-8").replace("Track Name", "Nombre").replace("Track Duration (ms)", "Duración")
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "es.csv"
            ruta.write_text(texto, encoding="utf-8")
            self.assertEqual(leer_exportify(ruta)[1].titulo, "Lamento boliviano")

    def test_otro_formato_da_error_claro(self):
        mio = Path(__file__).parent.parent / "ejemplos" / "lista.csv"
        with self.assertRaisesRegex(ValueError, "no parece un CSV de Exportify"):
            leer_exportify(mio)


if __name__ == "__main__":
    unittest.main()
