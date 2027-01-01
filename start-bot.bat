@echo off
rem Starts the bot for the main server. Double-click it, or let Windows run it at sign-in.
rem Close this window to stop the bot. A second copy refuses to start.
cd /d "%~dp0"
title Respawn HQ bot - close this window to stop it

:run
".venv\Scripts\python.exe" bot.py --target main --yes
echo.
echo The bot stopped (exit code %errorlevel%).
echo If the reason is above, fix it. The bot restarts in 30 seconds. Close this window to stop.
timeout /t 30 /nobreak >nul
goto run
