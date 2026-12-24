@echo off
title Install MAX Print Agent + Assistant

set "TARGET_DIR=%LOCALAPPDATA%\MaxPrintBot"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"

echo [1/4] Copying files to %TARGET_DIR%...
if not exist "%TARGET_DIR%" mkdir "%TARGET_DIR%"
taskkill /F /IM max-print-agent.exe > nul 2>&1
copy /Y "%~dp0max-print-agent.exe" "%TARGET_DIR%\max-print-agent.exe" > nul
if not exist "%TARGET_DIR%\config.yaml" (
    copy /Y "%~dp0config.yaml" "%TARGET_DIR%\config.yaml" > nul
)

echo [2/4] Starting max-print-agent.exe...
powershell -NoProfile -WindowStyle Hidden -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP_DIR%\MaxPrintAgent.lnk'); $s.TargetPath = '%TARGET_DIR%\max-print-agent.exe'; $s.WorkingDirectory = '%TARGET_DIR%'; $s.Save()"
explorer.exe "%TARGET_DIR%\max-print-agent.exe"

if exist "%~dp0Assistant.exe" (
    echo [3/4] Installing and starting Assistant.exe...
    taskkill /F /IM Assistant.exe > nul 2>&1
    copy /Y "%~dp0Assistant.exe" "%TARGET_DIR%\Assistant.exe" > nul
    powershell -NoProfile -WindowStyle Hidden -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP_DIR%\Assistant.lnk'); $s.TargetPath = '%TARGET_DIR%\Assistant.exe'; $s.WorkingDirectory = '%TARGET_DIR%'; $s.Save()"
    explorer.exe "%TARGET_DIR%\Assistant.exe"
) else (
    echo [3/4] Assistant.exe not found!
)

echo [4/4] Done! Set permanent password in Assistant window.
pause
