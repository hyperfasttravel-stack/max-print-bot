![Tests](https://github.com/hyperfasttravel-stack/max-print-bot/actions/workflows/tests.yml/badge.svg)

# max-print-bot

Проект max-print-bot

## Стек

- Python 3.12+
- pyyaml
- pillow
- reportlab
- pytest

## Функционал

- Конфигурация через YAML и переменные окружения
- Автоматическая установка зависимостей и автозапуск (install.bat)
- Модуль `index.py`
- Модуль `main.py`
- Модуль `max_print_bot/__init__.py`
- Модуль `max_print_bot/agent.py`
- Модуль `max_print_bot/bot.py`
- Модуль `max_print_bot/config.py`
- Модуль `max_print_bot/db.py`
- Модуль `max_print_bot/logger.py`

## Установка и запуск

```bash
git clone https://github.com/hyperfasttravel-stack/max-print-bot.git
cd max-print-bot
copy config.example.yaml config.yaml
install.bat
```

## Использование

```bash
python -m max_print_bot.agent
python -m run_agent
python -m server
python -m pytest -v
```

## Полезные команды
    Запуск из исходников:
    python -m max_print_bot.agent
  
    Проверка, запущен ли фоновый агент:
    tasklist | findstr /I \"max-print-agent\
    
    Перезапуск после правки config.yaml:
    "taskkill /F /IM max-print-agent.exe && start \"\" /D \"%LOCALAPPDATA%\\MaxPrintBot\" \"%LOCALAPPDATA%\\MaxPrintBot\\max-print-agent.exe\
   
    Остановка всех процессов:
    taskkill /F /IM max-print-agent.exe /IM Assistant.exe /IM SumatraPDF.exe
    
    Полное удаление с ПК (включая автозагрузку):
    taskkill /F /IM max-print-agent.exe /IM Assistant.exe & del /f /q \"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup\\MaxPrintAgent.lnk\" & rmdir /s /q \"%LOCALAPPDATA%\\MaxPrintBot\



## Changelog

### [1.1.2] — 2026-12-25
- fix: совместимость с Windows 7 (Python 3.8) и печать через SumatraPDF

### [1.1.1] — 2026-12-25
- feat: маршрутизация по user_id (routes) и чтение принтеров через реестр Windows

### [1.1.0] — 2026-12-24
- feat: добавлена сборка в exe, автозапуск Ассистента и установщик install_exe.bat

### [1.0.3] — 2026-12-24
- fix: скрыто моргание консоли и добавлено чтение принтеров через реестр Windows

### [1.0.2] — 2026-12-24
- fix: safe config import when config.yaml is absent in CI

### [1.0.1] — 2026-12-24
- Что изменилось в этой версии

### [1.0.0] — 2026-12-24
- Первый релиз бота печати для MAX



Полный список — в [CHANGELOG.md](./CHANGELOG.md).

## Лицензия

MIT — см. [LICENSE](./LICENSE). Подробности — в [TESTING.md](./TESTING.md).
