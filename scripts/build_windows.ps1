param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    if (-not (Test-Path ".venv")) {
        & $Python -m venv .venv
    }
    $venvPython = Join-Path $root ".venv\Scripts\python.exe"
    & $venvPython -m pip install --upgrade pip
    & $venvPython -m pip install -r requirements-build.txt

    & (Join-Path $root ".venv\Scripts\pyinstaller.exe") --noconfirm --clean DomeOS-DownloadTool.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller 构建失败" }

    $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $iscc)) {
        $iscc = "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    }
    if (-not (Test-Path $iscc)) {
        throw "未找到 Inno Setup 6，请先安装：https://jrsoftware.org/isdl.php"
    }
    & $iscc "installer\DomeOS-DownloadTool.iss"
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup 构建失败" }

    Write-Host ""
    Write-Host "构建完成：release\DomeOS-DownloadTool-Setup-2.0.0.exe"
} finally {
    Pop-Location
}
