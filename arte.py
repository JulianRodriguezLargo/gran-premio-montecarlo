"""
GRAN PREMIO MONTE CARLO - Arte generado por código
==================================================
Aquí no hay imágenes descargadas: los caballos, los jinetes, las tribunas y
el paisaje se DIBUJAN con figuras geométricas de Pygame (círculos, polígonos
y líneas). Cada caballo se dibuja en 12 poses de galope, que al mostrarse
una tras otra forman la animación.
"""

from __future__ import annotations

import math
import random

import pygame

# Tamaño "base" del dibujo de un caballo (antes de escalar)
BASE_ANCHO, BASE_ALTO = 224, 160
NARIZ_X = 190          # posición de la nariz dentro del dibujo base
SUELO_Y = 152          # línea del suelo dentro del dibujo base
N_FRAMES = 12          # poses del ciclo de galope
SUPER = 3              # se dibuja 3 veces más grande y se reduce (bordes suaves)

PIEL = (236, 188, 150)
CONTORNO = (30, 22, 18)


def mezclar(c1, c2, t):
    """Color intermedio entre c1 y c2 (t entre 0 y 1)."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def oscurecer(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


class _Pincel:
    """Ayudante para dibujar en coordenadas base sobre una superficie ampliada."""

    def __init__(self, surf, s):
        self.surf = surf
        self.s = s

    def p(self, punto):
        return (punto[0] * self.s, punto[1] * self.s)

    def circ(self, color, centro, r):
        pygame.draw.circle(self.surf, color, self.p(centro), max(1, r * self.s))

    def elip(self, color, centro, rx, ry):
        rect = pygame.Rect(0, 0, int(2 * rx * self.s), int(2 * ry * self.s))
        rect.center = self.p(centro)
        pygame.draw.ellipse(self.surf, color, rect)

    def poli(self, color, puntos):
        pygame.draw.polygon(self.surf, color, [self.p(q) for q in puntos])

    def seg(self, color, p1, p2, w1, w2=None):
        """Segmento grueso con extremos redondeados (ancho w1 -> w2)."""
        if w2 is None:
            w2 = w1
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        self.poli(color, [
            (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
            (p2[0] + nx * w2 / 2, p2[1] + ny * w2 / 2),
            (p2[0] - nx * w2 / 2, p2[1] - ny * w2 / 2),
            (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2),
        ])
        self.circ(color, p1, w1 / 2)
        self.circ(color, p2, w2 / 2)

    def curva(self, color, p0, p1, p2, w0, w2, pasos=14):
        """Curva de Bézier cuadrática gruesa (para la cola)."""
        previo = p0
        for n in range(1, pasos + 1):
            t = n / pasos
            a = (1 - t) ** 2
            b = 2 * (1 - t) * t
            c = t * t
            q = (a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1])
            w_a = w0 + (w2 - w0) * (n - 1) / pasos
            w_b = w0 + (w2 - w0) * t
            self.seg(color, previo, q, w_a, w_b)
            previo = q


def _polar(origen, angulo_grados, largo):
    """Punto a `largo` del origen; 0 grados = hacia abajo, positivo = hacia adelante."""
    a = math.radians(angulo_grados)
    return (origen[0] + math.sin(a) * largo, origen[1] + math.cos(a) * largo)


def _pata(pz, pivote, ang1, ang2, largo1, largo2, color, ancho_arriba, casco):
    rodilla = _polar(pivote, ang1, largo1)
    pie = _polar(rodilla, ang2, largo2)
    pz.seg(color, pivote, rodilla, ancho_arriba, 7.5)
    pz.seg(color, rodilla, pie, 6.5, 5.0)
    # casco
    punta = _polar(pie, ang2 + 55, 4.5)
    pz.seg(casco, pie, punta, 6.5, 5.5)


def _angulos_delantera(theta):
    """Pata delantera: (ángulo del antebrazo, ángulo de la caña)."""
    a1 = 6 + 50 * math.sin(theta)
    flexion = 82 * max(0.0, math.cos(theta)) ** 1.15
    return a1, a1 - flexion


def _angulos_trasera(theta):
    """Pata trasera: (ángulo del muslo, ángulo de la caña)."""
    a1 = -14 + 44 * math.sin(theta)
    flexion = 58 * max(0.0, math.cos(theta)) ** 1.15
    return a1, a1 + 30 + flexion


def _dibujar_caballo(caballo, fase, fuente_numero):
    """
    Dibuja un caballo con su jinete. `fase` es un número entre 0 y 1 que indica
    el momento del galope; si es None, el caballo está quieto.
    Devuelve una superficie ampliada SUPER veces.
    """
    s = SUPER
    surf = pygame.Surface((BASE_ANCHO * s, BASE_ALTO * s), pygame.SRCALPHA)
    pz = _Pincel(surf, s)

    pelaje = caballo.pelaje
    sombra = oscurecer(pelaje, 0.66)
    luz = mezclar(pelaje, (255, 255, 255), 0.16)
    crin = caballo.crin
    casco = (36, 28, 24)
    quieto = fase is None
    u = 0.0 if quieto else fase
    dos_pi = 2 * math.pi

    # Balanceo del cuerpo y estiramiento del cuello
    bote = 0.0 if quieto else -2.6 * math.sin(dos_pi * u * 1 + 0.6)
    estira = 0.0 if quieto else 2.5 * math.sin(dos_pi * u + 2.2)

    def b(x, y):  # punto del cuerpo (con balanceo)
        return (x, y + bote)

    cadera = b(62, 96)
    hombro = b(125, 95)

    if quieto:
        tra_cerca, tra_lejos = (-20, 12), (-13, 10)
        del_cerca, del_lejos = (2, 2), (-4, -4)
    else:
        tra_cerca = _angulos_trasera(dos_pi * (u + 0.00))
        tra_lejos = _angulos_trasera(dos_pi * (u + 0.13))
        del_cerca = _angulos_delantera(dos_pi * (u + 0.52))
        del_lejos = _angulos_delantera(dos_pi * (u + 0.64))

    # --- cola -------------------------------------------------------------
    base_cola = b(43, 76)
    if quieto:
        pz.curva(crin, base_cola, (30, 92), (36, 124), 9, 3)
    else:
        onda = 5 * math.sin(dos_pi * u * 2)
        pz.curva(crin, base_cola, (26, 62 + onda), (6, 78 - onda), 9, 3)
        pz.curva(crin, base_cola, (28, 70 - onda), (10, 90 + onda * 0.5), 7, 2)

    # --- patas del lado lejano (más oscuras, detrás del cuerpo) -------------
    _pata(pz, (cadera[0] + 6, cadera[1] - 2), tra_lejos[0], tra_lejos[1], 28, 27, sombra, 15, casco)
    _pata(pz, (hombro[0] + 5, hombro[1] - 2), del_lejos[0], del_lejos[1], 27, 27, sombra, 11, casco)

    # --- cuerpo -------------------------------------------------------------
    pz.circ(pelaje, b(64, 82), 23)            # grupa
    pz.elip(pelaje, b(92, 85), 42, 20)        # barriga
    pz.circ(pelaje, b(122, 84), 21)           # pecho
    pz.elip(luz, b(70, 74), 15, 9)            # brillo en la grupa
    pz.elip(sombra, b(94, 99), 30, 5)         # sombra de la barriga

    # --- cuello y cabeza ----------------------------------------------------
    if quieto:
        dx, dy = -6.0, -8.0
    else:
        dx, dy = estira, bote * 0.6 - estira * 0.5
    pz.poli(pelaje, [b(108, 70), b(138, 90), (164 + dx, 58 + dy), (148 + dx, 40 + dy)])
    cabeza = [(146, 40), (158, 35), (184, 56), (184, 64), (175, 68), (157, 59)]
    pz.poli(pelaje, [(x + dx, y + dy) for x, y in cabeza])
    pz.circ(pelaje, (158 + dx, 49 + dy), 11.5)       # mejilla
    pz.circ(pelaje, (179.5 + dx, 61.5 + dy), 6.2)    # hocico
    pz.elip(sombra, (180 + dx, 64 + dy), 5, 3)
    # orejas
    pz.poli(sombra, [(147 + dx, 38 + dy), (146 + dx, 24 + dy), (153 + dx, 35 + dy)])
    pz.poli(pelaje, [(151 + dx, 37 + dy), (153 + dx, 22 + dy), (159 + dx, 35 + dy)])
    # ojo y nariz
    pz.circ((20, 14, 12), (164 + dx, 46 + dy), 2.5)
    pz.circ((255, 255, 255), (164.8 + dx, 45.2 + dy), 0.8)
    pz.circ((20, 14, 12), (182 + dx, 60 + dy), 1.3)

    # --- crin ---------------------------------------------------------------
    arriba = (149 + dx, 38 + dy)
    cruz = b(112, 68)
    mechones = 7
    for n in range(mechones):
        t0, t1 = n / mechones, (n + 1) / mechones
        q0 = (arriba[0] + (cruz[0] - arriba[0]) * t0, arriba[1] + (cruz[1] - arriba[1]) * t0)
        q1 = (arriba[0] + (cruz[0] - arriba[0]) * t1, arriba[1] + (cruz[1] - arriba[1]) * t1)
        if quieto:
            punta = (q0[0] - 4, q0[1] + 13)
        else:
            vuelo = 3 * math.sin(dos_pi * u * 2 + n * 0.9)
            punta = (q0[0] - 15, q0[1] - 3 + vuelo)
        pz.poli(crin, [q0, punta, q1])
    pz.seg(crin, arriba, cruz, 5, 4)
    pz.poli(crin, [(150 + dx, 36 + dy), (160 + dx, 34 + dy), (158 + dx, 44 + dy)])  # copete

    # --- manta con el número ---------------------------------------------------
    manta = [b(76, 64), b(104, 64), b(106, 87), b(78, 87)]
    pz.poli((250, 250, 250), manta)
    pz.poli(caballo.color, [b(76, 64), b(104, 64), b(104.4, 68.5), b(76.4, 68.5)])
    num = fuente_numero.render(str(caballo.numero), True, (24, 24, 30))
    surf.blit(num, num.get_rect(center=pz.p(b(90.5, 78.5))))

    # --- jinete --------------------------------------------------------------
    j_cadera = b(95, 55)
    j_rodilla = b(112, 62)
    j_pie = b(104, 80)
    j_hombro = b(121, 41) if not quieto else b(114, 34)
    j_mano = (139 + dx * 0.6, 57 + dy * 0.6) if not quieto else b(132, 56)
    j_cabeza = (j_hombro[0] + 8.5, j_hombro[1] - 10.5)
    pz.seg((244, 244, 244), j_cadera, j_rodilla, 10, 8)            # pantalón
    pz.seg((244, 244, 244), j_rodilla, j_pie, 7, 5.5)
    pz.seg((26, 22, 22), (j_pie[0] - 1, j_pie[1] - 5), (j_pie[0] + 5, j_pie[1] + 1), 6.5, 6)  # bota
    pz.seg(caballo.color, j_cadera, j_hombro, 15, 14)             # torso
    medio = ((j_cadera[0] + j_hombro[0]) / 2, (j_cadera[1] + j_hombro[1]) / 2)
    pz.seg(caballo.color2, (medio[0] - 3, medio[1] + 3), (medio[0] + 3, medio[1] - 3), 15, 15)  # franja
    pz.seg(caballo.color2, j_hombro, j_mano, 7, 5.5)               # manga
    pz.circ(PIEL, j_mano, 3.3)
    pz.circ(PIEL, j_cabeza, 8.6)
    # casco del jinete
    casco_rect = pygame.Rect(0, 0, int(19.5 * s), int(19.5 * s))
    casco_rect.center = pz.p((j_cabeza[0] - 0.6, j_cabeza[1] - 1.2))
    pygame.draw.ellipse(surf, caballo.color, casco_rect)
    pz.poli(PIEL, [(j_cabeza[0] - 9, j_cabeza[1] + 1.5), (j_cabeza[0] + 9, j_cabeza[1] + 1.5),
                   (j_cabeza[0] + 8, j_cabeza[1] + 9), (j_cabeza[0] - 6, j_cabeza[1] + 9)])
    pz.circ(PIEL, (j_cabeza[0] + 0.5, j_cabeza[1] + 3), 6.8)
    pz.seg(caballo.color2, (j_cabeza[0] + 3, j_cabeza[1] - 0.5), (j_cabeza[0] + 13, j_cabeza[1] + 0.5), 3.4, 2.6)  # visera
    pz.circ(caballo.color2, (j_cabeza[0] - 1, j_cabeza[1] - 10.5), 2.2)
    pz.seg((30, 30, 36), (j_cabeza[0] + 2.5, j_cabeza[1] + 2.6), (j_cabeza[0] + 7.5, j_cabeza[1] + 3), 3.4, 3.2)  # gafas
    # riendas
    pz.seg((40, 30, 24), j_mano, (176 + dx, 63 + dy), 1.4, 1.2)

    # --- patas del lado cercano ------------------------------------------------
    _pata(pz, cadera, tra_cerca[0], tra_cerca[1], 28, 27, pelaje, 17, casco)
    _pata(pz, hombro, del_cerca[0], del_cerca[1], 27, 27, pelaje, 12, casco)
    pz.circ(pelaje, (cadera[0] + 2, cadera[1] - 6), 13)
    pz.circ(pelaje, (hombro[0] - 1, hombro[1] - 5), 10)

    # --- contorno oscuro (estilo caricatura) ------------------------------------
    mascara = pygame.mask.from_surface(surf, 90)
    silueta = mascara.to_surface(setcolor=CONTORNO + (255,), unsetcolor=(0, 0, 0, 0))
    final = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    r = int(1.5 * s)
    for ox, oy in ((-r, 0), (r, 0), (0, -r), (0, r), (-r, -r), (r, -r), (-r, r), (r, r)):
        final.blit(silueta, (ox, oy))
    final.blit(surf, (0, 0))
    return final


class SpriteCaballo:
    """Imágenes de un caballo (12 poses de galope + 1 quieto) a una escala dada."""

    def __init__(self, caballo, escala, grandes=None):
        self.caballo = caballo
        self.escala = escala
        if grandes is None:
            grandes = dibujar_poses(caballo)
        tam = (int(BASE_ANCHO * escala), int(BASE_ALTO * escala))
        self.galope = [pygame.transform.smoothscale(g, tam).convert_alpha() for g in grandes[:N_FRAMES]]
        self.quieto = pygame.transform.smoothscale(grandes[N_FRAMES], tam).convert_alpha()
        self.nariz = int(NARIZ_X * escala)
        self.suelo = int(SUELO_Y * escala)
        self.ancho, self.alto = tam
        # sombra en el piso
        sw, sh = int(150 * escala), int(20 * escala)
        self.sombra = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(self.sombra, (0, 0, 0, 70), self.sombra.get_rect())

    def frame(self, fase):
        """Imagen del galope que corresponde a la fase (0..1)."""
        return self.galope[int(fase * N_FRAMES) % N_FRAMES]

    def dibujar(self, destino, x_nariz, y_suelo, fase=None, con_sombra=True):
        """Dibuja el caballo con la nariz en x_nariz y los cascos en y_suelo."""
        img = self.quieto if fase is None else self.frame(fase)
        if con_sombra:
            destino.blit(self.sombra, (x_nariz - self.nariz + int(36 * self.escala),
                                       y_suelo - self.sombra.get_height() // 2 - 2))
        destino.blit(img, (x_nariz - self.nariz, y_suelo - self.suelo))


def dibujar_poses(caballo):
    """Las 12 poses de galope y la pose quieta, en tamaño grande."""
    fuente = pygame.font.Font(None, int(25 * SUPER))
    poses = [_dibujar_caballo(caballo, n / N_FRAMES, fuente) for n in range(N_FRAMES)]
    poses.append(_dibujar_caballo(caballo, None, fuente))
    return poses


def crear_sprites(caballo, escalas):
    """Crea el mismo caballo en varios tamaños dibujándolo una sola vez."""
    grandes = dibujar_poses(caballo)
    return [SpriteCaballo(caballo, e, grandes) for e in escalas]


# ---------------------------------------------------------------------------
# PAISAJE
# ---------------------------------------------------------------------------

def degradado_vertical(tam, arriba, abajo):
    """Superficie con un degradado de color de arriba hacia abajo."""
    ancho, alto = tam
    surf = pygame.Surface(tam)
    for y in range(alto):
        pygame.draw.line(surf, mezclar(arriba, abajo, y / max(1, alto - 1)), (0, y), (ancho, y))
    return surf


def crear_cielo(clima, ancho=1280, alto=360):
    if clima == "lluvia":
        return degradado_vertical((ancho, alto), (70, 80, 96), (150, 160, 170)).convert()
    return degradado_vertical((ancho, alto), (58, 140, 222), (190, 228, 250)).convert()


def crear_nube(rng, clima):
    ancho, alto = rng.randint(150, 260), rng.randint(50, 80)
    surf = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    color = (112, 120, 132, 235) if clima == "lluvia" else (255, 255, 255, 235)
    for _ in range(7):
        rx, ry = rng.randint(34, 62), rng.randint(18, 30)
        cx, cy = rng.randint(rx, ancho - rx), rng.randint(ry, alto - ry)
        pygame.draw.ellipse(surf, color, (cx - rx, cy - ry, 2 * rx, 2 * ry))
    pygame.draw.ellipse(surf, color, (20, alto // 2, ancho - 40, alto // 2 - 4))
    return surf.convert_alpha()


def crear_colinas(clima, ancho=1280, alto=150):
    """Franja de colinas lejanas que se puede repetir (empalma sin costura)."""
    surf = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    capas = [((112, 164, 150), 46, 3, 0.4), ((88, 148, 112), 34, 5, 1.9), ((64, 128, 84), 22, 8, 4.0)]
    for n, (color, amp, ciclos, desfase) in enumerate(capas):
        if clima == "lluvia":
            color = mezclar(color, (96, 104, 112), 0.55)
        base = 58 + n * 30
        puntos = [(0, alto)]
        for x in range(0, ancho + 1, 8):
            y = base - amp * math.sin(2 * math.pi * ciclos * x / ancho + desfase) \
                - amp * 0.35 * math.sin(2 * math.pi * (ciclos * 2 + 1) * x / ancho + desfase * 2)
            puntos.append((x, y))
        puntos.append((ancho, alto))
        pygame.draw.polygon(surf, color, puntos)
    return surf.convert_alpha()


VALLAS_PUBLICIDAD = [
    ("MONTE CARLO", (190, 30, 45), (255, 255, 255)),
    ("CAFÉ LA MEDIA μ", (60, 40, 30), (250, 220, 150)),
    ("SEGUROS SIGMA σ", (30, 80, 160), (255, 255, 255)),
    ("LEY DE LOS GRANDES NÚMEROS S.A.", (245, 200, 60), (30, 30, 30)),
    ("BANCO 1/√N", (20, 120, 90), (255, 255, 255)),
    ("RADIO AZAR 95.0 FM", (120, 50, 160), (255, 255, 255)),
]


def crear_tribuna(variante=0, clima="seco", ancho=1280, alto=190):
    """
    Franja de fondo que se repite: una tribuna con público, un tramo con
    árboles y las vallas de publicidad. Las dos variantes alternadas hacen
    que el público 'salte' y que las banderas ondeen.
    """
    rng = random.Random(77)
    surf = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    modulo = 820
    # --- árboles en el tramo sin tribuna ---
    verde = (46, 118, 62) if clima != "lluvia" else (52, 92, 66)
    for x in range(modulo + 30, ancho + 10, 62):
        h = rng.randint(70, 110)
        pygame.draw.rect(surf, (94, 66, 44), (x - 4, alto - 44 - h // 2, 8, h // 2))
        tono = oscurecer(verde, rng.uniform(0.85, 1.15))
        pygame.draw.circle(surf, tono, (x, alto - 44 - h // 2 - 14), 30)
        pygame.draw.circle(surf, oscurecer(tono, 1.1), (x - 14, alto - 44 - h // 2), 22)
        pygame.draw.circle(surf, oscurecer(tono, 0.92), (x + 16, alto - 44 - h // 2 + 4), 24)
    # --- estructura de la tribuna ---
    pygame.draw.rect(surf, (214, 214, 220), (20, 34, modulo - 40, alto - 34))
    pygame.draw.polygon(surf, (176, 44, 52), [(6, 38), (modulo - 6, 38), (modulo - 30, 12), (30, 12)])
    pygame.draw.rect(surf, (140, 30, 40), (6, 36, modulo - 12, 6))
    for px in range(40, modulo - 20, 123):
        pygame.draw.rect(surf, (150, 150, 160), (px, 40, 7, alto - 70))
    # --- público: filas de personas de colores ---
    colores = [(239, 68, 68), (59, 130, 246), (250, 204, 21), (34, 197, 94), (244, 244, 245),
               (249, 115, 22), (168, 85, 247), (236, 72, 153), (20, 184, 166)]
    pieles = [PIEL, (196, 140, 100), (140, 96, 70), (250, 214, 180)]
    for fila in range(6):
        y = 58 + fila * 15
        for x in range(34, modulo - 28, 11):
            jx = x + rng.randint(-2, 2)
            anima = rng.random() < 0.6
            salto = 3 if (anima and (x // 11 + fila + variante) % 2 == 0) else 0
            color = rng.choice(colores)
            piel = rng.choice(pieles)
            pygame.draw.rect(surf, oscurecer(color, 0.9), (jx - 4, y + 4 - salto, 8, 9), border_radius=2)
            pygame.draw.circle(surf, piel, (jx, y - salto), 4)
    # --- baranda y vallas de publicidad (a todo lo ancho) ---
    pygame.draw.rect(surf, (236, 236, 240), (0, alto - 44, ancho, 5))
    pygame.draw.rect(surf, (70, 74, 86), (0, alto - 39, ancho, 39))
    fuente = pygame.font.Font(None, 22)
    x = 14
    n = 0
    while True:
        texto, fondo, tinta = VALLAS_PUBLICIDAD[n % len(VALLAS_PUBLICIDAD)]
        img = fuente.render(texto, True, tinta)
        w = img.get_width() + 22
        if x + w > ancho - 8:
            break
        pygame.draw.rect(surf, fondo, (x, alto - 34, w, 28), border_radius=3)
        pygame.draw.rect(surf, (255, 255, 255), (x, alto - 34, w, 28), 1, border_radius=3)
        surf.blit(img, (x + 11, alto - 34 + (28 - img.get_height()) // 2 + 1))
        x += w + 14
        n += 1
    # --- banderas en el techo ---
    for bx in range(60, modulo - 30, 150):
        pygame.draw.line(surf, (90, 90, 100), (bx, 14), (bx, 0), 2)
        color = [(250, 204, 21), (59, 130, 246), (239, 68, 68)][(bx // 150) % 3]
        d = 3 if variante else 0
        pygame.draw.polygon(surf, color, [(bx, 0), (bx + 20, 4 + d), (bx, 9)])
    return surf.convert_alpha()


# ---------------------------------------------------------------------------
# COMENTARISTAS (retratos)
# ---------------------------------------------------------------------------

def crear_comentarista(quien, tam=84):
    """Retrato de un comentarista: 0 = narrador, 1 = analista."""
    s = 3
    g = pygame.Surface((tam * s, tam * s), pygame.SRCALPHA)
    pz = _Pincel(g, s * tam / 84)
    if quien == 0:
        fondo, saco, pelo, piel = (30, 64, 120), (190, 40, 50), (70, 50, 40), (230, 180, 140)
    else:
        fondo, saco, pelo, piel = (90, 40, 120), (30, 130, 110), (40, 28, 24), (214, 160, 124)
    pz.circ(fondo, (42, 42), 41)
    pz.elip(saco, (42, 82), 30, 22)                          # hombros
    pz.poli((250, 250, 250), [(36, 62), (48, 62), (42, 74)])  # camisa
    pz.seg(piel, (42, 56), (42, 64), 12)                      # cuello
    if quien == 1:
        pz.elip(pelo, (42, 40), 25, 27)                       # melena
    pz.elip(piel, (42, 40), 19, 22)                           # cara
    if quien == 0:
        pz.elip(pelo, (42, 22), 19, 9)                        # pelo corto
        pz.poli(pelo, [(23, 24), (30, 18), (27, 36)])
        pz.poli(pelo, [(61, 24), (54, 18), (57, 36)])
        pz.seg(pelo, (33, 51), (51, 51), 4.5, 4.5)            # bigote
        pz.elip((120, 40, 40), (42, 56), 5, 2.6)
    else:
        pz.poli(pelo, [(22, 34), (30, 16), (56, 15), (63, 34), (52, 25), (32, 26)])
        pz.elip((176, 50, 70), (42, 54), 6, 2.8)
        for cx in (34, 50):                                    # gafas
            pygame.draw.circle(g, (30, 30, 40), pz.p((cx, 40)), int(7.5 * pz.s), max(2, int(1.6 * pz.s)))
        pz.seg((30, 30, 40), (41, 40), (43, 40), 1.6)
    pz.circ((30, 22, 20), (34, 40), 2.4)
    pz.circ((30, 22, 20), (50, 40), 2.4)
    # audífonos con micrófono
    pygame.draw.arc(g, (30, 30, 34), pygame.Rect(pz.p((19, 14)), (int(46 * pz.s), int(50 * pz.s))),
                    math.radians(10), math.radians(170), max(3, int(3.5 * pz.s)))
    pz.elip((30, 30, 34), (21, 42), 5, 9)
    pz.elip((30, 30, 34), (63, 42), 5, 9)
    pz.seg((30, 30, 34), (21, 48), (33, 59), 2.2)
    pz.circ((60, 60, 66), (34, 60), 3.6)
    return pygame.transform.smoothscale(g, (tam, tam)).convert_alpha()


def crear_ficha(tam=28):
    """Icono de ficha de casino (la 'moneda' del juego)."""
    s = 4
    g = pygame.Surface((tam * s, tam * s), pygame.SRCALPHA)
    c = tam * s // 2
    pygame.draw.circle(g, (120, 20, 30), (c, c), c)
    pygame.draw.circle(g, (220, 50, 60), (c, c), int(c * 0.9))
    for n in range(8):
        a = n * math.pi / 4
        p1 = (c + math.cos(a) * c * 0.62, c + math.sin(a) * c * 0.62)
        p2 = (c + math.cos(a) * c * 0.9, c + math.sin(a) * c * 0.9)
        pygame.draw.line(g, (255, 255, 255), p1, p2, max(2, int(c * 0.2)))
    pygame.draw.circle(g, (255, 255, 255), (c, c), int(c * 0.6))
    pygame.draw.circle(g, (220, 50, 60), (c, c), int(c * 0.48))
    return pygame.transform.smoothscale(g, (tam, tam)).convert_alpha()
