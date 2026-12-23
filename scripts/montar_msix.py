#!/usr/bin/env python3
"""Monta a pasta que o makeappx transforma no pacote da Microsoft Store (MSIX).

    python scripts/montar_msix.py --app dist/Marginalia-<v>-win-x64 --out build/msix --identity <Package/Identity/Name> \\
        --publisher "CN=..." --publisher-display "<nome>" --version <v>

Identidade, publisher e nome de exibicao tem de ser os que o Partner Center mostra para o nome reservado (Product
management > Product identity); a Store recusa o pacote que nao bate. Quem assina e a Store: nao precisa de certificado.
Os logos pedem o Pillow (`pip install pillow`).
"""
import argparse
import re
import shutil
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ICONE = Path(__file__).resolve().parent.parent / "crates" / "ui" / "assets" / "app" / "marginalia.png"

# nome do arquivo -> (largura, altura) dos logos que o manifesto aponta
LOGOS = {
    "StoreLogo.png": (50, 50),
    "Square44x44Logo.png": (44, 44),
    "Square71x71Logo.png": (71, 71),
    "Square150x150Logo.png": (150, 150),
    "Square310x310Logo.png": (310, 310),
    "Wide310x150Logo.png": (310, 150),
}

# O nome reservado no Partner Center: a Store recusa o pacote se Properties trouxer outro.
# O menu Iniciar usa o DisplayName de VisualElements, que fica curto.
NOME = "Marginalia: visualizador de imagens para paleógrafos"

# O executavel e compilado com o MSVC e pede o runtime do Visual C++: a Store instala o VCLibs junto.
MANIFESTO = """<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name={identity} Publisher={publisher} Version={version} ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{nome}</DisplayName>
    <PublisherDisplayName>{publisher_display}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.22621.0" />
    <PackageDependency Name="Microsoft.VCLibs.140.00.UWPDesktop" MinVersion="14.0.24217.0"
                       Publisher="CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US" />
  </Dependencies>
  <Resources>
    <Resource Language="pt-BR" />
  </Resources>
  <Applications>
    <Application Id="Marginalia" Executable="marginalia.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Marginalia"
                          Description="Leitor de imagens para pesquisa genealógica."
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png"
                         Square71x71Logo="Assets\\Square71x71Logo.png"
                         Square310x310Logo="Assets\\Square310x310Logo.png" />
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""


def versao_da_store(versao: str) -> str:
    """A Store quer a.b.c.0: a ultima parte e reservada a ela."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", versao)
    if not m:
        raise ValueError(f"versao {versao!r} deve ter o formato 1.2.3")
    return versao + ".0"


def manifesto(identity: str, publisher: str, publisher_display: str, versao: str) -> str:
    return MANIFESTO.format(nome=escape(NOME), identity=quoteattr(identity), publisher=quoteattr(publisher),
                            publisher_display=escape(publisher_display), version=quoteattr(versao_da_store(versao)))


def conferir_app(app: Path) -> None:
    for nome in ("marginalia.exe", "pdfium.dll"):
        if not (app / nome).is_file():
            raise FileNotFoundError(f"{app / nome} nao existe: rode scripts/empacotar_win.ps1 antes")


def gravar_logos(destino: Path) -> None:
    from PIL import Image

    destino.mkdir(parents=True, exist_ok=True)
    mestre = Image.open(ICONE).convert("RGBA")
    for nome, (largura, altura) in LOGOS.items():
        lado = min(largura, altura)
        logo = mestre.resize((lado, lado), Image.LANCZOS)
        tela = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
        tela.paste(logo, ((largura - lado) // 2, (altura - lado) // 2), logo)
        tela.save(destino / nome)


def montar(app: Path, out: Path, identity: str, publisher: str, publisher_display: str, versao: str) -> None:
    conferir_app(app)
    xml = manifesto(identity, publisher, publisher_display, versao)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(app, out)
    (out / "STORE_BUILD").write_text("Pacote da Microsoft Store: quem atualiza e a Store.\n", encoding="utf-8")
    gravar_logos(out / "Assets")
    (out / "AppxManifest.xml").write_text(xml, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--app", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--identity", required=True)
    ap.add_argument("--publisher", required=True)
    ap.add_argument("--publisher-display", required=True)
    ap.add_argument("--version", required=True)
    a = ap.parse_args()
    montar(a.app, a.out, a.identity, a.publisher, a.publisher_display, a.version)
    print(f"pacote montado em {a.out}")


if __name__ == "__main__":
    main()
