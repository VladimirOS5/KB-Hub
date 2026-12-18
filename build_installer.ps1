# Сборка exe + установщика KB Hub одним скриптом
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 1. Стопим старый процесс, иначе WinError 5
Get-Process KBHub -ErrorAction SilentlyContinue | Stop-Process -Force

# 2. Активируем venv (если не активирован)
if (-not $env:VIRTUAL_ENV) { & .\venv\Scripts\Activate.ps1 }

# 3. Иконка
if (-not (Test-Path icon.ico)) { python make_icon.py }

# 4. Сборка exe
pyinstaller KBHub.spec --noconfirm

# 5. Копируем плагины рядом с exe
Copy-Item -Recurse -Force plugins dist\KBHub\plugins

# 6. Ищем ISCC и компилируем установщик
$iscc = @(
  "C:\Users\77tvl\AppData\Local\Programs\Inno Setup 6\ISCC.exe",
  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
  "C:\Program Files\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $iscc) { Write-Host "ISCC не найден. Установи Inno Setup." -ForegroundColor Red; exit 1 }
& $iscc installer\KBHub.iss

Write-Host ""
Write-Host "✓ Сборка готова:" -ForegroundColor Green
Write-Host "  exe:     .\dist\KBHub\KBHub.exe"
Write-Host "  setup:   .\installer\output\KBHub-Setup-1.0.0.exe"