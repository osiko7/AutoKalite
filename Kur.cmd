@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto hata
".venv\Scripts\python.exe" -m pip install -r SourceCode\requirements.txt
if errorlevel 1 goto hata
".venv\Scripts\python.exe" Scripts\sunucu.py kur
if errorlevel 1 goto hata
echo Kurulum tamamlandi. Baslat.cmd ile uygulamayi acin.
pause
exit /b 0
:hata
echo Python, ODBC Driver 18 ve SQL Server Express durumunu kontrol edin.
pause
exit /b 1
