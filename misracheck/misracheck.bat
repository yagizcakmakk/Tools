@echo off
rem misracheck grafik arayuzu / graphical interface
cd /d "%~dp0"
where py >nul 2>nul && (py -3 misracheck.py gui & goto end)
where python >nul 2>nul && (python misracheck.py gui & goto end)
echo Python 3.7 ya da ustu bulunamadi. https://www.python.org adresinden kurun.
echo Python 3.7 or newer was not found.
pause
:end
if errorlevel 1 pause
