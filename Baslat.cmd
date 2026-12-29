@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto hata
".venv\Scripts\python.exe" Scripts\sunucu.py kontrol
if errorlevel 1 goto hata
echo Tarayicida http://127.0.0.1:8002 adresini acin. Durdurmak icin Ctrl+C kullanin.
".venv\Scripts\python.exe" -m uvicorn SourceCode.panel:app --host 127.0.0.1 --port 8002
if errorlevel 1 goto hata
exit /b 0
:hata
echo Kur.cmd dosyasini ve varsa 8002 portunu kullanan eski pencereyi kontrol edin.
pause
exit /b 1
