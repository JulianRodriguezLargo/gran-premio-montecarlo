"""
GRAN PREMIO MONTE CARLO - Motor de simulación
=============================================
Proyecto final de Modelos y Simulación.

Este archivo contiene TODO el modelo matemático y NO depende de Pygame:
se puede ejecutar solo, desde la terminal, para obtener los resultados:

    python simulacion.py --carreras 10000 --distancia 1000 --clima seco

EL MODELO
---------
* Cada caballo i tiene una velocidad media (mu_i) y una irregularidad (sigma_i).
* La carrera avanza en pasos de 1 segundo. En cada segundo el caballo avanza
      d ~ Normal(mu_i, sigma_i)        (si sale negativo se toma 0: no retrocede)
* Gana el primero que cruza la meta. El instante exacto del cruce se calcula
  interpolando dentro del último segundo.

EL MÉTODO
---------
No existe una fórmula sencilla para "la probabilidad de que gane cada caballo",
así que se usa el método de Monte Carlo: se repite la carrera miles de veces
con números aleatorios y se cuenta cuántas veces gana cada uno.
    probabilidad estimada = victorias / carreras
El error de la estimación baja como 1 / raíz(N).
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import time
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# 1. LOS CABALLOS (parámetros de entrada del modelo)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Caballo:
    numero: int          # número en la manta (1..6) y carril
    nombre: str
    apodo: str
    mu: float            # velocidad media en pista seca (metros por segundo)
    sigma: float         # desviación estándar del avance en cada segundo
    barro: float         # fracción de velocidad que pierde con lluvia (0.03 = 3 %)
    descripcion: str
    color: tuple         # color de la chaquetilla del jinete (y de las gráficas)
    color2: tuple        # segundo color de la chaquetilla
    pelaje: tuple        # color del cuerpo del caballo
    crin: tuple          # color de la crin y la cola


CABALLOS = [
    Caballo(1, "Relámpago", "El velocista", 16.40, 3.5, 0.045,
            "Rápido y explosivo. Favorito en la distancia clásica.",
            (242, 194, 48), (30, 30, 36), (44, 42, 50), (16, 16, 20)),
    Caballo(2, "Metrónomo", "El reloj suizo", 16.50, 0.8, 0.030,
            "El mejor promedio y casi sin variación. Rey de las carreras largas.",
            (59, 130, 246), (255, 255, 255), (198, 200, 208), (112, 116, 128)),
    Caballo(3, "Canela", "La equilibrada", 16.35, 2.2, 0.012,
            "Buena velocidad y carácter estable. Le encanta el barro.",
            (239, 68, 68), (255, 255, 255), (178, 96, 46), (110, 54, 24)),
    Caballo(4, "Huracán", "El impredecible", 16.05, 6.6, 0.035,
            "Puro azar: a veces vuela y a veces se frena. Peligroso en carreras cortas.",
            (34, 197, 94), (20, 20, 24), (112, 68, 38), (24, 20, 20)),
    Caballo(5, "Trueno", "El guerrero", 16.15, 3.0, 0.004,
            "Promedio modesto, pero la lluvia casi no lo afecta.",
            (168, 85, 247), (250, 220, 90), (224, 184, 104), (250, 244, 228)),
    Caballo(6, "Tortuga", "La sorpresa", 15.95, 2.6, 0.020,
            "La más lenta. Solo gana cuando todos los demás fallan.",
            (249, 115, 22), (255, 255, 255), (150, 124, 104), (84, 66, 54)),
]

# Carreras disponibles en el juego: (clave, nombre, metros)
DISTANCIAS = [
    ("sprint", "Sprint", 300),
    ("clasica", "Clásica", 1000),
    ("maraton", "Maratón", 3000),
]

CLIMAS = [("seco", "Soleado"), ("lluvia", "Lluvia")]

# Con lluvia todos los caballos se vuelven más irregulares.
FACTOR_SIGMA_LLUVIA = 1.30

# La casa de apuestas
MARGEN_CASA = 0.08          # la casa se queda con el 8 % en promedio
CARRERAS_CASA = 300         # ...pero calculó sus cuotas con pocas simulaciones
CUOTA_MAXIMA = 40.0
SEMILLA_CASA = 1944         # semilla fija: las cuotas son iguales en cada ejecución


def parametros(caballo: Caballo, clima: str = "seco") -> tuple:
    """Devuelve (mu, sigma) del caballo según el clima."""
    if clima == "lluvia":
        return caballo.mu * (1.0 - caballo.barro), caballo.sigma * FACTOR_SIGMA_LLUVIA
    return caballo.mu, caballo.sigma


def nombre_distancia(metros: int) -> str:
    for _, nombre, m in DISTANCIAS:
        if m == metros:
            return nombre
    return f"{metros} m"


# ---------------------------------------------------------------------------
# 2. UNA CARRERA
# ---------------------------------------------------------------------------

def tiempo_llegada(mu: float, sigma: float, distancia: float, gauss) -> float:
    """
    Simula la carrera de UN caballo y devuelve el instante (en segundos)
    en que cruza la meta.

    `gauss` es la función generadora de números aleatorios normales
    (por ejemplo random.Random(semilla).gauss).
    """
    x = 0.0   # posición actual (metros)
    t = 0     # segundos completos transcurridos
    while True:
        d = gauss(mu, sigma)          # avance aleatorio de este segundo
        if d < 0.0:
            d = 0.0                   # un caballo no retrocede
        nx = x + d
        if nx >= distancia:
            # Cruzó la meta dentro de este segundo: se interpola el instante.
            return t + (distancia - x) / d
        x = nx
        t += 1


def simular_carrera(params: list, distancia: float, rng: random.Random) -> list:
    """
    Simula una carrera completa. `params` es una lista de (mu, sigma).
    Devuelve la lista de tiempos de llegada (uno por caballo).
    Los caballos son independientes entre sí: gana el de menor tiempo.
    """
    gauss = rng.gauss
    return [tiempo_llegada(mu, sigma, distancia, gauss) for mu, sigma in params]


def orden_de_llegada(tiempos: list) -> list:
    """Índices de los caballos ordenados del primero al último."""
    return sorted(range(len(tiempos)), key=tiempos.__getitem__)


def simular_trayectorias(params: list, distancia: float, rng: random.Random,
                         extra: int = 7) -> tuple:
    """
    Igual que simular_carrera, pero guarda la posición de cada caballo en
    cada segundo. La usa la parte gráfica para animar la carrera.

    Devuelve (posiciones, tiempos):
        posiciones[i][k] = metros recorridos por el caballo i en el segundo k
        tiempos[i]       = instante en que el caballo i cruza la meta
    Después de la meta los caballos siguen unos segundos y van frenando.
    """
    gauss = rng.gauss
    posiciones = []
    tiempos = []
    for mu, sigma in params:
        xs = [0.0]
        x = 0.0
        t = 0
        llegada = None
        while llegada is None:
            d = gauss(mu, sigma)
            if d < 0.0:
                d = 0.0
            nx = x + d
            if nx >= distancia:
                llegada = t + (distancia - x) / d
            x = nx
            t += 1
            xs.append(x)
        posiciones.append(xs)
        tiempos.append(llegada)

    # Todas las listas con el mismo largo; tras la meta el caballo desacelera.
    largo = int(math.ceil(max(tiempos))) + extra + 1
    for (mu, sigma), xs in zip(params, posiciones):
        freno = 1.0
        while len(xs) < largo:
            freno *= 0.90
            xs.append(xs[-1] + max(0.0, gauss(mu, sigma * 0.3)) * freno)
    return posiciones, tiempos


# ---------------------------------------------------------------------------
# 3. ESTADÍSTICA: funciones auxiliares
# ---------------------------------------------------------------------------

def _phi(z: float) -> float:
    """Función de distribución de la normal estándar."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _momentos_efectivos(mu: float, sigma: float) -> tuple:
    """
    Media y desviación del avance real por segundo, d = max(0, Normal(mu, sigma)).
    (Como el caballo no retrocede, la media real es apenas mayor que mu.)
    """
    if sigma <= 0:
        return mu, 0.0
    a = mu / sigma
    dens = math.exp(-0.5 * a * a) / math.sqrt(2.0 * math.pi)
    acum = _phi(a)
    m1 = mu * acum + sigma * dens
    m2 = (mu * mu + sigma * sigma) * acum + mu * sigma * dens
    return m1, math.sqrt(max(0.0, m2 - m1 * m1))


def tiempo_teorico(mu: float, sigma: float, distancia: float) -> tuple:
    """Media y desviación aproximadas del tiempo de llegada de un caballo."""
    m, s = _momentos_efectivos(mu, sigma)
    media = distancia / m
    return media, s * math.sqrt(media) / m


def probabilidad_teorica(params: list, distancia: float, puntos: int = 900) -> list:
    """
    Aproximación TEÓRICA de la probabilidad de ganar de cada caballo, para
    VALIDAR la simulación con un método independiente.

    Por el Teorema Central del Límite, la posición de un caballo a los t
    segundos es aproximadamente Normal(mu*t, sigma*raíz(t)). Entonces
        F_i(t) = P(el caballo i ya llegó en el instante t)
               = Phi( (mu_i*t - L) / (sigma_i*raíz(t)) )
    y la probabilidad de que i gane es la integral de
        f_i(t) * producto_{j != i} (1 - F_j(t))
    que aquí se calcula numéricamente.
    """
    efectivos = [_momentos_efectivos(mu, sigma) for mu, sigma in params]
    medias = [distancia / m for m, _ in efectivos]
    desvs = [s * math.sqrt(distancia / m) / m for m, s in efectivos]
    t0 = max(1e-6, min(mm - 7 * dd for mm, dd in zip(medias, desvs)))
    t1 = max(mm + 7 * dd for mm, dd in zip(medias, desvs))
    paso = (t1 - t0) / puntos
    k = len(params)

    def F(i, t):
        m, s = efectivos[i]
        if s <= 0:
            return 1.0 if m * t >= distancia else 0.0
        return _phi((m * t - distancia) / (s * math.sqrt(t)))

    probs = [0.0] * k
    previo = [F(i, t0) for i in range(k)]
    for n in range(1, puntos + 1):
        t = t0 + n * paso
        actual = [F(i, t) for i in range(k)]
        medio = [0.5 * (a + b) for a, b in zip(previo, actual)]
        for i in range(k):
            df = actual[i] - previo[i]
            if df <= 0.0:
                continue
            sobreviven = 1.0
            for j in range(k):
                if j != i:
                    sobreviven *= (1.0 - medio[j])
            probs[i] += df * sobreviven
        previo = actual
    total = sum(probs)
    return [p / total for p in probs] if total > 0 else [1.0 / k] * k


def intervalo_confianza(p: float, n: int, z: float = 1.96) -> tuple:
    """Intervalo de confianza del 95 % para una proporción estimada con n carreras."""
    if n <= 0:
        return 0.0, 1.0
    error = z * math.sqrt(max(p * (1.0 - p), 1e-12) / n)
    return max(0.0, p - error), min(1.0, p + error)


# ---------------------------------------------------------------------------
# 4. EXPERIMENTO MONTE CARLO (se puede ejecutar por partes)
# ---------------------------------------------------------------------------

class Experimento:
    """
    Repite la carrera `total` veces y acumula las estadísticas.

    Se ejecuta "por partes" con avanzar(segundos), para que el juego pueda
    dibujar las gráficas mientras la simulación sigue corriendo.
    """

    BINS = 56  # barras de los histogramas de tiempos

    def __init__(self, caballos: list, distancia: float, clima: str = "seco",
                 semilla: int = 2026, total: int = 10000):
        self.caballos = caballos
        self.distancia = distancia
        self.clima = clima
        self.semilla = semilla
        self.total = total
        self.rng = random.Random(semilla)
        self.params = [parametros(c, clima) for c in caballos]
        k = len(caballos)
        self.k = k
        self.n = 0                                  # carreras simuladas
        self.victorias = [0] * k
        self.podios = [0] * k                       # llegadas en los 3 primeros
        self.matriz = [[0] * k for _ in range(k)]   # matriz[caballo][posición]
        self.suma_t = [0.0] * k
        self.suma_t2 = [0.0] * k
        self.fotos = 0                              # finales con menos de 0.05 s
        self.suma_margen = 0.0
        self.convergencia = []                      # [(n, (victorias...)), ...]
        self._proximo_punto = 10
        self.segundos_cpu = 0.0
        self.teorica = probabilidad_teorica(self.params, distancia)
        # Rango de los histogramas (a partir de la media y desviación teóricas)
        teo = [tiempo_teorico(mu, s, distancia) for mu, s in self.params]
        self.t_min = min(m - 4.2 * d for m, d in teo)
        self.t_max = max(m + 4.2 * d for m, d in teo)
        self.hist = [[0] * self.BINS for _ in range(k)]

    # -- ejecución ---------------------------------------------------------
    @property
    def terminado(self) -> bool:
        return self.n >= self.total

    @property
    def hechas(self) -> int:
        return self.n

    def avanzar(self, presupuesto: float = 0.012) -> int:
        """Simula carreras durante `presupuesto` segundos. Devuelve cuántas hizo."""
        inicio = time.perf_counter()
        limite = inicio + presupuesto
        gauss = self.rng.gauss
        params = self.params
        L = self.distancia
        k = self.k
        bins = self.BINS
        t_min = self.t_min
        escala = bins / (self.t_max - self.t_min)
        hechas = 0
        while self.n < self.total:
            tiempos = [tiempo_llegada(mu, sigma, L, gauss) for mu, sigma in params]
            orden = sorted(range(k), key=tiempos.__getitem__)
            self.n += 1
            hechas += 1
            self.victorias[orden[0]] += 1
            for pos, i in enumerate(orden):
                self.matriz[i][pos] += 1
                if pos < 3:
                    self.podios[i] += 1
            margen = tiempos[orden[1]] - tiempos[orden[0]]
            self.suma_margen += margen
            if margen < 0.05:
                self.fotos += 1
            for i in range(k):
                t = tiempos[i]
                self.suma_t[i] += t
                self.suma_t2[i] += t * t
                b = int((t - t_min) * escala)
                if 0 <= b < bins:
                    self.hist[i][b] += 1
            if self.n >= self._proximo_punto:
                self.convergencia.append((self.n, tuple(self.victorias)))
                self._proximo_punto = max(self.n + 1, int(self.n * 1.06))
            if time.perf_counter() >= limite:
                break
        if self.terminado and (not self.convergencia or self.convergencia[-1][0] != self.n):
            self.convergencia.append((self.n, tuple(self.victorias)))
        self.segundos_cpu += time.perf_counter() - inicio
        return hechas

    def ejecutar_todo(self) -> "Experimento":
        while not self.terminado:
            self.avanzar(1.0)
        return self

    # -- resultados --------------------------------------------------------
    def prob(self, i: int) -> float:
        return self.victorias[i] / self.n if self.n else 0.0

    def prob_podio(self, i: int) -> float:
        return self.podios[i] / self.n if self.n else 0.0

    def ic95(self, i: int) -> tuple:
        return intervalo_confianza(self.prob(i), self.n)

    def tiempo_medio(self, i: int) -> float:
        return self.suma_t[i] / self.n if self.n else 0.0

    def tiempo_desv(self, i: int) -> float:
        if self.n < 2:
            return 0.0
        m = self.suma_t[i] / self.n
        return math.sqrt(max(0.0, self.suma_t2[i] / self.n - m * m))

    def error_maximo(self) -> float:
        """Mayor mitad de intervalo de confianza (en puntos de probabilidad)."""
        if not self.n:
            return 1.0
        return max((self.ic95(i)[1] - self.ic95(i)[0]) / 2 for i in range(self.k))

    def resumen(self, cuotas: dict | None = None) -> list:
        filas = []
        for i, c in enumerate(self.caballos):
            p = self.prob(i)
            lo, hi = self.ic95(i)
            fila = {
                "numero": c.numero,
                "caballo": c.nombre,
                "mu": round(self.params[i][0], 3),
                "sigma": round(self.params[i][1], 3),
                "victorias": self.victorias[i],
                "prob_ganar": round(p, 5),
                "ic95_min": round(lo, 5),
                "ic95_max": round(hi, 5),
                "prob_teorica": round(self.teorica[i], 5),
                "prob_podio": round(self.prob_podio(i), 5),
                "tiempo_medio_s": round(self.tiempo_medio(i), 3),
                "tiempo_desv_s": round(self.tiempo_desv(i), 3),
                "cuota_justa": round(1.0 / p, 2) if p > 0 else "",
            }
            if cuotas:
                q = cuotas["ganador"][i]
                fila["cuota_casa"] = q
                fila["valor_esperado"] = round(p * q - 1.0, 4)
            filas.append(fila)
        return filas

    def exportar_csv(self, ruta: str, cuotas: dict | None = None) -> None:
        """Guarda la tabla de resultados (se abre con Excel: separador ; y coma decimal)."""
        filas = []
        for fila in self.resumen(cuotas):
            completa = {"distancia_m": self.distancia, "clima": self.clima,
                        "carreras": self.n, "semilla": self.semilla}
            completa.update(fila)
            filas.append({k: (str(v).replace(".", ",") if isinstance(v, float) else v)
                          for k, v in completa.items()})
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()), delimiter=";")
            w.writeheader()
            w.writerows(filas)


# ---------------------------------------------------------------------------
# 5. LA CASA DE APUESTAS
# ---------------------------------------------------------------------------

_cache_cuotas: dict = {}


def cuotas_casa(caballos: list, distancia: float, clima: str = "seco") -> dict:
    """
    Cuotas que ofrece la casa de apuestas.

    La casa estimó las probabilidades con SOLO 300 carreras simuladas y luego
    descontó su margen:      cuota = (1 - margen) / probabilidad_estimada
    Como 300 carreras es poco, sus estimaciones tienen error... y ahí está la
    gracia del laboratorio: con más simulaciones se descubre dónde se equivocó.
    """
    clave = (tuple(c.numero for c in caballos), distancia, clima)
    if clave in _cache_cuotas:
        return _cache_cuotas[clave]
    semilla = SEMILLA_CASA + int(distancia) * 7 + (13 if clima == "lluvia" else 0)
    exp = Experimento(caballos, distancia, clima, semilla, CARRERAS_CASA).ejecutar_todo()
    k = len(caballos)
    n = exp.n
    p_gan = [(exp.victorias[i] + 1) / (n + k) for i in range(k)]       # suavizado
    p_pod = [(exp.podios[i] + 1) / (n + 2) for i in range(k)]
    cuotas = {
        "p_ganador": p_gan,
        "p_podio": p_pod,
        "ganador": [round(min(CUOTA_MAXIMA, max(1.05, (1 - MARGEN_CASA) / p)), 2) for p in p_gan],
        "podio": [round(min(CUOTA_MAXIMA, max(1.02, (1 - MARGEN_CASA) / p)), 2) for p in p_pod],
    }
    _cache_cuotas[clave] = cuotas
    return cuotas


# ---------------------------------------------------------------------------
# 6. EXPERIMENTO "DISTANCIAS": ley de los grandes números
# ---------------------------------------------------------------------------

class ExperimentoDistancias:
    """
    Estima la probabilidad de ganar de cada caballo para varias distancias.
    Muestra que en carreras cortas manda la suerte y en las largas el promedio.
    """

    DISTANCIAS = [100, 200, 400, 700, 1000, 1500, 2200, 3000, 4000, 5000]

    def __init__(self, caballos: list, clima: str = "seco", semilla: int = 2026,
                 por_distancia: int = 2000):
        self.caballos = caballos
        self.clima = clima
        self.semilla = semilla
        self.por_distancia = por_distancia
        self.rng = random.Random(semilla)
        self.params = [parametros(c, clima) for c in caballos]
        self.k = len(caballos)
        self.victorias = [[0] * self.k for _ in self.DISTANCIAS]
        self.n = [0] * len(self.DISTANCIAS)
        self._turno = 0
        # Curva teórica (para comparar) en una malla de distancias
        self.malla = [100 * (50 ** (j / 21)) for j in range(22)]
        self.teorica = [probabilidad_teorica(self.params, d, 320) for d in self.malla]

    @property
    def total(self) -> int:
        return self.por_distancia * len(self.DISTANCIAS)

    @property
    def hechas(self) -> int:
        return sum(self.n)

    @property
    def terminado(self) -> bool:
        return self.hechas >= self.total

    def avanzar(self, presupuesto: float = 0.012) -> None:
        limite = time.perf_counter() + presupuesto
        gauss = self.rng.gauss
        nd = len(self.DISTANCIAS)
        while not self.terminado:
            j = self._turno
            self._turno = (self._turno + 1) % nd
            if self.n[j] >= self.por_distancia:
                continue
            L = self.DISTANCIAS[j]
            mejor, t_mejor = 0, math.inf
            for i, (mu, sigma) in enumerate(self.params):
                t = tiempo_llegada(mu, sigma, L, gauss)
                if t < t_mejor:
                    mejor, t_mejor = i, t
            self.victorias[j][mejor] += 1
            self.n[j] += 1
            if time.perf_counter() >= limite:
                break

    def prob(self, j: int, i: int) -> float:
        return self.victorias[j][i] / self.n[j] if self.n[j] else 0.0


# ---------------------------------------------------------------------------
# 7. EXPERIMENTO "APOSTADOR": ¿qué estrategia de apuesta sobrevive?
# ---------------------------------------------------------------------------

ESTRATEGIAS = [
    ("favorito", "Siempre al favorito"),
    ("batacazo", "Siempre al menos probable"),
    ("azar", "Un caballo al azar"),
    ("valor", "Mejor valor esperado"),
]


class ExperimentoApostadores:
    """
    Simula a muchos apostadores que juegan muchas carreras seguidas con una
    apuesta fija, cada grupo con una estrategia distinta. Todos ven las
    mismas carreras, así la comparación es justa.
    """

    def __init__(self, caballos: list, distancia: float, clima: str, cuotas: dict,
                 prob_referencia: list, semilla: int = 2026, apostadores: int = 40,
                 carreras: int = 200, apuesta: float = 10.0, saldo: float = 1000.0):
        self.caballos = caballos
        self.distancia = distancia
        self.cuotas = cuotas["ganador"]
        self.rng = random.Random(semilla)
        self.params = [parametros(c, clima) for c in caballos]
        self.k = len(caballos)
        self.apostadores = apostadores
        self.carreras = carreras
        self.apuesta = apuesta
        self.saldo_inicial = saldo
        ve = [prob_referencia[i] * self.cuotas[i] - 1.0 for i in range(self.k)]
        self.valor_esperado = ve
        self.eleccion = {
            "favorito": min(range(self.k), key=lambda i: self.cuotas[i]),
            "batacazo": max(range(self.k), key=lambda i: self.cuotas[i]),
            "azar": None,
            "valor": max(range(self.k), key=lambda i: ve[i]),
        }
        # saldos[estrategia][apostador] = lista con el saldo tras cada carrera
        self.saldos = {clave: [[saldo] for _ in range(apostadores)] for clave, _ in ESTRATEGIAS}
        self._apostador = 0
        self._carrera = 0

    @property
    def total(self) -> int:
        return self.apostadores * self.carreras

    @property
    def hechas(self) -> int:
        return self._apostador * self.carreras + self._carrera

    @property
    def terminado(self) -> bool:
        return self._apostador >= self.apostadores

    def avanzar(self, presupuesto: float = 0.012) -> None:
        limite = time.perf_counter() + presupuesto
        gauss = self.rng.gauss
        L = self.distancia
        while not self.terminado:
            ganador, t_mejor = 0, math.inf
            for i, (mu, sigma) in enumerate(self.params):
                t = tiempo_llegada(mu, sigma, L, gauss)
                if t < t_mejor:
                    ganador, t_mejor = i, t
            a = self._apostador
            for clave, _ in ESTRATEGIAS:
                elegido = self.eleccion[clave]
                if elegido is None:
                    elegido = self.rng.randrange(self.k)
                lista = self.saldos[clave][a]
                if lista[-1] < self.apuesta:
                    lista.append(lista[-1])        # arruinado: ya no puede apostar
                elif elegido == ganador:
                    lista.append(lista[-1] + self.apuesta * (self.cuotas[elegido] - 1.0))
                else:
                    lista.append(lista[-1] - self.apuesta)
            self._carrera += 1
            if self._carrera >= self.carreras:
                self._carrera = 0
                self._apostador += 1
            if time.perf_counter() >= limite:
                break

    def completos(self) -> int:
        """Cantidad de apostadores con todas sus carreras ya simuladas."""
        return self._apostador

    def promedio(self, clave: str) -> list:
        """Saldo promedio (entre apostadores completos) tras cada carrera."""
        listas = self.saldos[clave][:self.completos()]
        if not listas:
            return []
        return [sum(l[r] for l in listas) / len(listas) for r in range(self.carreras + 1)]

    def porcentaje_ganadores(self, clave: str) -> float:
        listas = self.saldos[clave][:self.completos()]
        if not listas:
            return 0.0
        return sum(1 for l in listas if l[-1] > self.saldo_inicial) / len(listas)

    def porcentaje_arruinados(self, clave: str) -> float:
        listas = self.saldos[clave][:self.completos()]
        if not listas:
            return 0.0
        return sum(1 for l in listas if l[-1] < self.apuesta) / len(listas)


# ---------------------------------------------------------------------------
# 8. USO DESDE LA TERMINAL
# ---------------------------------------------------------------------------

def _main() -> None:
    ap = argparse.ArgumentParser(description="Gran Premio Monte Carlo - simulación por consola")
    ap.add_argument("--carreras", type=int, default=10000, help="número de carreras a simular")
    ap.add_argument("--distancia", type=int, default=1000, help="metros de la carrera")
    ap.add_argument("--clima", choices=["seco", "lluvia"], default="seco")
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--csv", default="", help="archivo CSV donde guardar la tabla")
    args = ap.parse_args()

    exp = Experimento(CABALLOS, args.distancia, args.clima, args.semilla, args.carreras)
    exp.ejecutar_todo()
    cuotas = cuotas_casa(CABALLOS, args.distancia, args.clima)

    print(f"\nGRAN PREMIO MONTE CARLO  |  {args.distancia} m  |  clima: {args.clima}  |  "
          f"{exp.n} carreras  |  semilla {args.semilla}  |  {exp.segundos_cpu:.2f} s\n")
    print(f"{'#':>2} {'Caballo':<11}{'mu':>7}{'sigma':>7}{'P(ganar)':>10}{'IC 95 %':>18}"
          f"{'Teórica':>9}{'P(podio)':>10}{'T. medio':>10}{'Justa':>8}{'Casa':>8}{'VE':>8}")
    for i, c in enumerate(CABALLOS):
        p = exp.prob(i)
        lo, hi = exp.ic95(i)
        q = cuotas["ganador"][i]
        justa = f"{1 / p:8.2f}" if p > 0 else "     ---"
        print(f"{c.numero:>2} {c.nombre:<11}{exp.params[i][0]:7.2f}{exp.params[i][1]:7.2f}"
              f"{p * 100:9.2f}%   [{lo * 100:5.2f} - {hi * 100:5.2f}]%"
              f"{exp.teorica[i] * 100:8.2f}%{exp.prob_podio(i) * 100:9.2f}%"
              f"{exp.tiempo_medio(i):9.2f}s{justa}{q:8.2f}{(p * q - 1) * 100:+7.1f}%")
    print(f"\nFinales de fotografía (menos de 0.05 s): {exp.fotos / exp.n * 100:.1f} %"
          f"   |   margen medio: {exp.suma_margen / exp.n:.2f} s")
    print("VE = valor esperado por cada ficha apostada (positivo = la casa se equivocó).\n")
    if args.csv:
        exp.exportar_csv(args.csv, cuotas)
        print(f"Tabla guardada en {args.csv}\n")


if __name__ == "__main__":
    _main()
