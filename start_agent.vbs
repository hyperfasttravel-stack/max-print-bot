Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\max-print-bot"
WshShell.Run "pythonw.exe -m max_print_bot.agent", 0, False
