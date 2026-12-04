@echo off
title Crear GranPremioMonteCarlo.exe
cd /d "%~dp0"
echo ============================================================
echo   Crea GranPremioMonteCarlo.exe (no necesita Python para jugar)
echo   Tarda unos minutos y solo hay que hacerlo una vez.
echo ============================================================
set PY=python
where python >nul 2>nul
if errorlevel 1 set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Para CREAR el .exe hace falta Python en este equipo.
  echo Instalalo desde https://www.python.org/downloads/ y marca "Add Python to PATH".
  pause
  exit /b 1
)
echo Instalando PyInstaller y Pygame...
%PY% -m pip install --upgrade pyinstaller
%PY% -c "import pygame" >nul 2>nul
if errorlevel 1 ( %PY% -m pip install pygame || %PY% -m pip install pygame-ce )
rem Si cloudflared esta en esta carpeta, se mete DENTRO del .exe (modo salon por Internet)
set CF=
set EXTRA=
for %%F in (cloudflared*.exe) do set "CF=%%F"
if defined CF set EXTRA=--add-binary "%CF%;."
if defined CF echo Se incluye cloudflared dentro del .exe: el modo por Internet no necesitara nada aparte.
if not defined CF echo No hay cloudflared en esta carpeta: el .exe se crea sin el modo por Internet incluido.
echo Empaquetando el juego...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name GranPremioMonteCarlo --icon icono.ico --add-data "salon.html;." --add-data "icono.png;." %EXTRA% --exclude-module pkg_resources main.py
if errorlevel 1 (
  echo Hubo un error al crear el .exe. Revisa los mensajes de arriba.
  pause
  exit /b 1
)
copy /y "dist\GranPremioMonteCarlo.exe" "GranPremioMonteCarlo.exe" >nul
rmdir /s /q build >nul 2>nul
rmdir /s /q dist >nul 2>nul
del /q GranPremioMonteCarlo.spec >nul 2>nul
echo.
echo Listo: GranPremioMonteCarlo.exe quedo en esta carpeta.
echo Se puede copiar a cualquier computador con Windows y abrir con doble clic.
pause
