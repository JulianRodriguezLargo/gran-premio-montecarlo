"""
GRAN PREMIO MONTE CARLO
=======================
Juego de carreras de caballos + laboratorio de simulación Monte Carlo.
Proyecto final de Modelos y Simulación.

Cómo ejecutarlo:
    pip install pygame
    python main.py

Teclas:  F11 pantalla completa | M silenciar sonidos | V apagar la voz | ESC volver

Archivos del proyecto:
    simulacion.py   el modelo matemático y los experimentos Monte Carlo
    main.py         este archivo: ventana y ciclo principal del juego
    escenas.py      menú, taquilla de apuestas, resultados y ayuda
    carrera.py      la carrera animada
    salon.py        modo salón: servidor web para apostar desde el celular
    salon.html      la página que se abre en el celular
    escena_salon.py pantallas del modo salón (código QR y resultados)
    efectos.py      fuegos artificiales, flashes y reflectores
    informe.py      informe automático con gráficas y conclusiones
    qrcodegen.py    generador de códigos QR (Project Nayuki, licencia MIT)
    laboratorio.py  las gráficas del laboratorio Monte Carlo
    pista.py        dibujo del hipódromo
    arte.py         dibujo de los caballos y el paisaje
    sonido.py       efectos de sonido y voz
    comentarios.py  los comentaristas
    ui.py           botones, textos y gráficas
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

import arte
import comentarios
import pista
import rutas
import salon
import simulacion as sim
import sonido
import ui

# Escriban aquí los nombres del equipo: aparecen en el menú principal.
AUTORES = "Julián Andrés Rodríguez Largo  ·  Samantha Elena De Aguas Sabalza  ·  Samuel Serrano Riascos"

TITULO = "Gran Premio Monte Carlo"
SALDO_INICIAL = 1000
FPS = 60
# volumen de la música de fondo en cada pantalla (0 = sin música)
MUSICA = {"menu": 0.30, "apuestas": 0.24, "salon": 0.30, "ayuda": 0.16}


class Juego:
    """Ventana, recursos compartidos y ciclo principal."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITULO)
        # Si la pantalla es pequeña (portátiles de 1366 x 768), la ventana arranca más chica.
        info = pygame.display.Info()
        factor = 1.0
        if info.current_w > 0 and info.current_h > 0:
            factor = min(1.0, (info.current_w - 60) / ui.ANCHO, (info.current_h - 120) / ui.ALTO)
        self.tam_ventana = (max(640, int(ui.ANCHO * factor)), max(360, int(ui.ALTO * factor)))
        self.ventana = pygame.display.set_mode(self.tam_ventana, pygame.RESIZABLE)
        self.lienzo = pygame.Surface((ui.ANCHO, ui.ALTO)).convert()
        self.vista = pygame.Rect(0, 0, ui.ANCHO, ui.ALTO)   # zona de la ventana donde se ve el juego
        self.completa = False
        self.reloj = pygame.time.Clock()
        self.activo = True
        self.autores = AUTORES
        self.raton_forzado = None          # lo usan las pruebas automáticas

        # ---- recursos (se muestran mensajes mientras cargan) ----
        self._cargando("Dibujando los caballos...", 0.1)
        self.caballos = sim.CABALLOS
        self.sprites_pista, self.sprites_podio, self.sprites_tarjeta = [], [], []
        for i, c in enumerate(self.caballos):
            en_pista, podio, tarjeta = arte.crear_sprites(c, [pista.ESCALA_CARRIL[i], 0.9, 0.62])
            self.sprites_pista.append(en_pista)
            self.sprites_podio.append(podio)
            self.sprites_tarjeta.append(tarjeta)
            self._cargando("Dibujando los caballos...", 0.1 + 0.5 * (i + 1) / len(self.caballos))
        try:                                       # ícono de la ventana (el mismo del .exe)
            pygame.display.set_icon(pygame.transform.smoothscale(pygame.image.load(rutas.recurso("icono.png")), (32, 32)))
        except (pygame.error, FileNotFoundError):
            pygame.display.set_icon(pygame.transform.smoothscale(
                self.sprites_podio[2].quieto.subsurface((90, 10, 110, 110)), (32, 32)))
        self.retratos = [arte.crear_comentarista(0), arte.crear_comentarista(1)]
        self.ficha = arte.crear_ficha(28)
        self.ficha_grande = arte.crear_ficha(44)
        self._cargando("Construyendo el hipódromo...", 0.7)
        self.pista = pista.Pista(self.caballos, self.sprites_pista)
        self._cargando("Afinando la banda y los comentaristas...", 0.85)
        self.sonidos = sonido.Sonidos()
        self.voz = sonido.Voz()
        self.cabina = comentarios.Cabina(self.voz)
        self.sala = salon.Sala(sim.CABALLOS)      # modo salón (el servidor arranca al entrar)

        # ---- estado del jugador ----
        self.saldo = SALDO_INICIAL
        self.prestamos = 0
        self.historial = []                # una entrada por carrera jugada
        self.config = {"distancia": 1000, "clima": "seco"}
        self.aviso_texto = ""
        self.aviso_tiempo = 0.0
        self.fundido = 1.0                 # 1 = pantalla negra, 0 = visible

        # ---- escenas ----
        from carrera import EscenaCarrera
        from escena_salon import EscenaResultadoSalon, EscenaSalon
        from escenas import EscenaApuestas, EscenaAyuda, EscenaMenu, EscenaResultado
        from laboratorio import EscenaLaboratorio
        self.escenas = {
            "menu": EscenaMenu(self),
            "apuestas": EscenaApuestas(self),
            "carrera": EscenaCarrera(self),
            "resultado": EscenaResultado(self),
            "laboratorio": EscenaLaboratorio(self),
            "ayuda": EscenaAyuda(self),
            "salon": EscenaSalon(self),
            "resultado_salon": EscenaResultadoSalon(self),
        }
        self.nombre_escena = ""
        self.escena = None
        self.cambiar("menu")

    # ------------------------------------------------------------------
    def _cargando(self, mensaje: str, avance: float):
        self.lienzo.fill(ui.FONDO)
        ui.texto(self.lienzo, "GRAN PREMIO", (ui.ANCHO // 2, 250), 70, ui.BLANCO, "center")
        ui.texto(self.lienzo, "MONTE CARLO", (ui.ANCHO // 2, 320), 92, ui.ORO, "center")
        ui.barra(self.lienzo, (ui.ANCHO // 2 - 220, 420, 440, 16), avance, ui.ORO)
        ui.texto(self.lienzo, mensaje, (ui.ANCHO // 2, 462), 24, ui.GRIS, "center")
        self._presentar()
        pygame.event.pump()

    def cambiar(self, nombre: str, **datos):
        """Pasa a otra escena."""
        if self.escena is not None and hasattr(self.escena, "salir"):
            self.escena.salir()
        self.nombre_escena = nombre
        self.escena = self.escenas[nombre]
        self.fundido = 1.0
        self.escena.entrar(**datos)

    def salir(self):
        self.activo = False

    def avisar(self, mensaje: str, segundos: float = 3.5):
        """Muestra un mensaje breve en la parte inferior de la pantalla."""
        self.aviso_texto = mensaje
        self.aviso_tiempo = segundos

    # ------------------------------------------------------------------
    def raton(self) -> tuple:
        """Posición del ratón en coordenadas del lienzo de 1280 x 720."""
        if self.raton_forzado is not None:
            return self.raton_forzado
        return self._a_lienzo(pygame.mouse.get_pos())

    def _a_lienzo(self, pos) -> tuple:
        x = (pos[0] - self.vista.x) * ui.ANCHO / max(1, self.vista.w)
        y = (pos[1] - self.vista.y) * ui.ALTO / max(1, self.vista.h)
        return int(x), int(y)

    def _presentar(self):
        """Copia el lienzo a la ventana, ajustándolo a su tamaño."""
        self.ventana = pygame.display.get_surface() or self.ventana   # puede cambiar al redimensionar
        vw, vh = self.ventana.get_size()
        if (vw, vh) == (ui.ANCHO, ui.ALTO):
            self.vista = pygame.Rect(0, 0, vw, vh)
            self.ventana.blit(self.lienzo, (0, 0))
        else:
            escala = min(vw / ui.ANCHO, vh / ui.ALTO)
            tam = (max(1, int(ui.ANCHO * escala)), max(1, int(ui.ALTO * escala)))
            self.vista = pygame.Rect((vw - tam[0]) // 2, (vh - tam[1]) // 2, *tam)
            self.ventana.fill((0, 0, 0))
            self.ventana.blit(pygame.transform.smoothscale(self.lienzo, tam), self.vista)
        pygame.display.flip()

    def _alternar_pantalla(self):
        self.completa = not self.completa
        if self.completa:
            self.ventana = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.ventana = pygame.display.set_mode(self.tam_ventana, pygame.RESIZABLE)

    # ------------------------------------------------------------------
    def cuadro(self, dt: float, eventos: list):
        """Procesa un cuadro: eventos, lógica y dibujo."""
        # mientras se escribe un nombre, las teclas M y V escriben letras (no son atajos)
        escribiendo = getattr(self.escena, "captura_teclado", False)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                self.activo = False
            elif ev.type == pygame.TEXTINPUT:
                if escribiendo:
                    self.escena.texto_escrito(ev.text)
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_F11:
                    self._alternar_pantalla()
                elif escribiendo:
                    self.escena.tecla(ev.key)
                elif ev.key == pygame.K_m:
                    callado = self.sonidos.alternar_silencio()
                    self.avisar("Sonidos apagados" if callado else "Sonidos encendidos", 1.5)
                elif ev.key == pygame.K_v:
                    if not self.voz.disponible:
                        self.avisar("Este equipo no tiene sintetizador de voz: los comentarios solo se ven.", 3)
                    else:
                        activa = self.voz.alternar()
                        self.avisar("Voz de los comentaristas encendida" if activa
                                    else "Voz de los comentaristas apagada", 1.5)
                else:
                    self.escena.tecla(ev.key)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                pos = self._a_lienzo(ev.pos) if self.raton_forzado is None else ev.pos
                self.escena.clic(pos)

        self.escena.actualizar(dt)
        self.cabina.actualizar(dt)
        self.sonidos.bucle("musica", MUSICA.get(self.nombre_escena, 0.0))

        raton = self.raton()
        self.escena.dibujar(self.lienzo, raton)

        if self.aviso_tiempo > 0:
            self.aviso_tiempo -= dt
            ancho = ui.render(self.aviso_texto, 24).get_width() + 40
            rect = pygame.Rect(0, 0, ancho, 44)
            rect.midbottom = (ui.ANCHO // 2, ui.ALTO - 14)
            ui.panel(self.lienzo, rect, (10, 12, 22), ui.ORO, 12, alfa=235)
            ui.texto(self.lienzo, self.aviso_texto, rect.center, 24, ui.BLANCO, "center")
        if self.fundido > 0:
            self.fundido = max(0.0, self.fundido - dt * 4.0)
            velo = pygame.Surface((ui.ANCHO, ui.ALTO))
            velo.set_alpha(int(255 * self.fundido))
            self.lienzo.blit(velo, (0, 0))
        self._presentar()

    def ejecutar(self):
        while self.activo:
            dt = min(0.05, self.reloj.tick(FPS) / 1000.0)
            self.cuadro(dt, pygame.event.get())
        self.escenas["salon"].cerrar()
        self.voz.cerrar()
        pygame.quit()


def main():
    try:
        Juego().ejecutar()
    except Exception:
        # Si algo falla, que el error se pueda leer antes de que se cierre la ventana.
        import traceback
        traceback.print_exc()
        pygame.quit()
        if sys.stdin and sys.stdin.isatty():
            input("\nOcurrió un error (ver arriba). Presiona ENTER para salir...")
        sys.exit(1)


if __name__ == "__main__":
    main()
