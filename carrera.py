"""
GRAN PREMIO MONTE CARLO - La carrera animada
============================================
La carrera se SIMULA completa al empezar (con el mismo modelo que usa el
laboratorio) y después se reproduce como una película:

    presentación -> cuenta regresiva -> carrera -> foto de llegada
                 -> repetición en cámara lenta -> llegada del resto -> resultados

Durante la carrera:  ESPACIO o los botones x1 / x2 / x4 cambian la velocidad.
Clic o ESPACIO en la presentación, la foto o la repetición: saltar.

En el MODO SALÓN las apuestas vienen de los celulares (ver salon.py) y la
posición de los caballos se envía a los celulares mientras se corre.
"""

from __future__ import annotations

import random

import pygame

import comentarios
import efectos
import pista as _pista
import simulacion as sim
import ui
from escenas import insignia, nombre_clima, posiciones_en
from ui import Boton

# Segundos de carrera que se muestran por cada segundo real, según la distancia
RITMO = {300: 1.25, 1000: 1.9, 3000: 3.3}
PRESENTA_CADA = 1.6        # segundos que se muestra la ficha de cada caballo
VENTANA_REPETICION = 2.4   # segundos de carrera que se repiten antes de la meta
DURACION_REPETICION = 4.2  # segundos reales que dura la repetición


def _suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class EscenaCarrera:
    def __init__(self, juego):
        self.j = juego
        self.b_vel = [Boton((1088 + n * 62, 10, 56, 38), f"x{v}", self._fijar_velocidad, "opcion", 24, v)
                      for n, v in enumerate((1, 2, 4))]
        self.velo_flash = pygame.Surface((ui.ANCHO, ui.ALTO))
        self.velo_flash.fill((255, 255, 255))
        # viñeta (bordes oscuros) para la repetición
        self.vineta = pygame.Surface((ui.ANCHO, ui.ALTO), pygame.SRCALPHA)
        for k in range(60):
            alfa = int(150 * (1 - k / 60) ** 2)
            pygame.draw.rect(self.vineta, (0, 0, 0, alfa), (k * 2, k * 2, ui.ANCHO - k * 4, ui.ALTO - k * 4), 2)

    # ------------------------------------------------------------------
    def entrar(self, apuesta=None, salon=False):
        j = self.j
        cfg = j.config
        self.salon = salon
        self.apuesta = None if salon else apuesta
        self.distancia = cfg["distancia"]
        self.clima = cfg["clima"]
        self.cuotas = sim.cuotas_casa(j.caballos, self.distancia, self.clima)
        self.params = [sim.parametros(c, self.clima) for c in j.caballos]
        # La carrera completa se simula aquí, de una sola vez.
        self.trayectorias, self.tiempos = sim.simular_trayectorias(self.params, self.distancia, random.Random())
        self.orden = sim.orden_de_llegada(self.tiempos)
        self.probs = sim.probabilidad_teorica(self.params, self.distancia)
        self.t = 0.0                      # segundos de carrera
        self.reloj = 0.0                  # segundos reales en la fase actual
        self.fase = "presentacion"
        self.velocidad = 1
        self.ritmo = RITMO.get(self.distancia, 2.0)
        self.lenta = False
        self.fases_galope = [random.random() for _ in j.caballos]
        self.cuenta = 3
        self.flash = 0.0
        self.t_max = 0.0                  # hasta dónde llegó la carrera (la repetición vuelve atrás)
        self.repetida = False
        self.flashes = efectos.Flashes()
        self.disparos_oidos = 0
        self.reloj_envio = 0.0
        self.xs = [0.0] * len(j.caballos)
        j.pista.configurar(self.distancia, self.clima)
        j.pista.enfocar(self.xs)
        j.cabina.limpiar()

        # ---- apuestas del salón (celulares) ----
        self.apuestas_salon = []
        if salon:
            self.apuestas_salon = j.sala.cerrar_apuestas()
            conteo = [0] * len(j.caballos)
            for jg in self.apuestas_salon:
                conteo[jg["apuesta"]["caballo"]] += 1
            j.pista.conteo = conteo
        self.conteo = j.pista.conteo

        apostado = self.apuesta["caballo"] if self.apuesta else None
        monto = self.apuesta["monto"] if self.apuesta else 0
        self.narrador = comentarios.Narrador(j.cabina, j.caballos, self.distancia, self.clima,
                                             self.probs, apostado, monto)
        self.narrador.presentacion(sim.nombre_distancia(self.distancia))
        if salon:
            n = len(self.apuestas_salon)
            if n:
                fav = max(range(len(conteo)), key=lambda i: conteo[i])
                j.cabina.decir(comentarios.NARRADOR,
                               f"En el salón hay {n} {'apuesta' if n == 1 else 'apuestas'}. "
                               f"El más apostado es {j.caballos[fav].nombre}, con {conteo[fav]}.")
            else:
                j.cabina.decir(comentarios.NARRADOR, "Nadie en el salón apostó esta vez. ¡Que corran igual!")
        j.sonidos.tocar("fanfarria", 0.7)

    def salir(self):
        self.j.sonidos.bucle("galope", 0)
        self.j.sonidos.bucle("lluvia", 0)
        self.j.pista.conteo = None
        self.j.pista.foco = None

    def _fijar_velocidad(self, b):
        self.velocidad = b.dato

    # ------------------------------------------------------------------
    def clic(self, pos):
        for b in self.b_vel:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return
        self._saltar()

    def tecla(self, k):
        if k == pygame.K_ESCAPE:
            self.j.cabina.limpiar()
            if self.salon:
                self.j.sala.reabrir()         # se cancela: las apuestas siguen abiertas
                self.j.cambiar("salon")
            else:
                self.j.cambiar("apuestas")
        elif k in (pygame.K_SPACE, pygame.K_RETURN):
            if self.fase == "corriendo":
                self.velocidad = {1: 2, 2: 4, 4: 1}[self.velocidad]
            else:
                self._saltar()

    def _saltar(self):
        """Clic o ESPACIO: saltar la presentación, la foto o la repetición."""
        if self.fase == "presentacion":
            self.j.cabina.limpiar()
            self._a_fase("cuenta")
        elif self.fase == "foto" and self.reloj > 0.6:
            self._empezar_repeticion()
        elif self.fase == "repeticion" and self.reloj > 0.4:
            self._fin_repeticion()
        elif self.fase == "final":
            self._terminar()

    def _empezar_repeticion(self):
        if self.repetida:
            self._a_fase("final")
            return
        self.repetida = True
        self.t = max(0.0, self.tiempos[self.orden[0]] - VENTANA_REPETICION)
        self.xs = posiciones_en(self.trayectorias, self.t)
        self.j.pista.enfocar(self.xs)
        self.j.sonidos.tocar("pitido_largo", 0.35)
        self._a_fase("repeticion")

    def _fin_repeticion(self):
        self.t = self.tiempos[self.orden[0]]
        self.flash = 0.8
        self.j.sonidos.tocar("foto")
        self._a_fase("final")

    def _a_fase(self, fase):
        self.fase = fase
        self.reloj = 0.0
        if fase == "cuenta":
            self.cuenta = 3
            self.j.sonidos.tocar("pitido")

    def _terminar(self):
        datos = {"orden": self.orden, "tiempos": self.tiempos, "apuesta": self.apuesta,
                 "distancia": self.distancia, "clima": self.clima, "probs": self.probs,
                 "narrador": self.narrador}
        if self.salon:
            datos["filas"] = self.j.sala.terminar(self.orden, self.tiempos)
            self.j.cambiar("resultado_salon", datos=datos)
        else:
            self.j.cambiar("resultado", datos=datos)

    # ------------------------------------------------------------------
    def actualizar(self, dt):
        j = self.j
        self.reloj += dt
        ganador = self.orden[0]
        t_ganador = self.tiempos[ganador]
        previas = self.xs
        avance = 0.0                       # segundos de carrera que avanzan en este cuadro

        if self.fase == "presentacion":
            # se presenta cada caballo; se sigue cuando terminan la ronda y los comentaristas
            if self.reloj > PRESENTA_CADA * len(j.caballos) + 0.3 and j.cabina.libre():
                self._a_fase("cuenta")

        elif self.fase == "cuenta":
            paso = 3 - int(self.reloj / 0.8)
            if paso != self.cuenta and paso >= 1:
                self.cuenta = paso
                j.sonidos.tocar("pitido")
            if self.reloj >= 2.4:
                j.sonidos.tocar("campana", 0.9)
                self.narrador.salida()
                self._a_fase("corriendo")

        elif self.fase == "corriendo":
            xs_orden = sorted(self.xs, reverse=True)
            cerca = self.distancia - xs_orden[0] < max(18.0, 0.02 * self.distancia)
            self.lenta = cerca and (xs_orden[0] - xs_orden[1]) < 3.0
            factor = 0.4 if self.lenta else float(self.velocidad)
            avance = dt * self.ritmo * factor
            if self.t + avance >= t_ganador:
                # el ganador cruza la meta: se congela la imagen justo en ese instante
                avance = t_ganador - self.t
                self.t = t_ganador
                self.flash = 1.0
                self.lenta = False
                j.sonidos.tocar("foto")
                j.sonidos.tocar("ovacion", 0.9)
                self.narrador.llegada(self.orden, self.tiempos)
                self._a_fase("foto")
            else:
                self.t += avance

        elif self.fase == "foto":
            if self.reloj > 2.6:
                self._empezar_repeticion()
                previas = self.xs

        elif self.fase == "repeticion":
            avance = dt * VENTANA_REPETICION / DURACION_REPETICION
            if self.t + avance >= t_ganador:
                avance = 0.0
                self._fin_repeticion()
            else:
                self.t += avance

        elif self.fase == "final":
            avance = dt * self.ritmo * 2.2
            self.t += avance
            if self.t > max(self.tiempos) + 1.5 or self.reloj > 4.5:
                self._terminar()
                return

        self.xs = posiciones_en(self.trayectorias, self.t)
        velocidades = [(a - b) / avance if avance > 1e-9 else 0.0 for a, b in zip(self.xs, previas)]
        if self.fase in ("corriendo", "final", "repeticion"):
            # avance de la animación de galope (limitado para que no se vea "a saltos")
            if self.fase == "final":
                paso_visual = dt * 1.5
            elif self.fase == "repeticion":
                paso_visual = dt * 0.45
            elif self.lenta:
                paso_visual = dt * 0.5
            else:
                paso_visual = dt * min(1.7, float(self.velocidad))
            for i, v in enumerate(velocidades):
                self.fases_galope[i] = (self.fases_galope[i] + paso_visual * (1.2 + 0.085 * v)) % 1.0
            if self.fase == "corriendo":
                self.narrador.durante(self.xs)

        # público y sonidos de ambiente
        progreso = max(self.xs) / self.distancia
        emocion = 0.2 if self.fase in ("presentacion", "cuenta") else min(1.0, 0.25 + progreso ** 3)
        if self.fase in ("foto", "final", "repeticion"):
            emocion = 1.0
        j.pista.emocion = emocion
        j.pista.actualizar(dt, self.xs, velocidades if self.fase in ("corriendo", "final", "repeticion") else None)
        self.t_max = max(self.t_max, self.t)
        j.pista.foco = self._presentado() if self.fase == "presentacion" else None

        # flashes de los fotógrafos: más cuanto más cerca de la meta
        if self.fase == "corriendo":
            tasa = 0.0 if progreso < 0.75 else 2 + 14 * (progreso - 0.75) / 0.25
        else:
            tasa = {"foto": 16 if self.reloj < 1.0 else 5, "repeticion": 1.5, "final": 6}.get(self.fase, 0.0)
        self.flashes.actualizar(dt, tasa)
        if self.flashes.disparos > self.disparos_oidos:
            if self.flashes.disparos - self.disparos_oidos >= 3 or random.random() < 0.3:
                j.sonidos.tocar("foto", 0.12)
            self.disparos_oidos = self.flashes.disparos

        # modo salón: se envía a los celulares cómo va la carrera (10 veces por segundo)
        if self.salon:
            self.reloj_envio -= dt
            if self.reloj_envio <= 0:
                self.reloj_envio = 0.1
                quien, texto = j.cabina.actual if j.cabina.actual else (None, "")
                ganador_ya = self.orden[0] if self.fase in ("foto", "repeticion", "final") else None
                xs_envio = self.xs if self.fase != "repeticion" else posiciones_en(self.trayectorias, self.t_max)
                j.sala.actualizar_vivo(self.fase, xs_envio, self.t, texto,
                                       comentarios.NOMBRES[quien] if quien is not None else "", ganador_ya)
        j.sonidos.bucle("publico", 0.10 + 0.35 * emocion)
        j.sonidos.bucle("galope", 0.45 if self.fase in ("corriendo", "final") else 0.0)
        j.sonidos.bucle("lluvia", 0.5 if self.clima == "lluvia" else 0.0)
        self.flash = max(0.0, self.flash - dt * 2.5)
        for b in self.b_vel:
            b.activo = b.dato == self.velocidad

    # ------------------------------------------------------------------
    def dibujar(self, surf, raton):
        j = self.j
        apostado = self.apuesta["caballo"] if self.apuesta else None
        quietos = self.fase in ("presentacion", "cuenta")
        fases = [None] * len(self.xs) if quietos else self.fases_galope
        j.pista.techo_rotulo = 330 if self.fase in ("foto", "final") else 0
        j.pista.dibujar(surf, self.xs, fases, apostado)
        self.flashes.dibujar(surf)
        if self.fase == "repeticion":
            surf.blit(self.vineta, (0, 0))

        orden_actual = sorted(range(len(self.xs)), key=lambda i: -self.xs[i])
        lider = orden_actual[0]

        # ---- barra superior: recorrido ----
        ui.panel(surf, (226, 8, 848, 44), (10, 14, 28), None, 12, alfa=205)
        x0, x1 = 300, 976
        pygame.draw.line(surf, (90, 100, 130), (x0, 30), (x1, 30), 4)
        for n in range(1, 4):
            xm = x0 + (x1 - x0) * n / 4
            pygame.draw.line(surf, (90, 100, 130), (xm, 24), (xm, 36), 2)
        for fila in range(4):          # banderita de meta
            for col in range(2):
                color = (245, 245, 245) if (fila + col) % 2 == 0 else (20, 20, 24)
                pygame.draw.rect(surf, color, (x1 + 4 + col * 6, 18 + fila * 6, 6, 6))
        ui.texto(surf, "SALIDA", (x0 - 18, 30), 16, ui.GRIS, "midright")
        for i in reversed(orden_actual):
            frac = max(0.0, min(1.0, self.xs[i] / self.distancia))
            insignia(surf, j.caballos[i], (int(x0 + (x1 - x0) * frac), 30), 11, 19)
        falta = max(0, self.distancia - self.xs[lider])
        ui.texto(surf, f"{falta:.0f} m", (1066, 30), 21, ui.BLANCO, "midright")

        # ---- tabla de posiciones ----
        ui.panel(surf, (10, 8, 208, 232), (10, 14, 28), None, 12, alfa=205)
        ui.texto(surf, f"{sim.nombre_distancia(self.distancia).upper()} · {self.distancia} m",
                 (22, 16), 19, ui.ORO)
        ui.texto(surf, nombre_clima(self.clima), (206, 16), 19, ui.GRIS, "topright")
        for pos, i in enumerate(orden_actual):
            c = j.caballos[i]
            y = 42 + pos * 32
            if apostado == i:
                ui.panel(surf, (14, y - 2, 200, 30), (90, 74, 20), ui.ORO, 7, grosor=1)
            ui.texto(surf, f"{pos + 1}º", (22, y + 5), 21, ui.BLANCO)
            insignia(surf, c, (64, y + 13), 11, 19)
            ui.texto(surf, c.nombre, (82, y + 4), 22, ui.BLANCO)
            if pos > 0 and not quietos:
                dif = self.xs[lider] - self.xs[i]
                ui.texto(surf, f"-{dif:.0f} m", (208, y + 6), 18, ui.GRIS, "topright")

        # ---- velocidad ----
        ui.panel(surf, (1082, 8, 188, 44), (10, 14, 28), None, 12, alfa=205)
        for b in self.b_vel:
            b.dibujar(surf, raton)

        # ---- comentaristas ----
        comentarios.dibujar_burbuja(surf, j.cabina, j.retratos, (226, 60, 848, 104))

        # ---- tu apuesta, en vivo (o las del salón) ----
        if self.apuesta:
            self._dibujar_apuesta(surf, orden_actual)
        elif self.salon:
            self._dibujar_salon(surf, orden_actual)

        # ---- textos según la fase ----
        centro = (ui.ANCHO // 2, 300)
        if self.fase == "presentacion":
            self._dibujar_ficha_presentacion(surf)
            ui.texto(surf, "Clic o ESPACIO para empezar la carrera", (ui.ANCHO // 2, ui.ALTO - 16), 22,
                     ui.BLANCO, "midbottom", sombra=(0, 0, 0))
        elif self.fase == "cuenta":
            pulso = 1.0 - (self.reloj / 0.8) % 1.0
            tam = int(150 + 70 * pulso)
            ui.texto(surf, str(self.cuenta), centro, tam, ui.ORO, "center", sombra=(0, 0, 0))
        elif self.fase == "corriendo":
            if self.reloj < 1.2:
                ui.texto(surf, "¡LARGARON!", centro, 110, ui.ORO, "center", sombra=(0, 0, 0))
            if self.lenta:
                ui.panel(surf, (ui.ANCHO // 2 - 110, 172, 220, 34), (160, 30, 40), (255, 255, 255), 8)
                ui.texto(surf, "CÁMARA LENTA", (ui.ANCHO // 2, 189), 24, ui.BLANCO, "center")
        elif self.fase == "repeticion":
            caja = pygame.Rect(0, 0, 330, 46)
            caja.center = (ui.ANCHO // 2, 196)
            ui.panel(surf, caja, (170, 24, 36), (255, 255, 255), 10, grosor=2)
            if int(self.reloj * 2.5) % 2 == 0:
                pygame.draw.circle(surf, (255, 255, 255), (caja.x + 26, caja.centery), 8)
            ui.texto(surf, "REPETICIÓN", (caja.x + 46, caja.centery + 1), 30, ui.BLANCO, "midleft")
            ui.texto(surf, "×¼", (caja.right - 16, caja.centery + 1), 26, (255, 220, 220), "midright")
            ui.texto(surf, "Clic o ESPACIO para saltar", (ui.ANCHO // 2, 232), 19, ui.BLANCO, "center",
                     sombra=(0, 0, 0))
        elif self.fase in ("foto", "final"):
            ganador = self.orden[0]
            margen = self.tiempos[self.orden[1]] - self.tiempos[ganador]
            if self.fase == "foto":
                # línea roja de la foto de llegada: sobre la meta y en el carril del ganador
                pygame.draw.line(surf, (255, 40, 40), (j.pista.x_meta(392), 392),
                                 (j.pista.x_meta(ui.ALTO), ui.ALTO), 2)
                yg = _pista.CARRIL_Y[ganador]
                xg = j.pista.x_meta(yg)
                pygame.draw.line(surf, (255, 40, 40), (xg, yg + 6), (xg, yg - 150 * _pista.ESCALA_CARRIL[ganador]), 3)
            titulo = "¡FOTO FINISH!" if margen < 0.06 else "¡GANADOR!"
            caja = pygame.Rect(0, 0, 620, 132)
            caja.center = (ui.ANCHO // 2, 258)
            ui.panel(surf, caja, (10, 14, 28), ui.ORO, 18, alfa=228, grosor=3)
            ui.texto(surf, titulo, (caja.centerx, caja.y + 14), 34, ui.ORO, "midtop")
            c = j.caballos[ganador]
            r = ui.texto(surf, c.nombre.upper(), (caja.centerx + 22, caja.y + 46), 60, ui.BLANCO, "midtop")
            insignia(surf, c, (r.x - 30, r.centery - 2), 20, 30)
            detalle = (f"por {ui.decimal(margen)} s sobre {j.caballos[self.orden[1]].nombre}"
                       f"  ·  tiempo {ui.decimal(self.tiempos[ganador])} s")
            ui.texto(surf, detalle, (caja.centerx, caja.bottom - 12), 22, ui.GRIS, "midbottom")

        # ---- resultado de la apuesta, apenas se define ----
        if self.apuesta and self.fase in ("foto", "final", "repeticion"):
            resultado = self._resultado_apuesta()
            if resultado is not None:
                gano = resultado > 0
                # abajo, como los rótulos de la televisión: así no tapa la llegada
                cinta = pygame.Rect(0, 0, 580, 50)
                cinta.center = (ui.ANCHO // 2, 686)
                ui.panel(surf, cinta, (16, 110, 60) if gano else (140, 32, 40), (255, 255, 255), 14, grosor=2)
                surf.blit(j.ficha_grande, (cinta.x + 10, cinta.y + 3))
                if gano:
                    mensaje = f"¡TU APUESTA GANÓ!   +{ui.miles(resultado)} FICHAS"
                else:
                    mensaje = f"TU APUESTA NO GANÓ   −{ui.miles(-resultado)} FICHAS"
                ui.texto(surf, mensaje, (cinta.centerx + 22, cinta.centery + 1), 32, ui.BLANCO, "center",
                         max_ancho=cinta.w - 80)

        if self.flash > 0:
            self.velo_flash.set_alpha(int(230 * self.flash))
            surf.blit(self.velo_flash, (0, 0))

    # ------------------------------------------------------------------
    # La apuesta del jugador
    # ------------------------------------------------------------------
    def _cobro(self, acierta: bool, a=None) -> float:
        """Ganancia (+) si la apuesta acierta o pérdida (−) si no."""
        a = a or self.apuesta
        return a["monto"] * (a["cuota"] - 1.0) if acierta else -float(a["monto"])

    def _resultado_apuesta(self):
        """
        Devuelve None mientras la apuesta no esté decidida. Cuando se decide,
        devuelve cuánto gana (+) o pierde (−) el jugador.
          * Apuesta a ganador: se decide cuando el primer caballo cruza la meta.
          * Apuesta a podio: se decide cuando cruza su caballo o cuando ya cruzaron tres.
        """
        return self._decidir(self.apuesta)

    def _decidir(self, a):
        """Resultado (+ ganancia / − pérdida) de una apuesta, o None si todavía no se sabe."""
        i = a["caballo"]
        if self.fase not in ("foto", "final", "repeticion"):
            return None
        t = max(self.t, self.t_max)
        if a["tipo"] == "ganador":
            return self._cobro(self.orden[0] == i, a)
        cruzaron = sum(1 for tl in self.tiempos if tl <= t + 1e-9)
        if self.tiempos[i] <= t + 1e-9 or cruzaron >= 3:
            return self._cobro(i in self.orden[:3], a)
        return None

    def _dibujar_apuesta(self, surf, orden_actual):
        """Tarjeta con la apuesta y cómo va en este momento."""
        j = self.j
        a = self.apuesta
        c = j.caballos[a["caballo"]]
        tipo = "GANADOR" if a["tipo"] == "ganador" else "PODIO (TOP 3)"
        tarjeta = pygame.Rect(10, 248, 312, 86)
        resultado = self._resultado_apuesta()
        if resultado is None:
            fondo, borde = (10, 14, 28), ui.ORO
        elif resultado > 0:
            fondo, borde = (12, 60, 38), ui.VERDE
        else:
            fondo, borde = (70, 20, 28), ui.ROJO
        ui.panel(surf, tarjeta, fondo, borde, 12, alfa=232, grosor=2)
        surf.blit(j.ficha, (tarjeta.x + 10, tarjeta.y + 8))
        ui.texto(surf, f"TU APUESTA · {tipo} · PAGA × {ui.decimal(a['cuota'])}",
                 (tarjeta.x + 46, tarjeta.y + 8), 17, ui.ORO, max_ancho=tarjeta.w - 56)
        insignia(surf, c, (tarjeta.x + 58, tarjeta.y + 40), 12, 20)
        ui.texto(surf, f"{ui.miles(a['monto'])} fichas a {c.nombre}", (tarjeta.x + 78, tarjeta.y + 30), 25, ui.BLANCO,
                 max_ancho=tarjeta.w - 88)
        if resultado is not None:
            if resultado > 0:
                estado, color = f"¡GANASTE +{ui.miles(resultado)} fichas!", ui.VERDE
            else:
                estado, color = f"Perdiste {ui.miles(-resultado)} fichas", ui.ROJO
        elif self.fase in ("presentacion", "cuenta"):
            estado, color = f"Si acierta, ganas +{ui.miles(self._cobro(True))} fichas", ui.BLANCO
        else:
            pos = orden_actual.index(a["caballo"])
            acierta = pos == 0 if a["tipo"] == "ganador" else pos < 3
            if acierta:
                estado, color = f"Va {pos + 1}º. Si termina así: +{ui.miles(self._cobro(True))}", ui.VERDE
            else:
                estado, color = f"Va {pos + 1}º. Si termina así: −{ui.miles(a['monto'])}", ui.ROJO
        ui.texto(surf, estado, (tarjeta.x + 14, tarjeta.y + 60), 22, color, max_ancho=tarjeta.w - 24)

    # ------------------------------------------------------------------
    # Presentación tipo televisión
    # ------------------------------------------------------------------
    def _presentado(self):
        if self.fase != "presentacion":
            return None
        return int(self.reloj / PRESENTA_CADA) % len(self.j.caballos)

    def _dibujar_ficha_presentacion(self, surf):
        j = self.j
        i = self._presentado()
        c = j.caballos[i]
        local = self.reloj % PRESENTA_CADA
        visible = _suave(min(local / 0.3, (PRESENTA_CADA - local) / 0.25))
        ficha = pygame.Rect(0, 0, 640, 112)
        ficha.center = (ui.ANCHO // 2 + int((1 - visible) * 120), 236)
        capa = pygame.Surface(ficha.size, pygame.SRCALPHA)
        ui.panel(capa, capa.get_rect(), (10, 14, 28), ui.ORO, 16, alfa=235, grosor=2)
        pygame.draw.rect(capa, c.color, (0, 12, 10, ficha.h - 24), border_radius=4)
        insignia(capa, c, (62, 56), 34, 44)
        ui.texto(capa, f"PRESENTACIÓN · CABALLO {i + 1} DE {len(j.caballos)}", (112, 12), 16, ui.ORO)
        ui.texto(capa, c.nombre.upper(), (110, 30), 44, ui.BLANCO)
        ui.texto(capa, c.apodo, (ficha.w - 16, 40), 21, ui.GRIS, "topright", max_ancho=250)
        mu, sigma = self.params[i]
        datos = (f"Probabilidad de ganar {ui.porcentaje(self.probs[i])}  ·  Paga × "
                 f"{ui.decimal(self.cuotas['ganador'][i])}  ·  μ {ui.decimal(mu)} m/s  ·  σ {ui.decimal(sigma)}")
        if self.salon and self.conteo:
            n = self.conteo[i]
            datos += f"  ·  {n} {'apuesta' if n == 1 else 'apuestas'}"
        ui.texto(capa, datos, (112, 80), 19, (210, 216, 232), max_ancho=ficha.w - 126)
        capa.set_alpha(int(255 * visible))
        surf.blit(capa, ficha)

    # ------------------------------------------------------------------
    # Modo salón: tabla en vivo de las apuestas de los celulares
    # ------------------------------------------------------------------
    def _dibujar_salon(self, surf, orden_actual):
        j = self.j
        filas = []
        for jg in self.apuestas_salon:
            a = jg["apuesta"]
            r = self._decidir(a)
            if r is None:
                if self.fase in ("presentacion", "cuenta"):
                    r, seguro = None, False
                else:
                    pos = orden_actual.index(a["caballo"])
                    acierta = pos == 0 if a["tipo"] == "ganador" else pos < 3
                    r, seguro = self._cobro(acierta, a), False
            else:
                seguro = True
            filas.append((jg["nombre"], a, r, seguro))
        n = len(filas)
        maximo = 7
        alto = 40 + 28 * min(n, maximo) + (24 if n > maximo else 0) + (0 if n else 28)
        tarjeta = pygame.Rect(10, 248, 312, alto)
        ui.panel(surf, tarjeta, (10, 14, 28), ui.ORO, 12, alfa=228, grosor=2)
        ui.texto(surf, f"SALÓN · {n} {'APUESTA' if n == 1 else 'APUESTAS'}", (tarjeta.x + 12, tarjeta.y + 10),
                 18, ui.ORO)
        if self.fase not in ("presentacion", "cuenta"):
            ui.texto(surf, "si termina así", (tarjeta.right - 12, tarjeta.y + 12), 15, ui.GRIS, "topright")
        if not n:
            ui.texto(surf, "Nadie apostó en esta carrera", (tarjeta.x + 12, tarjeta.y + 40), 19, ui.GRIS)
        filas.sort(key=lambda f: -(f[2] if f[2] is not None else f[1]["monto"] * (f[1]["cuota"] - 1)))
        for k, (nombre, a, r, seguro) in enumerate(filas[:maximo]):
            y = tarjeta.y + 38 + k * 28
            insignia(surf, j.caballos[a["caballo"]], (tarjeta.x + 22, y + 11), 10, 17)
            ui.texto(surf, nombre, (tarjeta.x + 40, y + 1), 20, ui.BLANCO, max_ancho=150)
            if r is None:
                texto, color = f"{ui.miles(a['monto'])} × {ui.decimal(a['cuota'])}", ui.GRIS
            else:
                texto = ("+" if r > 0 else "−") + ui.miles(abs(r))
                color = ui.VERDE if r > 0 else ui.ROJO
            ui.texto(surf, texto, (tarjeta.right - 12, y + 1), 20 if not seguro else 22, color, "topright")
        if n > maximo:
            ui.texto(surf, f"y {n - maximo} más...", (tarjeta.x + 40, tarjeta.y + 38 + maximo * 28), 18, ui.GRIS)
