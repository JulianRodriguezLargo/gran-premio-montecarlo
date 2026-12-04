"""
GRAN PREMIO MONTE CARLO - Pantallas: menú, taquilla, resultado y ayuda
======================================================================
Cada pantalla ("escena") es una clase con los mismos métodos:
    entrar()      se llama al llegar a la pantalla
    clic(pos)     clic del ratón
    tecla(k)      tecla presionada
    actualizar(dt)
    dibujar(surf, raton)
"""

from __future__ import annotations

import math
import random

import pygame

import comentarios
import efectos
import simulacion as sim
import ui
from ui import Boton


def nombre_clima(clima: str) -> str:
    return "Lluvia" if clima == "lluvia" else "Soleado"


def posiciones_en(trayectorias: list, t: float) -> list:
    """Posición de cada caballo en el instante t (interpolando entre segundos)."""
    k = int(t)
    f = t - k
    xs = []
    for tr in trayectorias:
        if k >= len(tr) - 1:
            xs.append(tr[-1])
        else:
            xs.append(tr[k] + (tr[k + 1] - tr[k]) * f)
    return xs


def dibujar_saldo(surf, juego, pos_derecha):
    """Escribe el saldo del jugador alineado a la derecha."""
    r = ui.texto(surf, f"{ui.miles(juego.saldo)} fichas", pos_derecha, 34, ui.ORO, "midright")
    surf.blit(juego.ficha, (r.x - 36, r.centery - 14))


def insignia(surf, caballo, centro, radio=15, tam=24):
    """Círculo con el número y el color del caballo."""
    pygame.draw.circle(surf, ui.NEGRO, centro, radio + 2)
    pygame.draw.circle(surf, caballo.color, centro, radio)
    tinta = (20, 20, 26) if sum(caballo.color) > 380 else ui.BLANCO
    ui.texto(surf, str(caballo.numero), (centro[0], centro[1] + 1), tam, tinta, "center")


def dibujar_podio(surf, juego, orden, t, rotulos=None):
    """Podio con los tres primeros. rotulos: {caballo: texto} para una cinta dorada encima."""
    rotulos = rotulos or {}
    base = 468
    bloques = [(1, 76, 96), (0, 294, 132), (2, 512, 66)]     # (posición, x, alto)
    pygame.draw.ellipse(surf, (26, 38, 70), (30, base - 22, 720, 40))
    for pos, x, alto in bloques:
        i = orden[pos]
        c = juego.caballos[i]
        rect = pygame.Rect(x, base - alto, 206, alto)
        color = [(214, 170, 50), (150, 158, 172), (166, 110, 70)][pos]
        pygame.draw.rect(surf, ui.NEGRO, rect.move(0, 4), border_radius=8)
        pygame.draw.rect(surf, color, rect, border_radius=8)
        ui.texto(surf, f"{pos + 1}º", (rect.centerx, rect.y + 16), 44, (30, 24, 10), "midtop")
        aparece = min(1.0, max(0.0, t * 2.2 - (2 - pos) * 0.5))
        if aparece > 0:
            caida = int((1 - aparece) ** 2 * -160)
            juego.sprites_podio[i].dibujar(surf, rect.centerx + 84, rect.y + 5 + caida,
                                           None if aparece >= 1 else 0.3, con_sombra=False)
            ui.texto(surf, c.nombre, (rect.centerx, rect.y - 168), 30, ui.BLANCO, "midbottom", sombra=(0, 0, 0))
            if i in rotulos and aparece >= 1:
                ancho = max(118, ui.render(rotulos[i], 20).get_width() + 22)
                cinta = pygame.Rect(0, 0, ancho, 26)
                cinta.midbottom = (rect.centerx, rect.y - 196 + 3 * math.sin(t * 5))
                ui.panel(surf, cinta, ui.ORO, ui.NEGRO, 8, grosor=2)
                ui.texto(surf, rotulos[i], (cinta.centerx, cinta.centery + 1), 20, (40, 30, 10), "center")


# ---------------------------------------------------------------------------
# MENÚ PRINCIPAL
# ---------------------------------------------------------------------------

class EscenaMenu:
    def __init__(self, juego):
        self.j = juego
        x, w = 70, 420
        self.botones = [
            Boton((x, 296, w, 60), "JUGAR: APOSTAR Y CORRER", lambda: juego.cambiar("apuestas"), "primario", 30),
            Boton((x, 366, w, 50), "MODO SALÓN: TODOS APUESTAN (QR)", lambda: juego.cambiar("salon"),
                  "verde", 25),
            Boton((x, 426, w, 50), "LABORATORIO MONTE CARLO", lambda: juego.cambiar("laboratorio"), "secundario", 25),
            Boton((x, 486, w, 50), "CÓMO FUNCIONA", lambda: juego.cambiar("ayuda"), "secundario", 25),
            Boton((x, 546, w, 46), "SALIR", juego.salir, "secundario", 24),
        ]
        self.velo = pygame.Surface((700, ui.ALTO), pygame.SRCALPHA)
        for px in range(700):
            alfa = int(238 * (1 - px / 700) ** 1.15)
            pygame.draw.line(self.velo, (8, 12, 26, alfa), (px, 0), (px, ui.ALTO))
        self.trayectorias = None
        self.t = 0.0
        self.fases = [0.0] * 6

    def entrar(self):
        self.j.cabina.limpiar()
        self._nueva_demo()

    def salir(self):
        self.j.sonidos.detener_bucles()

    def _nueva_demo(self):
        """Carrera de demostración que se ve detrás del menú."""
        dist = 3000
        self.j.pista.configurar(dist, "seco")
        params = [sim.parametros(c) for c in self.j.caballos]
        self.trayectorias, self.tiempos = sim.simular_trayectorias(params, dist, random.Random())
        self.t = random.uniform(8, 20)
        self.fases = [random.random() for _ in self.j.caballos]
        self.j.pista.enfocar(posiciones_en(self.trayectorias, self.t))

    def clic(self, pos):
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return

    def tecla(self, k):
        if k == pygame.K_ESCAPE:
            self.j.salir()
        elif k in (pygame.K_RETURN, pygame.K_SPACE):
            self.j.cambiar("apuestas")

    def actualizar(self, dt):
        self.t += dt * 1.5
        xs = posiciones_en(self.trayectorias, self.t)
        if max(xs) > self.j.pista.distancia - 150:
            self._nueva_demo()
            xs = posiciones_en(self.trayectorias, self.t)
        for i in range(len(self.fases)):
            self.fases[i] = (self.fases[i] + dt * 2.5) % 1.0
        self.j.pista.emocion = 0.3
        self.j.pista.actualizar(dt, xs, [16.0] * len(xs))
        self.j.sonidos.bucle("publico", 0.10)
        self.j.sonidos.bucle("galope", 0.10)
        self._xs = xs

    def dibujar(self, surf, raton):
        self.j.pista.dibujar(surf, self._xs, self.fases, etiquetas=False)
        surf.blit(self.velo, (0, 0))
        ui.texto(surf, "GRAN PREMIO", (70, 96), 84, ui.BLANCO, sombra=(0, 0, 0))
        ui.texto(surf, "MONTE CARLO", (68, 160), 112, ui.ORO, sombra=(0, 0, 0))
        ui.texto(surf, "Carreras de caballos simuladas con el método de Monte Carlo",
                 (72, 252), 24, ui.BLANCO, sombra=(0, 0, 0))
        for b in self.botones:
            b.dibujar(surf, raton)
        surf.blit(self.j.ficha, (72, 606))
        ui.texto(surf, f"Tu saldo: {ui.miles(self.j.saldo)} fichas", (108, 609), 26, ui.ORO, sombra=(0, 0, 0))
        if not self.j.voz.disponible:
            voz = "no disponible en este equipo"
        else:
            voz = "activada" if self.j.voz.activa else "apagada"
        ui.texto(surf, f"F11 pantalla completa  ·  M sonido  ·  V voz ({voz})", (72, 652), 19, ui.GRIS,
                 sombra=(0, 0, 0))
        if self.j.autores:
            ancho = ui.render(self.j.autores, 22).get_width()
            ui.panel(surf, (60, 671, ancho + 24, 34), (8, 12, 26), ui.ORO, 10, alfa=200, grosor=1)
            ui.texto(surf, self.j.autores, (72, 679), 22, ui.BLANCO)
        ui.texto(surf, "Proyecto final · Modelos y Simulación", (ui.ANCHO - 20, ui.ALTO - 12), 20,
                 ui.BLANCO, "bottomright", sombra=(0, 0, 0))


# ---------------------------------------------------------------------------
# TAQUILLA DE APUESTAS
# ---------------------------------------------------------------------------

class EscenaApuestas:
    def __init__(self, juego):
        self.j = juego
        self.elegido = None
        self.monto = 0
        self.tipo = "ganador"
        self.t = 0.0
        self.tarjetas = [pygame.Rect(20 + (i % 3) * 284, 76 + (i // 3) * 288, 272, 276) for i in range(6)]
        X = 892
        self.b_dist = [Boton((X + n * 122, 108, 114, 40), f"{nombre} {m} m", self._fijar_distancia, "opcion", 19, m)
                       for n, (_, nombre, m) in enumerate(sim.DISTANCIAS)]
        self.b_clima = [Boton((X + n * 183, 182, 175, 40), nombre, self._fijar_clima, "opcion", 22, clave)
                        for n, (clave, nombre) in enumerate(sim.CLIMAS)]
        self.b_tipo = [Boton((X, 256, 175, 40), "Ganador", self._fijar_tipo, "opcion", 22, "ganador"),
                       Boton((X + 183, 256, 175, 40), "Podio (top 3)", self._fijar_tipo, "opcion", 22, "podio")]
        self.b_fichas = [Boton((X + n * 91, 398, 85, 40), f"+{v}", self._sumar, "secundario", 24, v)
                         for n, v in enumerate((10, 50, 100, 500))]
        self.b_fichas.append(Boton((X, 446, 175, 38), "Borrar", self._sumar, "secundario", 22, 0))
        self.b_fichas.append(Boton((X + 183, 446, 175, 38), "Apostar todo", self._sumar, "secundario", 22, -1))
        self.b_correr = Boton((X, 562, 358, 62), "¡A CORRER!", self._correr, "primario", 40)
        self.b_sin = Boton((X, 636, 175, 40), "Correr sin apostar", self._correr_sin, "secundario", 20)
        self.b_lab = Boton((X + 183, 636, 175, 40), "Ir al laboratorio", lambda: juego.cambiar("laboratorio"),
                           "secundario", 20)
        self.b_menu = Boton((20, 16, 120, 40), "< Menú", lambda: juego.cambiar("menu"), "secundario", 22)
        self.botones = (self.b_dist + self.b_clima + self.b_tipo + self.b_fichas +
                        [self.b_correr, self.b_sin, self.b_lab, self.b_menu])
        self.cuotas = None

    # -- acciones ----------------------------------------------------------
    def entrar(self):
        self.j.cabina.limpiar()
        self.monto = min(self.monto, self.j.saldo)
        self._recalcular()

    def _recalcular(self):
        cfg = self.j.config
        self.cuotas = sim.cuotas_casa(self.j.caballos, cfg["distancia"], cfg["clima"])
        self.params = [sim.parametros(c, cfg["clima"]) for c in self.j.caballos]

    def _fijar_distancia(self, b):
        self.j.config["distancia"] = b.dato
        self._recalcular()

    def _fijar_clima(self, b):
        self.j.config["clima"] = b.dato
        self._recalcular()

    def _fijar_tipo(self, b):
        self.tipo = b.dato

    def _sumar(self, b):
        if b.dato == 0:
            self.monto = 0
        elif b.dato == -1:
            self.monto = self.j.saldo
        else:
            self.monto = min(self.j.saldo, self.monto + b.dato)
        self.j.sonidos.tocar("ficha", 0.7)

    def _cuota(self, i):
        return self.cuotas[self.tipo][i]

    def _correr(self):
        if self.elegido is None or self.monto <= 0:
            return
        apuesta = {"caballo": self.elegido, "monto": self.monto, "tipo": self.tipo,
                   "cuota": self._cuota(self.elegido)}
        self.j.cambiar("carrera", apuesta=apuesta)

    def _correr_sin(self):
        self.j.cambiar("carrera", apuesta=None)

    def clic(self, pos):
        for i, r in enumerate(self.tarjetas):
            if r.collidepoint(pos):
                self.elegido = i
                self.j.sonidos.tocar("clic")
                return
        for b in self.botones:
            if b.clic(pos):
                if b not in self.b_fichas:
                    self.j.sonidos.tocar("clic")
                return

    def tecla(self, k):
        if k == pygame.K_ESCAPE:
            self.j.cambiar("menu")
        elif k == pygame.K_RETURN:
            self._correr()
        elif pygame.K_1 <= k <= pygame.K_6:
            self.elegido = k - pygame.K_1

    def actualizar(self, dt):
        self.t += dt
        cfg = self.j.config
        for b in self.b_dist:
            b.activo = b.dato == cfg["distancia"]
        for b in self.b_clima:
            b.activo = b.dato == cfg["clima"]
        for b in self.b_tipo:
            b.activo = b.dato == self.tipo
        self.b_correr.habilitado = self.elegido is not None and self.monto > 0

    # -- dibujo --------------------------------------------------------------
    def _tarjeta(self, surf, i, rect, raton):
        c = self.j.caballos[i]
        elegido = i == self.elegido
        sobre = rect.collidepoint(raton)
        ui.panel(surf, rect, ui.PANEL2 if (sobre or elegido) else ui.PANEL,
                 ui.ORO if elegido else ui.BORDE, 14, grosor=3 if elegido else 1)
        insignia(surf, c, (rect.x + 30, rect.y + 32), 17, 26)
        ui.texto(surf, c.nombre, (rect.x + 56, rect.y + 12), 30, ui.BLANCO)
        ui.texto(surf, c.apodo, (rect.x + 57, rect.y + 39), 19, ui.GRIS)
        # caballo (el elegido galopa)
        spr = self.j.sprites_tarjeta[i]
        fase = (self.t * 2.2) % 1.0 if elegido else None
        spr.dibujar(surf, rect.right - 12, rect.y + 160, fase)
        ui.parrafo(surf, c.descripcion, (rect.x + 14, rect.y + 68), 17, ui.GRIS, 112, 1.2, 5)
        # estadísticas
        mu, sigma = self.params[i]
        y = rect.y + 170
        ui.texto(surf, "Velocidad media (μ)", (rect.x + 14, y), 17, ui.GRIS)
        ui.texto(surf, f"{ui.decimal(mu)} m/s", (rect.right - 14, y), 17, ui.BLANCO, "topright")
        ui.barra(surf, (rect.x + 14, y + 16, rect.w - 28, 7), (mu - 15.0) / 1.8, ui.AZUL)
        y += 30
        ui.texto(surf, "Irregularidad (σ)", (rect.x + 14, y), 17, ui.GRIS)
        ui.texto(surf, ui.decimal(sigma, 1), (rect.right - 14, y), 17, ui.BLANCO, "topright")
        ui.barra(surf, (rect.x + 14, y + 16, rect.w - 28, 7), sigma / 9.0, ui.ROJO)
        # cuota
        caja = pygame.Rect(rect.x + 14, rect.bottom - 44, rect.w - 28, 34)
        ui.panel(surf, caja, (16, 22, 40), None, 8)
        ui.texto(surf, "LA CASA PAGA", (caja.x + 10, caja.centery), 17, ui.GRIS, "midleft")
        ui.texto(surf, f"× {ui.decimal(self._cuota(i))}", (caja.right - 10, caja.centery + 1), 30, ui.ORO, "midright")

    def dibujar(self, surf, raton):
        surf.fill(ui.FONDO)
        pygame.draw.rect(surf, (18, 26, 48), (0, 0, ui.ANCHO, 68))
        self.b_menu.dibujar(surf, raton)
        ui.texto(surf, "TAQUILLA DE APUESTAS", (160, 36), 42, ui.BLANCO, "midleft")
        dibujar_saldo(surf, self.j, (ui.ANCHO - 24, 36))

        for i, r in enumerate(self.tarjetas):
            self._tarjeta(surf, i, r, raton)

        # ayuda bajo las tarjetas
        ui.panel(surf, (20, 650, 840, 56), (30, 30, 20), (120, 100, 40), 10, grosor=1)
        ui.texto(surf, "Dato: la casa calculó estas cuotas con solo 300 carreras simuladas, así que se equivoca.",
                 (34, 660), 20, ui.ORO, max_ancho=812)
        ui.texto(surf, "En el Laboratorio puedes simular 50.000 carreras y descubrir en qué caballos paga de más.",
                 (34, 682), 20, ui.BLANCO, max_ancho=812)

        # panel derecho
        X = 892
        ui.panel(surf, (876, 76, 390, 630), ui.PANEL, ui.BORDE, 14, grosor=1)
        ui.texto(surf, "CARRERA", (X, 86), 18, ui.GRIS)
        ui.texto(surf, "CLIMA", (X, 160), 18, ui.GRIS)
        ui.texto(surf, "TIPO DE APUESTA", (X, 234), 18, ui.GRIS)
        ui.texto(surf, "TUS FICHAS EN JUEGO", (X, 310), 18, ui.GRIS)
        caja = pygame.Rect(X, 332, 358, 56)
        ui.panel(surf, caja, (16, 22, 40), ui.BORDE, 10, grosor=1)
        surf.blit(self.j.ficha_grande, (caja.x + 12, caja.y + 6))
        ui.texto(surf, ui.miles(self.monto), (caja.right - 16, caja.centery + 2), 48, ui.BLANCO, "midright")
        for b in self.botones:
            if b is not self.b_menu:
                b.dibujar(surf, raton)

        # resumen de la apuesta
        if self.elegido is None:
            lineas = ["1. Elige un caballo haciendo clic en su tarjeta."]
            color = ui.GRIS
        elif self.monto <= 0:
            lineas = [f"Elegiste a {self.j.caballos[self.elegido].nombre}.", "2. Ahora elige cuántas fichas apostar."]
            color = ui.GRIS
        else:
            c = self.j.caballos[self.elegido]
            cobro = self.monto * self._cuota(self.elegido)
            condicion = "gana" if self.tipo == "ganador" else "llega entre los 3 primeros"
            lineas = [f"Si {c.nombre} {condicion}",
                      f"recibes {ui.miles(cobro)} fichas (+{ui.miles(cobro - self.monto)})."]
            color = ui.VERDE
        y = 498
        for linea in lineas:
            ui.texto(surf, linea, (X, y), 22, color, max_ancho=358)
            y += 26
        ui.texto(surf, "Teclas: 1-6 elegir caballo · ENTER correr", (X + 179, 690), 17, ui.GRIS_OSCURO, "center")


# ---------------------------------------------------------------------------
# RESULTADO
# ---------------------------------------------------------------------------

class EscenaResultado:
    def __init__(self, juego):
        self.j = juego
        self.botones = [
            Boton((916, 566, 340, 58), "OTRA CARRERA", lambda: juego.cambiar("apuestas"), "primario", 32),
            Boton((916, 636, 165, 44), "Laboratorio", lambda: juego.cambiar("laboratorio"), "secundario", 22),
            Boton((1091, 636, 165, 44), "Menú", lambda: juego.cambiar("menu"), "secundario", 22),
        ]
        self.fondo = ui.FONDO
        self.fuegos = efectos.Fuegos(zona=(60, 96, 680, 170))
        self.confeti = []
        self.t = 0.0
        self.datos = None

    def entrar(self, datos):
        j = self.j
        self.datos = datos
        self.t = 0.0
        self.fuegos = efectos.Fuegos(zona=(60, 96, 680, 170))
        self.estallidos_oidos = 0
        self.confeti = []
        orden = datos["orden"]
        apuesta = datos["apuesta"]
        self.ganancia = None
        self.mensaje_prestamo = ""
        self.saldo_antes = j.saldo
        if apuesta:
            acierto = (orden[0] == apuesta["caballo"]) if apuesta["tipo"] == "ganador" \
                else (apuesta["caballo"] in orden[:3])
            self.ganancia = apuesta["monto"] * (apuesta["cuota"] - 1.0) if acierto else -float(apuesta["monto"])
            j.saldo = int(round(j.saldo + self.ganancia))
            if self.ganancia > 0:
                rng = random.Random()
                colores = [ui.ORO, ui.VERDE, ui.AZUL, ui.ROJO, (240, 240, 240), (192, 132, 252)]
                self.confeti = [[rng.uniform(0, ui.ANCHO), rng.uniform(-ui.ALTO, 0), rng.uniform(-40, 40),
                                 rng.uniform(120, 260), rng.choice(colores), rng.uniform(0, 6)]
                                for _ in range(150)]
        self.saldo_despues = j.saldo
        j.historial.append({"distancia": datos["distancia"], "clima": datos["clima"], "ganador": orden[0],
                            "apuesta": apuesta, "ganancia": self.ganancia})
        if j.saldo < 10:
            j.prestamos += 1
            j.saldo += 500
            self.mensaje_prestamo = (f"Te quedaste sin fichas: el banco te presta 500 "
                                     f"(préstamo n.º {j.prestamos}). Eso es la 'ruina del jugador'.")
        self.sono = False

    def clic(self, pos):
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return

    def tecla(self, k):
        if k in (pygame.K_RETURN, pygame.K_SPACE):
            self.j.cambiar("apuestas")
        elif k == pygame.K_ESCAPE:
            self.j.cambiar("menu")

    def salir(self):
        self.j.cabina.limpiar()
        self.j.sonidos.detener_bucles()

    def actualizar(self, dt):
        self.t += dt
        self.j.sonidos.bucle("galope", 0)
        self.j.sonidos.bucle("lluvia", 0)
        self.j.sonidos.bucle("publico", max(0.0, 0.25 - self.t * 0.05))
        if not self.sono and self.t > 0.5:
            self.sono = True
            if self.ganancia is not None:
                self.j.sonidos.tocar("ganar" if self.ganancia > 0 else "perder", 0.8)
            self.datos["narrador"].cierre(self.datos["orden"][0], self.ganancia)
        # fuegos artificiales: una salva al aparecer el ganador y luego, si ganaste, unos cuantos más
        if 0.9 < self.t < 1.0 + dt and not self.fuegos.lanzados:
            for x in (200, 400, 600):
                self.fuegos.lanzar(x)
            self.j.sonidos.tocar("cohete", 0.5)
        gano = self.ganancia is not None and self.ganancia > 0
        self.fuegos.actualizar(dt, (1.6 if gano else 0.5) if 1.5 < self.t < 12 else 0.0)
        if self.fuegos.estallidos > self.estallidos_oidos:
            self.estallidos_oidos = self.fuegos.estallidos
            self.j.sonidos.tocar("estallido", 0.35)
        for p in self.confeti:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[5] += dt * 6
            if p[1] > ui.ALTO + 10 and self.t < 7.0:
                p[1] = -10

    def dibujar(self, surf, raton):
        j = self.j
        d = self.datos
        orden, tiempos = d["orden"], d["tiempos"]
        surf.fill(ui.FONDO)
        pygame.draw.rect(surf, (18, 26, 48), (0, 0, ui.ANCHO, 84))
        ui.texto(surf, "RESULTADO OFICIAL", (40, 16), 46, ui.ORO)
        ui.texto(surf, f"{sim.nombre_distancia(d['distancia'])} · {d['distancia']} m · {nombre_clima(d['clima'])}",
                 (42, 56), 22, ui.GRIS)
        dibujar_saldo(surf, j, (ui.ANCHO - 24, 42))
        self.fuegos.dibujar(surf)

        # ---- podio ----
        apostado = d["apuesta"]["caballo"] if d["apuesta"] else None
        dibujar_podio(surf, j, orden, self.t, {apostado: "TU APUESTA"} if apostado is not None else {})

        # ---- tu apuesta: por quién apostaste y cómo te fue ----
        franja = pygame.Rect(30, 494, 730, 64)
        if d["apuesta"]:
            a = d["apuesta"]
            c = j.caballos[apostado]
            gano = self.ganancia > 0
            pos = orden.index(apostado)
            ui.panel(surf, franja, (30, 44, 30) if gano else (48, 26, 30), ui.VERDE if gano else ui.ROJO, 12, grosor=2)
            surf.blit(j.ficha_grande, (franja.x + 10, franja.y + 10))
            tipo = "GANADOR" if a["tipo"] == "ganador" else "PODIO (TOP 3)"
            ui.texto(surf, f"TU APUESTA · {tipo} · PAGA × {ui.decimal(a['cuota'])}", (franja.x + 66, franja.y + 8),
                     17, ui.ORO)
            insignia(surf, c, (franja.x + 80, franja.y + 42), 13, 21)
            ui.texto(surf, f"{ui.miles(a['monto'])} fichas a {c.nombre}", (franja.x + 102, franja.y + 31), 27, ui.BLANCO)
            if pos == 0:
                llegada = "Llegó 1º: ¡ganó la carrera!"
            else:
                llegada = f"Llegó {pos + 1}º, a {ui.decimal(tiempos[apostado] - tiempos[orden[0]])} s del ganador"
            ui.texto(surf, llegada, (franja.right - 14, franja.y + 9), 22, ui.VERDE if gano else ui.ROJO, "topright",
                     max_ancho=330)
            ui.texto(surf, f"Saldo: de {ui.miles(self.saldo_antes)} a {ui.miles(self.saldo_despues)} fichas",
                     (franja.right - 14, franja.y + 37), 20, ui.BLANCO, "topright", max_ancho=330)
        else:
            ui.panel(surf, franja, ui.PANEL, ui.BORDE, 12, grosor=1)
            ui.texto(surf, "No apostaste en esta carrera. En la taquilla puedes elegir un caballo y tus fichas.",
                     franja.center, 21, ui.GRIS, "center", max_ancho=franja.w - 30)

        # ---- tabla de llegada ----
        ui.panel(surf, (776, 100, 480, 276), ui.PANEL, ui.BORDE, 14, grosor=1)
        ui.texto(surf, "ORDEN DE LLEGADA", (796, 112), 20, ui.GRIS)
        ui.texto(surf, "TIEMPO", (1136, 112), 20, ui.GRIS, "topright")
        ui.texto(surf, "DIF.", (1236, 112), 20, ui.GRIS, "topright")
        for pos, i in enumerate(orden):
            c = j.caballos[i]
            y = 140 + pos * 38
            if d["apuesta"] and d["apuesta"]["caballo"] == i:
                ui.panel(surf, (786, y - 2, 460, 36), (64, 54, 20), ui.ORO, 8, grosor=1)
            ui.texto(surf, f"{pos + 1}º", (800, y + 5), 26, ui.ORO if pos == 0 else ui.BLANCO)
            insignia(surf, c, (862, y + 16), 13, 21)
            ui.texto(surf, c.nombre, (886, y + 5), 26, ui.BLANCO)
            ui.texto(surf, f"{ui.decimal(tiempos[i])} s", (1136, y + 5), 26, ui.BLANCO, "topright")
            dif = tiempos[i] - tiempos[orden[0]]
            ui.texto(surf, "—" if pos == 0 else f"+{ui.decimal(dif)}", (1236, y + 5), 24, ui.GRIS, "topright")

        # ---- apuesta ----
        ui.panel(surf, (776, 388, 480, 166), ui.PANEL, ui.BORDE, 14, grosor=1)
        if d["apuesta"]:
            a = d["apuesta"]
            ui.texto(surf, "RESULTADO DE TU APUESTA", (796, 401), 19, ui.GRIS)
            # el número "sube" poco a poco hasta la cifra final
            avance = min(1.0, max(0.0, (self.t - 0.5) / 1.3))
            mostrado = abs(self.ganancia) * (1 - (1 - avance) ** 3)
            if self.ganancia > 0:
                ui.texto(surf, f"¡GANASTE +{ui.miles(mostrado)}!", (1016, 452), 52, ui.VERDE, "center")
            else:
                ui.texto(surf, f"Perdiste {ui.miles(mostrado)} fichas", (1016, 452), 44, ui.ROJO, "center")
        else:
            ui.texto(surf, "Carrera sin apuesta", (1016, 440), 38, ui.GRIS, "center")
        jugadas = [h for h in j.historial if h["apuesta"]]
        aciertos = sum(1 for h in jugadas if h["ganancia"] > 0)
        neto = sum(h["ganancia"] for h in jugadas)
        def plural(n, uno, varios):
            return f"{n} {uno if n == 1 else varios}"
        ui.texto(surf, f"Sesión: {plural(len(j.historial), 'carrera', 'carreras')} · "
                       f"{plural(len(jugadas), 'apuesta', 'apuestas')} · {plural(aciertos, 'acierto', 'aciertos')} · "
                       f"neto {'+' if neto >= 0 else '−'}{ui.miles(abs(neto))}", (1016, 496), 20, ui.BLANCO, "center",
                 max_ancho=450)
        if self.mensaje_prestamo:
            ui.texto(surf, self.mensaje_prestamo, (1016, 526), 18, ui.ORO, "center", max_ancho=456)
        else:
            g = orden[0]
            p = d["probs"][g]
            ui.texto(surf, f"{j.caballos[g].nombre} tenía {ui.porcentaje(p)} de probabilidad de ganar "
                           f"(cuota justa × {ui.decimal(1 / max(p, 1e-4))})", (1016, 526), 18, ui.GRIS, "center",
                     max_ancho=456)

        # ---- comentaristas y botones ----
        comentarios.dibujar_burbuja(surf, j.cabina, j.retratos, (30, 566, 860, 114), siempre=True)
        for b in self.botones:
            b.dibujar(surf, raton)
        for x, y, _, _, color, giro in self.confeti:
            ancho = 4 + 5 * abs(math.sin(giro))
            pygame.draw.rect(surf, color, (x, y, ancho, 10))


# ---------------------------------------------------------------------------
# AYUDA
# ---------------------------------------------------------------------------

# Cada tarjeta: (título, [líneas]). Las líneas que empiezan con "=" son fórmulas.
AYUDA = [
    ("1. El modelo", [
        "Cada segundo, cada caballo avanza una distancia al azar:",
        "= avance = Normal(μ, σ)",
        "μ es su velocidad media y σ su irregularidad. Un caballo nunca retrocede. "
        "Gana el primero que cruza la meta.",
    ]),
    ("2. El método de Monte Carlo", [
        "No hay una fórmula sencilla para saber quién gana. Por eso la carrera se repite "
        "miles de veces con números aleatorios y se cuenta:",
        "= probabilidad = victorias ÷ carreras",
        "El error baja como 1/√N: con 100 veces más carreras, el error es 10 veces menor.",
    ]),
    ("3. Las apuestas", [
        "= cuota justa = 1 ÷ probabilidad",
        "La casa paga un poco menos de lo justo. Por eso importa el valor esperado:",
        "= VE = probabilidad × cuota − 1",
        "Si el VE es negativo, a la larga se pierde.",
    ]),
    ("4. Qué se puede descubrir", [
        "· Sprint: la suerte pesa mucho y el favorito es Huracán, el más irregular.",
        "· Maratón: manda el promedio y domina Metrónomo. Es la ley de los grandes números.",
        "· La casa calculó sus cuotas con solo 300 carreras. En el Laboratorio se ve "
        "en qué caballos se equivocó.",
    ]),
]


class EscenaAyuda:
    def __init__(self, juego):
        self.j = juego
        self.b_volver = Boton((20, 16, 120, 40), "< Menú", lambda: juego.cambiar("menu"), "secundario", 22)

    def entrar(self):
        pass

    def clic(self, pos):
        if self.b_volver.clic(pos):
            self.j.sonidos.tocar("clic")

    def tecla(self, k):
        if k in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.j.cambiar("menu")

    def actualizar(self, dt):
        pass

    def dibujar(self, surf, raton):
        surf.fill(ui.FONDO)
        pygame.draw.rect(surf, (18, 26, 48), (0, 0, ui.ANCHO, 68))
        self.b_volver.dibujar(surf, raton)
        ui.texto(surf, "CÓMO FUNCIONA", (160, 36), 42, ui.BLANCO, "midleft")
        for n, (titulo, lineas) in enumerate(AYUDA):
            rect = pygame.Rect(30 + (n % 2) * 616, 82 + (n // 2) * 296, 604, 284)
            ui.panel(surf, rect, ui.PANEL, ui.BORDE, 14, grosor=1)
            ui.texto(surf, titulo, (rect.x + 22, rect.y + 14), 36, ui.ORO)
            y = rect.y + 60
            for linea in lineas:
                if linea.startswith("="):
                    caja = pygame.Rect(rect.x + 22, y, rect.w - 44, 42)
                    ui.panel(surf, caja, (14, 20, 38), ui.BORDE, 8, grosor=1)
                    ui.texto(surf, linea[1:].strip(), caja.center, 30, ui.ORO, "center", max_ancho=caja.w - 16)
                    y += 52
                else:
                    y = ui.parrafo(surf, linea, (rect.x + 22, y), 25, ui.BLANCO, rect.w - 44, 1.22) + 8
        ui.texto(surf, "Teclas:  F11 pantalla completa  ·  M sonido  ·  V voz  ·  ESC volver  ·  "
                       "En la carrera: ESPACIO cambia la velocidad",
                 (ui.ANCHO // 2, 692), 20, ui.GRIS, "center")
