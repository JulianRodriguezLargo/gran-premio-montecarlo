"""
GRAN PREMIO MONTE CARLO - Elementos de interfaz
===============================================
Textos, paneles, botones y gráficas que usan todas las pantallas.
Todo el juego se dibuja en un lienzo de 1280 x 720 que luego se ajusta
al tamaño de la ventana.
"""

from __future__ import annotations

import math

import pygame

ANCHO, ALTO = 1280, 720

# Paleta de colores
FONDO = (13, 19, 35)
PANEL = (23, 32, 56)
PANEL2 = (34, 46, 78)
BORDE = (62, 78, 122)
ORO = (245, 196, 66)
BLANCO = (245, 246, 250)
GRIS = (164, 174, 196)
GRIS_OSCURO = (104, 114, 140)
VERDE = (52, 211, 153)
ROJO = (248, 113, 113)
AZUL = (96, 165, 250)
NEGRO = (8, 10, 16)

_fuentes: dict = {}
_cache_texto: dict = {}
_cache_panel: dict = {}


def fuente(tam: int) -> pygame.font.Font:
    """Fuente incluida con Pygame (igual en Windows, Mac y Linux)."""
    f = _fuentes.get(tam)
    if f is None:
        f = pygame.font.Font(None, tam)
        _fuentes[tam] = f
    return f


def render(texto: str, tam: int = 24, color=BLANCO) -> pygame.Surface:
    """Texto convertido en imagen (con memoria para no repetir trabajo)."""
    clave = (texto, tam, color)
    img = _cache_texto.get(clave)
    if img is None:
        if len(_cache_texto) > 2500:
            _cache_texto.clear()
        img = fuente(tam).render(texto, True, color)
        _cache_texto[clave] = img
    return img


def texto(surf, cadena, pos, tam=24, color=BLANCO, ancla="topleft", sombra=None, max_ancho=None):
    """
    Escribe un texto. `ancla` indica qué punto del texto queda en `pos`
    (topleft, center, midtop, topright, midleft, midright, midbottom...).
    Si se da `max_ancho`, el texto se achica hasta caber.
    """
    cadena = str(cadena)
    img = render(cadena, tam, color)
    while max_ancho and img.get_width() > max_ancho and tam > 12:
        tam -= 1
        img = render(cadena, tam, color)
    rect = img.get_rect(**{ancla: pos})
    if sombra:
        surf.blit(render(cadena, tam, sombra), rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def envolver(cadena: str, tam: int, ancho: int) -> list:
    """Parte un texto en varias líneas para que quepa en `ancho` píxeles."""
    f = fuente(tam)
    lineas = []
    for parrafo in cadena.split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = palabra if not actual else actual + " " + palabra
            if f.size(prueba)[0] <= ancho or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas


def parrafo(surf, cadena, pos, tam=22, color=BLANCO, ancho=400, interlineado=1.25, max_lineas=None):
    """Escribe un texto de varias líneas. Devuelve la coordenada y final."""
    x, y = pos
    lineas = envolver(cadena, tam, ancho)
    if max_lineas:
        lineas = lineas[:max_lineas]
    salto = int(fuente(tam).get_height() * interlineado)
    for linea in lineas:
        surf.blit(render(linea, tam, color), (x, y))
        y += salto
    return y


def panel(surf, rect, color=PANEL, borde=None, radio=12, alfa=None, grosor=2):
    """Rectángulo redondeado; con `alfa` (0-255) se dibuja translúcido."""
    rect = pygame.Rect(rect)
    if alfa is None:
        pygame.draw.rect(surf, color, rect, border_radius=radio)
    else:
        clave = (rect.size, color, alfa, radio)
        img = _cache_panel.get(clave)
        if img is None:
            if len(_cache_panel) > 300:
                _cache_panel.clear()
            img = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(img, color + (alfa,), img.get_rect(), border_radius=radio)
            _cache_panel[clave] = img
        surf.blit(img, rect.topleft)
    if borde:
        pygame.draw.rect(surf, borde, rect, grosor, border_radius=radio)


def barra(surf, rect, fraccion, color, fondo=PANEL2, radio=5):
    """Barra de progreso."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, fondo, rect, border_radius=radio)
    fraccion = max(0.0, min(1.0, fraccion))
    if fraccion > 0:
        lleno = pygame.Rect(rect.x, rect.y, max(radio, int(rect.w * fraccion)), rect.h)
        pygame.draw.rect(surf, color, lleno, border_radius=radio)


def miles(n) -> str:
    """12345 -> '12.345' (separador de miles con punto)."""
    return f"{int(round(n)):,}".replace(",", ".")


def porcentaje(p: float, decimales: int = 1) -> str:
    return f"{p * 100:.{decimales}f} %".replace(".", ",")


def decimal(x: float, decimales: int = 2) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


class Boton:
    """Botón con texto. `accion` es la función que se llama al hacer clic."""

    ESTILOS = {
        "primario": (ORO, (255, 220, 110), (40, 30, 10)),
        "secundario": (PANEL2, (52, 68, 110), BLANCO),
        "verde": ((22, 163, 74), (34, 197, 94), BLANCO),
        "rojo": ((185, 60, 60), (220, 80, 80), BLANCO),
        "opcion": (PANEL2, (52, 68, 110), GRIS),
    }

    def __init__(self, rect, etiqueta, accion=None, estilo="secundario", tam=24, dato=None):
        self.rect = pygame.Rect(rect)
        self.etiqueta = etiqueta
        self.accion = accion
        self.estilo = estilo
        self.tam = tam
        self.dato = dato
        self.activo = False       # para botones de opción (seleccionado)
        self.habilitado = True
        self.visible = True

    def dibujar(self, surf, raton):
        if not self.visible:
            return
        base, encima, tinta = self.ESTILOS[self.estilo]
        sobre = self.habilitado and self.rect.collidepoint(raton)
        color = encima if sobre else base
        borde = None
        if self.estilo == "opcion" and self.activo:
            color, tinta, borde = (64, 54, 20), ORO, ORO
        if not self.habilitado:
            color, tinta = (40, 46, 62), GRIS_OSCURO
        pygame.draw.rect(surf, (0, 0, 0), self.rect.move(0, 3), border_radius=10)
        pygame.draw.rect(surf, color, self.rect, border_radius=10)
        if borde:
            pygame.draw.rect(surf, borde, self.rect, 2, border_radius=10)
        texto(surf, self.etiqueta, self.rect.center, self.tam, tinta, "center",
              max_ancho=self.rect.w - 12)

    def clic(self, pos) -> bool:
        """Devuelve True si el clic cayó en el botón (y ejecuta su acción)."""
        if self.visible and self.habilitado and self.rect.collidepoint(pos):
            if self.accion:
                self.accion(self) if self.dato is not None else self.accion()
            return True
        return False


# ---------------------------------------------------------------------------
# GRÁFICAS
# ---------------------------------------------------------------------------

def ejes(surf, rect, y_min, y_max, marcas_y, formato=lambda v: f"{v:g}", titulo_y="", titulo_x=""):
    """Dibuja el marco de una gráfica con líneas de referencia horizontales."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, (17, 24, 44), rect)
    for v in marcas_y:
        y = rect.bottom - (v - y_min) / (y_max - y_min) * rect.h
        pygame.draw.line(surf, (40, 52, 84), (rect.x, y), (rect.right, y), 1)
        texto(surf, formato(v), (rect.x - 8, y), 18, GRIS, "midright")
    pygame.draw.rect(surf, BORDE, rect, 1)
    if titulo_y:
        img = pygame.transform.rotate(render(titulo_y, 18, GRIS), 90)
        surf.blit(img, img.get_rect(center=(rect.x - 58, rect.centery)))
    if titulo_x:
        texto(surf, titulo_x, (rect.centerx, rect.bottom + 26), 18, GRIS, "midtop")


def linea(surf, color, puntos, grosor=2):
    """Línea quebrada; ignora listas con menos de dos puntos."""
    if len(puntos) >= 2:
        pygame.draw.lines(surf, color, False, puntos, grosor)


def marcas_bonitas(maximo: float, n: int = 5) -> list:
    """Valores 'redondos' para las marcas de un eje que va de 0 a `maximo`."""
    if maximo <= 0:
        return [0.0]
    bruto = maximo / n
    potencia = 10 ** math.floor(math.log10(bruto))
    for m in (1, 2, 2.5, 5, 10):
        if bruto <= m * potencia:
            paso = m * potencia
            break
    marcas = []
    v = 0.0
    while v <= maximo * 1.0001:
        marcas.append(round(v, 10))
        v += paso
    return marcas
