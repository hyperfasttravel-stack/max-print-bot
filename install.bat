@echo off
chcp 65001 > nul
title Установка MAX Print Bot

echo [1/4] Проверка Python...
python --version > nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден! Установите Python с сайта python.org (с галочкой Add Python to PATH).
    pause
    exit /b 1
)

echo [2/4] Установка библиотек (pyyaml, pillow, reportlab)...
python -m pip install --upgrade pip > nul
python -m pip install pyyaml pillow reportlab
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить библиотеки. Проверьте интернет.
    pause
    exit /b 1
)

echo [3/4] Создание start_agent.vbs с путём %~dp0...
set "WORK_DIR=%~dp0"
if "%WORK_DIR:~-1%"=="\" set "WORK_DIR=%WORK_DIR:~0,-1%"

(
echo Set WshShell = CreateObject^("WScript.Shell"^)
echo WshShell.CurrentDirectory = "%WORK_DIR%"
echo WshShell.Run "pythonw.exe -m max_print_bot.agent", 0, False
) > "%WORK_DIR%\start_agent.vbs"

echo [4/4] Добавление в автозагрузку и запуск в фоне...
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
copy /Y "%WORK_DIR%\start_agent.vbs" "%STARTUP%\start_agent.vbs" > nul
wscript.exe "%WORK_DIR%\start_agent.vbs"

echo.
echo ====================================================
echo Установка завершена! Бот запущен в фоне.
echo Проверьте имя принтера в файле config.yaml.
echo ====================================================
pause
