"""
GRAN PREMIO MONTE CARLO - Sonido y voz
======================================
* Efectos de sonido: no hay archivos de audio. Cada sonido (campana, galope,
  público, fanfarria...) se FABRICA con matemáticas: ondas seno y ruido.
* Voz de los comentaristas: se usa el sintetizador de voz que ya trae el
  sistema operativo (Windows, macOS o Linux), sin instalar nada adicional.

Prueba rápida:   python sonido.py
"""

from __future__ import annotations

import array
import base64
import math
import random
import shutil
import subprocess
import sys
import time

import pygame

FRECUENCIA = 22050  # muestras por segundo


# ---------------------------------------------------------------------------
# SÍNTESIS DE EFECTOS
# ---------------------------------------------------------------------------

def _vacio(segundos: float) -> list:
    return [0.0] * int(FRECUENCIA * segundos)


def _tono(muestras, inicio, duracion, frecuencia, volumen=0.5, caida=6.0, armonicos=(1.0,),
          ataque=0.005, frecuencia_final=None):
    """Suma una nota a la lista de muestras."""
    n0 = int(inicio * FRECUENCIA)
    n = int(duracion * FRECUENCIA)
    fase = 0.0
    for k in range(n):
        if n0 + k >= len(muestras):
            break
        t = k / FRECUENCIA
        f = frecuencia if frecuencia_final is None else frecuencia + (frecuencia_final - frecuencia) * k / n
        fase += 2 * math.pi * f / FRECUENCIA
        env = math.exp(-caida * t) * min(1.0, t / ataque) * min(1.0, (duracion - t) / 0.01)
        v = 0.0
        for h, amp in enumerate(armonicos, start=1):
            v += amp * math.sin(fase * h)
        muestras[n0 + k] += v * env * volumen


def _ruido(muestras, inicio, duracion, volumen=0.5, caida=20.0, suavizado=0.0, rng=None):
    """Suma un golpe de ruido (suavizado > 0 lo vuelve más grave)."""
    rng = rng or random.Random(1)
    n0 = int(inicio * FRECUENCIA)
    n = int(duracion * FRECUENCIA)
    previo = 0.0
    for k in range(n):
        if n0 + k >= len(muestras):
            break
        t = k / FRECUENCIA
        v = rng.uniform(-1, 1)
        previo = previo * suavizado + v * (1 - suavizado)
        muestras[n0 + k] += previo * math.exp(-caida * t) * volumen


def _empalmar(muestras, segundos=0.25):
    """Funde el final con el principio para que el sonido se repita sin 'clic'."""
    n = int(segundos * FRECUENCIA)
    total = len(muestras)
    for k in range(n):
        a = k / n
        muestras[k] = muestras[k] * a + muestras[total - n + k] * (1 - a)
    del muestras[total - n:]


_cache_ondas: dict = {}


def _onda(frecuencia, duracion, volumen, caida, armonicos, ataque=0.005) -> list:
    """Una nota completa como lista de muestras (se guarda para reutilizarla)."""
    clave = (round(frecuencia, 2), duracion, volumen, caida, armonicos, ataque)
    m = _cache_ondas.get(clave)
    if m is None:
        m = _vacio(duracion)
        _tono(m, 0, duracion, frecuencia, volumen, caida, armonicos, ataque)
        _cache_ondas[clave] = m
    return m


def _sumar(muestras, inicio, onda):
    n0 = int(inicio * FRECUENCIA)
    total = len(muestras)
    for k, v in enumerate(onda):
        muestras[(n0 + k) % total] += v       # lo que sobra al final suena al principio (bucle)


def _hz(nota: int) -> float:
    """Número de nota MIDI -> frecuencia (69 = La 440 Hz)."""
    return 440.0 * 2 ** ((nota - 69) / 12)


def _crear_musica() -> list:
    """
    Música de fondo: una marcha alegre ORIGINAL de 8 compases que se repite.
    Melodía (onda tipo trompeta 8 bits), bajo "um-pa", acordes y batería.
    """
    pulso = 60 / 132                                  # 132 pulsos por minuto
    compases = 8
    m = _vacio(compases * 4 * pulso)
    C, D, E, F, G, A, B = 60, 62, 64, 65, 67, 69, 71
    # acorde de cada compás: Do, Fa, Sol, Do, Lam, Fa, Sol, Do
    acordes = [(C, E, G), (F, A, C + 12), (G, B, D + 12), (C, E, G),
               (A - 12, C, E), (F, A, C + 12), (G, B, D + 12), (C, E, G)]
    raices = [C - 24, F - 24, G - 24, C - 24, A - 36, F - 24, G - 24, C - 24]
    melodia = [
        [(E + 12, 1), (G + 12, 1), (C + 24, 1.5), (B + 12, 0.5)],
        [(A + 12, 1), (F + 12, 1), (A + 12, 1), (C + 24, 1)],
        [(B + 12, 1.5), (A + 12, 0.5), (G + 12, 1), (D + 12, 1)],
        [(E + 12, 1), (G + 12, 1), (C + 12, 2)],
        [(A + 12, 1), (C + 24, 1), (E + 24, 1.5), (D + 24, 0.5)],
        [(C + 24, 1), (A + 12, 1), (F + 12, 1), (A + 12, 1)],
        [(G + 12, 1), (B + 12, 1), (D + 24, 1), (B + 12, 1)],
        [(C + 24, 2), (G + 12, 1), (C + 24, 1)],
    ]
    trompeta = (1.0, 0.0, 0.33, 0.0, 0.2)
    rng = random.Random(7)
    for compas in range(compases):
        t0 = compas * 4 * pulso
        # melodía
        t = t0
        for nota, pulsos in melodia[compas]:
            dur = round(pulsos * pulso * 0.92, 3)
            _sumar(m, t, _onda(_hz(nota), dur, 0.11, 2.2, trompeta, 0.01))
            t += pulsos * pulso
        # bajo: raíz en 1 y 3, quinta en 2 y 4
        for p in range(4):
            nota = raices[compas] + (7 if p % 2 else 0)
            _sumar(m, t0 + p * pulso, _onda(_hz(nota), round(pulso * 0.8, 3), 0.20, 4.0, (1.0, 0.5, 0.25)))
        # acordes cortos a contratiempo
        for p in range(4):
            for nota in acordes[compas]:
                _sumar(m, t0 + (p + 0.5) * pulso, _onda(_hz(nota), 0.16, 0.035, 12.0, (1.0, 0.3)))
        # batería: bombo en 1 y 3, caja en 2 y 4, platillo en cada corchea
        for p in range(4):
            tp = t0 + p * pulso
            if p % 2 == 0:
                _tono(m, tp, 0.14, 110, 0.32, 22, frecuencia_final=45)
            else:
                _ruido(m, tp, 0.12, 0.13, 28, 0.25, rng)
            for medio in (0.0, 0.5):
                _ruido(m, tp + medio * pulso, 0.03, 0.035, 120, 0.0, rng)
    return m


def _crear_efectos() -> dict:
    rng = random.Random(42)
    fx = {}

    m = _vacio(0.06)
    _tono(m, 0, 0.05, 900, 0.35, 60)
    fx["clic"] = m

    m = _vacio(0.22)
    _tono(m, 0.0, 0.10, 1500, 0.3, 30, (1, 0.4))
    _tono(m, 0.06, 0.15, 2100, 0.3, 24, (1, 0.4))
    fx["ficha"] = m

    m = _vacio(0.16)
    _tono(m, 0, 0.14, 520, 0.4, 8, (1, 0.3))
    fx["pitido"] = m

    m = _vacio(0.5)
    _tono(m, 0, 0.45, 1040, 0.4, 4, (1, 0.3))
    fx["pitido_largo"] = m

    # campana de salida (dos golpes)
    m = _vacio(1.7)
    for golpe in (0.0, 0.24):
        for f, a in ((740, 0.30), (1113, 0.22), (1479, 0.18), (2217, 0.12), (2960, 0.08)):
            _tono(m, golpe, 1.4, f, a, 3.2)
        _ruido(m, golpe, 0.03, 0.3, 90, 0.2, rng)
    fx["campana"] = m

    # galope: cuatro golpes de casco y una pausa (se repite en bucle)
    m = _vacio(0.46)
    for inicio, fuerza in ((0.0, 1.0), (0.085, 0.8), (0.17, 0.9), (0.245, 0.7)):
        _tono(m, inicio, 0.07, 95, 0.55 * fuerza, 38, frecuencia_final=50)
        _ruido(m, inicio, 0.04, 0.32 * fuerza, 70, 0.72, rng)
    fx["galope"] = m

    # murmullo del público (bucle)
    m = _vacio(3.2)
    previo1 = previo2 = 0.0
    for k in range(len(m)):
        v = rng.uniform(-1, 1)
        previo1 = previo1 * 0.90 + v * 0.10
        previo2 = previo2 * 0.80 + previo1 * 0.20
        t = k / FRECUENCIA
        ola = 0.75 + 0.25 * math.sin(2 * math.pi * 0.625 * t) * math.sin(2 * math.pi * 0.3125 * t + 1.0)
        m[k] = previo2 * 2.4 * ola
    _empalmar(m, 0.3)
    fx["publico"] = m

    # ovación
    m = _vacio(3.0)
    previo1 = 0.0
    for k in range(len(m)):
        t = k / FRECUENCIA
        v = rng.uniform(-1, 1)
        previo1 = previo1 * 0.72 + v * 0.28
        env = min(1.0, t / 0.35) * math.exp(-max(0.0, t - 1.4) * 1.5)
        m[k] = previo1 * 1.15 * env
    for _ in range(7):   # silbidos
        t0 = rng.uniform(0.1, 1.8)
        f0 = rng.uniform(1700, 2400)
        _tono(m, t0, 0.3, f0, 0.07, 5, frecuencia_final=f0 * 1.3, ataque=0.05)
    fx["ovacion"] = m

    # fanfarria de trompeta
    m = _vacio(2.3)
    trompeta = (1.0, 0.7, 0.5, 0.3, 0.18)
    notas = [(392, 0.0, 0.14), (523, 0.15, 0.14), (659, 0.30, 0.14), (784, 0.45, 0.38),
             (659, 0.86, 0.14), (784, 1.01, 0.9)]
    for f, t0, d in notas:
        _tono(m, t0, d + 0.06, f, 0.16, 1.2, trompeta, ataque=0.02)
    fx["fanfarria"] = m

    # ganar: arpegio que sube
    m = _vacio(1.1)
    for n, f in enumerate((523, 659, 784, 1047, 1319)):
        _tono(m, n * 0.09, 0.6, f, 0.22, 5, (1, 0.5, 0.2))
    fx["ganar"] = m

    # perder: dos notas que bajan
    m = _vacio(0.9)
    _tono(m, 0.0, 0.35, 330, 0.25, 3, (1, 0.6, 0.4), frecuencia_final=300)
    _tono(m, 0.33, 0.5, 247, 0.25, 3, (1, 0.6, 0.4), frecuencia_final=200)
    fx["perder"] = m

    # obturador de cámara (foto finish)
    m = _vacio(0.2)
    _ruido(m, 0.0, 0.03, 0.7, 120, 0.3, rng)
    _ruido(m, 0.07, 0.05, 0.6, 70, 0.5, rng)
    fx["foto"] = m

    # lluvia (bucle)
    m = _vacio(2.2)
    previo1 = 0.0
    for k in range(len(m)):
        v = rng.uniform(-1, 1)
        alto = v - previo1          # resalta los agudos
        previo1 = previo1 * 0.5 + v * 0.5
        m[k] = alto * 0.22
    _empalmar(m, 0.25)
    fx["lluvia"] = m

    # fuegos artificiales: silbido que sube y estallido
    m = _vacio(0.7)
    _tono(m, 0, 0.65, 900, 0.06, 1.0, (1.0, 0.2), ataque=0.1, frecuencia_final=2200)
    _ruido(m, 0, 0.65, 0.05, 2.0, 0.0, rng)
    fx["cohete"] = m
    m = _vacio(1.3)
    _tono(m, 0, 0.5, 70, 0.5, 7, frecuencia_final=35)
    _ruido(m, 0, 1.2, 0.55, 4.5, 0.82, rng)
    for _ in range(14):                      # chisporroteo
        _ruido(m, rng.uniform(0.15, 1.1), 0.02, 0.12, 150, 0.0, rng)
    fx["estallido"] = m

    fx["musica"] = _crear_musica()
    return fx


class Sonidos:
    """Efectos de sonido. Si el equipo no tiene audio, simplemente no suena."""

    BUCLES = ("galope", "publico", "lluvia", "musica")

    def __init__(self):
        self.disponible = False
        self.silencio = False
        self._sonidos = {}
        self._canales = {}
        try:
            pygame.mixer.quit()    # pygame.init() ya lo abrió con otro formato
            try:
                pygame.mixer.init(FRECUENCIA, -16, 1, 512, allowedchanges=0)
            except TypeError:
                pygame.mixer.init(FRECUENCIA, -16, 1, 512)
            real, _, canales = pygame.mixer.get_init()
            repetir = max(1, round(real / FRECUENCIA)) * canales   # por si el equipo cambió el formato
            pygame.mixer.set_num_channels(14)
            pygame.mixer.set_reserved(len(self.BUCLES))
            for nombre, muestras in _crear_efectos().items():
                datos = array.array("h")
                for v in muestras:
                    entero = int(max(-1.0, min(1.0, v)) * 32000)
                    for _ in range(repetir):
                        datos.append(entero)
                self._sonidos[nombre] = pygame.mixer.Sound(buffer=datos.tobytes())
            for n, nombre in enumerate(self.BUCLES):
                self._canales[nombre] = pygame.mixer.Channel(n)
            self.disponible = True
        except Exception as error:  # sin tarjeta de sonido, etc.
            print("Aviso: no se pudo iniciar el audio:", error)

    def tocar(self, nombre: str, volumen: float = 1.0):
        if self.disponible and not self.silencio:
            s = self._sonidos[nombre]
            s.set_volume(volumen)
            s.play()

    def bucle(self, nombre: str, volumen: float):
        """Mantiene un sonido repitiéndose con el volumen indicado (0 = apagado)."""
        if not self.disponible:
            return
        canal = self._canales[nombre]
        if self.silencio or volumen <= 0.001:
            if canal.get_busy():
                canal.stop()
            return
        if not canal.get_busy():
            canal.play(self._sonidos[nombre], loops=-1)
        canal.set_volume(max(0.0, min(1.0, volumen)))

    def detener_bucles(self):
        for nombre in self.BUCLES:
            self.bucle(nombre, 0)

    def alternar_silencio(self) -> bool:
        self.silencio = not self.silencio
        if self.silencio and self.disponible:
            pygame.mixer.stop()
        return self.silencio


# ---------------------------------------------------------------------------
# VOZ DE LOS COMENTARISTAS
# ---------------------------------------------------------------------------

# Programa de PowerShell que queda esperando frases y las lee en voz alta con
# las voces en español instaladas en Windows.
_PS_VOZ = r"""
$ErrorActionPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = 2
$voces = @()
foreach ($v in $s.GetInstalledVoices()) {
  if ($v.Enabled -and $v.VoiceInfo.Culture.Name -like 'es*') { $voces += $v.VoiceInfo.Name }
}
if ($voces.Count -gt 0) { try { $s.SelectVoice($voces[0]) } catch {} }
while ($true) {
  $linea = [Console]::In.ReadLine()
  if ($linea -eq $null) { break }
  if ($linea -eq 'X') { $s.SpeakAsyncCancelAll(); continue }
  $p = $linea.Split('|')
  if ($p.Length -lt 3) { continue }
  try {
    if ($p[0] -eq '1') { $s.SpeakAsyncCancelAll() }
    if ($voces.Count -gt 1) { try { $s.SelectVoice($voces[[int]$p[1] % $voces.Count]) } catch {} }
    $t = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($p[2]))
    [void]$s.SpeakAsync($t)
  } catch {}
}
$s.SpeakAsyncCancelAll()
"""


class Voz:
    """
    Lee frases en voz alta usando el sintetizador del sistema:
      * Windows -> PowerShell + System.Speech (voces Sabina, Helena, Raúl...)
      * macOS   -> comando 'say'
      * Linux   -> comando 'espeak-ng' o 'espeak'
    Si no hay ninguno, el juego sigue funcionando: los comentarios se ven en
    pantalla pero no se oyen.
    """

    SEG_POR_LETRA = 0.064   # para calcular cuánto tarda en leerse una frase

    def __init__(self):
        self.motor = None
        self.activa = True
        self._proceso = None       # PowerShell (Windows) o la frase en curso (Mac/Linux)
        self._cola = []            # frases pendientes (Mac/Linux)
        self._ocupada_hasta = 0.0
        self._voces_mac = []
        try:
            self._detectar()
        except Exception as error:
            print("Aviso: no se pudo iniciar la voz:", error)
            self.motor = None

    def _detectar(self):
        if sys.platform.startswith("win"):
            codificado = base64.b64encode(_PS_VOZ.encode("utf-16-le")).decode("ascii")
            self._proceso = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-EncodedCommand", codificado],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=0x08000000)  # sin ventana de consola
            self.motor = "windows"
        elif sys.platform == "darwin" and shutil.which("say"):
            try:
                salida = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=5).stdout
                for linea in salida.splitlines():
                    if " es_" in linea:
                        self._voces_mac.append(linea.split(" es_")[0].strip())
            except Exception:
                pass
            self.motor = "mac"
        else:
            for programa in ("espeak-ng", "espeak"):
                if shutil.which(programa):
                    self.motor = programa
                    break

    @property
    def disponible(self) -> bool:
        return self.motor is not None

    def duracion(self, texto: str) -> float:
        return 0.45 + len(texto) * self.SEG_POR_LETRA

    def decir(self, texto: str, voz: int = 0, urgente: bool = False):
        """Lee la frase. Si es urgente, interrumpe lo que se esté diciendo."""
        if not self.disponible or not self.activa:
            return
        ahora = time.time()
        if urgente:
            self._ocupada_hasta = ahora
        self._ocupada_hasta = max(self._ocupada_hasta, ahora) + self.duracion(texto)
        if self.motor == "windows":
            b64 = base64.b64encode(texto.encode("utf-8")).decode("ascii")
            self._enviar(f"{1 if urgente else 0}|{voz}|{b64}")
        else:
            if urgente:
                self._cola.clear()
                self._matar()
            self._cola.append((texto, voz))
            self.actualizar()

    def _enviar(self, linea: str):
        try:
            self._proceso.stdin.write((linea + "\n").encode("ascii"))
            self._proceso.stdin.flush()
        except Exception:
            self.motor = None

    def _matar(self):
        if self._proceso is not None and self.motor != "windows":
            try:
                self._proceso.terminate()
            except Exception:
                pass
            self._proceso = None

    def actualizar(self):
        """En Mac/Linux lanza la siguiente frase cuando termina la anterior."""
        if self.motor in (None, "windows"):
            return
        if self._proceso is not None and self._proceso.poll() is None:
            return
        self._proceso = None
        if not self._cola:
            return
        texto, voz = self._cola.pop(0)
        try:
            if self.motor == "mac":
                orden = ["say", "-r", "205"]
                if self._voces_mac:
                    orden += ["-v", self._voces_mac[voz % len(self._voces_mac)]]
                orden.append(texto)
            else:
                orden = [self.motor, "-v", "es-la" if voz == 0 else "es-la+f3", "-s", "178", texto]
            self._proceso = subprocess.Popen(orden, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            self.motor = None

    def ocupada(self) -> bool:
        if not self.disponible or not self.activa:
            return False
        if self.motor == "windows":
            return time.time() < self._ocupada_hasta
        return bool(self._cola) or (self._proceso is not None and self._proceso.poll() is None)

    def callar(self):
        self._ocupada_hasta = 0.0
        if self.motor == "windows":
            self._enviar("X")
        else:
            self._cola.clear()
            self._matar()

    def alternar(self) -> bool:
        self.activa = not self.activa
        if not self.activa:
            self.callar()
        return self.activa

    def cerrar(self):
        try:
            if self.motor == "windows" and self._proceso is not None:
                self._proceso.stdin.close()
                self._proceso.terminate()
            else:
                self._matar()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# PRUEBA: python sonido.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    pygame.init()
    sonidos = Sonidos()
    voz = Voz()
    print("Audio disponible:", sonidos.disponible, "| Motor de voz:", voz.motor or "ninguno")
    for nombre in ("fanfarria", "campana", "ovacion", "estallido", "musica"):
        print("  sonido:", nombre)
        sonidos.tocar(nombre)
        time.sleep(2.4)
    frases = [(0, "¡Bienvenidos al Gran Premio Monte Carlo!"),
              (1, "Según la simulación, hoy puede pasar cualquier cosa.")]
    for quien, frase in frases:
        print("  voz:", frase)
        voz.decir(frase, quien)
        fin = time.time() + voz.duracion(frase) + 0.5
        while time.time() < fin:
            voz.actualizar()
            time.sleep(0.05)
    voz.cerrar()
    print("Prueba terminada.")
