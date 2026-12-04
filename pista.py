"""
GRAN PREMIO MONTE CARLO - La pista (parte gráfica de la carrera)
================================================================
Dibuja el hipódromo: cielo, colinas, tribunas, pista, meta, caballos, polvo
y lluvia. La cámara sigue al líder y se aleja cuando el pelotón se estira.

Esta clase solo DIBUJA. Las posiciones de los caballos vienen del motor de
simulación (simulacion.py).
"""

from __future__ import annotations

import math
import random

import pygame

import arte
import efectos
import ui

N_CARRILES = 6
CARRIL_Y = [458 + 41 * i for i in range(N_CARRILES)]        # línea de los cascos
ESCALA_CARRIL = [0.80 + 0.04 * i for i in range(N_CARRILES)]  # los de atrás, más pequeños
Y_HORIZONTE = 362
Y_PISTA = 398
Y_BARANDA = 698
# La pista se ve "en diagonal": lo que está más lejos (arriba) se corre a la
# derecha. Así los caballos no se tapan entre sí cuando van parejos.
SESGO = 0.45
Y_CENTRO = (CARRIL_Y[0] + CARRIL_Y[-1]) / 2


def sesgo(y: float) -> float:
    """Corrimiento horizontal (en píxeles) de un punto de la pista según su altura."""
    return (Y_CENTRO - y) * SESGO


def _suave(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Pista:
    def __init__(self, caballos, sprites, distancia=1000, clima="seco"):
        self.caballos = caballos
        self.sprites = sprites           # un SpriteCaballo por carril
        self._fondos = {}
        self._puntos = {}
        self._reflector = None
        self.configurar(distancia, clima)

    # ------------------------------------------------------------------
    def _crear_fondos(self, clima):
        rng = random.Random(11)
        fondo = {
            "cielo": arte.crear_cielo(clima, ui.ANCHO, Y_HORIZONTE + 4),
            "colinas": arte.crear_colinas(clima),
            "tribuna": [arte.crear_tribuna(0, clima), arte.crear_tribuna(1, clima)],
            "nubes": [arte.crear_nube(rng, clima) for _ in range(6)],
        }
        sol = pygame.Surface((220, 220), pygame.SRCALPHA)
        for r, a in ((108, 26), (86, 44), (66, 80)):
            pygame.draw.circle(sol, (255, 244, 190, a), (110, 110), r)
        pygame.draw.circle(sol, (255, 238, 150), (110, 110), 48)
        fondo["sol"] = sol.convert_alpha()
        velo = pygame.Surface((ui.ANCHO, ui.ALTO), pygame.SRCALPHA)
        velo.fill((20, 30, 56, 62))
        fondo["velo"] = velo.convert_alpha()
        return fondo

    def configurar(self, distancia, clima):
        """Prepara la pista para una carrera nueva."""
        self.techo_rotulo = 0          # altura mínima del rótulo "TU APUESTA" (ver dibujar_caballos)
        self.conteo = None             # modo salón: cuántas personas apostaron a cada caballo
        self.foco = None               # caballo iluminado por el reflector (presentación)
        self.distancia = distancia
        self.clima = clima
        if clima not in self._fondos:
            self._fondos[clima] = self._crear_fondos(clima)
        self.fondo = self._fondos[clima]
        self.cam = 0.0            # metro de la pista que sigue la cámara
        self.escala = 11.0        # píxeles por metro (zoom)
        self.ancla = 520.0        # posición en pantalla del punto que sigue la cámara
        self.desplaz = 0.0        # píxeles recorridos (para mover el fondo)
        self.t = 0.0
        self.emocion = 0.0        # 0..1: qué tan animado está el público
        rng = random.Random(3)
        self.nubes = [[rng.uniform(0, ui.ANCHO + 300), rng.uniform(16, 150), rng.uniform(4, 12), n]
                      for n in range(6)]
        self.gotas = [[rng.uniform(0, ui.ANCHO), rng.uniform(0, ui.ALTO), rng.uniform(700, 1000)]
                      for _ in range(150)] if clima == "lluvia" else []
        self.polvo = []
        self.rng = random.Random()
        self.paso_letrero = 50 if distancia <= 400 else 100

    # ------------------------------------------------------------------
    def sx(self, x: float) -> float:
        """Convierte un metro de la pista en una coordenada x de la pantalla."""
        return self.ancla + (x - self.cam) * self.escala

    def x_meta(self, y: float) -> float:
        """Coordenada x de la línea de meta a la altura y (la línea es diagonal)."""
        return self.sx(self.distancia) + sesgo(y)

    def _rango_visible(self):
        """Metros de pista que se alcanzan a ver (con margen por la diagonal)."""
        margen = 130 / self.escala
        izq = self.cam - self.ancla / self.escala - margen
        der = self.cam + (ui.ANCHO - self.ancla) / self.escala + margen
        return izq, der

    def enfocar(self, xs):
        """Coloca la cámara de inmediato (sin transición)."""
        lider = max(xs)
        self.cam = min(lider, self.distancia + 2.0)
        self.ancla = 520 + 380 * _suave(lider / 70.0)
        sep = min(lider, self.distancia + 12) - min(xs)
        self.escala = max(3.0, min(11.0, (self.ancla - 170) / max(sep + 3.0, 1.0)))

    def actualizar(self, dt, xs, velocidades=None):
        """Mueve la cámara, las nubes, la lluvia y el polvo."""
        self.t += dt
        lider = max(xs)
        ultimo = min(xs)
        obj_cam = min(lider, self.distancia + 2.0)
        obj_ancla = 520 + 380 * _suave(lider / 70.0)
        sep = min(lider, self.distancia + 12) - ultimo
        obj_escala = max(3.0, min(11.0, (obj_ancla - 170) / max(sep + 3.0, 1.0)))
        previo = self.cam
        self.cam += (obj_cam - self.cam) * (1 - math.exp(-dt * 9.0))
        self.ancla += (obj_ancla - self.ancla) * (1 - math.exp(-dt * 2.5))
        self.escala += (obj_escala - self.escala) * (1 - math.exp(-dt * 1.8))
        self.desplaz += (self.cam - previo) * self.escala

        for nube in self.nubes:
            nube[0] -= nube[2] * dt
            if nube[0] < -300:
                nube[0] = ui.ANCHO + 40
        for g in self.gotas:
            g[1] += g[2] * dt
            g[0] -= g[2] * 0.22 * dt
            if g[1] > ui.ALTO:
                g[1] = -20
                g[0] = self.rng.uniform(0, ui.ANCHO + 200)

        # polvo (o barro) que levantan los cascos
        if velocidades:
            for i, v in enumerate(velocidades):
                if v > 2.0 and self.rng.random() < dt * 16:
                    atras = 118 * ESCALA_CARRIL[i] / self.escala
                    self.polvo.append([xs[i] - atras + self.rng.uniform(-0.6, 0.6),
                                       CARRIL_Y[i] - 3, self.rng.uniform(-30, -8),
                                       0.0, self.rng.uniform(0.35, 0.7), i])
        vivos = []
        for p in self.polvo:
            p[3] += dt
            if p[3] < p[4]:
                p[1] += p[2] * dt
                vivos.append(p)
        self.polvo = vivos[-140:]

    # ------------------------------------------------------------------
    def _mosaico(self, surf, img, desplazamiento, y):
        ancho = img.get_width()
        x = -(desplazamiento % ancho)
        while x < ui.ANCHO:
            surf.blit(img, (x, y))
            x += ancho

    def _punto_polvo(self, radio, alfa, color):
        clave = (radio, alfa, color)
        img = self._puntos.get(clave)
        if img is None:
            img = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
            pygame.draw.circle(img, color + (alfa,), (radio, radio), radio)
            self._puntos[clave] = img
        return img

    def dibujar_fondo(self, surf):
        f = self.fondo
        lluvia = self.clima == "lluvia"
        surf.blit(f["cielo"], (0, 0))
        if not lluvia:
            surf.blit(f["sol"], (960, -10))
        for x, y, _, n in self.nubes:
            surf.blit(f["nubes"][n], (x - 280, y))
        self._mosaico(surf, f["colinas"], self.desplaz * 0.06, Y_HORIZONTE - 146)
        periodo = 0.22 if self.emocion > 0.6 else (0.4 if self.emocion > 0.25 else 0.8)
        variante = int(self.t / periodo) % 2
        self._mosaico(surf, f["tribuna"][variante], self.desplaz * 0.32 + 300, Y_HORIZONTE - 172)

        # césped y pista
        cesped = (70, 150, 72) if not lluvia else (62, 112, 76)
        tierra = (198, 156, 110) if not lluvia else (134, 106, 84)
        tierra2 = (188, 146, 100) if not lluvia else (124, 98, 78)
        pygame.draw.rect(surf, cesped, (0, Y_HORIZONTE + 18, ui.ANCHO, Y_PISTA - Y_HORIZONTE - 18))
        pygame.draw.rect(surf, tierra, (0, Y_PISTA, ui.ANCHO, Y_BARANDA - Y_PISTA + 6))
        pygame.draw.rect(surf, cesped, (0, Y_BARANDA + 6, ui.ANCHO, ui.ALTO - Y_BARANDA - 6))

        # franjas de la pista cada 10 metros: dan sensación de velocidad
        izq, der = self._rango_visible()
        y_ab = Y_BARANDA + 6
        s_arr, s_ab = sesgo(Y_PISTA), sesgo(y_ab)
        banda = 10.0
        k = math.floor(izq / (2 * banda))
        while k * 2 * banda < der:
            x0 = self.sx(k * 2 * banda)
            ancho = banda * self.escala + 1
            pygame.draw.polygon(surf, tierra2, [(x0 + s_arr, Y_PISTA), (x0 + ancho + s_arr, Y_PISTA),
                                                (x0 + ancho + s_ab, y_ab), (x0 + s_ab, y_ab)])
            k += 1
        if lluvia:  # charcos
            for n in range(int(izq // 37) - 1, int(der // 37) + 2):
                cy = Y_PISTA + 30 + (n * 97) % 250
                cx = self.sx(n * 37 + 9) + sesgo(cy)
                pygame.draw.ellipse(surf, (112, 124, 140), (cx, cy, 5.2 * self.escala + 30, 12))

        # baranda del fondo con postes y letreros de distancia
        s_fondo = sesgo(Y_PISTA - 4)
        paso_poste = 5.0 if self.escala > 5.5 else 10.0
        n = math.floor(izq / paso_poste)
        while n * paso_poste < der:
            x = self.sx(n * paso_poste) + s_fondo
            pygame.draw.rect(surf, (226, 226, 232), (x - 2, Y_PISTA - 14, 4, 16))
            n += 1
        pygame.draw.rect(surf, (246, 246, 250), (0, Y_PISTA - 16, ui.ANCHO, 5))

        paso = self.paso_letrero
        n = max(1, math.floor((self.distancia - der) / paso))
        while True:
            restante = n * paso
            xw = self.distancia - restante
            if xw < izq - 5 or xw < 15:
                break
            if xw <= der + 5:
                x = self.sx(xw) + s_fondo
                pygame.draw.rect(surf, (90, 90, 100), (x - 2, Y_PISTA - 48, 4, 36))
                ui.panel(surf, (x - 34, Y_PISTA - 70, 68, 26), (250, 250, 250), (60, 60, 70), 5)
                ui.texto(surf, f"{restante} m", (x, Y_PISTA - 57), 22, (30, 30, 40), "center")
            n += 1

        # partidor (salida): una viga diagonal sobre la pista
        x0 = self.sx(0)
        if -160 < x0 < ui.ANCHO + 160:
            a, b = x0 + sesgo(Y_PISTA - 8) + 10, x0 + sesgo(y_ab) + 10
            pygame.draw.polygon(surf, (22, 80, 52), [(a, Y_PISTA - 8), (a + 13, Y_PISTA - 8), (b + 13, y_ab), (b, y_ab)])
            pygame.draw.polygon(surf, (40, 132, 86), [(a, Y_PISTA - 8), (a + 5, Y_PISTA - 8), (b + 5, y_ab), (b, y_ab)])
            ui.panel(surf, (a - 30, Y_PISTA - 44, 78, 26), (28, 96, 62), (255, 255, 255), 6)
            ui.texto(surf, "SALIDA", (a + 9, Y_PISTA - 31), 20, ui.BLANCO, "center")

        # meta: franja a cuadros diagonal, poste y letrero
        xm = self.sx(self.distancia)
        if -160 < xm < ui.ANCHO + 160:
            lado = 9
            fila = 0
            y = Y_PISTA
            while y < y_ab:
                y2 = min(y + lado, y_ab)
                for col in range(2):
                    color = (245, 245, 245) if (fila + col) % 2 == 0 else (24, 24, 28)
                    xa, xb = xm + col * lado + sesgo(y), xm + col * lado + sesgo(y2)
                    pygame.draw.polygon(surf, color, [(xa, y), (xa + lado, y), (xb + lado, y2), (xb, y2)])
                y += lado
                fila += 1
            xp = xm + sesgo(Y_PISTA - 10)
            for n in range(9):  # poste a rayas
                color = (220, 40, 50) if n % 2 == 0 else (250, 250, 250)
                pygame.draw.rect(surf, color, (xp + 5, Y_PISTA - 20 - (n + 1) * 14, 8, 14))
            ui.panel(surf, (xp - 36, Y_PISTA - 182, 90, 34), (200, 30, 44), (255, 255, 255), 6)
            ui.texto(surf, "META", (xp + 9, Y_PISTA - 165), 30, ui.BLANCO, "center")

    def dibujar_caballos(self, surf, xs, fases, apostado=None, etiquetas=True):
        lluvia = self.clima == "lluvia"
        color_polvo = (112, 92, 76) if lluvia else (226, 200, 160)
        por_carril = [[] for _ in range(N_CARRILES)]
        for p in self.polvo:
            por_carril[p[5]].append(p)
        for i in range(N_CARRILES):
            spr = self.sprites[i]
            corrido = sesgo(CARRIL_Y[i])
            x = self.sx(xs[i]) + corrido
            for p in por_carril[i]:
                vida = p[3] / p[4]
                radio = int(3 + 7 * vida)
                alfa = int(150 * (1 - vida)) // 30 * 30
                if alfa > 0:
                    img = self._punto_polvo(radio, alfa, color_polvo)
                    surf.blit(img, (self.sx(p[0]) + corrido - radio, p[1] - radio))
            if x < -30 or x - spr.ancho > ui.ANCHO:
                continue
            if self.foco == i:
                # reflector: un óvalo de luz en el suelo, debajo del caballo presentado
                if self._reflector is None:
                    self._reflector = pygame.transform.smoothscale(efectos.brillo(80, (255, 236, 170)), (300, 80))
                pulso = 0.9 + 0.1 * math.sin(self.t * 6)
                luz = self._reflector.copy()
                luz.fill((int(255 * pulso),) * 3, special_flags=pygame.BLEND_MULT)
                surf.blit(luz, (x - spr.ancho * 0.55 - 150, CARRIL_Y[i] - 40), special_flags=pygame.BLEND_ADD)
            spr.dibujar(surf, int(x), CARRIL_Y[i], fases[i])
        if etiquetas:
            for i in range(N_CARRILES):
                e = ESCALA_CARRIL[i]
                x = self.sx(xs[i]) + sesgo(CARRIL_Y[i]) - 66 * e
                y = CARRIL_Y[i] - 146 * e
                if x < -20 or x > ui.ANCHO + 20:
                    continue
                c = self.caballos[i]
                if apostado == i:
                    # el caballo del jugador: flecha dorada y rótulo "TU APUESTA"
                    rebote = 4 * math.sin(self.t * 7)
                    pygame.draw.polygon(surf, ui.NEGRO, [(x - 12, y - 36 + rebote), (x + 12, y - 36 + rebote),
                                                         (x, y - 16 + rebote)])
                    pygame.draw.polygon(surf, ui.ORO, [(x - 9, y - 34 + rebote), (x + 9, y - 34 + rebote),
                                                       (x, y - 19 + rebote)])
                    rotulo = pygame.Rect(0, 0, 112, 24)
                    rotulo.midbottom = (x, y - 36 + rebote)
                    if rotulo.top < self.techo_rotulo:
                        # arriba hay un cartel (el del ganador): el rótulo va al lado de la insignia
                        rotulo.midright = (x - 18, max(y, self.techo_rotulo + 14))
                    rotulo.clamp_ip(pygame.Rect(4, 4, ui.ANCHO - 8, ui.ALTO - 8))
                    ui.panel(surf, rotulo, ui.ORO, ui.NEGRO, 8, grosor=2)
                    ui.texto(surf, "TU APUESTA", (rotulo.centerx, rotulo.centery + 1), 19, (40, 30, 10), "center")
                if self.foco == i:
                    # caballo que se está presentando: aro y flecha blanca que rebota
                    pygame.draw.circle(surf, ui.ORO, (x, y), 19 + int(3 * math.sin(self.t * 6)), 3)
                    rebote = 5 * math.sin(self.t * 7)
                    punta = y - 24 + rebote
                    pygame.draw.polygon(surf, ui.NEGRO, [(x - 15, punta - 22), (x + 15, punta - 22), (x, punta + 2)])
                    pygame.draw.polygon(surf, (255, 255, 255), [(x - 11, punta - 20), (x + 11, punta - 20),
                                                                (x, punta - 3)])
                pygame.draw.circle(surf, ui.NEGRO, (x, y), 13)
                pygame.draw.circle(surf, c.color, (x, y), 11)
                tinta = (20, 20, 26) if sum(c.color) > 380 else ui.BLANCO
                ui.texto(surf, str(c.numero), (x, y + 1), 22, tinta, "center")
                if self.conteo and self.conteo[i] > 0:
                    # modo salón: cuántas personas le apostaron (muñequito + número)
                    numero = ui.render(str(self.conteo[i]), 20)
                    pastilla = pygame.Rect(x + 16, y - 12, numero.get_width() + 34, 24)
                    ui.panel(surf, pastilla, ui.ORO, ui.NEGRO, 8, grosor=2)
                    tinta = (40, 30, 10)
                    cx = pastilla.x + 13
                    pygame.draw.circle(surf, tinta, (cx, pastilla.y + 8), 4)                  # cabeza
                    pygame.draw.rect(surf, tinta, (cx - 7, pastilla.y + 14, 14, 9),          # hombros
                                     border_top_left_radius=7, border_top_right_radius=7)
                    surf.blit(numero, numero.get_rect(midleft=(pastilla.x + 24, pastilla.centery + 1)))

    def dibujar_frente(self, surf):
        """Baranda cercana y lluvia: van por delante de los caballos."""
        izq, der = self._rango_visible()
        s_frente = sesgo(Y_BARANDA + 4)
        paso_poste = 5.0 if self.escala > 5.5 else 10.0
        n = math.floor(izq / paso_poste)
        while n * paso_poste < der:
            x = self.sx(n * paso_poste) + s_frente
            pygame.draw.rect(surf, (214, 214, 222), (x - 3, Y_BARANDA, 6, 22))
            n += 1
        pygame.draw.rect(surf, (250, 250, 252), (0, Y_BARANDA - 2, ui.ANCHO, 7))
        pygame.draw.rect(surf, (200, 200, 210), (0, Y_BARANDA + 5, ui.ANCHO, 2))
        if self.clima == "lluvia":
            surf.blit(self.fondo["velo"], (0, 0))
            for x, y, _ in self.gotas:
                pygame.draw.line(surf, (196, 210, 232), (x, y), (x - 4, y + 16), 1)

    def insignia_en(self, i, xs) -> tuple:
        """Dónde se dibuja el número del caballo i (sirve para señalarlo)."""
        e = ESCALA_CARRIL[i]
        return self.sx(xs[i]) + sesgo(CARRIL_Y[i]) - 66 * e, CARRIL_Y[i] - 146 * e

    def dibujar(self, surf, xs, fases, apostado=None, etiquetas=True):
        self.dibujar_fondo(surf)
        self.dibujar_caballos(surf, xs, fases, apostado, etiquetas)
        self.dibujar_frente(surf)
