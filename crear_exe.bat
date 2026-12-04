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
echo Empaquetando el juego...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name GranPremioMonteCarlo --icon icono.ico --add-data "salon.html;." --add-data "icono.png;." --exclude-module pkg_resources main.py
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
