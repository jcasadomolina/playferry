"""Tests de iniciar sesión con el navegador: detectar la sesión y montar las cabeceras."""
import unittest

from playferry import navegador


def cookie(nombre, dominio=".youtube.com", valor="x"):
    return {"name": nombre, "domain": dominio, "value": valor}


class TestNavegador(unittest.TestCase):
    def test_sin_iniciar_sesion_no_hay_sesion(self):
        self.assertFalse(navegador.sesion_iniciada([cookie("YSC"), cookie("SOCS")]))

    def test_la_cookie_de_otro_dominio_no_cuenta(self):
        self.assertFalse(navegador.sesion_iniciada([cookie("__Secure-3PAPISID", ".google.com")]))

    def test_detecta_la_sesion_y_solo_usa_cookies_de_youtube(self):
        cookies = [cookie("__Secure-3PAPISID", valor="abc"), cookie("YSC", "music.youtube.com", "y"), cookie("NID", ".google.com", "g")]
        self.assertTrue(navegador.sesion_iniciada(cookies))
        texto = navegador.cabeceras(cookies)
        self.assertIn("cookie: __Secure-3PAPISID=abc; YSC=y\n", texto)
        self.assertNotIn("NID", texto)
        self.assertIn("x-goog-authuser: 0", texto)
        self.assertIn("authorization: SAPISIDHASH ", texto)

    def test_ytmusicapi_la_toma_como_sesion_de_navegador(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from ytmusicapi import YTMusic
        from ytmusicapi.auth.types import AuthType
        from playferry import ytmusic
        d = Path(tempfile.mkdtemp())
        with mock.patch.object(ytmusic, "CONFIG", d), mock.patch.object(ytmusic, "SESION", d / "s.json"):
            ytmusic.guardar_cabeceras(navegador.cabeceras([cookie("__Secure-3PAPISID", valor="abc")]))
            self.assertEqual(YTMusic(str(d / "s.json")).auth_type, AuthType.BROWSER)


if __name__ == "__main__":
    unittest.main()


class NavegadorFalso:
    """Simula la tabla de Exportify: dos páginas de listas y un botón «Export» que descarga el CSV."""
    def __init__(self, *_args, paginas=None, carpeta=None, **_kw):
        self.paginas, self.pagina, self.carpeta = paginas, 0, carpeta
        self.exportada = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def enviar(self, metodo, **params):
        return {}

    def evaluar(self, js):
        from playferry import exportify
        if js == exportify.FILAS_JS:
            return self.paginas[self.pagina]
        if js == exportify.SIGUIENTE_JS:
            if self.pagina + 1 < len(self.paginas):
                self.pagina += 1
                return True
            return False
        uri = js[js.rindex("(") + 2:-2]
        if any(f["uri"] == uri for f in self.paginas[self.pagina]):
            self.exportada = uri
            import shutil
            shutil.copy(EJEMPLOS / "exportify.csv", self.carpeta / "Mi lista.csv")
            return True
        return False


from pathlib import Path
EJEMPLOS = Path(__file__).parent.parent / "ejemplos"
PAGINAS = [[{"uri": "spotify:playlist:a", "nombre": "Uno", "total": "12"},
            {"uri": "spotify:playlist:b", "nombre": "Dos", "total": "3"}],
           [{"uri": "spotify:playlist:c", "nombre": "Tres", "total": "40 "}]]


class TestExportify(unittest.TestCase):
    def test_lee_todas_las_paginas(self):
        from unittest import mock
        from playferry import exportify
        with mock.patch.object(navegador, "Navegador", lambda *a, **k: NavegadorFalso(paginas=PAGINAS)):
            listas = exportify.listas_spotify(esperar=lambda _: None)
        self.assertEqual(listas, [("spotify:playlist:a", "Uno", 12), ("spotify:playlist:b", "Dos", 3),
                                  ("spotify:playlist:c", "Tres", 40)])

    def test_exporta_la_lista_de_la_segunda_pagina(self):
        import shutil
        import tempfile
        from unittest import mock
        from playferry import exportify
        carpeta = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, carpeta)
        falso = NavegadorFalso(paginas=PAGINAS, carpeta=carpeta)
        with mock.patch.object(navegador, "Navegador", lambda *a, **k: falso):
            ruta = exportify.exportar("spotify:playlist:c", carpeta, esperar=lambda _: None)
        self.assertEqual(falso.exportada, "spotify:playlist:c")
        self.assertTrue(exportify.leer_exportify(ruta))
