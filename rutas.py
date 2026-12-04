"""
GRAN PREMIO MONTE CARLO - Rutas de archivos
===========================================
El juego puede ejecutarse de dos formas:
  * como programa de Python (python main.py, o el lanzador .bat), o
  * como GranPremioMonteCarlo.exe, hecho con PyInstaller.

En el .exe, el código y los archivos internos (salon.html) se descomprimen en
una carpeta temporal que se borra al cerrar el programa. Por eso los resultados
(informes, tablas para Excel) se guardan junto al .exe, nunca en esa carpeta.
"""

import os
import sys

CONGELADO = getattr(sys, "frozen", False)          # True cuando corre como .exe


def carpeta_programa() -> str:
    """Carpeta donde está el juego: la del .exe o la de los archivos .py."""
    if CONGELADO:
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def recurso(nombre: str) -> str:
    """Ruta de un archivo que viaja dentro del programa (por ejemplo salon.html)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre)


def carpeta_resultados() -> str:
    """Carpeta 'resultados', junto al juego o al .exe."""
    return os.path.join(carpeta_programa(), "resultados")
