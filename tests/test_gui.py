"""Prueba de humo de la ventana: se construye, carga una lista y pinta los resultados de la búsqueda."""
import unittest
from pathlib import Path
from unittest import mock

EJEMPLOS = Path(__file__).parent.parent / "ejemplos"

try:
    import tkinter as tk
    tk.Tk().destroy()
    HAY_PANTALLA = True
except Exception:  # sin Tkinter o sin pantalla (servidores, CI)
    HAY_PANTALLA = False


@unittest.skipUnless(HAY_PANTALLA, "necesita Tkinter y una pantalla")
class TestVentana(unittest.TestCase):
    def setUp(self):
        from playferry import gui
        with mock.patch.object(gui.App, "_al_abrir"):  # sin leer Descargas ni la sesión real
            self.app = gui.App()
        self.app.withdraw()
        self.addCleanup(self.app.destroy)

    def test_carga_lista_y_muestra_resultados(self):
        app = self.app
        self.assertEqual(str(app.b_buscar["state"]), "disabled")
        app.cargar_lista(EJEMPLOS / "exportify.csv")
        filas = app.t_canciones.get_children()
        self.assertEqual(len(filas), len(app.canciones))
        self.assertEqual(str(app.b_buscar["state"]), "normal")
        self.assertEqual(str(app.b_crear["state"]), "disabled")

        resultados = [{"titulo": c.titulo, "artista": c.artista, "estado": "ok", "parecido": 0.9,
                       "yt_titulo": c.titulo, "yt_artista": c.artista, "video_id": f"v{n}"}
                      for n, c in enumerate(app.canciones)]
        resultados[0]["estado"] = "no"
        app._buscadas(resultados)
        self.assertEqual(app.t_canciones.item(filas[0], "values")[0], "✖ No está")
        self.assertEqual(str(app.b_crear["state"]), "normal")
        self.assertIn(f"Encontradas {len(resultados) - 1}", app.estado["text"])


if __name__ == "__main__":
    unittest.main()
