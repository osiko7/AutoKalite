@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Once Kur.cmd ile Python ortamini hazirlayin.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" Scripts\sunucu.py yedek
set "kod=%errorlevel%"
pause
exit /b %kod%
