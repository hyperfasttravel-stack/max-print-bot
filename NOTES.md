markdown
### Управление фоновым агентом в Windows (cmd)

- **Проверить, запущен ли агент в фоне:**
  ```bat
  tasklist | findstr /I "max-print-agent"
Use code with caution.
• Перезапустить агент после изменения config.yaml:bat
taskkill /F /IM max-print-agent.exe 2>nul && start "" /D "%LOCALAPPDATA%\MaxPrintBot" "%LOCALAPPDATA\(\%\MaxPrintBot\max-\)print-agent.exe"
Use code with caution.
• Остановить все процессы бота и помощников:bat
taskkill /F /IM max-print-agent.exe /IM Assistant.exe /IM SumatraPDF.exe
Use code with caution.
• Полностью удалить агент с компьютера (включая автозагрузку):bat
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