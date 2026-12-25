@echo off
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw app.py & exit /b)
where pythonw >nul 2>nul && (start "" pythonw app.py & exit /b)
echo Python bulunamadi. https://www.python.org adresinden Python 3 kurun.
pause
