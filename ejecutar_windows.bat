@echo off
title Gran Premio Monte Carlo
cd /d "%~dp0"
set PY=python
where python >nul 2>nul
if errorlevel 1 set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo No se encontro Python en este equipo.
  echo Instalalo desde https://www.python.org/downloads/ y marca la casilla "Add Python to PATH".
  pause
  exit /b 1
)
%PY% -c "import pygame" >nul 2>nul
if errorlevel 1 (
  echo Instalando Pygame por primera vez. Espera un momento...
  %PY% -m pip install pygame || %PY% -m pip install pygame-ce
)
%PY% main.py
if errorlevel 1 pause
