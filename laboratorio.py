"""
GRAN PREMIO MONTE CARLO - Laboratorio
=====================================
Aquí está la parte "seria" del proyecto: se simulan miles de carreras y se
ven los resultados en vivo, en cinco pestañas:

    1 Probabilidades  barras con la probabilidad de ganar, su margen de error,
                      la comparación con la teoría y el valor esperado de apostar
    2 Convergencia    cómo se estabiliza la estimación al aumentar las carreras
    3 Tiempos         distribución del tiempo de llegada de cada caballo
    4 Distancias      ley de los grandes números: suerte vs. promedio
    5 Apostador       qué pasa con el saldo según la estrategia de apuesta

Teclas: 1-5 cambian de pestaña, ESPACIO simula o pausa.
"""

from __future__ import annotations

import math
import os
import pathlib
import random
import time
import webbrowser

import pygame

import informe
import rutas
import simulacion as sim
import ui
from escenas import insignia, nombre_clima
from ui import Boton

PESTANAS = ["1 Probabilidades", "2 Convergencia", "3 Tiempos", "4 Distancias", "5 Apostador"]

EXPLICACION = [
    "Qué muestra: cada barra es la fracción de las carreras que ganó cada caballo. La raya blanca es el margen "
    "de error (intervalo de confianza del 95 %) y el rombo es el valor teórico, calculado con una fórmula "
    "independiente: si coinciden, la simulación queda validada. VALOR ESP. es lo que se gana o se pierde en "
    "promedio por cada ficha apostada.",
    "Qué muestra: cómo cambia la probabilidad estimada a medida que se simulan más carreras. Al principio salta "
    "mucho y después se estabiliza. Las dos líneas grises forman un embudo: es el error esperado, que se reduce "
    "como 1/√N. Por eso con pocas carreras no se puede confiar en el resultado.",
    "Qué muestra: cuánto tarda cada caballo en llegar a la meta. Una curva angosta es un caballo regular "
    "(σ pequeña); una curva ancha, uno impredecible (σ grande). Gana quien llega antes: los irregulares ganan "
    "cuando les toca un día del lado izquierdo de su curva.",
    "Qué muestra: la probabilidad de ganar de cada caballo según el largo de la carrera. En carreras cortas pesa "
    "la suerte y gana seguido el más irregular; en las largas la suerte se compensa y domina el de mayor velocidad "
    "media. Puntos: simulación. Líneas finas: fórmula teórica.",
    "Qué muestra: el saldo de 40 apostadores que juegan 200 carreras seguidas con una estrategia fija. La línea "
    "gruesa es el promedio y las delgadas son apostadores individuales. Con cuotas que pagan menos de lo justo "
    "el saldo baja; solo sube la estrategia que aprovecha los errores de la casa.",
]

COLOR_ESTRATEGIA = {"favorito": ui.AZUL, "batacazo": ui.ROJO, "azar": (200, 204, 216), "valor": ui.VERDE}
POR_DISTANCIA = {1000: 400, 10000: 2000, 50000: 6000}
FONDO_GRAFICA = (17, 24, 44)


def _mezcla(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _punteada(surf, color, p1, p2, largo=6, grosor=1):
    """Línea de trazos entre dos puntos."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    total = math.hypot(dx, dy)
    if total <= 0:
        return
    n = int(total // (largo * 2)) + 1
    for k in range(n):
        a = k * 2 * largo / total
        b = min(1.0, (k * 2 + 1) * largo / total)
        pygame.draw.line(surf, color, (p1[0] + dx * a, p1[1] + dy * a), (p1[0] + dx * b, p1[1] + dy * b), grosor)


class EscenaLaboratorio:
    def __init__(self, juego):
        self.j = juego
        self.distancia = 1000
        self.clima = "seco"
        self.total = 10000
        self.semilla = 2026
        self.pestana = 0
        self.corriendo = False
        self.exp = None
        self.exp_dist = None
        self.exp_apos = None
        self.ritmo = 0.0
        self._marca = (0.0, 0)
        self.origen_ref = ""

        x = 24
        self.b_dist = [Boton((x + n * 89, 102, 83, 36), f"{m} m", self._fijar, "opcion", 21, ("distancia", m))
                       for n, (_, _, m) in enumerate(sim.DISTANCIAS)]
        self.b_clima = [Boton((x + n * 134, 168, 127, 36), nombre, self._fijar, "opcion", 21, ("clima", clave))
                        for n, (clave, nombre) in enumerate(sim.CLIMAS)]
        self.b_total = [Boton((x + n * 89, 234, 83, 36), ui.miles(m), self._fijar, "opcion", 21, ("total", m))
                        for n, m in enumerate((1000, 10000, 50000))]
        self.b_semilla = [Boton((x, 300, 127, 34), "Nueva semilla", self._semilla_nueva, "secundario", 19),
                          Boton((x + 134, 300, 127, 34), "Semilla 2026", self._semilla_fija, "secundario", 19)]
        self.b_simular = Boton((x, 352, 261, 58), "SIMULAR", self._simular, "verde", 34)
        self.b_reiniciar = Boton((x, 420, 127, 38), "Reiniciar", self._reiniciar, "secundario", 21)
        self.b_exportar = Boton((x + 134, 420, 127, 38), "Exportar", self._exportar, "secundario", 21)
        self.b_informe = Boton((x, 468, 261, 44), "DESCARGAR INFORME", self._informe, "primario", 23)
        self.preparando = False
        self.ver_explicacion = False
        self.b_pie = Boton((1112, 612, 148, 24), "Ver explicación", self._alternar_pie, "secundario", 16)
        self.b_menu = Boton((x, 658, 127, 38), "< Menú", lambda: juego.cambiar("menu"), "secundario", 21)
        self.b_taquilla = Boton((x + 134, 658, 127, 38), "Taquilla", lambda: juego.cambiar("apuestas"),
                                "secundario", 21)
        self.b_pestanas = [Boton((312 + n * 192, 12, 186, 40), nombre, self._fijar_pestana, "opcion", 22, n)
                           for n, nombre in enumerate(PESTANAS)]
        self.botones = (self.b_dist + self.b_clima + self.b_total + self.b_semilla + self.b_pestanas +
                        [self.b_simular, self.b_reiniciar, self.b_exportar, self.b_informe, self.b_menu,
                         self.b_taquilla])

    # ------------------------------------------------------------------
    # Experimentos
    # ------------------------------------------------------------------
    def entrar(self):
        self.j.cabina.limpiar()
        self.j.sonidos.detener_bucles()
        cfg = self.j.config
        if (cfg["distancia"], cfg["clima"]) != (self.distancia, self.clima) and self.exp is None:
            self.distancia, self.clima = cfg["distancia"], cfg["clima"]

    def salir(self):
        self.corriendo = False

    def _cuotas(self):
        return sim.cuotas_casa(self.j.caballos, self.distancia, self.clima)

    def _reiniciar(self):
        """Borra los resultados (se usa también al cambiar la configuración)."""
        self.corriendo = False
        self.exp = None
        self.exp_dist = None
        self.exp_apos = None
        self.ritmo = 0.0

    def _principal(self):
        if self.exp is None:
            self.exp = sim.Experimento(self.j.caballos, self.distancia, self.clima, self.semilla, self.total)
        return self.exp

    def _activo(self):
        """Experimento que corresponde a la pestaña que se está viendo."""
        if self.pestana <= 2:
            return self._principal()
        if self.pestana == 3:
            return self._distancias()
        return self._apostadores()

    def _distancias(self):
        if self.exp_dist is None:
            self.exp_dist = sim.ExperimentoDistancias(self.j.caballos, self.clima, self.semilla,
                                                      POR_DISTANCIA[self.total])
        return self.exp_dist

    def _apostadores(self):
        if self.exp_apos is None:
            if self.exp is not None and self.exp.n >= 2000:
                referencia = [self.exp.prob(i) for i in range(self.exp.k)]
                self.origen_ref = f"tu simulación de {ui.miles(self.exp.n)} carreras"
            else:
                referencia = self._principal().teorica
                self.origen_ref = "la fórmula teórica"
            self.exp_apos = sim.ExperimentoApostadores(self.j.caballos, self.distancia, self.clima,
                                                       self._cuotas(), referencia, self.semilla)
        return self.exp_apos

    def _fijar(self, b):
        campo, valor = b.dato
        if getattr(self, campo) != valor:
            setattr(self, campo, valor)
            self._reiniciar()

    def _fijar_pestana(self, b):
        self.pestana = b.dato
        self.corriendo = False
        self.ritmo = 0.0

    def _semilla_nueva(self):
        self.semilla = random.randint(1000, 9999)
        self._reiniciar()

    def _semilla_fija(self):
        if self.semilla != 2026:
            self.semilla = 2026
            self._reiniciar()

    def _simular(self):
        exp = self._activo()
        if exp.terminado:
            # repetir: mismo experimento desde cero (con la misma semilla da EXACTAMENTE lo mismo)
            if self.pestana <= 2:
                self.exp = None
            elif self.pestana == 3:
                self.exp_dist = None
            else:
                self.exp_apos = None
            exp = self._activo()
            self.corriendo = True
        else:
            self.corriendo = not self.corriendo
        self._marca = (time.perf_counter(), exp.hechas)

    def _exportar(self):
        carpeta = rutas.carpeta_resultados()
        try:
            os.makedirs(carpeta, exist_ok=True)
            marca = time.strftime("%Y%m%d_%H%M%S")
            base = os.path.join(carpeta, f"montecarlo_{self.distancia}m_{self.clima}_{marca}")
            guardados = []
            if self.exp is not None and self.exp.n > 0:
                self.exp.exportar_csv(base + ".csv", self._cuotas())
                guardados.append("tabla .csv")
            pygame.image.save(self.j.lienzo, base + ".png")
            guardados.append("imagen .png")
            self.j.avisar("Guardado en la carpeta 'resultados': " + " e ".join(guardados))
        except OSError as error:
            self.j.avisar(f"No se pudo guardar: {error}")

    # ------------------------------------------------------------------
    # Informe automático
    # ------------------------------------------------------------------
    def _informe(self):
        """Simula lo que falte (las 5 pestañas) y luego escribe el informe."""
        self.corriendo = False
        self.preparando = True

    def _paso_informe(self):
        """Un poco de trabajo por cuadro, para que la pantalla siga respondiendo."""
        # en orden: el de apostadores se crea DESPUÉS, para que use las probabilidades simuladas
        for crear in (self._principal, self._distancias, self._apostadores):
            exp = crear()
            if not exp.terminado:
                exp.avanzar(0.03)
                return
        self.preparando = False
        try:
            ruta = informe.generar(self.j, self)
        except OSError as error:
            self.j.avisar(f"No se pudo guardar el informe: {error}", 5)
            return
        self.j.sonidos.tocar("ganar", 0.6)
        self.j.avisar("Informe guardado en la carpeta 'resultados' y abierto en el navegador.", 5)
        try:
            webbrowser.open(pathlib.Path(ruta).resolve().as_uri())
        except Exception:
            pass
        self.ultimo_informe = ruta

    def _alternar_pie(self):
        self.ver_explicacion = not self.ver_explicacion

    def _conclusion(self):
        """Conclusión automática de la pestaña actual (solo si su experimento terminó)."""
        exp = self._activo()
        if not exp.terminado:
            return None
        if self.pestana == 0:
            f = informe.conclusion_probabilidades(exp, self._cuotas())
            casa = f[2]
            if ": paga de más en " in casa:          # versión corta para que quepa en pantalla
                casa = "La casa paga de más en " + casa.split(": paga de más en ")[1]
            return f[0] + " " + casa
        if self.pestana == 1:
            return " ".join(informe.conclusion_convergencia(exp)[:2])
        if self.pestana == 2:
            return " ".join(informe.conclusion_tiempos(exp))
        if self.pestana == 3:
            return " ".join(informe.conclusion_distancias(exp))
        return informe.conclusion_apostador(exp)[-1]

    # ------------------------------------------------------------------
    def clic(self, pos):
        if self.preparando:
            return
        if self.b_pie.clic(pos):
            self.j.sonidos.tocar("clic")
            return
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return

    def tecla(self, k):
        if self.preparando:
            if k == pygame.K_ESCAPE:
                self.preparando = False
                self.j.avisar("Informe cancelado.", 2)
            return
        if k == pygame.K_ESCAPE:
            self.j.cambiar("menu")
        elif k == pygame.K_SPACE:
            self._simular()
        elif pygame.K_1 <= k <= pygame.K_5:
            self.pestana = k - pygame.K_1
            self.corriendo = False
            self.ritmo = 0.0

    def actualizar(self, dt):
        for b in self.b_dist:
            b.activo = b.dato[1] == self.distancia
        for b in self.b_clima:
            b.activo = b.dato[1] == self.clima
        for b in self.b_total:
            b.activo = b.dato[1] == self.total
        for n, b in enumerate(self.b_pestanas):
            b.activo = n == self.pestana
        if self.preparando:
            self._paso_informe()
        exp = self._activo()
        if self.corriendo:
            exp.avanzar(0.012)
            ahora = time.perf_counter()
            t0, n0 = self._marca
            if ahora - t0 > 0.4:
                self.ritmo = (exp.hechas - n0) / (ahora - t0)
                self._marca = (ahora, exp.hechas)
            if exp.terminado:
                self.corriendo = False
                self.j.sonidos.tocar("ficha", 0.8)
        if self.corriendo:
            self.b_simular.etiqueta, self.b_simular.estilo = "PAUSAR", "rojo"
        elif exp.terminado:
            self.b_simular.etiqueta, self.b_simular.estilo = "REPETIR", "verde"
        elif exp.hechas > 0:
            self.b_simular.etiqueta, self.b_simular.estilo = "CONTINUAR", "verde"
        else:
            self.b_simular.etiqueta, self.b_simular.estilo = "SIMULAR", "verde"

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def dibujar(self, surf, raton):
        surf.fill(ui.FONDO)
        self._panel_control(surf, raton)
        for b in self.b_pestanas:
            b.dibujar(surf, raton)
        area = pygame.Rect(312, 60, 956, 540)
        ui.panel(surf, area, ui.PANEL, ui.BORDE, 14, grosor=1)
        [self._tab_probabilidades, self._tab_convergencia, self._tab_tiempos,
         self._tab_distancias, self._tab_apostador][self.pestana](surf, area)
        pie = pygame.Rect(312, 608, 956, 100)
        conclusion = self._conclusion()
        if conclusion and not self.ver_explicacion:
            ui.panel(surf, pie, (18, 48, 36), ui.VERDE, 12, grosor=1)
            ui.texto(surf, "CONCLUSIÓN (calculada con estos resultados)", (pie.x + 16, pie.y + 9), 17, ui.VERDE)
            ui.parrafo(surf, conclusion, (pie.x + 16, pie.y + 33), 19, ui.BLANCO, pie.w - 32, 1.12, 3)
        else:
            ui.panel(surf, pie, (30, 30, 20), (120, 100, 40), 12, grosor=1)
            ui.parrafo(surf, EXPLICACION[self.pestana], (pie.x + 16, pie.y + 10), 22, ui.BLANCO, pie.w - 32, 1.16, 5)
        if conclusion:
            self.b_pie.etiqueta = "Ver conclusión" if self.ver_explicacion else "Ver explicación"
            self.b_pie.dibujar(surf, raton)
        if self.preparando:
            self._dibujar_preparando(surf)

    def _dibujar_preparando(self, surf):
        velo = pygame.Surface((ui.ANCHO, ui.ALTO), pygame.SRCALPHA)
        velo.fill((6, 8, 16, 205))
        surf.blit(velo, (0, 0))
        caja = pygame.Rect(0, 0, 640, 250)
        caja.center = (ui.ANCHO // 2, ui.ALTO // 2)
        ui.panel(surf, caja, ui.PANEL, ui.ORO, 18, grosor=2)
        ui.texto(surf, "Preparando el informe...", (caja.centerx, caja.y + 26), 36, ui.ORO, "midtop")
        pasos = [("Probabilidades, convergencia y tiempos", self.exp),
                 ("Distancias", self.exp_dist), ("Estrategias de apuesta", self.exp_apos)]
        for n, (nombre, exp) in enumerate(pasos):
            y = caja.y + 90 + n * 40
            fr = 0.0 if exp is None else (exp.hechas / exp.total if exp.total else 1.0)
            ui.texto(surf, nombre, (caja.x + 30, y), 20, ui.BLANCO if fr < 1 else ui.VERDE)
            ui.barra(surf, (caja.x + 380, y + 4, 230, 12), fr, ui.VERDE)
        ui.texto(surf, "ESC para cancelar", (caja.centerx, caja.bottom - 20), 17, ui.GRIS, "midbottom")

    def _panel_control(self, surf, raton):
        ui.panel(surf, (12, 12, 285, 696), ui.PANEL, ui.BORDE, 14, grosor=1)
        ui.texto(surf, "LABORATORIO", (24, 22), 36, ui.ORO)
        ui.texto(surf, "Método de Monte Carlo", (25, 54), 20, ui.GRIS)
        ui.texto(surf, "DISTANCIA", (24, 84), 17, ui.GRIS)
        ui.texto(surf, "CLIMA", (24, 150), 17, ui.GRIS)
        ui.texto(surf, "CARRERAS A SIMULAR", (24, 216), 17, ui.GRIS)
        ui.texto(surf, "SEMILLA DEL AZAR", (24, 282), 17, ui.GRIS)
        ui.texto(surf, str(self.semilla), (285, 280), 21, ui.BLANCO, "topright")
        for b in self.botones:
            if b not in self.b_pestanas:
                b.dibujar(surf, raton)
        exp = self._activo()
        fraccion = exp.hechas / exp.total if exp.total else 0
        ui.barra(surf, (24, 528, 261, 14), fraccion, ui.VERDE)
        ui.texto(surf, f"{ui.miles(exp.hechas)} de {ui.miles(exp.total)} carreras", (24, 548), 21, ui.BLANCO)
        if self.corriendo and self.ritmo > 0:
            ui.texto(surf, f"{ui.miles(self.ritmo)} carreras por segundo", (24, 572), 19, ui.GRIS)
        elif exp.terminado:
            ui.texto(surf, "Simulación terminada", (24, 572), 19, ui.VERDE)
        elif exp.hechas == 0:
            ui.texto(surf, "Presiona SIMULAR (o ESPACIO)", (24, 572), 19, ui.GRIS)
        else:
            ui.texto(surf, "En pausa", (24, 572), 19, ui.ORO)
        if self.exp is not None and self.exp.n > 0:
            ui.texto(surf, "Error máximo (IC 95 %):", (24, 600), 17, ui.GRIS)
            ui.texto(surf, f"± {ui.decimal(self.exp.error_maximo() * 100, 2)} puntos", (24, 620), 22, ui.BLANCO)

    def _titulo(self, surf, area, titulo, derecha=""):
        ui.texto(surf, titulo, (area.x + 20, area.y + 14), 27, ui.BLANCO, max_ancho=area.w - 300)
        if derecha:
            ui.texto(surf, derecha, (area.right - 20, area.y + 18), 20, ui.GRIS, "topright")

    def _leyenda_caballos(self, surf, x, y, valores=None, paso=40):
        for i, c in enumerate(self.j.caballos):
            yy = y + i * paso
            pygame.draw.rect(surf, c.color, (x, yy + 4, 22, 6), border_radius=3)
            ui.texto(surf, c.nombre, (x + 30, yy - 3), 21, ui.BLANCO)
            if valores:
                ui.texto(surf, valores[i], (x + 30, yy + 15), 18, ui.GRIS)

    # ---- pestaña 1 ---------------------------------------------------------
    def _tab_probabilidades(self, surf, area):
        exp = self._principal()
        cuotas = self._cuotas()
        k = exp.k
        self._titulo(surf, area, f"Probabilidad de ganar · {sim.nombre_distancia(self.distancia)} "
                                 f"{self.distancia} m · {nombre_clima(self.clima)}",
                     f"{ui.miles(exp.n)} carreras simuladas")
        x_barra, w_barra = 478, 372
        columnas = [("P(GANAR)", 930), ("± IC 95 %", 1006), ("PODIO", 1066), ("JUSTA", 1126),
                    ("CASA", 1186), ("VALOR ESP.", 1256)]
        y0 = area.y + 60
        ui.texto(surf, "CABALLO", (area.x + 20, y0), 16, ui.GRIS)
        for nombre, x in columnas:
            ui.texto(surf, nombre, (x, y0), 16, ui.GRIS, "topright")
        maximo = max(max(exp.teorica), max((exp.prob(i) for i in range(k)), default=0))
        tope = max(0.5, math.ceil((maximo + 0.04) * 10) / 10)
        alto_fila = 58
        y_filas = y0 + 26
        for marca in range(0, int(tope * 100) + 1, 10):
            x = x_barra + w_barra * (marca / 100) / tope
            pygame.draw.line(surf, (44, 56, 90), (x, y_filas), (x, y_filas + k * alto_fila), 1)
            ui.texto(surf, f"{marca} %", (x, y_filas + k * alto_fila + 4), 16, ui.GRIS, "midtop")
        valores = []
        for i, c in enumerate(self.j.caballos):
            y = y_filas + i * alto_fila
            cy = y + alto_fila // 2
            insignia(surf, c, (area.x + 36, cy), 14, 22)
            ui.texto(surf, c.nombre, (area.x + 60, cy), 24, ui.BLANCO, "midleft")
            p = exp.prob(i)
            lo, hi = exp.ic95(i)
            if exp.n:
                ancho = w_barra * p / tope
                pygame.draw.rect(surf, c.color, (x_barra, cy - 14, max(2, ancho), 28), border_radius=4)
                xa, xb = x_barra + w_barra * lo / tope, x_barra + w_barra * hi / tope
                pygame.draw.line(surf, ui.NEGRO, (xa, cy), (xb, cy), 6)
                pygame.draw.line(surf, ui.BLANCO, (xa, cy), (xb, cy), 2)
                pygame.draw.line(surf, ui.BLANCO, (xa, cy - 7), (xa, cy + 7), 2)
                pygame.draw.line(surf, ui.BLANCO, (xb, cy - 7), (xb, cy + 7), 2)
            xt = x_barra + w_barra * exp.teorica[i] / tope
            rombo = [(xt, cy - 24), (xt + 6, cy - 17), (xt, cy - 10), (xt - 6, cy - 17)]
            pygame.draw.polygon(surf, ui.BLANCO, rombo)
            pygame.draw.polygon(surf, ui.NEGRO, rombo, 1)
            if exp.n:
                q = cuotas["ganador"][i]
                ve = p * q - 1
                valores.append((i, ve))
                ui.texto(surf, ui.porcentaje(p), (930, cy), 23, ui.BLANCO, "midright")
                ui.texto(surf, f"± {ui.decimal((hi - lo) * 50, 1)}", (1006, cy), 20, ui.GRIS, "midright")
                ui.texto(surf, ui.porcentaje(exp.prob_podio(i), 0), (1066, cy), 20, ui.GRIS, "midright")
                ui.texto(surf, ui.decimal(1 / p) if p > 0 else "—", (1126, cy), 20, ui.GRIS, "midright")
                ui.texto(surf, ui.decimal(q), (1186, cy), 20, ui.ORO, "midright")
                ui.texto(surf, f"{'+' if ve >= 0 else '−'}{abs(ve) * 100:.0f} %", (1256, cy), 23,
                         ui.VERDE if ve > 0 else ui.ROJO, "midright")
        # leyenda y conclusiones
        y = y_filas + k * alto_fila + 26
        pygame.draw.rect(surf, ui.GRIS, (area.x + 20, y + 3, 22, 12), border_radius=3)
        ui.texto(surf, "simulación", (area.x + 48, y), 18, ui.GRIS)
        x = area.x + 150
        pygame.draw.line(surf, ui.BLANCO, (x, y + 9), (x + 26, y + 9), 2)
        pygame.draw.line(surf, ui.BLANCO, (x, y + 3), (x, y + 15), 2)
        pygame.draw.line(surf, ui.BLANCO, (x + 26, y + 3), (x + 26, y + 15), 2)
        ui.texto(surf, "margen de error (IC 95 %)", (x + 34, y), 18, ui.GRIS)
        x = area.x + 404
        pygame.draw.polygon(surf, ui.BLANCO, [(x, y + 2), (x + 6, y + 9), (x, y + 16), (x - 6, y + 9)])
        ui.texto(surf, "valor teórico", (x + 12, y), 18, ui.GRIS)
        if not exp.n:
            ui.texto(surf, "Presiona SIMULAR para lanzar las carreras. Los rombos ya muestran el valor teórico.",
                     (area.x + 20, y + 28), 21, ui.ORO, max_ancho=area.w - 40)
            return
        buenas = [(i, ve) for i, ve in valores if ve > 0.01]
        if buenas:
            nombres = ", ".join(f"{self.j.caballos[i].nombre} (+{ve * 100:.0f} %)" for i, ve in buenas)
            mensaje, color = f"La casa paga de más en: {nombres}. Ahí apostar tiene valor esperado positivo.", ui.VERDE
        else:
            mensaje, color = "Ninguna apuesta tiene valor esperado positivo: aquí la casa gana siempre.", ui.ROJO
        if exp.n < 2000:
            mensaje = "(Pocas carreras todavía: simula más para confiar.) " + mensaje
        ui.texto(surf, mensaje, (area.x + 20, y + 26), 22, color, max_ancho=area.w - 40)
        ui.texto(surf, f"JUSTA = 1 ÷ probabilidad   ·   CASA = cuota que paga la casa   ·   Finales de fotografía: "
                       f"{ui.porcentaje(exp.fotos / exp.n)}   ·   Ventaja media del ganador: "
                       f"{ui.decimal(exp.suma_margen / exp.n)} s", (area.x + 20, y + 52), 18, ui.GRIS,
                 max_ancho=area.w - 40)

    # ---- pestaña 2 ---------------------------------------------------------
    def _tab_convergencia(self, surf, area):
        exp = self._principal()
        self._titulo(surf, area, "Convergencia: la estimación se estabiliza con más carreras",
                     f"{ui.miles(exp.n)} carreras simuladas")
        g = pygame.Rect(area.x + 84, area.y + 62, 690, 400)
        tope = max(0.5, math.ceil((max(exp.teorica) + 0.14) * 10) / 10)
        ui.ejes(surf, g, 0, tope, [m / 10 for m in range(0, int(tope * 10) + 1)],
                lambda v: f"{v * 100:.0f} %", "probabilidad estimada de ganar",
                "carreras simuladas (escala logarítmica)")
        log_max = math.log10(exp.total / 10)

        def px(n):
            return g.x + g.w * math.log10(max(n, 10) / 10) / log_max

        def py(p):
            return g.bottom - g.h * min(p, tope) / tope

        marca = 10
        while marca <= exp.total:
            x = px(marca)
            pygame.draw.line(surf, (40, 52, 84), (x, g.y), (x, g.bottom), 1)
            ui.texto(surf, ui.miles(marca), (x, g.bottom + 5), 17, ui.GRIS, "midtop")
            marca *= 10
        if exp.total not in (100, 1000, 10000, 100000):
            ui.texto(surf, ui.miles(exp.total), (g.right, g.bottom + 5), 17, ui.GRIS, "midtop")
        # embudo del error esperado alrededor del favorito
        fav = max(range(exp.k), key=lambda i: exp.teorica[i])
        p0 = exp.teorica[fav]
        arriba, abajo = [], []
        for paso in range(81):
            n = 10 * (exp.total / 10) ** (paso / 80)
            e = 1.96 * math.sqrt(p0 * (1 - p0) / n)
            arriba.append((px(n), py(p0 + e)))
            abajo.append((px(n), py(max(0.0, p0 - e))))
        ui.linea(surf, (120, 130, 156), arriba, 2)
        ui.linea(surf, (120, 130, 156), abajo, 2)
        # una línea por caballo
        for i, c in enumerate(self.j.caballos):
            puntos = [(px(n), py(v[i] / n)) for n, v in exp.convergencia]
            ui.linea(surf, c.color, puntos, 3)
            yt = py(exp.teorica[i])
            pygame.draw.polygon(surf, c.color, [(g.right + 3, yt), (g.right + 13, yt - 6), (g.right + 13, yt + 6)])
        pygame.draw.rect(surf, ui.BORDE, g, 1)
        valores = [ui.porcentaje(exp.prob(i)) if exp.n else "—" for i in range(exp.k)]
        self._leyenda_caballos(surf, g.right + 34, g.y + 6, valores, 44)
        y = g.y + 6 + 6 * 44 + 8
        pygame.draw.line(surf, (120, 130, 156), (g.right + 34, y + 8), (g.right + 56, y + 8), 2)
        ui.texto(surf, "embudo de error", (g.right + 64, y - 2), 18, ui.GRIS)
        ui.texto(surf, f"de {self.j.caballos[fav].nombre}", (g.right + 64, y + 16), 18, ui.GRIS)
        pygame.draw.polygon(surf, ui.GRIS, [(g.right + 36, y + 52), (g.right + 46, y + 46), (g.right + 46, y + 58)])
        ui.texto(surf, "valor teórico", (g.right + 64, y + 43), 18, ui.GRIS)
        if not exp.n:
            ui.texto(surf, "Presiona SIMULAR", g.center, 30, ui.ORO, "center")

    # ---- pestaña 3 ---------------------------------------------------------
    def _tab_tiempos(self, surf, area):
        exp = self._principal()
        self._titulo(surf, area, "Tiempo de llegada de cada caballo (distribución)",
                     f"{ui.miles(exp.n)} carreras simuladas")
        g = pygame.Rect(area.x + 84, area.y + 62, 660, 400)
        bins = exp.BINS
        cima = max((max(h) for h in exp.hist), default=0)
        frac_max = (cima / exp.n) if exp.n else 0.1
        marcas = ui.marcas_bonitas(frac_max * 1.08, 5)
        tope = max(marcas[-1], frac_max * 1.08) if marcas[-1] > 0 else 0.1
        ui.ejes(surf, g, 0, tope, marcas, lambda v: f"{v * 100:.1f} %".replace(".", ","),
                "fracción de las carreras", "tiempo de llegada (segundos)")
        ancho_t = exp.t_max - exp.t_min
        paso_t = ui.marcas_bonitas(ancho_t, 6)[1] if ancho_t > 0 else 1
        t = math.ceil(exp.t_min / paso_t) * paso_t
        while t <= exp.t_max:
            x = g.x + g.w * (t - exp.t_min) / ancho_t
            pygame.draw.line(surf, (40, 52, 84), (x, g.y), (x, g.bottom), 1)
            ui.texto(surf, f"{t:g}".replace(".", ","), (x, g.bottom + 5), 17, ui.GRIS, "midtop")
            t += paso_t
        if exp.n:
            for i, c in enumerate(self.j.caballos):
                puntos = []
                for b in range(bins):
                    x = g.x + g.w * (b + 0.5) / bins
                    y = g.bottom - g.h * min(tope, exp.hist[i][b] / exp.n) / tope
                    puntos.append((x, y))
                ui.linea(surf, c.color, puntos, 3)
        else:
            ui.texto(surf, "Presiona SIMULAR", g.center, 30, ui.ORO, "center")
        pygame.draw.rect(surf, ui.BORDE, g, 1)
        valores = [f"{ui.decimal(exp.tiempo_medio(i))} ± {ui.decimal(exp.tiempo_desv(i))} s" if exp.n else "—"
                   for i in range(exp.k)]
        ui.texto(surf, "media ± desviación", (g.right + 36, g.y - 2), 17, ui.GRIS)
        self._leyenda_caballos(surf, g.right + 36, g.y + 28, valores, 46)
        ui.texto(surf, "Más a la izquierda =", (g.right + 36, g.y + 318), 18, ui.GRIS)
        ui.texto(surf, "llega antes.", (g.right + 36, g.y + 338), 18, ui.GRIS)

    # ---- pestaña 4 ---------------------------------------------------------
    def _tab_distancias(self, surf, area):
        exp = self._activo()
        self._titulo(surf, area, "Ley de los grandes números: probabilidad de ganar según la distancia",
                     f"{ui.miles(exp.por_distancia)} carreras por distancia")
        g = pygame.Rect(area.x + 84, area.y + 62, 690, 400)
        maximo = max(max(fila) for fila in exp.teorica)
        tope = math.ceil((maximo + 0.06) * 10) / 10
        ui.ejes(surf, g, 0, tope, [m / 10 for m in range(0, int(tope * 10) + 1)],
                lambda v: f"{v * 100:.0f} %", "probabilidad de ganar",
                "distancia de la carrera en metros (escala logarítmica)")
        log_min, log_max = math.log10(100), math.log10(5000)

        def px(d):
            return g.x + g.w * (math.log10(d) - log_min) / (log_max - log_min)

        def py(p):
            return g.bottom - g.h * min(p, tope) / tope

        for d in (100, 200, 500, 1000, 2000, 5000):
            x = px(d)
            pygame.draw.line(surf, (40, 52, 84), (x, g.y), (x, g.bottom), 1)
            ui.texto(surf, ui.miles(d), (x, g.bottom + 5), 17, ui.GRIS, "midtop")
        for _, nombre, d in sim.DISTANCIAS:
            x = px(d)
            _punteada(surf, ui.ORO, (x, g.y + 22), (x, g.bottom), 5, 1)
            ui.texto(surf, nombre, (x, g.y + 4), 18, ui.ORO, "midtop")
        for i, c in enumerate(self.j.caballos):
            teo = [(px(d), py(exp.teorica[j][i])) for j, d in enumerate(exp.malla)]
            ui.linea(surf, _mezcla(c.color, FONDO_GRAFICA, 0.35), teo, 2)
        for i, c in enumerate(self.j.caballos):
            for j, d in enumerate(exp.DISTANCIAS):
                if exp.n[j] >= 30:
                    centro = (px(d), py(exp.prob(j, i)))
                    pygame.draw.circle(surf, ui.NEGRO, centro, 7)
                    pygame.draw.circle(surf, c.color, centro, 5)
        pygame.draw.rect(surf, ui.BORDE, g, 1)
        self._leyenda_caballos(surf, g.right + 34, g.y + 6, None, 34)
        y = g.y + 6 + 6 * 34 + 10
        pygame.draw.circle(surf, ui.GRIS, (g.right + 45, y + 8), 5)
        ui.texto(surf, "simulación", (g.right + 64, y), 18, ui.GRIS)
        pygame.draw.line(surf, ui.GRIS, (g.right + 34, y + 34), (g.right + 56, y + 34), 2)
        ui.texto(surf, "teoría", (g.right + 64, y + 26), 18, ui.GRIS)
        if exp.hechas == 0:
            ui.texto(surf, "Presiona SIMULAR para poner los puntos sobre las curvas teóricas",
                     (g.centerx, g.bottom - 24), 22, ui.ORO, "center")

    # ---- pestaña 5 ---------------------------------------------------------
    def _tab_apostador(self, surf, area):
        exp = self._activo()
        self._titulo(surf, area, f"¿Qué estrategia sobrevive? · {sim.nombre_distancia(self.distancia)} · "
                                 f"{nombre_clima(self.clima)}",
                     f"{exp.completos()} de {exp.apostadores} apostadores")
        g = pygame.Rect(area.x + 84, area.y + 62, 560, 400)
        promedios = {clave: exp.promedio(clave) for clave, _ in sim.ESTRATEGIAS}
        muestras = {clave: exp.saldos[clave][:min(exp.completos(), 5)] for clave, _ in sim.ESTRATEGIAS}
        valores = [exp.saldo_inicial]
        for clave, _ in sim.ESTRATEGIAS:
            valores += promedios[clave]
            for lista in muestras[clave]:
                valores += (min(lista), max(lista))
        y_min = 0.0
        y_max = max(exp.saldo_inicial + 500, math.ceil(max(valores) / 500) * 500)
        paso = 500 if (y_max - y_min) <= 4000 else (1000 if (y_max - y_min) <= 8000 else 2500)
        marcas = []
        v = math.ceil(y_min / paso) * paso
        while v <= y_max:
            marcas.append(v)
            v += paso
        ui.ejes(surf, g, y_min, y_max, marcas, lambda v: ui.miles(v), "saldo (fichas)", "carreras apostadas")

        def px(r):
            return g.x + g.w * r / exp.carreras

        def py(s):
            return g.bottom - g.h * (max(y_min, min(y_max, s)) - y_min) / (y_max - y_min)

        for r in range(0, exp.carreras + 1, 50):
            pygame.draw.line(surf, (40, 52, 84), (px(r), g.y), (px(r), g.bottom), 1)
            ui.texto(surf, str(r), (px(r), g.bottom + 5), 17, ui.GRIS, "midtop")
        _punteada(surf, ui.BLANCO, (g.x, py(exp.saldo_inicial)), (g.right, py(exp.saldo_inicial)), 6, 1)
        for clave, _ in sim.ESTRATEGIAS:
            tenue = _mezcla(COLOR_ESTRATEGIA[clave], FONDO_GRAFICA, 0.68)
            for lista in muestras[clave]:
                ui.linea(surf, tenue, [(px(r), py(s)) for r, s in enumerate(lista)], 1)
        for clave, _ in sim.ESTRATEGIAS:
            prom = promedios[clave]
            ui.linea(surf, COLOR_ESTRATEGIA[clave], [(px(r), py(s)) for r, s in enumerate(prom)], 4)
        pygame.draw.rect(surf, ui.BORDE, g, 1)
        # leyenda con resultados
        x = g.right + 24
        y = g.y - 2
        for clave, nombre in sim.ESTRATEGIAS:
            color = COLOR_ESTRATEGIA[clave]
            pygame.draw.rect(surf, color, (x, y + 5, 22, 7), border_radius=3)
            ui.texto(surf, nombre, (x + 30, y - 2), 21, ui.BLANCO, max_ancho=250)
            elegido = exp.eleccion[clave]
            if elegido is None:
                detalle = "apuesta a uno distinto cada vez"
            else:
                detalle = (f"apuesta a {self.j.caballos[elegido].nombre} "
                           f"(VE {exp.valor_esperado[elegido] * 100:+.0f} %)")
            ui.texto(surf, detalle, (x + 30, y + 19), 17, ui.GRIS, max_ancho=250)
            if promedios[clave]:
                final = promedios[clave][-1]
                ui.texto(surf, f"saldo final promedio: {ui.miles(final)}", (x + 30, y + 38), 18,
                         ui.VERDE if final > exp.saldo_inicial else ui.ROJO, max_ancho=250)
                ui.texto(surf, f"ganan: {ui.porcentaje(exp.porcentaje_ganadores(clave), 0)}  ·  "
                               f"arruinados: {ui.porcentaje(exp.porcentaje_arruinados(clave), 0)}",
                         (x + 30, y + 57), 17, ui.GRIS, max_ancho=250)
            y += 88
        ui.texto(surf, "Apuesta fija: 10 fichas por carrera.", (x, y + 4), 17, ui.GRIS, max_ancho=280)
        ui.texto(surf, "VE calculado con", (x, y + 24), 17, ui.GRIS)
        ui.texto(surf, self.origen_ref + ".", (x, y + 42), 17, ui.GRIS, max_ancho=280)
        if exp.hechas == 0:
            ui.texto(surf, "Presiona SIMULAR", g.center, 30, ui.ORO, "center")
