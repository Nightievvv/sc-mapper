# Builds dist\SCMapper\SCMapper.exe and strips Qt parts the app doesn't use.
Set-Location $PSScriptRoot

# PyInstaller logs to stderr; judge success by the exit code only
& .\.venv\Scripts\pyinstaller.exe --noconfirm --windowed --name SCMapper --icon assets\app.ico `
    --add-data "assets;assets" --add-data "scmapper\qml;scmapper\qml" --add-data "scmapper\locales;scmapper\locales" `
    --add-data "CHANGELOG.md;." --add-data "changelog;changelog" --collect-all vgamepad `
    --exclude-module customtkinter --exclude-module pystray --exclude-module tkinter `
    --distpath dist --workpath build SCMapper.pyw
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$qt = "dist\SCMapper\_internal\PySide6"
$drop = @(
    # Quick Controls styles other than Basic
    "qml\QtQuick\Controls\FluentWinUI3", "qml\QtQuick\Controls\Fusion", "qml\QtQuick\Controls\Imagine",
    "qml\QtQuick\Controls\Material", "qml\QtQuick\Controls\Universal", "qml\QtQuick\Controls\Windows",
    "qml\QtQuick\Controls\Native", "qml\QtQuick\Controls\designer",
    # QML modules the UI doesn't import
    "qml\QtQuick\VirtualKeyboard", "qml\QtQuick\Particles", "qml\QtQuick\Timeline", "qml\QtQuick\Pdf",
    "qml\QtQuick\LocalStorage", "qml\QtQuick\Dialogs", "qml\QtQuick\VectorImage", "qml\QtQuick\Scene2D",
    "qml\QtQuick\Scene3D", "qml\QtQuick\tooling", "qml\QtQuick\NativeStyle", "qml\QtTest",
    # software OpenGL fallback (the window renders through Direct3D 11)
    "opengl32sw.dll"
)
foreach ($d in $drop) { $p = Join-Path $qt $d; if (Test-Path $p) { Remove-Item -Recurse -Force $p } }
$dlls = "Qt6QuickControls2FluentWinUI3*", "Qt6QuickControls2Imagine*", "Qt6QuickControls2Material*",
        "Qt6QuickControls2Universal*", "Qt6QuickControls2Fusion*", "Qt6QuickControls2Windows*",
        "Qt6LabsStyleKit*", "Qt6QuickDialogs2*", "Qt6VirtualKeyboard*", "Qt6QuickParticles*",
        "Qt6QuickTimeline*", "Qt6Pdf*", "Qt6Test*", "Qt6QuickTest*", "libcrypto-3-x64.dll", "libssl-3-x64.dll"
foreach ($pat in $dlls) { Get-ChildItem $qt -Filter $pat -ErrorAction SilentlyContinue | Remove-Item -Force }

$mb = (Get-ChildItem dist\SCMapper -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Write-Host ("Built dist\SCMapper ({0:N0} MB)" -f $mb)

# release archive for GitHub (the in-app updater looks for SCMapper-*-win64.zip)
$ver = (Select-String scmapper\__init__.py -Pattern 'VERSION = "(.+)"').Matches[0].Groups[1].Value
$zip = "dist\SCMapper-v$ver-win64.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path dist\SCMapper -DestinationPath $zip -CompressionLevel Optimal
Write-Host "Release archive: $zip"
