"""
GRAN PREMIO MONTE CARLO - Efectos visuales
==========================================
* Fuegos artificiales (pantalla de resultados).
* Flashes de los fotógrafos en la tribuna (llegada de la carrera).
* Luz de "reflector" para presentar a cada caballo.

Los brillos se dibujan con mezcla aditiva (BLEND_ADD): la luz se SUMA a lo que
hay debajo, como en la vida real, y por eso se ven luminosos.
"""

from __future__ import annotations

import math
import random

import pygame

import ui

COLORES_FUEGO = [(255, 200, 70), (255, 90, 90), (90, 200, 255), (130, 255, 150),
                 (220, 130, 255), (255, 255, 255)]

_cache_brillos: dict = {}


def brillo(radio: int, color, intensidad: float = 1.0) -> pygame.Surface:
    """Círculo de luz que se desvanece hacia el borde (para mezclar con BLEND_ADD)."""
    nivel = max(1, min(8, int(round(intensidad * 8))))
    clave = (radio, tuple(color), nivel)
    s = _cache_brillos.get(clave)
    if s is None:
        k_int = nivel / 8
        s = pygame.Surface((radio * 2, radio * 2))
        s.fill((0, 0, 0))
        for r in range(radio, 0, -1):
            k = (1 - r / radio) ** 1.8 * k_int
            pygame.draw.circle(s, (int(color[0] * k), int(color[1] * k), int(color[2] * k)), (radio, radio), r)
        _cache_brillos[clave] = s
    return s


def luz(surf, centro, radio, color, intensidad=1.0):
    s = brillo(int(radio), color, intensidad)
    surf.blit(s, (centro[0] - radio, centro[1] - radio), special_flags=pygame.BLEND_ADD)


# ---------------------------------------------------------------------------
# FUEGOS ARTIFICIALES
# ---------------------------------------------------------------------------

class Fuegos:
    """Cohetes que suben y explotan en chispas que caen con la gravedad."""

    GRAVEDAD = 150.0

    def __init__(self, zona=(60, 60, ui.ANCHO - 120, 330), suelo=ui.ALTO + 10):
        self.zona = pygame.Rect(zona)          # donde explotan
        self.suelo = suelo                     # desde donde salen
        self.cohetes = []                      # [x, y, vx, vy, y_explota, color]
        self.chispas = []                      # [x, y, vx, vy, vida, vida_max, color]
        self.rng = random.Random()
        self.reloj = 0.0
        self.estallidos = 0                    # la escena lo usa para tocar el sonido
        self.lanzados = 0

    def lanzar(self, x=None, color=None):
        r = self.rng
        x = r.uniform(self.zona.left, self.zona.right) if x is None else x
        y_exp = r.uniform(self.zona.top, self.zona.bottom)
        vy = -math.sqrt(2 * self.GRAVEDAD * 0.35 * (self.suelo - y_exp)) - 260
        self.cohetes.append([x + r.uniform(-30, 30), self.suelo, r.uniform(-25, 25), vy, y_exp,
                             color or r.choice(COLORES_FUEGO)])
        self.lanzados += 1

    def _explotar(self, x, y, color):
        r = self.rng
        n = r.randint(55, 85)
        rapidez = r.uniform(150, 230)
        anillo = r.random() < 0.35                       # algunas explotan en anillo perfecto
        segundo = r.choice(COLORES_FUEGO) if r.random() < 0.4 else color
        for k in range(n):
            ang = 2 * math.pi * k / n + r.uniform(-0.05, 0.05)
            v = rapidez * (1.0 if anillo else r.uniform(0.35, 1.0))
            vida = r.uniform(1.1, 1.8)
            self.chispas.append([x, y, math.cos(ang) * v, math.sin(ang) * v, vida, vida,
                                 color if k % 3 else segundo])
        self.estallidos += 1

    def actualizar(self, dt, por_segundo=0.0):
        """por_segundo: cuántos cohetes se lanzan solos cada segundo (0 = ninguno)."""
        self.reloj += dt
        if por_segundo > 0 and self.rng.random() < dt * por_segundo:
            self.lanzar()
        vivos = []
        for c in self.cohetes:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[3] += self.GRAVEDAD * 0.35 * dt
            if c[1] <= c[4] or c[3] >= 0:
                self._explotar(c[0], c[1], c[5])
            else:
                vivos.append(c)
        self.cohetes = vivos
        resistencia = math.exp(-1.6 * dt)
        quedan = []
        for p in self.chispas:
            p[2] *= resistencia
            p[3] = p[3] * resistencia + self.GRAVEDAD * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] > 0:
                quedan.append(p)
        self.chispas = quedan

    def dibujar(self, surf):
        for x, y, vx, vy, _, color in self.cohetes:
            luz(surf, (int(x), int(y)), 9, color, 0.9)
            pygame.draw.line(surf, (255, 230, 170), (x, y), (x - vx * 0.04, y - vy * 0.04), 2)
        for x, y, vx, vy, vida, vida_max, color in self.chispas:
            k = vida / vida_max
            parpadeo = 0.75 + 0.25 * math.sin(vida * 40 + x)
            luz(surf, (int(x), int(y)), 7, color, k * parpadeo)
            if k > 0.5:
                pygame.draw.line(surf, color, (x, y), (x - vx * 0.03, y - vy * 0.03), 2)

    @property
    def activos(self) -> bool:
        return bool(self.cohetes or self.chispas)


# ---------------------------------------------------------------------------
# FLASHES DE LOS FOTÓGRAFOS
# ---------------------------------------------------------------------------

class Flashes:
    """Destellos blancos en la tribuna, como cámaras disparando."""

    def __init__(self, zona=(0, 228, ui.ANCHO, 100)):
        self.zona = pygame.Rect(zona)
        self.lista = []                        # [x, y, vida]
        self.rng = random.Random()
        self.disparos = 0

    def actualizar(self, dt, por_segundo):
        if por_segundo > 0:
            # varias cámaras por cuadro si la tasa es alta
            esperados = dt * por_segundo
            while esperados > 0:
                if self.rng.random() < min(1.0, esperados):
                    self.lista.append([self.rng.uniform(self.zona.left, self.zona.right),
                                       self.rng.uniform(self.zona.top, self.zona.bottom), 0.16])
                    self.disparos += 1
                esperados -= 1
        for f in self.lista:
            f[2] -= dt
        self.lista = [f for f in self.lista if f[2] > 0]

    def dibujar(self, surf):
        for x, y, vida in self.lista:
            k = vida / 0.16
            luz(surf, (int(x), int(y)), 34, (255, 255, 240), k)
            largo = 18 * k
            pygame.draw.line(surf, (255, 255, 255), (x - largo, y), (x + largo, y), 2)
            pygame.draw.line(surf, (255, 255, 255), (x, y - largo * 0.7), (x, y + largo * 0.7), 2)
