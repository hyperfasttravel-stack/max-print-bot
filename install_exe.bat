@echo off
chcp 65001 > nul
title Установка MAX Print Agent

set "TARGET_DIR=%LOCALAPPDATA%\MaxPrintBot"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"

echo [1/3] Копирование файлов в %TARGET_DIR%...
if not exist "%TARGET_DIR%" mkdir "%TARGET_DIR%"
taskkill /F /IM max-print-agent.exe > nul 2>&1
copy /Y "%~dp0max-print-agent.exe" "%TARGET_DIR%\max-print-agent.exe" > nul
if not exist "%TARGET_DIR%\config.yaml" (
    copy /Y "%~dp0config.yaml" "%TARGET_DIR%\config.yaml" > nul
)

echo [2/3] Добавление в автозагрузку текущего пользователя...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP_DIR%\MaxPrintAgent.lnk'); $s.TargetPath = '%TARGET_DIR%\max-print-agent.exe'; $s.WorkingDirectory = '%TARGET_DIR%'; $s.Save()"

echo [3/3] Запуск агента...
start "" /D "%TARGET_DIR%" "%TARGET_DIR%\max-print-agent.exe"

echo.
echo Готово! Агент установлен в %TARGET_DIR% и добавлен в автозагрузку.
echo Отредактируйте имя принтера в %TARGET_DIR%\config.yaml при необходимости.
pause
