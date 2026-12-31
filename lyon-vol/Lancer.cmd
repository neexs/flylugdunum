@echo off
rem Lance le jeu dans une fenetre Chrome dediee, sur la carte graphique performante.
cd /d "%~dp0"
start "Serveur Lyon en vol libre" /min python serveur.py 8421
set "NAV=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%NAV%" set "NAV=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
timeout /t 2 /nobreak >nul 2>&1
start "" "%NAV%" --user-data-dir="%TEMP%\lyon-vol-navigateur" --no-first-run --force_high_performance_gpu --start-maximized --app=http://localhost:8421/
