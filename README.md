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

## Полезные команды и заметки

### Управление фоновым агентом в Windows (cmd)

- **Проверить, запущен ли агент в фоне:**
  ```bat
  tasklist | findstr /I "max-print-agent"
Use code with caution.

• Перезапустить агент после изменения config.yaml: bat

taskkill /F /IM max-print-agent.exe 2>nul && start "" /D "%LOCALAPPDATA%\MaxPrintBot" "%LOCALAPPDATA\(\%\MaxPrintBot\max-\)print-agent.exe"

Use code with caution.

• Остановить все процессы бота и помощников: bat

taskkill /F /IM max-print-agent.exe /IM Assistant.exe /IM SumatraPDF.exe

Use code with caution.

• Полностью удалить агент с компьютера (включая автозагрузку): bat

taskkill /F /IM max-print-agent.exe /IM Assistant.exe 2>nul

del /f /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\MaxPrintAgent.lnk" 2>nul

del /f /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Assistant.lnk" 2>nul

rmdir /s /q "%LOCALAPPDATA%\MaxPrintBot"

Use code with caution.

Команды бота в мессенджере MAX

• /start — приветствие, вывод вашего user_id и назначенного почтового ящика печати.

• /status — проверка связи с ПК, список принтеров Windows, выбранный принтер и статистика очереди.

• /retry — сбросить ошибки и повторно отправить на печать зависшие файлы (например, после добавления бумаги).

• /clear_errors — очистить список старых ошибочных задач в базе.

Примечания по совместимости

• Для работы на Windows 7 SP1 собирать max-print-agent.exe нужно через Python 3.8.10 (Python 3.10+ поддерживает только Windows 8.1/10/11).

• Для тихой печати PDF и изображений без окон в папку %LOCALAPPDATA%\MaxPrintBot\ рядом с агентом должен лежать портативный SumatraPDF.exe (версия 3.6.1 32-bit работает на Windows 7–11).

## Changelog

### [1.1.3] — 2026-12-30
- fix: совместимость IMAP с Python 3.8 и актуальный домен MAX API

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
