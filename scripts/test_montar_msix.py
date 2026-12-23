import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import montar_msix

NS = {"p": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}


class VersaoTest(unittest.TestCase):
    def test_quarta_parte_e_da_store(self):
        self.assertEqual(montar_msix.versao_da_store("0.1.1"), "0.1.1.0")
        with self.assertRaises(ValueError):
            montar_msix.versao_da_store("0.1")


class ManifestoTest(unittest.TestCase):
    def test_identidade_e_escapes(self):
        xml = montar_msix.manifesto("Eu.Marginalia", "CN=A & B", "A & B", "1.2.3")
        raiz = ET.fromstring(xml.encode("utf-8"))
        ident = raiz.find("p:Identity", NS)
        self.assertEqual(ident.get("Name"), "Eu.Marginalia")
        self.assertEqual(ident.get("Publisher"), "CN=A & B")
        self.assertEqual(ident.get("Version"), "1.2.3.0")
        self.assertEqual(raiz.find("p:Properties/p:PublisherDisplayName", NS).text, "A & B")

    def test_nome_reservado_na_store_e_curto_no_menu_iniciar(self):
        raiz = ET.fromstring(montar_msix.manifesto("a", "CN=a", "a", "1.2.3").encode("utf-8"))
        nome = "Marginalia: visualizador de imagens para paleógrafos"
        self.assertEqual(raiz.find("p:Properties/p:DisplayName", NS).text, nome)
        visual = raiz.find("p:Applications/p:Application/{http://schemas.microsoft.com/appx/manifest/uap/windows10}VisualElements", NS)
        self.assertEqual(visual.get("DisplayName"), "Marginalia")

    def test_recusa_pacote_sem_o_executavel_ou_a_pdfium(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "app"
            app.mkdir()
            (app / "marginalia.exe").write_bytes(b"MZ")
            with self.assertRaises(FileNotFoundError):
                montar_msix.conferir_app(app)
            (app / "pdfium.dll").write_bytes(b"MZ")
            montar_msix.conferir_app(app)


if __name__ == "__main__":
    unittest.main()
