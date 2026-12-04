"""
GRAN PREMIO MONTE CARLO - Modo salón (apuestas desde el celular)
=================================================================
El computador del juego abre un pequeño servidor web en la red local.
Cada persona escanea el código QR, escribe su nombre y apuesta desde su
celular; todos apuestan en la MISMA carrera que se ve en el proyector.

    celular  --(Wi-Fi)-->  este computador (puerto 8000)  -->  juego

Rutas del servidor:
    GET  /?s=CODIGO          página para el celular (salon.html)
    GET  /estado?s=..&id=..  estado de la sala en JSON (el celular lo pide cada segundo)
    POST /unirse             {"s", "nombre"}                         -> {"id": "..."}
    POST /apostar            {"s", "id", "caballo", "monto", "tipo"}
    POST /cancelar           {"s", "id"}

APUESTA MANUAL (plan B sin red): desde el computador también se puede
registrar la apuesta de quien no tenga celular o no logre conectarse
(Sala.unirse_manual). Esas apuestas entran a la misma carrera y tabla.

CÓDIGO DE SALA: el QR lleva un código secreto (?s=...). Sin ese código no se
puede entrar, y al "Vaciar sala" se crea un código nuevo: los celulares que
estaban conectados quedan fuera y deben escanear otra vez el QR de la pantalla.

Solo usa la biblioteca estándar de Python (http.server, threading, json).
El servidor corre en un hilo aparte; el juego y el servidor comparten la
clase Sala, protegida con un candado (threading.Lock).
"""

from __future__ import annotations

import csv
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import rutas
import simulacion as sim

SALDO_INICIAL = 1000
PRESTAMO = 500              # si alguien queda con menos de 10 fichas, el banco le presta esto
MAX_JUGADORES = 80          # personas por sala (se puede subir; el límite real suele ser la red Wi-Fi)
LETRAS_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # sin 0/O ni 1/I para que no se confundan
PUERTOS = range(8000, 8011)
CARPETA = rutas.carpeta_programa()     # donde está el juego (o el .exe)


def orden_tabla(jg) -> tuple:
    """
    Orden de la tabla del salón: por ganancia acumulada (neto), que es lo mismo
    que "fichas menos lo que le debe al banco". Así, quien se quedó sin fichas y
    recibió un préstamo no queda por encima de quien nunca se arruinó.
    """
    return (-jg["neto"], jg["llegada"])


def deuda(jg) -> int:
    return PRESTAMO * jg.get("prestamos", 0)


def limpiar_nombre(nombre) -> str:
    """Quita caracteres raros y espacios de más; máximo 18 caracteres."""
    nombre = re.sub(r"[\x00-\x1f<>]", "", str(nombre))
    return " ".join(nombre.split())[:18]


def clave_nombre(nombre) -> str:
    """Forma de comparar nombres: sin mayúsculas, tildes ni espacios de más."""
    texto = unicodedata.normalize("NFKD", limpiar_nombre(nombre).casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def nuevo_codigo() -> str:
    return "".join(secrets.choice(LETRAS_CODIGO) for _ in range(6))


def _hex(color) -> str:
    return "#%02x%02x%02x" % tuple(color[:3])


# ---------------------------------------------------------------------------
# LA SALA: jugadores, apuestas y resultados
# ---------------------------------------------------------------------------

class Sala:
    def __init__(self, caballos):
        self.candado = threading.Lock()
        self.caballos = caballos
        self.jugadores: dict = {}            # id -> datos del jugador
        self.fase = "apuestas"               # apuestas | carrera | resultado
        self.ronda = 1
        self.distancia = 1000
        self.clima = "seco"
        self.cuotas = sim.cuotas_casa(caballos, self.distancia, self.clima)
        self.vivo = {}                       # posiciones durante la carrera
        self.resultado = None                # orden y tiempos al terminar
        self.version_carrera = 0             # cambia si cambian distancia o clima
        self.codigo = nuevo_codigo()         # va dentro del QR; cambia al vaciar la sala

    # ---------------- lo llama el juego ----------------
    def configurar(self, distancia, clima) -> int:
        """Cambia la carrera. Las apuestas hechas con las cuotas viejas se devuelven."""
        with self.candado:
            if (distancia, clima) == (self.distancia, self.clima):
                return 0
            self.distancia, self.clima = distancia, clima
            self.cuotas = sim.cuotas_casa(self.caballos, distancia, clima)
            self.version_carrera += 1
            devueltas = 0
            for jg in self.jugadores.values():
                if jg["apuesta"]:
                    jg["apuesta"] = None
                    jg["aviso"] = "Cambió la carrera (distancia o clima): vuelve a apostar."
                    devueltas += 1
            return devueltas

    def jugadores_lista(self) -> list:
        """Copia de los jugadores, en orden de llegada (para dibujar)."""
        with self.candado:
            return [dict(jg, apuesta=dict(jg["apuesta"]) if jg["apuesta"] else None)
                    for jg in sorted(self.jugadores.values(), key=lambda j: j["llegada"])]

    def apuestas(self) -> list:
        return [jg for jg in self.jugadores_lista() if jg["apuesta"]]

    def cerrar_apuestas(self) -> list:
        """Empieza la carrera: ya no se aceptan apuestas."""
        with self.candado:
            self.fase = "carrera"
            self.resultado = None
            self.vivo = {"etapa": "presentacion", "xs": [0.0] * len(self.caballos), "t": 0.0,
                         "comentario": "", "quien": "", "ganador": None}
        return self.apuestas()

    def reabrir(self):
        """Se canceló la carrera (ESC): se vuelve a las apuestas sin cobrar nada."""
        with self.candado:
            self.fase = "apuestas"
            self.vivo = {}

    def actualizar_vivo(self, etapa, xs, t, comentario="", quien="", ganador=None):
        with self.candado:
            self.vivo = {"etapa": etapa, "xs": [round(x, 1) for x in xs], "t": round(t, 2),
                         "comentario": comentario, "quien": quien, "ganador": ganador}

    def terminar(self, orden, tiempos) -> list:
        """Paga las apuestas. Devuelve la tabla de la ronda (una fila por jugador)."""
        with self.candado:
            for jg in self.jugadores.values():
                a = jg["apuesta"]
                jg["saldo_antes"] = jg["saldo"]
                jg["prestamo"] = False
                if a:
                    acierto = orden[0] == a["caballo"] if a["tipo"] == "ganador" else a["caballo"] in orden[:3]
                    ganancia = int(round(a["monto"] * (a["cuota"] - 1.0))) if acierto else -a["monto"]
                    jg["saldo"] += ganancia
                    jg["ganancia"] = ganancia
                    jg["apuestas_hechas"] += 1
                    jg["aciertos"] += 1 if acierto else 0
                    jg["neto"] += ganancia
                    jg["posicion_caballo"] = orden.index(a["caballo"]) + 1
                else:
                    jg["ganancia"] = None
                    jg["posicion_caballo"] = None
                if jg["saldo"] < 10:
                    jg["saldo"] += PRESTAMO
                    jg["prestamos"] += 1
                    jg["prestamo"] = True
            self.fase = "resultado"
            self.resultado = {"orden": list(orden), "tiempos": [round(t, 2) for t in tiempos]}
            self.vivo = {}
        return self.jugadores_lista()

    def nueva_ronda(self):
        with self.candado:
            self.fase = "apuestas"
            self.ronda += 1
            self.resultado = None
            for jg in self.jugadores.values():
                jg["apuesta"] = None
                jg["ganancia"] = None
                jg["aviso"] = ""

    def nueva_partida(self):
        """
        Todos vuelven a empezar con 1.000 fichas, sin deudas ni estadísticas, y el
        contador de carreras vuelve a 1. Los jugadores siguen en la sala: no hay
        que escanear el QR de nuevo (a diferencia de reiniciar()).
        """
        with self.candado:
            for jg in self.jugadores.values():
                jg.update(saldo=SALDO_INICIAL, saldo_antes=SALDO_INICIAL, apuesta=None, ganancia=None,
                          apuestas_hechas=0, aciertos=0, neto=0, prestamos=0, prestamo=False,
                          posicion_caballo=None,
                          aviso=f"Nueva partida: todos empiezan otra vez con {SALDO_INICIAL:,} fichas.".replace(",", "."))
            self.fase = "apuestas"
            self.ronda = 1
            self.resultado = None
            self.vivo = {}

    def reiniciar(self):
        """Borra a todos los jugadores y cambia el código: hay que volver a escanear el QR."""
        with self.candado:
            self.jugadores.clear()
            self.codigo = nuevo_codigo()
            self.fase = "apuestas"
            self.ronda = 1
            self.resultado = None

    # ---------------- lo llama el servidor (celulares) ----------------
    def unirse(self, nombre: str):
        """
        Agrega un jugador nuevo. No se permiten nombres repetidos: "Julián", "julian"
        y "JULIAN" cuentan como el mismo nombre, así nadie ocupa el lugar de otro.
        """
        nombre = limpiar_nombre(nombre)
        if not nombre:
            return None, "Escribe tu nombre."
        with self.candado:
            clave = clave_nombre(nombre)
            for jg in self.jugadores.values():
                if clave_nombre(jg["nombre"]) == clave:
                    return None, (f"Ya hay alguien llamado «{jg['nombre']}» en la sala. "
                                  "Escribe otro nombre (por ejemplo, con tu apellido).")
            if len(self.jugadores) >= MAX_JUGADORES:
                return None, "La sala está llena."
            ident = secrets.token_hex(8)
            self.jugadores[ident] = {
                "id": ident, "nombre": nombre, "saldo": SALDO_INICIAL, "apuesta": None, "llegada": time.time(),
                "ganancia": None, "saldo_antes": SALDO_INICIAL, "apuestas_hechas": 0, "aciertos": 0, "neto": 0,
                "prestamos": 0, "prestamo": False, "posicion_caballo": None, "aviso": "", "visto": time.time(),
                "manual": False,
            }
            return ident, nombre

    def jugador_por_nombre(self, nombre: str):
        """Copia del jugador con ese nombre (sin importar mayúsculas ni tildes), o None."""
        clave = clave_nombre(nombre)
        with self.candado:
            for jg in self.jugadores.values():
                if clave_nombre(jg["nombre"]) == clave:
                    return dict(jg, apuesta=dict(jg["apuesta"]) if jg["apuesta"] else None)
        return None

    def jugador(self, ident):
        """Copia del jugador con ese identificador, o None."""
        with self.candado:
            jg = self.jugadores.get(ident)
            return dict(jg, apuesta=dict(jg["apuesta"]) if jg["apuesta"] else None) if jg else None

    def unirse_manual(self, nombre: str):
        """
        Jugador nuevo registrado desde el computador (sin celular). Igual que en
        el celular, no se permite un nombre que ya esté en la sala. Para apostar
        por alguien que ya está (por ejemplo, si se le cayó el celular), se hace
        clic en su nombre en la lista y se usa su identificador.
        """
        ident, texto = self.unirse(nombre)
        if ident:
            with self.candado:
                self.jugadores[ident]["manual"] = True
        return ident, texto

    def apostar(self, ident, caballo, monto, tipo):
        with self.candado:
            jg = self.jugadores.get(ident)
            if jg is None:
                return False, "No estás en la sala. Vuelve a entrar."
            if self.fase != "apuestas":
                return False, "Las apuestas ya están cerradas."
            try:
                caballo, monto = int(caballo), int(monto)
            except (TypeError, ValueError):
                return False, "Apuesta no válida."
            if not 0 <= caballo < len(self.caballos) or tipo not in ("ganador", "podio"):
                return False, "Apuesta no válida."
            if monto < 1 or monto > jg["saldo"]:
                return False, f"Puedes apostar entre 1 y {jg['saldo']} fichas."
            cuota = self.cuotas[tipo][caballo]
            jg["apuesta"] = {"caballo": caballo, "monto": monto, "tipo": tipo, "cuota": cuota}
            jg["aviso"] = ""
            return True, "¡Apuesta registrada!"

    def cancelar(self, ident):
        with self.candado:
            jg = self.jugadores.get(ident)
            if jg and self.fase == "apuestas":
                jg["apuesta"] = None
                return True, "Apuesta cancelada."
            return False, "Ya no se puede cancelar."

    def estado(self, ident) -> dict:
        """Todo lo que necesita ver un celular, en un diccionario listo para JSON."""
        with self.candado:
            jg = self.jugadores.get(ident)
            if jg:
                jg["visto"] = time.time()
            jugadores = sorted(self.jugadores.values(), key=orden_tabla)
            tabla = [{"nombre": j["nombre"], "saldo": j["saldo"], "ganancia": j["ganancia"], "deuda": deuda(j),
                      "caballo": j["apuesta"]["caballo"] if j["apuesta"] else None, "yo": j is jg}
                     for j in jugadores]
            por_caballo = [0] * len(self.caballos)
            for j in self.jugadores.values():
                if j["apuesta"]:
                    por_caballo[j["apuesta"]["caballo"]] += 1
            return {
                "fase": self.fase,
                "ronda": self.ronda,
                "version": self.version_carrera,
                "carrera": {"distancia": self.distancia, "clima": self.clima,
                            "nombre": sim.nombre_distancia(self.distancia)},
                "caballos": [{"numero": c.numero, "nombre": c.nombre, "apodo": c.apodo, "color": _hex(c.color),
                              "cuota_ganador": self.cuotas["ganador"][i], "cuota_podio": self.cuotas["podio"][i],
                              "apuestas": por_caballo[i]}
                             for i, c in enumerate(self.caballos)],
                "yo": None if jg is None else {
                    "nombre": jg["nombre"], "saldo": jg["saldo"], "apuesta": jg["apuesta"], "aviso": jg["aviso"],
                    "ganancia": jg["ganancia"], "saldo_antes": jg["saldo_antes"], "prestamo": jg["prestamo"],
                    "posicion_caballo": jg["posicion_caballo"], "aciertos": jg["aciertos"],
                    "apuestas_hechas": jg["apuestas_hechas"], "neto": jg["neto"],
                    "puesto": next((k + 1 for k, j in enumerate(jugadores) if j is jg), None),
                },
                "jugadores": len(self.jugadores),
                "apostaron": sum(1 for j in self.jugadores.values() if j["apuesta"]),
                "tabla": tabla[:12] + [t for t in tabla[12:] if t["yo"]],
                "vivo": self.vivo,
                "resultado": self.resultado,
            }


# ---------------------------------------------------------------------------
# EL SERVIDOR WEB
# ---------------------------------------------------------------------------

class _Manejador(BaseHTTPRequestHandler):
    sala: Sala = None
    pagina: bytes = b""
    server_version = "GranPremio/1.0"

    def log_message(self, *args):      # sin mensajes en la consola
        pass

    def _responder(self, codigo, cuerpo: bytes, tipo="application/json; charset=utf-8"):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, datos, codigo=200):
        self._responder(codigo, json.dumps(datos, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            self._responder(200, self.pagina, "text/html; charset=utf-8")
        elif url.path == "/estado":
            q = parse_qs(url.query)
            if q.get("s", [""])[0] != self.sala.codigo:
                self._json({"sala_cerrada": True})
                return
            self._json(self.sala.estado(q.get("id", [""])[0]))
        elif url.path == "/favicon.ico":
            self._responder(204, b"", "image/x-icon")
        else:
            self._json({"error": "no existe"}, 404)

    def do_POST(self):
        try:
            largo = int(self.headers.get("Content-Length", "0"))
            if largo > 4096:
                raise ValueError
            datos = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
            if not isinstance(datos, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            self._json({"ok": False, "mensaje": "Petición no válida."}, 400)
            return
        ruta = urlparse(self.path).path
        if datos.get("s") != self.sala.codigo:
            self._json({"ok": False, "sala_cerrada": True,
                        "mensaje": "La sala se reinició: escanea otra vez el código QR de la pantalla."})
            return
        if ruta == "/unirse":
            ident, texto = self.sala.unirse(datos.get("nombre", ""))
            self._json({"ok": ident is not None, "id": ident, "nombre": texto if ident else None,
                        "mensaje": "" if ident else texto})
        elif ruta == "/apostar":
            ok, texto = self.sala.apostar(datos.get("id"), datos.get("caballo"), datos.get("monto"),
                                          datos.get("tipo"))
            self._json({"ok": ok, "mensaje": texto})
        elif ruta == "/cancelar":
            ok, texto = self.sala.cancelar(datos.get("id"))
            self._json({"ok": ok, "mensaje": texto})
        else:
            self._json({"error": "no existe"}, 404)


class Servidor:
    """Arranca el servidor web en un hilo aparte."""

    def __init__(self, sala: Sala):
        self.sala = sala
        self.puerto = None
        self.error = ""
        self._httpd = None
        try:
            with open(rutas.recurso("salon.html"), "rb") as f:
                pagina = f.read()
        except OSError:
            pagina = "<h1>Falta el archivo salon.html</h1>".encode("utf-8")
        manejador = type("Manejador", (_Manejador,), {"sala": sala, "pagina": pagina})
        for puerto in PUERTOS:
            try:
                self._httpd = ThreadingHTTPServer(("0.0.0.0", puerto), manejador)
                self._httpd.daemon_threads = True
                self.puerto = puerto
                break
            except OSError as e:
                self.error = str(e)
        self.direcciones = direcciones_locales()
        self.cambios_red = 0                 # aumenta cada vez que cambian las direcciones
        if self._httpd:
            threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
            threading.Thread(target=self._vigilar_red, daemon=True).start()

    def _vigilar_red(self):
        """Cada 3 segundos revisa si el computador cambió de red (otra IP)."""
        while self._httpd is not None:
            time.sleep(3)
            self.revisar_red()

    def revisar_red(self) -> bool:
        nuevas = direcciones_locales()
        if nuevas != self.direcciones:
            self.direcciones = nuevas
            self.cambios_red += 1
            return True
        return False

    @property
    def activo(self) -> bool:
        return self._httpd is not None

    def cerrar(self):
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None


def direcciones_locales() -> list:
    """Direcciones IP de este computador en la red local (la más probable primero)."""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))           # no envía nada: solo elige la tarjeta de red
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.append(info[4][0])
    except OSError:
        pass
    vistas, buenas = set(), []
    for ip in ips:
        if ip in vistas or ip.startswith("127.") or ip.startswith("169.254."):
            continue
        vistas.add(ip)
        buenas.append(ip)
    return buenas or ["127.0.0.1"]


# ---------------------------------------------------------------------------
# MODO SALÓN POR INTERNET (opcional, con cloudflared)
# ---------------------------------------------------------------------------

class Tunel:
    """
    Si la red Wi-Fi no deja que los celulares vean al computador, se puede
    publicar el juego en Internet con un "túnel" gratuito de Cloudflare.
    Requiere el programa cloudflared (un solo archivo): se busca junto al juego
    (o al .exe), DENTRO del .exe (si se incluyó al crearlo), en la carpeta de
    Descargas o instalado en el sistema.
    El túnel da una dirección https://....trycloudflare.com
    """

    # dirección del túnel (no la de la API de Cloudflare, que aparece en los mensajes de error)
    PATRON = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")
    # nombres con los que se descarga de GitHub (también "(1)" si se descargó dos veces)
    OFICIAL = re.compile(r"^cloudflared(-(windows|linux|darwin)-[a-z0-9]+)?( \(\d+\))?(\.exe)?$")

    def __init__(self):
        self.estado = "apagado"        # apagado | buscando | listo | error | no_instalado
        self.url = ""
        self.detalle = ""              # por qué falló (se muestra en pantalla)
        self.ruta = ""                 # dónde se encontró cloudflared
        self.inicio = 0.0
        self._proceso = None

    @staticmethod
    def propias() -> list:
        """Carpetas del propio juego: donde está, y la interna del .exe (si viene incluido)."""
        interna = getattr(sys, "_MEIPASS", None)       # solo existe dentro del .exe
        return [CARPETA] + ([interna] if interna else [])

    @staticmethod
    def carpetas() -> list:
        """Carpetas donde se busca: las del juego, desde donde se abrió y Descargas."""
        casa = os.path.expanduser("~")
        lista = Tunel.propias() + [os.getcwd(), os.path.join(casa, "Downloads"), os.path.join(casa, "Descargas")]
        vistas, unicas = set(), []
        for c in lista:
            clave = os.path.normcase(os.path.abspath(c))
            if clave not in vistas and os.path.isdir(c):
                vistas.add(clave)
                unicas.append(c)
        return unicas

    @staticmethod
    def programa():
        """
        Busca cloudflared con el nombre que traiga al descargarlo
        (por ejemplo cloudflared-windows-amd64.exe). Devuelve su ruta o None.
        """
        windows = sys.platform.startswith("win")
        propias = {os.path.normcase(os.path.abspath(c)) for c in Tunel.propias()}
        for carpeta in Tunel.carpetas():
            junto_al_juego = os.path.normcase(os.path.abspath(carpeta)) in propias
            try:
                nombres = sorted(os.listdir(carpeta))
            except OSError:
                continue
            for nombre in nombres:
                bajo = nombre.lower()
                if not bajo.startswith("cloudflared"):
                    continue
                if windows != bajo.endswith(".exe") or bajo.endswith((".msi", ".tgz", ".zip", ".deb", ".rpm")):
                    continue
                if not junto_al_juego and not Tunel.OFICIAL.match(bajo):
                    continue                    # fuera de la carpeta del juego, solo los nombres oficiales
                ruta = os.path.join(carpeta, nombre)
                if not os.path.isfile(ruta):
                    continue
                if not windows and not os.access(ruta, os.X_OK):
                    try:
                        os.chmod(ruta, os.stat(ruta).st_mode | 0o111)   # darle permiso de ejecución
                    except OSError:
                        continue
                return ruta
        if windows:                             # instalado con winget o con el instalador .msi
            for base, sub in (("LOCALAPPDATA", r"Microsoft\WinGet\Links"),
                              ("ProgramFiles(x86)", "cloudflared"), ("ProgramFiles", "cloudflared")):
                ruta = os.path.join(os.environ.get(base, ""), sub, "cloudflared.exe")
                if os.environ.get(base) and os.path.isfile(ruta):
                    return ruta
        return shutil.which("cloudflared")

    def iniciar(self, puerto):
        if self._proceso is not None:
            return
        self.url, self.detalle = "", ""
        exe = self.programa()
        if not exe:
            self.estado = "no_instalado"
            return
        self.ruta = exe
        opciones = {}
        if sys.platform.startswith("win"):
            opciones["creationflags"] = 0x08000000           # CREATE_NO_WINDOW
        try:
            self._proceso = subprocess.Popen(
                [exe, "tunnel", "--no-autoupdate", "--url", f"http://localhost:{puerto}"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace", **opciones)
        except OSError as e:
            self.estado = "error"
            self.detalle = f"El sistema no dejó abrir cloudflared: {e.strerror or e}"
            self._registrar([f"No se pudo abrir {exe}: {e}"])
            return
        self.estado = "buscando"
        self.inicio = time.time()
        threading.Thread(target=self._leer, args=(self._proceso,), daemon=True).start()

    @staticmethod
    def _registrar(lineas):
        """Guarda lo que dijo cloudflared en resultados/cloudflared_log.txt (para revisar errores)."""
        try:
            carpeta = rutas.carpeta_resultados()
            os.makedirs(carpeta, exist_ok=True)
            with open(os.path.join(carpeta, "cloudflared_log.txt"), "a", encoding="utf-8") as f:
                f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.writelines(l if l.endswith("\n") else l + "\n" for l in lineas)
        except OSError:
            pass

    def _leer(self, proceso):
        lineas = []
        for linea in proceso.stdout:
            lineas.append(linea)
            m = self.PATRON.search(linea)
            if m and not self.url:
                self.url = m.group(0)
                self.estado = "listo"
                self._registrar(lineas[-40:] + [f"Dirección lista: {self.url}"])
        if self._proceso is proceso:           # el programa se cerró solo
            self.estado = "error"
            self.url = ""
            utiles = [l.strip() for l in lineas if l.strip()]
            ultima = re.sub(r"^\S+\s+(ERR|WRN|INF)\s+", "", utiles[-1]) if utiles else "cloudflared se cerró sin explicar por qué"
            self.detalle = ultima[:150]
            self._registrar(lineas[-60:])
            self._proceso = None

    def cerrar(self):
        proceso, self._proceso = self._proceso, None
        if proceso is not None:
            try:
                proceso.terminate()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# TABLA DEL SALÓN PARA EXCEL
# ---------------------------------------------------------------------------

def exportar_tabla(ruta: str, filas: list, orden: list, caballos: list, ronda: int, distancia: int, clima: str):
    """Guarda la tabla del salón en CSV (se abre con Excel: separador ';' y coma decimal)."""
    def dec(x):
        return f"{x:.2f}".replace(".", ",")
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Carrera", ronda, "Distancia (m)", distancia, "Clima", "lluvia" if clima == "lluvia" else "seco"])
        w.writerow(["Orden de llegada"] + [f"{k + 1}º {caballos[i].nombre}" for k, i in enumerate(orden)])
        w.writerow([])
        w.writerow(["Puesto", "Jugador", "Apostó desde", "Caballo", "Tipo", "Fichas apostadas", "Cuota",
                    "Llegada del caballo", "Ganancia", "Fichas antes", "Fichas ahora", "Préstamo en esta carrera",
                    "Deuda total con el banco", "Ganancia acumulada"])
        for k, jg in enumerate(sorted(filas, key=orden_tabla), start=1):
            a = jg["apuesta"]
            origen = "computador (manual)" if jg.get("manual") else "celular"
            if a and jg["ganancia"] is not None:
                w.writerow([k, jg["nombre"], origen, caballos[a["caballo"]].nombre, a["tipo"], a["monto"],
                            dec(a["cuota"]), f"{jg['posicion_caballo']}º", jg["ganancia"], jg["saldo_antes"],
                            jg["saldo"], "sí" if jg["prestamo"] else "", deuda(jg), jg["neto"]])
            else:
                w.writerow([k, jg["nombre"], origen, "", "", "", "", "", "", jg["saldo_antes"], jg["saldo"],
                            "sí" if jg["prestamo"] else "", deuda(jg), jg["neto"]])
    return ruta
