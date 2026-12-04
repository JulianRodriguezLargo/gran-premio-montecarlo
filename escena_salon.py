"""
GRAN PREMIO MONTE CARLO - Pantallas del modo salón
==================================================
* EscenaSalon:           sala de espera con el código QR y las apuestas que
                         llegan desde los celulares.
* FormularioManual:      plan B sin red: registrar a mano, desde el computador,
                         la apuesta de quien no pueda usar el celular.
* EscenaResultadoSalon:  podio y tabla de posiciones de todo el salón.
"""

from __future__ import annotations

import math
import os
import re
import time

import pygame

import comentarios
import efectos
import qrcodegen
import rutas
import salon
import simulacion as sim
import ui
from escenas import dibujar_podio, insignia, nombre_clima
from ui import Boton


def crear_qr(texto: str, lado: int) -> pygame.Surface:
    """Código QR de 'texto' dibujado en un cuadrado blanco de lado x lado píxeles."""
    qr = qrcodegen.QrCode.encode_text(texto, qrcodegen.QrCode.Ecc.MEDIUM)
    n = qr.get_size()
    borde = 3
    modulo = max(1, lado // (n + 2 * borde))
    total = modulo * (n + 2 * borde)
    s = pygame.Surface((lado, lado))
    s.fill((255, 255, 255))
    x0 = y0 = (lado - total) // 2 + borde * modulo
    for y in range(n):
        for x in range(n):
            if qr.get_module(x, y):
                s.fill((12, 14, 24), (x0 + x * modulo, y0 + y * modulo, modulo, modulo))
    return s


def _plural(n, uno, varios):
    return f"{n} {uno if n == 1 else varios}"


# ---------------------------------------------------------------------------
# APUESTA MANUAL (plan B si falla la red o alguien no tiene celular)
# ---------------------------------------------------------------------------

class FormularioManual:
    """Ventana para registrar desde el computador la apuesta de una persona."""

    FICHAS = (10, 50, 100, 500)

    def __init__(self, escena):
        self.escena = escena
        self.j = escena.j
        self.abierto = False
        caja = pygame.Rect(0, 0, 740, 600)
        caja.center = (ui.ANCHO // 2, 372)
        self.caja = caja
        x = caja.x + 30
        self.campo = pygame.Rect(x, caja.y + 110, caja.w - 60, 50)
        self.b_caballos = [Boton((x + (k % 3) * 230, caja.y + 214 + (k // 3) * 58, 220, 50), "", self._elegir,
                                 "opcion", 20, k) for k in range(6)]
        self.b_tipo = [Boton((x + n * 345, caja.y + 360, 335, 44), etiqueta, self._fijar_tipo, "opcion", 20, clave)
                       for n, (clave, etiqueta) in enumerate((("ganador", "Ganador (tiene que llegar 1º)"),
                                                             ("podio", "Podio (entre los 3 primeros)")))]
        self.b_fichas = [Boton((x + 268 + n * 74, caja.y + 432, 68, 44), f"+{f}", self._sumar, "secundario", 20, f)
                         for n, f in enumerate(self.FICHAS)]
        self.b_todo = Boton((x + 568, caja.y + 432, 68, 44), "Todo", self._todo, "secundario", 19)
        self.b_borrar = Boton((x + 642, caja.y + 432, 38, 44), "0", self._borrar, "secundario", 19)
        self.b_registrar = Boton((x, caja.bottom - 70, 330, 50), "REGISTRAR APUESTA", self._registrar, "primario", 24)
        self.b_quitar = Boton((x + 342, caja.bottom - 70, 176, 50), "Quitar su apuesta", self._quitar, "secundario", 19)
        self.b_cerrar = Boton((caja.right - 30 - 150, caja.bottom - 70, 150, 50), "Cerrar", self.cerrar,
                              "secundario", 20)
        self.botones = self.b_caballos + self.b_tipo + self.b_fichas + [self.b_todo, self.b_borrar, self.b_registrar,
                                                                        self.b_quitar, self.b_cerrar]
        self._limpiar()

    # ---------------- estado ----------------
    def _limpiar(self):
        self.nombre = ""
        self.ident = None        # jugador que ya está en la sala (si se abrió con clic en su nombre)
        self.caballo = None
        self.tipo = "ganador"
        self.monto = 0
        self.mensaje, self.color_mensaje = "", ui.BLANCO

    def _existente(self):
        """El jugador por el que se apuesta, si se eligió de la lista."""
        return self.j.sala.jugador(self.ident) if self.ident else None

    def _repetido(self):
        """Si el nombre escrito ya está en la sala (no se permiten nombres repetidos)."""
        if self.ident or not self.nombre.strip():
            return None
        return self.j.sala.jugador_por_nombre(self.nombre)

    def _saldo(self) -> int:
        jg = self._existente()
        return jg["saldo"] if jg else salon.SALDO_INICIAL

    def abrir(self, ident=None):
        """Sin `ident`: jugador nuevo. Con `ident`: apostar por alguien que ya está en la sala."""
        self._limpiar()
        self.abierto = True
        jg = self.j.sala.jugador(ident) if ident else None
        if jg:
            self.ident, self.nombre = ident, jg["nombre"]
            if jg["apuesta"]:
                a = jg["apuesta"]
                self.caballo, self.tipo, self.monto = a["caballo"], a["tipo"], a["monto"]
        pygame.key.start_text_input()

    def cerrar(self):
        self.abierto = False

    # ---------------- acciones ----------------
    def _elegir(self, b):
        self.caballo = b.dato

    def _fijar_tipo(self, b):
        self.tipo = b.dato

    def _sumar(self, b):
        self.monto = min(self._saldo(), self.monto + b.dato)
        self.j.sonidos.tocar("ficha", 0.6)

    def _todo(self):
        self.monto = self._saldo()
        self.j.sonidos.tocar("ficha", 0.6)

    def _borrar(self):
        self.monto = 0

    def _registrar(self):
        sala = self.j.sala
        if not self.nombre.strip():
            self.mensaje, self.color_mensaje = "Escribe el nombre de la persona.", ui.ROJO
            return
        if self._repetido():
            self.mensaje, self.color_mensaje = "Ese nombre ya está en la sala: escribe otro.", ui.ROJO
            return
        if self.caballo is None:
            self.mensaje, self.color_mensaje = "Elige un caballo.", ui.ROJO
            return
        if self.monto <= 0:
            self.mensaje, self.color_mensaje = "Elige cuántas fichas apuesta.", ui.ROJO
            return
        ident = self.ident
        if ident is None:                                 # jugador nuevo
            ident, texto = sala.unirse_manual(self.nombre)
            if ident is None:
                self.mensaje, self.color_mensaje = texto, ui.ROJO
                return
        ok, texto = sala.apostar(ident, self.caballo, self.monto, self.tipo)
        if not ok:
            self.mensaje, self.color_mensaje = texto, ui.ROJO
            return
        jg = sala.jugador(ident)
        hecho = (f"Registrada: {jg['nombre']} · {ui.miles(self.monto)} fichas a {self.j.caballos[self.caballo].nombre} "
                 f"({self.tipo}). Siguiente persona:")
        self.j.sonidos.tocar("campana", 0.4)
        self._limpiar()                                   # listo para la siguiente persona
        self.mensaje, self.color_mensaje = hecho, ui.VERDE

    def _quitar(self):
        jg = self._existente()
        if jg and jg["apuesta"]:
            self.j.sala.cancelar(jg["id"])
            self.mensaje, self.color_mensaje = f"Se quitó la apuesta de {jg['nombre']}.", ui.ORO
            self.caballo, self.monto = None, 0

    # ---------------- teclado y ratón ----------------
    def texto_escrito(self, texto: str):
        if self.ident:                    # se apuesta por alguien de la lista: su nombre no se cambia
            return
        limpio = re.sub(r"[\x00-\x1f<>]", "", texto)
        self.nombre = (self.nombre + limpio)[:18]
        self.mensaje = ""

    def tecla(self, k):
        if k == pygame.K_ESCAPE:
            self.cerrar()
        elif k == pygame.K_BACKSPACE and not self.ident:
            self.nombre = self.nombre[:-1]
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self._registrar()

    def clic(self, pos):
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return
        if not self.caja.collidepoint(pos):
            self.cerrar()

    # ---------------- dibujo ----------------
    def dibujar(self, surf, raton):
        j = self.j
        cuotas = j.sala.cuotas[self.tipo]
        velo = pygame.Surface((ui.ANCHO, ui.ALTO), pygame.SRCALPHA)
        velo.fill((4, 6, 14, 210))
        surf.blit(velo, (0, 0))
        c = self.caja
        ui.panel(surf, c, ui.PANEL, ui.ORO, 18, grosor=2)
        ui.texto(surf, "APUESTA MANUAL", (c.x + 30, c.y + 20), 38, ui.ORO)
        ui.texto(surf, "Para quien no tenga celular o no logre conectarse. La apuesta entra a la misma carrera.",
                 (c.x + 30, c.y + 58), 19, ui.GRIS, max_ancho=c.w - 60)

        ui.texto(surf, "NOMBRE", (c.x + 30, c.y + 88), 17, ui.GRIS)
        pygame.draw.rect(surf, (14, 20, 38), self.campo, border_radius=10)
        pygame.draw.rect(surf, ui.ORO, self.campo, 2, border_radius=10)
        img = ui.render(self.nombre, 28)
        surf.blit(img, img.get_rect(midleft=(self.campo.x + 14, self.campo.centery + 1)))
        if not self.ident and int(pygame.time.get_ticks() / 500) % 2 == 0:     # cursor que parpadea
            cx = self.campo.x + 16 + img.get_width()
            pygame.draw.line(surf, ui.BLANCO, (cx, self.campo.y + 11), (cx, self.campo.bottom - 11), 2)
        if not self.nombre:
            ui.texto(surf, "Escribe el nombre con el teclado", (self.campo.x + 22, self.campo.centery + 1), 22,
                     ui.GRIS_OSCURO, "midleft")
        jg = self._existente()
        repetido = self._repetido()
        if jg:
            origen = "registro manual" if jg.get("manual") else "celular"
            info = f"Apuestas por esta persona ({origen}): tiene {ui.miles(jg['saldo'])} fichas."
            if jg["apuesta"]:
                info += " Ya apostó: si registras otra, la reemplaza."
            ui.texto(surf, info, (c.x + 30, c.y + 166), 18, ui.ORO, max_ancho=c.w - 60)
        elif repetido:
            ui.texto(surf, f"«{repetido['nombre']}» ya está en la sala: escribe otro nombre. "
                           "Si es la misma persona, cierra y haz clic en su nombre en la lista.",
                     (c.x + 30, c.y + 166), 18, ui.ROJO, max_ancho=c.w - 60)
        elif self.nombre.strip():
            ui.texto(surf, f"Jugador nuevo: empieza con {ui.miles(salon.SALDO_INICIAL)} fichas.",
                     (c.x + 30, c.y + 166), 18, ui.GRIS)

        ui.texto(surf, "CABALLO", (c.x + 30, c.y + 192), 17, ui.GRIS)
        for b in self.b_caballos:
            cab = j.caballos[b.dato]
            b.etiqueta = ""
            b.activo = b.dato == self.caballo
            b.dibujar(surf, raton)
            insignia(surf, cab, (b.rect.x + 24, b.rect.centery), 13, 20)
            ui.texto(surf, cab.nombre, (b.rect.x + 46, b.rect.centery + 1), 21,
                     ui.ORO if b.activo else ui.BLANCO, "midleft")
            ui.texto(surf, f"× {ui.decimal(cuotas[b.dato])}", (b.rect.right - 12, b.rect.centery + 1), 19,
                     ui.ORO if b.activo else ui.GRIS, "midright")

        ui.texto(surf, "TIPO DE APUESTA", (c.x + 30, c.y + 338), 17, ui.GRIS)
        for b in self.b_tipo:
            b.activo = b.dato == self.tipo
            b.dibujar(surf, raton)

        ui.texto(surf, "FICHAS", (c.x + 30, c.y + 418), 17, ui.GRIS)
        ui.texto(surf, ui.miles(self.monto), (c.x + 30, c.y + 436), 44, ui.ORO)
        ui.texto(surf, f"de {ui.miles(self._saldo())}", (c.x + 30, c.y + 476), 17, ui.GRIS)
        for b in self.b_fichas + [self.b_todo, self.b_borrar]:
            b.dibujar(surf, raton)

        if self.mensaje:
            ui.texto(surf, self.mensaje, (c.x + 30, c.y + 498), 20, self.color_mensaje, max_ancho=c.w - 60)
        elif self.caballo is not None and self.monto > 0:
            gana = self.monto * (cuotas[self.caballo] - 1)
            ui.texto(surf, f"Si {j.caballos[self.caballo].nombre} {'gana' if self.tipo == 'ganador' else 'llega al podio'}:"
                           f" +{ui.miles(gana)} fichas", (c.x + 30, c.y + 498), 20, ui.VERDE)
        self.b_quitar.habilitado = bool(jg and jg["apuesta"])
        for b in (self.b_registrar, self.b_quitar, self.b_cerrar):
            b.dibujar(surf, raton)
        ui.texto(surf, "ENTER registra · ESC cierra", (c.right - 30, c.y + 26), 16, ui.GRIS, "topright")


# ---------------------------------------------------------------------------
# SALA DE ESPERA
# ---------------------------------------------------------------------------

class EscenaSalon:
    def __init__(self, juego):
        self.j = juego
        X = 892
        self.b_dist = [Boton((X + n * 118, 160, 110, 40), f"{nombre} {m} m", self._fijar_distancia, "opcion", 18, m)
                       for n, (_, nombre, m) in enumerate(sim.DISTANCIAS)]
        self.b_clima = [Boton((X + n * 177, 214, 169, 40), nombre, self._fijar_clima, "opcion", 21, clave)
                        for n, (clave, nombre) in enumerate(sim.CLIMAS)]
        self.b_correr = Boton((X, 560, 346, 62), "¡CERRAR APUESTAS Y CORRER!", self._correr, "primario", 25)
        self.b_menu = Boton((X, 634, 98, 42), "< Menú", lambda: juego.cambiar("menu"), "secundario", 18)
        self.b_partida = Boton((X + 106, 634, 128, 42), "Nueva partida", self._nueva_partida, "secundario", 18)
        self.b_vaciar = Boton((X + 242, 634, 104, 42), "Vaciar sala", self._vaciar, "secundario", 18)
        self.b_otra = Boton((48, 610, 178, 42), "Otra dirección", self._otra_direccion, "secundario", 19)
        self.b_internet = Boton((234, 610, 178, 42), "Por Internet", self._internet, "secundario", 19)
        self.b_manual = Boton((456, 640, 400, 40), "+ APUESTA MANUAL (sin celular)", self._abrir_manual, "verde", 20)
        self.botones = self.b_dist + self.b_clima + [self.b_correr, self.b_menu, self.b_partida, self.b_vaciar,
                                                     self.b_otra,
                                                     self.b_internet, self.b_manual]
        self.formulario = FormularioManual(self)
        self.filas_lista = []          # (rect, id) de cada fila de jugadores, para hacer clic
        self.servidor = None
        self.tunel = salon.Tunel()
        self.indice = 0
        self.url = ""
        self.qr = None
        self.t = 0.0
        self.confirmar_vaciar = 0.0
        self.confirmar_partida = 0.0
        self.tunel_avisado = False

    # ------------------------------------------------------------------
    def entrar(self):
        j = self.j
        j.cabina.limpiar()
        if self.servidor is None:
            self.servidor = salon.Servidor(j.sala)
            self.cambios_vistos = self.servidor.cambios_red
        if j.sala.fase == "resultado":
            j.sala.nueva_ronda()
        elif j.sala.fase == "carrera":
            j.sala.reabrir()
        j.sala.configurar(j.config["distancia"], j.config["clima"])
        self._armar_url()

    def salir(self):
        self.j.sonidos.detener_bucles()

    def cerrar(self):
        """Al salir del juego."""
        self.tunel.cerrar()
        if self.servidor:
            self.servidor.cerrar()

    def _urls(self) -> list:
        if not (self.servidor and self.servidor.activo):
            return []
        codigo = self.j.sala.codigo
        urls = [f"http://{ip}:{self.servidor.puerto}/?s={codigo}" for ip in self.servidor.direcciones]
        if self.tunel.estado == "listo":
            urls.append(f"{self.tunel.url}/?s={codigo}")
        return urls

    def _armar_url(self):
        urls = self._urls()
        if not urls:
            self.url, self.qr = "", None
            return
        self.indice %= len(urls)
        if urls[self.indice] != self.url:
            self.url = urls[self.indice]
            self.qr = crear_qr(self.url, 344)

    # ------------------------------------------------------------------
    def _fijar_distancia(self, b):
        self._configurar(b.dato, self.j.config["clima"])

    def _fijar_clima(self, b):
        self._configurar(self.j.config["distancia"], b.dato)

    def _configurar(self, distancia, clima):
        self.j.config["distancia"], self.j.config["clima"] = distancia, clima
        devueltas = self.j.sala.configurar(distancia, clima)
        if devueltas:
            self.j.avisar(f"Cambiaron las cuotas: {_plural(devueltas, 'apuesta devuelta', 'apuestas devueltas')}. "
                          f"Deben volver a apostar.", 4)

    def _correr(self):
        self.j.sonidos.tocar("campana", 0.5)
        self.j.cambiar("carrera", salon=True)

    def _nueva_partida(self):
        """Todos a 1.000 fichas sin sacarlos de la sala (pide un segundo clic para confirmar)."""
        if self.confirmar_partida > 0:
            self.j.sala.nueva_partida()
            self.confirmar_partida = 0.0
            self.j.avisar("Nueva partida: todos vuelven a 1.000 fichas. No hay que escanear de nuevo.", 4)
        else:
            self.confirmar_partida = 3.0
            self.confirmar_vaciar = 0.0

    def _vaciar(self):
        if self.confirmar_vaciar > 0:
            self.j.sala.reiniciar()
            self.confirmar_vaciar = 0.0
            self.j.avisar("Sala vacía y código nuevo: todos deben escanear otra vez el QR.", 4)
        else:
            self.confirmar_vaciar = 3.0
            self.confirmar_partida = 0.0

    def _abrir_manual(self, ident=None):
        self.formulario.abrir(ident)

    @property
    def captura_teclado(self) -> bool:
        """Mientras el formulario está abierto, el teclado escribe en él."""
        return self.formulario.abierto

    def texto_escrito(self, texto):
        self.formulario.texto_escrito(texto)

    def _sin_red(self) -> bool:
        return not (self.servidor and self.servidor.activo) or self.servidor.direcciones == ["127.0.0.1"]

    def _otra_direccion(self):
        if self.servidor and self.servidor.revisar_red():
            self.indice = 0                 # la red cambió: se vuelve a la dirección principal
        else:
            self.indice += 1
        self._armar_url()

    def _internet(self):
        if self.tunel.estado in ("buscando", "listo"):
            return
        if not self.tunel.programa():
            carpeta = os.path.basename(salon.CARPETA) or salon.CARPETA
            self.j.avisar(f"No se encontró cloudflared: cópialo en la carpeta «{carpeta}» (junto al juego) o en Descargas.", 7)
            return
        self.tunel.iniciar(self.servidor.puerto)

    # ------------------------------------------------------------------
    def clic(self, pos):
        if self.formulario.abierto:
            self.formulario.clic(pos)
            return
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return
        for rect, ident in self.filas_lista:           # clic en un jugador: apostar por él a mano
            if rect.collidepoint(pos):
                self.j.sonidos.tocar("clic")
                self._abrir_manual(ident)
                return

    def tecla(self, k):
        if self.formulario.abierto:
            self.formulario.tecla(k)
        elif k == pygame.K_ESCAPE:
            self.j.cambiar("menu")
        elif k == pygame.K_RETURN:
            self._correr()

    def actualizar(self, dt):
        self.t += dt
        self.confirmar_vaciar = max(0.0, self.confirmar_vaciar - dt)
        self.b_vaciar.etiqueta = "¿Seguro?" if self.confirmar_vaciar > 0 else "Vaciar sala"
        self.confirmar_partida = max(0.0, self.confirmar_partida - dt)
        self.b_partida.etiqueta = "¿Todos a 1.000?" if self.confirmar_partida > 0 else "Nueva partida"
        for b in self.b_dist:
            b.activo = b.dato == self.j.config["distancia"]
        for b in self.b_clima:
            b.activo = b.dato == self.j.config["clima"]
        if self.tunel.estado == "listo" and not self.tunel_avisado:
            self.tunel_avisado = True
            self.indice = len(self._urls()) - 1          # pasar al código de Internet
        if self.servidor and self.servidor.cambios_red != self.cambios_vistos:
            # el computador cambió de red: nuevo código QR sin cerrar el programa
            self.cambios_vistos = self.servidor.cambios_red
            self.indice = 0
            self.j.avisar("Cambió la red del computador: el código QR se actualizó. Escanéenlo de nuevo.", 5)
        self._armar_url()
        n = len(self._urls())
        self.b_otra.etiqueta = f"Otra dirección ({self.indice % max(1, n) + 1}/{max(1, n)})"
        self.b_otra.habilitado = n > 1
        self.b_internet.habilitado = self.tunel.estado not in ("buscando", "listo")

    # ------------------------------------------------------------------
    def dibujar(self, surf, raton):
        j = self.j
        sala = j.sala
        surf.fill(ui.FONDO)
        pygame.draw.rect(surf, (18, 26, 48), (0, 0, ui.ANCHO, 84))
        ui.texto(surf, "MODO SALÓN", (40, 14), 46, ui.ORO)
        ui.texto(surf, "Escaneen el código con la cámara del celular y apuesten todos en la misma carrera "
                       "(o registren la apuesta a mano)", (42, 56), 21, ui.GRIS, max_ancho=860)
        ui.texto(surf, f"Carrera n.º {sala.ronda}", (ui.ANCHO - 30, 42), 34, ui.BLANCO, "midright")

        # ---- código QR ----
        ui.panel(surf, (30, 100, 400, 590), ui.PANEL, ui.BORDE, 16, grosor=1)
        if self._sin_red():
            # plan B: sin red no sirve el QR; se apuesta a mano
            ui.texto(surf, "SIN RED", (230, 170), 54, ui.ORO, "center")
            ui.parrafo(surf, "Este computador no está conectado a ninguna red, así que los celulares no pueden entrar.",
                       (52, 220), 21, ui.BLANCO, ancho=356)
            ui.parrafo(surf, "Registren las apuestas a mano con el botón verde + APUESTA MANUAL. Todo lo demás "
                             "(carrera, podio y tabla del salón) funciona igual.", (52, 290), 21, ui.VERDE, ancho=356)
            ui.parrafo(surf, "Si se conectan a una red, el código QR aparece solo.", (52, 400), 19, ui.GRIS, ancho=356)
        elif self.qr is not None:
            marco = pygame.Rect(0, 0, 364, 364)
            marco.midtop = (230, 116)
            pygame.draw.rect(surf, (255, 255, 255), marco, border_radius=14)
            surf.blit(self.qr, self.qr.get_rect(center=marco.center))
            visible = self.url.replace("http://", "").replace("https://", "")
            ui.texto(surf, visible, (230, 506), 26 if len(visible) < 32 else 18, ui.ORO, "center", max_ancho=380)
            if self.url.startswith("https://"):
                ayuda = "Dirección por Internet: sirve con datos móviles o cualquier Wi-Fi."
            else:
                ayuda = ("Los celulares deben estar en la MISMA red Wi-Fi que este computador. "
                         "Si el computador cambia de red, el código se actualiza solo.")
            ui.parrafo(surf, ayuda, (52, 534), 19, ui.BLANCO, ancho=356)
        else:
            ui.texto(surf, "No se pudo abrir el servidor", (230, 300), 26, ui.ROJO, "center")
            if self.servidor and self.servidor.error:
                ui.texto(surf, self.servidor.error, (230, 340), 17, ui.GRIS, "center", max_ancho=370)
        for b in (self.b_otra, self.b_internet):
            b.visible = not self._sin_red() or self.tunel.estado in ("buscando", "listo")
            b.dibujar(surf, raton)
        estado_tunel = {"buscando": "Conectando con Internet...", "listo": "Dirección por Internet lista",
                        "error": "No se pudo abrir la conexión por Internet",
                        "no_instalado": "Falta cloudflared (ver README)"}.get(self.tunel.estado, "")
        detalle = ""
        if self.tunel.estado == "error":
            detalle = self.tunel.detalle
        elif self.tunel.estado == "buscando" and time.time() - self.tunel.inicio > 40:
            detalle = "Tarda demasiado: puede que esta red bloquee cloudflared."
        if estado_tunel:
            ui.texto(surf, estado_tunel, (230, 668), 17,
                     ui.ROJO if self.tunel.estado == "error" else ui.GRIS, "center")
        if detalle:                         # el motivo, debajo de los paneles (los detalles quedan en resultados)
            ui.texto(surf, f"Motivo: {detalle}", (36, 697), 15, ui.GRIS, max_ancho=1210)

        # ---- jugadores ----
        jugadores = sala.jugadores_lista()
        apostaron = sum(1 for jg in jugadores if jg["apuesta"])
        ui.panel(surf, (446, 100, 420, 590), ui.PANEL, ui.BORDE, 16, grosor=1)
        ui.texto(surf, "JUGADORES", (466, 114), 20, ui.GRIS)
        ui.texto(surf, f"{len(jugadores)} en la sala · {apostaron} {'apostó' if apostaron == 1 else 'apostaron'}",
                 (846, 114), 20, ui.BLANCO, "topright")
        if not jugadores:
            alfa = 0.75 + 0.25 * math.sin(self.t * 3)
            ui.texto(surf, "Esperando jugadores...", (656, 330), 30,
                     tuple(int(v * alfa) for v in ui.ORO), "center")
            ui.texto(surf, "Escaneen el código QR con el celular", (656, 370), 21, ui.GRIS, "center")
            ui.texto(surf, "o registren la apuesta con el botón verde", (656, 398), 21, ui.GRIS, "center")
        maximo = 14
        ahora = time.time()
        self.filas_lista = []
        for k, jg in enumerate(jugadores[:maximo]):
            y = 146 + k * 34
            fila = pygame.Rect(456, y - 3, 400, 32)
            self.filas_lista.append((fila, jg["id"]))
            if fila.collidepoint(raton) and not self.formulario.abierto:
                pygame.draw.rect(surf, (52, 68, 110), fila, border_radius=6)
            elif k % 2 == 0:
                pygame.draw.rect(surf, (24, 32, 58), fila, border_radius=6)
            if jg.get("manual"):
                # apostó a mano desde el computador
                ui.panel(surf, (464, y + 5, 16, 16), ui.ORO, None, 4)
                ui.texto(surf, "M", (472, y + 14), 14, (40, 30, 10), "center")
            else:
                conectado = ahora - jg["visto"] < 8
                pygame.draw.circle(surf, ui.VERDE if conectado else ui.GRIS_OSCURO, (472, y + 13), 5)
            ui.texto(surf, jg["nombre"], (486, y + 2), 22, ui.BLANCO, max_ancho=170)
            a = jg["apuesta"]
            if a:
                insignia(surf, j.caballos[a["caballo"]], (680, y + 13), 11, 18)
                tipo = "ganador" if a["tipo"] == "ganador" else "podio"
                ui.texto(surf, f"{ui.miles(a['monto'])} · {tipo}", (700, y + 3), 20, ui.ORO, max_ancho=100)
            else:
                ui.texto(surf, "eligiendo...", (680, y + 4), 19, ui.GRIS_OSCURO)
            ui.texto(surf, ui.miles(jg["saldo"]), (848, y + 4), 19, ui.GRIS, "topright")
        if len(jugadores) > maximo:
            ui.texto(surf, f"y {len(jugadores) - maximo} más...", (486, 146 + maximo * 34), 19, ui.GRIS)
        if jugadores:
            ui.texto(surf, "M = apuesta manual · clic en un nombre para apostar por esa persona", (656, 628), 15,
                     ui.GRIS_OSCURO, "midbottom")
        self.b_manual.dibujar(surf, raton)

        # ---- la carrera ----
        ui.panel(surf, (880, 100, 370, 590), ui.PANEL, ui.BORDE, 16, grosor=1)
        ui.texto(surf, "DISTANCIA", (894, 134), 18, ui.GRIS)
        ui.texto(surf, "CLIMA", (894, 192), 18, ui.GRIS)
        for b in self.b_dist + self.b_clima:
            b.dibujar(surf, raton)
        ui.texto(surf, "LO QUE APOSTÓ EL SALÓN", (894, 270), 18, ui.GRIS)
        ui.texto(surf, "paga ×", (1236, 270), 16, ui.GRIS, "topright")
        fichas = [0] * len(j.caballos)
        cuantos = [0] * len(j.caballos)
        for jg in jugadores:
            if jg["apuesta"]:
                fichas[jg["apuesta"]["caballo"]] += jg["apuesta"]["monto"]
                cuantos[jg["apuesta"]["caballo"]] += 1
        mayor = max(fichas) or 1
        for i, c in enumerate(j.caballos):
            y = 298 + i * 40
            insignia(surf, c, (906, y + 14), 12, 19)
            ui.texto(surf, c.nombre, (926, y + 3), 20, ui.BLANCO)
            ui.barra(surf, (926, y + 26, 220, 7), fichas[i] / mayor, c.color)
            if cuantos[i]:
                ui.texto(surf, f"{cuantos[i]} · {ui.miles(fichas[i])}", (1146, y + 4), 17, ui.ORO, "topright")
            ui.texto(surf, ui.decimal(sala.cuotas["ganador"][i]), (1236, y + 4), 20, ui.BLANCO, "topright")
        for b in (self.b_correr, self.b_menu, self.b_partida, self.b_vaciar):
            b.dibujar(surf, raton)
        if self.formulario.abierto:
            self.formulario.dibujar(surf, raton)


# ---------------------------------------------------------------------------
# RESULTADO DEL SALÓN
# ---------------------------------------------------------------------------

class EscenaResultadoSalon:
    def __init__(self, juego):
        self.j = juego
        self.botones = [
            Boton((916, 566, 340, 58), "OTRA CARRERA", self._otra, "primario", 32),
            Boton((916, 636, 200, 44), "Guardar para Excel", self._guardar, "secundario", 20),
            Boton((1126, 636, 130, 44), "Menú", lambda: juego.cambiar("menu"), "secundario", 22),
        ]
        self.t = 0.0

    def _otra(self):
        self.j.sala.nueva_ronda()
        self.j.cambiar("salon")

    def _guardar(self):
        """Tabla del salón en un CSV que se abre con Excel (carpeta 'resultados')."""
        d = self.datos
        carpeta = rutas.carpeta_resultados()
        nombre = f"salon_carrera_{self.j.sala.ronda}_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        try:
            salon.exportar_tabla(os.path.join(carpeta, nombre), d["filas"], d["orden"], self.j.caballos,
                                 self.j.sala.ronda, d["distancia"], d["clima"])
        except OSError as error:
            self.j.avisar(f"No se pudo guardar: {error}", 4)
            return
        self.ultimo_archivo = os.path.join(carpeta, nombre)
        self.j.avisar(f"Tabla guardada en resultados/{nombre} (se abre con Excel).", 5)

    def entrar(self, datos):
        j = self.j
        self.datos = datos
        self.t = 0.0
        self.sono = False
        self.fuegos = efectos.Fuegos(zona=(60, 96, 680, 170))
        self.estallidos_oidos = 0
        self.filas = sorted(datos["filas"], key=salon.orden_tabla)
        apuestas = [f for f in self.filas if f["ganancia"] is not None]
        self.n_apuestas = len(apuestas)
        self.aciertos = sum(1 for f in apuestas if f["ganancia"] > 0)
        self.casa = -sum(f["ganancia"] for f in apuestas)       # lo que gana (+) o pierde (−) la casa
        self.conteo = [0] * len(j.caballos)
        for f in apuestas:
            self.conteo[f["apuesta"]["caballo"]] += 1
        j.historial.append({"distancia": datos["distancia"], "clima": datos["clima"], "ganador": datos["orden"][0],
                            "apuesta": None, "ganancia": None, "salon": True})

    def clic(self, pos):
        for b in self.botones:
            if b.clic(pos):
                self.j.sonidos.tocar("clic")
                return

    def tecla(self, k):
        if k in (pygame.K_RETURN, pygame.K_SPACE):
            self._otra()
        elif k == pygame.K_ESCAPE:
            self.j.cambiar("menu")

    def salir(self):
        self.j.cabina.limpiar()
        self.j.sonidos.detener_bucles()

    def actualizar(self, dt):
        self.t += dt
        j = self.j
        j.sonidos.bucle("galope", 0)
        j.sonidos.bucle("lluvia", 0)
        j.sonidos.bucle("publico", max(0.0, 0.25 - self.t * 0.05))
        if not self.sono and self.t > 0.5:
            self.sono = True
            j.sonidos.tocar("ganar" if self.aciertos else "perder", 0.7)
            self.datos["narrador"].cierre(self.datos["orden"][0], None)
            if self.n_apuestas:
                frase = f"En el salón acertaron {self.aciertos} de {self.n_apuestas}. "
                if self.casa > 0:
                    frase += f"La casa se queda con {ui.miles(self.casa)} fichas."
                elif self.casa < 0:
                    frase += f"¡La casa pierde {ui.miles(-self.casa)} fichas!"
                j.cabina.decir(comentarios.NARRADOR, frase)
        if 0.9 < self.t < 1.0 + dt and not self.fuegos.lanzados:
            for x in (200, 400, 600):
                self.fuegos.lanzar(x)
            j.sonidos.tocar("cohete", 0.5)
        self.fuegos.actualizar(dt, (0.4 + 0.25 * self.aciertos) if 1.5 < self.t < 14 else 0.0)
        if self.fuegos.estallidos > self.estallidos_oidos:
            self.estallidos_oidos = self.fuegos.estallidos
            j.sonidos.tocar("estallido", 0.35)

    def dibujar(self, surf, raton):
        j = self.j
        d = self.datos
        orden, tiempos = d["orden"], d["tiempos"]
        surf.fill(ui.FONDO)
        pygame.draw.rect(surf, (18, 26, 48), (0, 0, ui.ANCHO, 84))
        ui.texto(surf, "RESULTADO DEL SALÓN", (40, 16), 46, ui.ORO)
        ui.texto(surf, f"Carrera n.º {j.sala.ronda} · {sim.nombre_distancia(d['distancia'])} · "
                       f"{d['distancia']} m · {nombre_clima(d['clima'])}", (42, 56), 22, ui.GRIS)
        self.fuegos.dibujar(surf)

        rotulos = {i: _plural(self.conteo[i], "APUESTA", "APUESTAS").upper() for i in orden[:3] if self.conteo[i]}
        dibujar_podio(surf, j, orden, self.t, rotulos)

        # ---- resumen del salón ----
        franja = pygame.Rect(30, 494, 730, 64)
        ui.panel(surf, franja, ui.PANEL, ui.ORO, 12, grosor=2)
        if self.n_apuestas:
            ui.texto(surf, f"ACERTARON {self.aciertos} DE {self.n_apuestas}", (franja.x + 18, franja.centery + 1),
                     34, ui.VERDE if self.aciertos else ui.ROJO, "midleft")
            if self.casa >= 0:
                casa, color = f"La casa gana {ui.miles(self.casa)} fichas", ui.GRIS
            else:
                casa, color = f"¡La casa pierde {ui.miles(-self.casa)} fichas!", ui.ORO
            ui.texto(surf, casa, (franja.right - 16, franja.y + 10), 21, color, "topright")
            fav = max(range(len(self.conteo)), key=lambda i: self.conteo[i])
            ui.texto(surf, f"El más apostado: {j.caballos[fav].nombre} (llegó {orden.index(fav) + 1}º)",
                     (franja.right - 16, franja.y + 36), 19, ui.BLANCO, "topright", max_ancho=360)
        else:
            ui.texto(surf, "Nadie apostó en esta carrera", franja.center, 26, ui.GRIS, "center")

        # ---- tabla del salón ----
        panel = pygame.Rect(776, 100, 480, 454)
        ui.panel(surf, panel, ui.PANEL, ui.BORDE, 14, grosor=1)
        ui.texto(surf, "LLEGADA", (796, 116), 18, ui.GRIS)
        for pos, i in enumerate(orden):
            x = 880 + pos * 60
            ui.texto(surf, f"{pos + 1}º", (x - 6, 124), 17, ui.GRIS, "midright")
            insignia(surf, j.caballos[i], (x + 12, 124), 12, 19)
        pygame.draw.line(surf, ui.BORDE, (790, 148), (1242, 148), 1)
        ui.texto(surf, "TABLA DEL SALÓN", (796, 158), 18, ui.GRIS)
        ui.texto(surf, "ESTA CARRERA", (1150, 158), 16, ui.GRIS, "topright")
        ui.texto(surf, "FICHAS", (1240, 158), 16, ui.GRIS, "topright")
        if not self.filas:
            ui.texto(surf, "No hay jugadores en la sala", (1016, 300), 24, ui.GRIS, "center")
        maximo = 9 if any(f["prestamos"] for f in self.filas) else 11      # deja espacio a la nota de préstamos
        for k, f in enumerate(self.filas[:maximo]):
            y = 184 + k * 33
            if k == 0:
                ui.panel(surf, (786, y - 3, 460, 31), (64, 54, 20), ui.ORO, 7, grosor=1)
            ui.texto(surf, f"{k + 1}.", (818, y + 3), 21, ui.ORO if k == 0 else ui.BLANCO, "topright")
            ui.texto(surf, f["nombre"], (828, y + 2), 22, ui.BLANCO, max_ancho=190)
            if f["ganancia"] is not None:
                insignia(surf, j.caballos[f["apuesta"]["caballo"]], (1036, y + 12), 10, 17)
                g = f["ganancia"]
                aparece = min(1.0, max(0.0, (self.t - 0.6) / 1.2))
                ui.texto(surf, ("+" if g > 0 else "−") + ui.miles(abs(g) * (1 - (1 - aparece) ** 3)),
                         (1150, y + 3), 21, ui.VERDE if g > 0 else ui.ROJO, "topright")
            else:
                ui.texto(surf, "—", (1150, y + 3), 21, ui.GRIS_OSCURO, "topright")
            ui.texto(surf, ui.miles(f["saldo"]), (1240, y + 3), 21, ui.ORO if f["prestamos"] else ui.BLANCO,
                     "topright")
        if len(self.filas) > maximo:
            ui.texto(surf, f"y {len(self.filas) - maximo} más (cada quien lo ve en su celular)",
                     (1016, 184 + maximo * 33), 17, ui.GRIS, "center")

        if any(f["prestamos"] for f in self.filas):
            ui.texto(surf, "Fichas en dorado: se quedó sin fichas y el banco le prestó 500. La tabla se ordena por",
                     (1016, 516), 15, ui.ORO, "center", max_ancho=460)
            ui.texto(surf, "lo ganado en total, así que esa deuda cuenta.", (1016, 534), 15, ui.ORO, "center",
                     max_ancho=460)
        comentarios.dibujar_burbuja(surf, j.cabina, j.retratos, (30, 566, 860, 114), siempre=True)
        for b in self.botones:
            b.dibujar(surf, raton)
        ui.texto(surf, f"Tiempo del ganador: {ui.decimal(tiempos[orden[0]])} s", (ui.ANCHO - 24, 42), 22,
                 ui.BLANCO, "midright")
