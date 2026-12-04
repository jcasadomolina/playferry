import unittest

from playferry.lista import Cancion
from playferry.parecido import estado, palabras, parecido
from playferry.ytmusic import buscar, elegir


def resultado(titulo, artistas, segundos, video="v1"):
    return {"title": titulo, "artists": [{"name": a} for a in artistas], "duration_seconds": segundos, "videoId": video}


class TestParecido(unittest.TestCase):
    def test_palabras_ignora_tildes_signos_y_feat(self):
        self.assertEqual(palabras("Lil Nobita (PMP Remix) - remix"), {"lil", "nobita", "pmp", "remix"})
        self.assertEqual(palabras("Tan Sensual (feat. Escandaloso Xpósito)"), {"tan", "sensual"})
        self.assertEqual(palabras("Con altura"), {"altura"})  # "con" fuera de paréntesis es relleno, no un invitado

    def test_misma_cancion_escrita_distinto(self):
        # caso real: Spotify vs YouTube Music
        p = parecido("Lil Nobita (PMP Remix) - remix", ["DAPS", "PMP"], 173,
                     "Lil Nobita (PMP Remix) (remix) (feat. PMP)", ["DAPS"], 174)
        self.assertEqual(estado(p), "ok")

    def test_otra_cancion_del_mismo_artista_no_vale(self):
        p = parecido("Lil Nobita (PMP Remix) - remix", ["DAPS", "PMP"], 173, "LiL BaRT", ["DAPS", "mauvetrip"], 121)
        self.assertEqual(estado(p), "no")

    def test_remix_frente_a_original_es_dudosa(self):
        p = parecido("Malamente", ["Rosalía"], 150, "Malamente (Remix)", ["Rosalía"], 190)
        self.assertEqual(estado(p), "dudosa")


class TestBuscar(unittest.TestCase):
    def test_elige_el_mejor_y_marca_las_no_encontradas(self):
        class YTFalso:
            def search(self, consulta, filter, limit):
                if "Malamente" in consulta:
                    return [resultado("Otra", ["Nadie"], 200, "malo"), resultado("Malamente", ["ROSALÍA"], 151, "bueno")]
                return []

        filas = buscar([Cancion("Malamente", "Rosalía", "El Mal Querer", 150),
                        Cancion("Inventada", "Nadie", "", 100)], yt=YTFalso(), aviso=lambda _: None)
        self.assertEqual((filas[0]["estado"], filas[0]["video_id"]), ("ok", "bueno"))
        self.assertEqual((filas[1]["estado"], filas[1]["video_id"]), ("no", ""))


class TestElegir(unittest.TestCase):
    filas = [
        {"estado": "ok", "video_id": "a", "titulo": "Uno", "artista": "X"},
        {"estado": "dudosa", "video_id": "b", "titulo": "Dos", "artista": "X"},
        {"estado": "no", "video_id": "", "titulo": "Tres", "artista": "X"},
        {"estado": "ok", "video_id": "a", "titulo": "Uno", "artista": "X"},  # repetida en la lista original
    ]

    def test_solo_seguras_y_sin_repetir(self):
        ids, fuera = elegir(self.filas)
        self.assertEqual(ids, ["a"])
        self.assertEqual([f["titulo"] for f in fuera], ["Dos", "Tres"])

    def test_incluir_dudosas(self):
        self.assertEqual(elegir(self.filas, incluir_dudosas=True)[0], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
