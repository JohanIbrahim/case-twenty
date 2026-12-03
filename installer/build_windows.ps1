# Build the Windows installer: dist\CaseTwenty-Setup-<version>.exe
#   powershell -ExecutionPolicy Bypass -File installer\build_windows.ps1 -Version 1.0.0
# Needs: Python 3.12 (py launcher or python on PATH), Node.js 22, Inno Setup 6 (https://jrsoftware.org/isdl.php).
# Run on Windows (PyInstaller can't cross-compile).
param([string]$Version = "0.0.0")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

function Run($exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe $($arguments -join ' ') failed (exit code $LASTEXITCODE)" }
}

# Which Python: $env:PYTHON if set (CI sets it), else the py launcher's 3.12 if that really works, else python.
$python = "python"; $pyArgs = @()
if ($env:PYTHON) {
    $python = $env:PYTHON
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.12 -c "import sys" 2>$null
    if ($LASTEXITCODE -eq 0) { $python = "py"; $pyArgs = @("-3.12") }
}
Write-Host "Using Python: $python $($pyArgs -join ' ')"

Write-Host "==> 1/4 Building the page (nuxt generate)" -ForegroundColor Cyan
Push-Location frontend
Run "npm" @("ci")
Run "npm" @("run", "generate")
Pop-Location

Write-Host "==> 2/4 Bundling Python + the game (PyInstaller)" -ForegroundColor Cyan
Run $python ($pyArgs + @("-m", "pip", "install", "--quiet", "-r", "requirements.txt", "pyinstaller"))
if (Test-Path build\pyinstaller) { Remove-Item -Recurse -Force build\pyinstaller }
Run $python ($pyArgs + @("-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", "build\pyinstaller",
                         "--workpath", "build\work", "installer\case_twenty.spec"))

Write-Host "==> 3/4 Checking the bundle holds no secrets" -ForegroundColor Cyan
$bundle = "build\pyinstaller\CaseTwenty"
$bad = Get-ChildItem $bundle -Recurse -File -Include ".env", "settings.json", "*.db"
if ($bad) { throw "Found $($bad[0].FullName) in the bundle. Stopping." }
$keys = Get-ChildItem $bundle -Recurse -File -Include *.py, *.json, *.txt, *.cfg, *.toml |
        Select-String -Pattern "sk-[A-Za-z0-9_-]{20,}" -List
if ($keys) { throw "Found something that looks like an OpenAI key in $($keys[0].Path). Stopping." }

Write-Host "==> 4/4 Making the installer (Inno Setup)" -ForegroundColor Cyan
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    foreach ($dir in @("${env:ProgramFiles(x86)}\Inno Setup 6", "$env:ProgramFiles\Inno Setup 6", "$env:LOCALAPPDATA\Programs\Inno Setup 6")) {
        if (Test-Path "$dir\ISCC.exe") { $iscc = "$dir\ISCC.exe"; break }
    }
}
if (-not $iscc) { throw "Inno Setup 6 not found. Install it from https://jrsoftware.org/isdl.php" }
Run $iscc @("/DAppVersion=$Version", "installer\windows\case_twenty.iss")
Write-Host "Done: dist\CaseTwenty-Setup-$Version.exe" -ForegroundColor Green
