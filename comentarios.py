"""
GRAN PREMIO MONTE CARLO - Los comentaristas
===========================================
Dos personajes narran la carrera:
  * Paco Galope (narrador): cuenta lo que pasa en la pista.
  * Dra. Azar (analista): explica lo que pasa con probabilidad y estadística.

Las frases se arman según lo que ocurre en la carrera (cambios de líder,
remontadas, recta final...). Se muestran en pantalla y, si el equipo tiene
sintetizador de voz, también se escuchan.
"""

from __future__ import annotations

import random

NARRADOR, ANALISTA = 0, 1
NOMBRES = ["Paco Galope", "Dra. Azar"]
LUGARES = ["primer", "segundo", "tercer", "cuarto", "quinto", "último"]


class Cabina:
    """Cabina de transmisión: muestra y dice una frase a la vez."""

    def __init__(self, voz):
        self.voz = voz
        self.actual = None        # (quién, texto) que se muestra ahora
        self.edad = 0.0           # segundos que lleva en pantalla
        self.duracion = 0.0       # segundos que tarda en decirse
        self.cola = []

    def decir(self, quien: int, texto: str, urgente: bool = False):
        """Agrega una frase. Las urgentes interrumpen a las demás."""
        if urgente:
            self.cola.clear()
            self._mostrar(quien, texto, True)
        else:
            self.cola.append((quien, texto))

    def _mostrar(self, quien, texto, urgente=False):
        self.actual = (quien, texto)
        self.edad = 0.0
        self.duracion = max(1.6, self.voz.duracion(texto))
        self.voz.decir(texto, quien, urgente)

    def actualizar(self, dt: float):
        self.edad += dt
        self.voz.actualizar()
        if self.actual is not None and self.edad < self.duracion:
            return
        if self.cola:
            self._mostrar(*self.cola.pop(0))

    def libre(self) -> bool:
        """True cuando ya se dijo todo lo pendiente."""
        return not self.cola and (self.actual is None or self.edad >= self.duracion)

    def silencio(self) -> float:
        """Segundos transcurridos desde que terminó la última frase."""
        if self.actual is None:
            return 99.0
        return self.edad - self.duracion

    def limpiar(self):
        self.cola.clear()
        self.actual = None
        self.voz.callar()


class Narrador:
    """Decide QUÉ decir en cada momento de la carrera."""

    def __init__(self, cabina, caballos, distancia, clima, probabilidades,
                 apostado=None, monto=0, rng=None):
        self.cabina = cabina
        self.caballos = caballos
        self.distancia = distancia
        self.clima = clima
        self.probs = probabilidades
        self.apostado = apostado
        self.monto = monto
        self.rng = rng or random.Random()
        k = len(caballos)
        self.favorito = max(range(k), key=lambda i: probabilidades[i])
        self.lider_ref = None
        self.orden_ref = list(range(k))
        self.hitos = set()
        self.dijo_recta = False
        self.ultimo_tipo = ""
        self.frases = 0
        self.analisis_dichos = set()
        self.umbral_recta = min(260.0, max(60.0, 0.14 * distancia))

    # -- utilidades --------------------------------------------------------
    def _n(self, i: int) -> str:
        return self.caballos[i].nombre

    def _elegir(self, opciones: list) -> str:
        return self.rng.choice(opciones)

    def _pct(self, i: int) -> str:
        p = self.probs[i] * 100
        return f"{p:.0f} %" if p >= 1 else "menos del 1 %"

    # -- antes de la carrera -------------------------------------------------
    def presentacion(self, nombre_carrera: str):
        pista = "pista mojada por la lluvia" if self.clima == "lluvia" else "pista seca y cielo despejado"
        self.cabina.decir(NARRADOR, f"¡Bienvenidos al Hipódromo Monte Carlo! Se corre la {nombre_carrera}, "
                                    f"{self.distancia} metros, con {pista}.")
        self.cabina.decir(ANALISTA, f"Según las cuentas, el favorito es {self._n(self.favorito)}, con "
                                    f"{self._pct(self.favorito)} de probabilidad. Pero el azar también corre.")
        if self.apostado is not None and self.monto > 0:
            self.cabina.decir(NARRADOR, f"Hay {self.monto} fichas apostadas a {self._n(self.apostado)}. ¡Suerte!")

    def salida(self):
        self.cabina.decir(NARRADOR, self._elegir(["¡Y arrancan!", "¡Se abren las puertas! ¡Largaron!",
                                                   "¡Partieron!"]), urgente=True)

    # -- durante la carrera ----------------------------------------------------
    def durante(self, xs: list):
        """Se llama en cada cuadro de la animación con las posiciones actuales."""
        k = len(xs)
        orden = sorted(range(k), key=lambda i: -xs[i])
        lider, segundo, tercero = orden[0], orden[1], orden[2]
        L = self.distancia
        avance = xs[lider] / L
        ventaja = xs[lider] - xs[segundo]

        # Recta final: frase urgente (interrumpe)
        if not self.dijo_recta and L - xs[lider] <= self.umbral_recta:
            self.dijo_recta = True
            if ventaja < 2.0:
                frase = f"¡Recta final! ¡{self._n(lider)} y {self._n(segundo)} llegan juntos!"
            else:
                frase = self._elegir([
                    f"¡Recta final! ¡{self._n(lider)} adelante, {self._n(segundo)} al acecho!",
                    f"¡Entran a la recta final! ¡Manda {self._n(lider)}, viene {self._n(segundo)}!",
                ])
            self._registrar(orden, "recta")
            self.cabina.decir(NARRADOR, frase, urgente=True)
            return

        if not self.cabina.libre() or self.cabina.silencio() < 0.35:
            return
        if self.lider_ref is None:           # primera frase tras la salida
            self.lider_ref = lider
            self.orden_ref = orden

        frase = None
        quien = NARRADOR
        tipo = ""
        pos_ref = {i: p for p, i in enumerate(self.orden_ref)}
        remontada = [i for p, i in enumerate(orden[:4]) if pos_ref[i] - p >= 2 and i != lider]

        if lider != self.lider_ref:
            tipo = "lider"
            frase = self._elegir([
                f"¡{self._n(lider)} toma la punta!",
                f"¡Cambio de líder! Ahora manda {self._n(lider)}.",
                f"¡{self._n(lider)} supera a {self._n(self.lider_ref)} y pasa al frente!",
                f"¡Atención! ¡{self._n(lider)} se pone adelante!",
            ])
        elif remontada and self.ultimo_tipo != "remontada":
            tipo = "remontada"
            i = remontada[0]
            lugar = LUGARES[orden.index(i)]
            frase = self._elegir([
                f"¡Ojo con {self._n(i)}, que viene remontando!",
                f"¡{self._n(i)} acelera y ya está en el {lugar} lugar!",
            ])
        elif self.dijo_recta:
            # en la recta final solo frases cortas
            if ventaja < 1.5 and self.ultimo_tipo != "duelo":
                tipo = "duelo"
                frase = f"¡{self._n(lider)} y {self._n(segundo)}, cabeza a cabeza!"
        else:
            for marca, nombre in ((0.25, "cuarto"), (0.5, "mitad"), (0.75, "tres")):
                if avance >= marca and marca not in self.hitos and avance < marca + 0.12:
                    self.hitos.add(marca)
                    tipo = "hito"
                    if marca == 0.25:
                        frase = f"Primer cuarto de carrera. {self._n(lider)} adelante y {self._n(segundo)} muy cerca."
                    elif marca == 0.5:
                        frase = (f"¡Mitad de carrera! Primero {self._n(lider)}, después {self._n(segundo)} "
                                 f"y {self._n(tercero)}.")
                    else:
                        frase = f"Quedan {int(round(L - xs[lider], -1))} metros. {self._n(lider)} sigue al frente."
                    break
                if avance >= marca:
                    self.hitos.add(marca)
            if frase is None:
                opciones = []
                if ventaja < 1.5 and self.ultimo_tipo != "duelo":
                    opciones.append(("duelo", NARRADOR, self._elegir([
                        f"¡{self._n(lider)} y {self._n(segundo)} van cabeza a cabeza!",
                        f"¡Nadie cede! {self._n(lider)} y {self._n(segundo)}, parejos adelante.",
                        f"{self._n(lider)} y {self._n(segundo)} pelean la punta metro a metro.",
                    ])))
                if ventaja > max(8.0, 0.012 * L) and self.ultimo_tipo != "fuga":
                    opciones.append(("fuga", NARRADOR, self._elegir([
                        f"{self._n(lider)} se escapa. Ya son {ventaja:.0f} metros de ventaja.",
                        f"¡{self._n(lider)} manda con {ventaja:.0f} metros de luz!",
                    ])))
                if self.apostado is not None and self.ultimo_tipo != "apuesta" and self.frases >= 1:
                    p = orden.index(self.apostado)
                    if p == 0:
                        texto = f"¡Tu caballo, {self._n(self.apostado)}, va ganando!"
                    elif p == k - 1:
                        texto = f"Tu caballo, {self._n(self.apostado)}, va de último. Todavía hay tiempo."
                    else:
                        texto = f"Tu caballo, {self._n(self.apostado)}, va en el {LUGARES[p]} lugar."
                    opciones.append(("apuesta", NARRADOR, texto))
                analisis = self._analisis(orden, avance)
                if analisis and self.ultimo_tipo != "analisis":
                    opciones.append(("analisis", ANALISTA, analisis))
                if self.ultimo_tipo != "resumen":
                    opciones.append(("resumen", NARRADOR, self._elegir([
                        f"Por ahora: {self._n(lider)}, {self._n(segundo)} y {self._n(tercero)}.",
                        f"{self._n(orden[-1])} cierra el grupo.",
                        f"{self._n(lider)} marca el paso, con {self._n(segundo)} pegado.",
                    ])))
                if opciones:
                    tipo, quien, frase = self.rng.choice(opciones[:3])

        if frase:
            self._registrar(orden, tipo)
            self.cabina.decir(quien, frase)

    def _registrar(self, orden, tipo):
        self.lider_ref = orden[0]
        self.orden_ref = orden
        self.ultimo_tipo = tipo
        self.frases += 1

    def _analisis(self, orden, avance):
        """Comentario 'de laboratorio' de la analista (cada uno se dice una sola vez)."""
        lider = orden[0]
        candidatos = []
        if "distancia" not in self.analisis_dichos:
            if self.distancia <= 400:
                candidatos.append(("distancia", "En una carrera tan corta la suerte pesa muchísimo. "
                                                "Cualquiera puede ganar."))
            elif self.distancia >= 2500:
                candidatos.append(("distancia", "En una carrera larga la suerte se compensa "
                                                "y termina mandando el promedio."))
            else:
                candidatos.append(("distancia", "Recuerden: cada segundo, cada caballo avanza "
                                                "una cantidad al azar."))
        if "sorpresa" not in self.analisis_dichos and self.probs[lider] < 0.10 and avance > 0.3:
            candidatos.append(("sorpresa", f"{self._n(lider)} solo tenía {self._pct(lider)} de probabilidad "
                                           f"de ganar. ¿Habrá batacazo?"))
        if "favorito" not in self.analisis_dichos and orden.index(self.favorito) >= 3 and avance > 0.3:
            lugar = LUGARES[orden.index(self.favorito)]
            candidatos.append(("favorito", f"El favorito, {self._n(self.favorito)}, va en el {lugar} lugar. "
                                           f"Ser favorito no es tener la carrera ganada."))
        if "lluvia" not in self.analisis_dichos and self.clima == "lluvia":
            candidatos.append(("lluvia", "Con lluvia todos corren más irregular. Atentos a las sorpresas."))
        if not candidatos:
            return None
        clave, texto = candidatos[-1]
        self.analisis_dichos.add(clave)
        return texto

    # -- llegada -------------------------------------------------------------------
    def llegada(self, orden: list, tiempos: list):
        ganador, segundo = orden[0], orden[1]
        margen = tiempos[segundo] - tiempos[ganador]
        if margen < 0.06:
            frase = f"¡Final de fotografía! ¡Gana {self._n(ganador)} por una nariz!"
        elif margen < 0.4:
            frase = f"¡{self._n(ganador)} cruza la meta! ¡Gana por muy poco sobre {self._n(segundo)}!"
        else:
            frase = self._elegir([f"¡{self._n(ganador)} cruza la meta! ¡Ganó {self._n(ganador)}!",
                                  f"¡Y gana {self._n(ganador)}! ¡Qué carrera!"])
        self.cabina.decir(NARRADOR, frase, urgente=True)

    def cierre(self, ganador: int, resultado_apuesta: float | None):
        """Comentarios de la pantalla de resultados."""
        p = self.probs[ganador]
        if p < 0.08:
            cada = max(2, round(1 / max(p, 0.001)))
            extra = f"¡Un batacazo! Algo así pasa más o menos una de cada {cada} carreras."
        elif p >= 0.25:
            extra = "Era de los favoritos: un resultado esperado."
        else:
            extra = "Un resultado normal dentro del azar."
        self.cabina.decir(ANALISTA, f"{self._n(ganador)} tenía {self._pct(ganador)} de probabilidad de ganar. {extra}")
        if resultado_apuesta is not None:
            if resultado_apuesta > 0:
                self.cabina.decir(NARRADOR, f"¡Y tú ganas {resultado_apuesta:.0f} fichas! ¡Felicitaciones!")
            else:
                self.cabina.decir(NARRADOR, "Esta vez no fue. Una sola carrera no dice nada: "
                                            "hay que simular miles.")


def dibujar_burbuja(surf, cabina, retratos, rect, siempre=False):
    """Dibuja el globo con el retrato del comentarista y la frase actual."""
    import pygame
    import ui
    if cabina.actual is None or (not siempre and cabina.silencio() > 3.5):
        return
    quien, texto = cabina.actual
    rect = pygame.Rect(rect)
    ui.panel(surf, rect, (12, 16, 30), (255, 255, 255), 16, alfa=212, grosor=2)
    retrato = retratos[quien]
    surf.blit(retrato, (rect.x + 10, rect.centery - retrato.get_height() // 2))
    x = rect.x + retrato.get_width() + 24
    color = ui.ORO if quien == NARRADOR else (94, 234, 212)
    ui.texto(surf, NOMBRES[quien].upper(), (x, rect.y + 9), 19, color)
    ancho = rect.right - x - 14
    tam = 27
    lineas = ui.envolver(texto, tam, ancho)
    while len(lineas) > 2 and tam > 19:
        tam -= 2
        lineas = ui.envolver(texto, tam, ancho)
    alto = ui.fuente(tam).get_height() + 2
    y = rect.y + 30 + max(0, (rect.h - 36 - alto * len(lineas)) // 2)
    for linea in lineas[:3]:
        surf.blit(ui.render(linea, tam, ui.BLANCO), (x, y))
        y += alto
