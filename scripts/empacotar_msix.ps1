<#
Monta dist\Marginalia.msix, o pacote da Microsoft Store (Windows x64, com o Windows SDK e o Pillow instalados).

Uso:  powershell -ExecutionPolicy Bypass -File scripts\empacotar_msix.ps1

Variaveis de ambiente (Partner Center > Product management > Product identity):
  MSIX_IDENTITY, MSIX_PUBLISHER ("CN=..."), MSIX_PUBLISHER_DISPLAY

O pacote sai sem assinatura: quem assina e a Store. Para instalar localmente, assine antes com um certificado
autoassinado cujo assunto seja o MSIX_PUBLISHER.
#>
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
Push-Location $raiz
try {
    foreach ($v in "MSIX_IDENTITY", "MSIX_PUBLISHER", "MSIX_PUBLISHER_DISPLAY") {
        if (-not [Environment]::GetEnvironmentVariable($v)) { throw "defina $v (copie do Partner Center > Product identity)" }
    }
    & (Join-Path $PSScriptRoot "empacotar_win.ps1")
    $versao = (Select-String -Path "crates\ui\Cargo.toml" -Pattern '^version = "(.*)"' | Select-Object -First 1).Matches.Groups[1].Value

    python scripts\montar_msix.py --app "dist\Marginalia-$versao-win-x64" --out build\msix `
        --identity $env:MSIX_IDENTITY --publisher $env:MSIX_PUBLISHER `
        --publisher-display $env:MSIX_PUBLISHER_DISPLAY --version $versao
    if ($LASTEXITCODE -ne 0) { throw "falha ao montar a pasta do pacote" }

    $makeappx = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe" |
        Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $makeappx) { throw "makeappx.exe nao encontrado (instale o Windows SDK)" }
    & $makeappx.FullName pack /d build\msix /p dist\Marginalia.msix /o
    if ($LASTEXITCODE -ne 0) { throw "falha no makeappx" }
    Write-Host "Pronto: dist\Marginalia.msix"
} finally {
    Pop-Location
}
