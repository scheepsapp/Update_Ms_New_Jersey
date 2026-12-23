@echo off
cd /d "%~dp0"
echo MS New Jersey Updater wordt gebouwd...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol='Tls12'; if (-not (Get-Module -ListAvailable ps2exe)) { Install-PackageProvider NuGet -Scope CurrentUser -Force | Out-Null; Install-Module ps2exe -Scope CurrentUser -Force }; $p=@{inputFile='MS_New_Jersey_Updater.ps1'; outputFile='MS_New_Jersey_Updater.exe'; noConsole=$true; STA=$true; requireAdmin=$true; title='MS New Jersey Updater'}; if (Test-Path 'app.ico') { $p.iconFile='app.ico' }; Invoke-ps2exe @p"
echo.
if exist MS_New_Jersey_Updater.exe (echo Klaar: MS_New_Jersey_Updater.exe) else (echo Bouwen is mislukt, zie de melding hierboven.)
pause
