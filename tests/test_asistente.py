"""Tests de las piezas que usa el asistente: detectar descargas, leer listas de YouTube Music e iniciar sesión."""
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from playferry import exportify, ytmusic
from playferry.lista import Cancion

EJEMPLOS = Path(__file__).parent.parent / "ejemplos"


class TestDescargas(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)

    def test_solo_detecta_csv_de_exportify(self):
        shutil.copy(EJEMPLOS / "exportify.csv", self.dir / "Spotify.csv")
        shutil.copy(EJEMPLOS / "lista.csv", self.dir / "otra cosa.csv")
        self.assertEqual([p.name for p in exportify.exportaciones(self.dir)], ["Spotify.csv"])

    def test_ignora_los_anteriores_a_la_espera(self):
        viejo = self.dir / "vieja.csv"
        shutil.copy(EJEMPLOS / "exportify.csv", viejo)
        os.utime(viejo, (time.time() - 3600,) * 2)
        self.assertIsNone(exportify.esperar_exportacion(self.dir, desde=time.time() - 60, limite=0))

    def test_espera_hasta_que_llega_el_archivo(self):
        llamadas = []

        def esperar(segundos):  # simula que el navegador termina la descarga durante la espera
            llamadas.append(segundos)
            shutil.copy(EJEMPLOS / "exportify.csv", self.dir / "Nueva.csv")

        ruta = exportify.esperar_exportacion(self.dir, desde=time.time() - 1, limite=60, esperar=esperar)
        self.assertEqual(ruta.name, "Nueva.csv")


class TestListasYouTube(unittest.TestCase):
    def test_mis_listas_quita_me_gusta_y_episodios(self):
        yt = mock.Mock()
        yt.get_library_playlists.return_value = [
            {"playlistId": "LM", "title": "Música que me gusta"},
            {"playlistId": "PL1", "title": "Viaje", "count": "12"},
            {"playlistId": "SE", "title": "Episodios"},
        ]
        self.assertEqual(ytmusic.mis_listas(yt), [("PL1", "Viaje", "12")])

    def test_canciones_de_una_lista(self):
        yt = mock.Mock()
        yt.get_playlist.return_value = {"tracks": [
            {"title": "Malamente", "artists": [{"name": "Rosalía"}], "album": {"name": "El Mal Querer"},
             "duration_seconds": 150, "videoId": "a"},
            {"title": "Vídeo borrado", "artists": [], "album": None, "videoId": None},
        ]}
        self.assertEqual(ytmusic.canciones_de(yt, "PL1"), [Cancion("Malamente", "Rosalía", "El Mal Querer", 150)])


class TestIniciarSesion(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        for nombre, valor in {"CONFIG": self.dir, "SESION_OAUTH": self.dir / "oauth.json"}.items():
            parche = mock.patch.object(ytmusic, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def credenciales(self, respuestas):
        c = mock.Mock()
        c.get_code.return_value = {"verification_url": "https://www.google.com/device", "user_code": "ABC-DEF",
                                   "device_code": "d", "interval": 5, "expires_in": 600}
        c.token_from_code.side_effect = respuestas
        return c

    def test_espera_hasta_que_el_usuario_inicia_sesion(self):
        token = {"access_token": "t", "refresh_token": "r", "scope": "s", "token_type": "Bearer", "expires_in": 3600}
        c = self.credenciales([{"error": "authorization_pending"}, {"error": "authorization_pending"}, token])
        mostrado, esperas = [], []
        ytmusic.iniciar_sesion(lambda url, codigo: mostrado.append(codigo), esperar=esperas.append, credenciales=c)
        self.assertEqual(mostrado, ["ABC-DEF"])
        self.assertEqual(esperas, [5, 5, 5])
        self.assertEqual(json.loads((self.dir / "oauth.json").read_text())["refresh_token"], "r")

    def test_si_el_usuario_rechaza_da_error_claro(self):
        c = self.credenciales([{"error": "access_denied"}])
        with self.assertRaisesRegex(RuntimeError, "rechazó"):
            ytmusic.iniciar_sesion(lambda *_: None, esperar=lambda _: None, credenciales=c)


if __name__ == "__main__":
    unittest.main()


class TestCabecerasNavegador(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        for nombre, valor in {"CONFIG": self.dir, "SESION": self.dir / "navegador.json"}.items():
            parche = mock.patch.object(ytmusic, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def test_rechaza_lo_que_no_son_cabeceras(self):
        with self.assertRaises(ValueError):
            ytmusic.guardar_cabeceras("hola, esto es otra cosa del portapapeles")
        self.assertFalse(ytmusic.SESION.exists())

    def test_guarda_cabeceras_validas(self):
        ytmusic.guardar_cabeceras("accept: */*\ncookie: SAPISID=abc; __Secure-3PAPISID=abc\nx-goog-authuser: 0\n")
        datos = json.loads(ytmusic.SESION.read_text(encoding="utf-8"))
        self.assertIn("SAPISID=abc", datos["cookie"])
