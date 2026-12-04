<div align="center">

# 🏇 Gran Premio Monte Carlo

### Simulación estocástica de carreras de caballos con el método de Monte Carlo

**Probabilidades de victoria · validación teórica · decisiones bajo incertidumbre**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Pygame 2](https://img.shields.io/badge/Pygame-2.x-1E8449)](https://www.pygame.org/)
![Windows · macOS · Linux](https://img.shields.io/badge/Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-555555)
![Modelo: biblioteca estándar](https://img.shields.io/badge/modelo-solo%20biblioteca%20est%C3%A1ndar-0A7EA4)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-F2C230)](LICENSE)
[![Última versión](https://img.shields.io/github/v/release/JulianRodriguezLargo/gran-premio-montecarlo?label=versi%C3%B3n)](https://github.com/JulianRodriguezLargo/gran-premio-montecarlo/releases/latest)

**[⬇️ Descargar para Windows (.exe)](https://github.com/JulianRodriguezLargo/gran-premio-montecarlo/releases/latest)** · no se necesita instalar Python

Proyecto final de **Modelos y Simulación** · Ingeniería de Sistemas · Noveno semestre · 2026

</div>

<p align="center">
  <img src="docs/capturas/carrera.gif" alt="Carrera animada: Relámpago gana con un final de fotografía" width="760">
  <br>
  <sub>Una carrera del juego: el modelo decide al ganador y la animación lo reproduce. Aquí, un final apretado con cámara
  lenta y foto de llegada.</sub>
</p>

| Ficha del proyecto | |
|---|---|
| **Proyecto** | Gran Premio Monte Carlo |
| **Asignatura** | Modelos y Simulación |
| **Profesor** | Julián Ramiro Rodríguez Sánchez |
| **Programa** | Ingeniería de Sistemas · Noveno semestre |
| **Integrantes** | Samuel Serrano Riascos · Samantha Elena De Aguas Sabalza · Julián Andrés Rodríguez Largo |
| **Tipo de simulación** | Monte Carlo · modelo estocástico, dinámico y de tiempo discreto (paso de 1 segundo) |
| **Tecnología** | Python 3 · Pygame 2 · servidor web de la biblioteca estándar · HTML/CSS/JavaScript |
| **Documento de alcance** | [docs/documento_de_alcance.pdf](docs/documento_de_alcance.pdf) |

> [!TIP]
> **Inicio rápido (Windows):** descargar `GranPremioMonteCarlo.exe` desde [Releases](https://github.com/JulianRodriguezLargo/gran-premio-montecarlo/releases/latest) y abrirlo con doble
> clic; no necesita Python. Con Python 3.9 o superior, hacer doble clic en `ejecutar_windows.bat`.
> Todos los detalles están en [Instalación y ejecución](#12-instalación-y-ejecución).

---

## Contenido

1. [Resumen](#1-resumen)
2. [Problemática](#2-problemática)
3. [Objetivos](#3-objetivos)
4. [Enfoque del proyecto](#4-enfoque-del-proyecto)
5. [El método de Monte Carlo](#5-el-método-de-monte-carlo)
6. [El modelo de simulación](#6-el-modelo-de-simulación)
7. [Funcionalidades del programa](#7-funcionalidades-del-programa)
8. [Cómo leer las gráficas del laboratorio](#8-cómo-leer-las-gráficas-del-laboratorio)
9. [Informe automático y exportación de datos](#9-informe-automático-y-exportación-de-datos)
10. [Resultados principales](#10-resultados-principales)
11. [Desarrollo del proyecto](#11-desarrollo-del-proyecto) · [Cómo funciona el código](#113-cómo-funciona-el-código)
12. [Instalación y ejecución](#12-instalación-y-ejecución)
13. [Guía de uso](#13-guía-de-uso)
14. [Alcance y limitaciones](#14-alcance-y-limitaciones)
15. [Preguntas frecuentes](#15-preguntas-frecuentes)
16. [Glosario](#16-glosario)
17. [Equipo, licencia y créditos](#17-equipo-licencia-y-créditos)
18. [Referencias](#18-referencias)

> [!NOTE]
> **Lectura rápida:** el problema y el método están en las secciones [2](#2-problemática) a [5](#5-el-método-de-monte-carlo);
> lo que hace el programa, en la [7](#7-funcionalidades-del-programa); cómo leer cada gráfica, en la
> [8](#8-cómo-leer-las-gráficas-del-laboratorio), y cómo está hecho el código, en la [11.3](#113-cómo-funciona-el-código).

---

## 1. Resumen

**Gran Premio Monte Carlo** es un programa de escritorio en Python que simula carreras de caballos cuyo avance es
aleatorio. Una sola carrera no dice cuál caballo es mejor, porque el azar puede hacer ganar al más lento; por eso el
programa repite la carrera **miles de veces** y cuenta. Con ese conteo:

- **estima la probabilidad de victoria** de cada caballo, con su **margen de error** (intervalo de confianza del 95 %);
- la **compara con un cálculo teórico independiente**, para comprobar que la simulación es correcta;
- estudia cómo cambia el resultado con la **distancia** y el **clima**;
- y la usa para **tomar decisiones bajo incertidumbre**: cuotas justas, valor esperado de una apuesta y por qué, a la
  larga, la casa de apuestas gana.

Todo se presenta como un videojuego: una carrera animada con comentaristas, un **laboratorio** con cinco análisis
gráficos, un **modo salón** en el que todo el grupo apuesta desde el celular escaneando un código QR, y un **informe
automático** con las gráficas, las tablas y las conclusiones.

| En cifras | |
|---|---|
| Caballos | 6, cada uno con velocidad media (μ) e irregularidad (σ) propias |
| Carreras del juego | Sprint 300 m · Clásica 1.000 m · Maratón 3.000 m, con pista seca o lluvia |
| Carreras por experimento | 1.000, 10.000 o 50.000 (10.000 carreras se simulan en alrededor de 1 segundo) |
| Análisis del laboratorio | 5: probabilidades, convergencia, tiempos, distancias y estrategias de apuesta |
| Modo salón | hasta 80 personas apostando desde el celular, sin instalar nada |
| Código | unas 7.300 líneas propias (6.900 de Python y 400 de HTML/JavaScript) |
| Recursos externos | ninguno: gráficos, sonidos y música se generan por código |

---

## 2. Problemática

Muchos fenómenos reales dependen del azar: el tiempo de atención en una fila, la demanda de un producto, la falla de
un equipo o el resultado de una competencia. En ellos **un resultado observado no basta para sacar conclusiones**: lo
que importa es la distribución de todos los resultados posibles y su probabilidad.

Una carrera de caballos lo muestra con claridad. Cada caballo tiene una velocidad media y una irregularidad: unos son
constantes y otros a veces vuelan y a veces se frenan. La pregunta parece sencilla, **¿qué probabilidad tiene cada uno
de ganar?**, pero responderla con lápiz y papel es difícil:

- la posición de cada caballo es una **suma de avances aleatorios** que, además, no pueden ser negativos (un caballo no
  retrocede), así que no es exactamente una normal;
- el ganador es el **mínimo de seis tiempos de llegada aleatorios**, cada uno con una distribución distinta;
- y la respuesta **cambia con la distancia y con el clima**.

No existe una fórmula cerrada y sencilla para ese problema. Además, la intuición engaña:

| Lo que parece obvio | Lo que muestra la simulación |
|---|---|
| “El caballo con mejor promedio es el favorito.” | En la Clásica, Metrónomo tiene el mejor tiempo medio, pero Relámpago gana más carreras (28,5 % frente a 22,5 %). |
| “Si ganó la última carrera, es el mejor.” | Con pocas carreras la estimación puede equivocarse en más de 8 puntos porcentuales. |
| “Apostar siempre al favorito es lo seguro.” | El favorito de la casa pierde, en promedio, un 25 % de lo apostado. |
| “La casa conoce las probabilidades.” | La casa estimó sus cuotas con solo 300 carreras y se equivocó hasta en 6 puntos. |

**Pregunta que guía el proyecto:** ¿cómo estimar, con una precisión conocida y verificable, la probabilidad de
victoria de cada caballo en un sistema aleatorio sin solución analítica sencilla, y cómo usar esas probabilidades para
tomar mejores decisiones bajo incertidumbre?

**Justificación.** El proyecto aplica los temas centrales de la asignatura (variables aleatorias, simulación de
Monte Carlo, intervalos de confianza, convergencia y validación de un modelo) en un caso fácil de entender. El
resultado se puede comprobar con un cálculo teórico, y presentarlo como juego permite que el grupo entienda los
conceptos viéndolos y participando.

---

## 3. Objetivos

### Objetivo general

Desarrollar en Python una simulación de Monte Carlo de carreras de caballos que estime la probabilidad de victoria de
cada caballo según la distancia y el clima, la valide con un cálculo teórico y la presente de forma interactiva en un
videojuego.

### Objetivos específicos y dónde se cumplen

Son los objetivos del [documento de alcance](docs/documento_de_alcance.pdf); la última columna indica qué parte del
programa cumple cada uno.

| | Objetivo específico | Dónde se cumple en el programa |
|---|---|---|
| **OE1** | Modelar el avance de cada caballo como una variable aleatoria normal, con velocidad media (μ) y variabilidad (σ) propias, e incluir el efecto de la lluvia. | `simulacion.py`: clase `Caballo`, funciones `parametros()` y `tiempo_llegada()` ([sección 6](#6-el-modelo-de-simulación)) |
| **OE2** | Estimar la probabilidad de ganar de cada caballo con su margen de error (intervalo de confianza del 95 %) y compararla con el valor teórico. | `simulacion.py`: clase `Experimento`, `intervalo_confianza()` y `probabilidad_teorica()`; pestaña **Probabilidades** del laboratorio |
| **OE3** | Mostrar los resultados en un laboratorio con gráficas: convergencia de la estimación, efecto de la distancia y estrategias de apuesta. | `laboratorio.py`: cinco pestañas con explicación y conclusión calculada ([sección 8](#8-cómo-leer-las-gráficas-del-laboratorio)) |
| **OE4** | Presentar la simulación como un juego de apuestas con fichas ficticias, con un modo en el que el grupo apuesta desde el celular mediante un código QR. | Modo juego (`escenas.py`, `carrera.py`) y modo salón (`salon.py`, `salon.html`, `escena_salon.py`) |

**Finalidad.** El programa es una herramienta didáctica: convierte conceptos abstractos de la asignatura en algo que
se ve, se prueba y se discute en clase. Quien lo usa puede comprobar por sí mismo que una sola carrera no prueba nada,
que miles de carreras sí, cuánto se equivoca una estimación con pocos datos y por qué apostar contra una casa con
margen a favor pierde a la larga.

---

## 4. Enfoque del proyecto

El foco del proyecto es **el método de Monte Carlo aplicado con rigor** a un sistema estocástico: no basta con
simular, también hay que **medir el error** de lo simulado y **validarlo** con un método independiente. El juego es el
medio para mostrarlo, no el fin.

| Aspecto | Enfoque |
|---|---|
| Tipo de modelo | Estocástico (variables aleatorias), dinámico (evoluciona en el tiempo) y de tiempo discreto (pasos de 1 s), con variables continuas. |
| Técnica | Simulación de Monte Carlo: réplicas independientes de la misma carrera con números pseudoaleatorios. |
| Preguntas | 1) ¿Quién gana y con qué probabilidad? 2) ¿Qué tan confiable es la estimación y cuántas réplicas hacen falta? 3) ¿Qué decisión conviene tomar con esa información? |
| Rigor | Intervalos de confianza, validación contra una aproximación teórica y resultados reproducibles con una semilla fija. |
| Transparencia | Cada gráfica trae su explicación y una conclusión calculada con los resultados del momento, no un texto escrito de antemano. |
| Participación | El modo salón convierte la clase en el experimento: cada persona apuesta y ve, carrera tras carrera, que la casa gana. |
| Público | Estudiantes y docente de la asignatura; está pensado para demostrarse en clase y proyectarse. |

---

## 5. El método de Monte Carlo

### La idea en una frase

> Cuando un resultado depende del azar y no hay una fórmula sencilla para calcular su probabilidad, se imita el
> experimento en el computador muchas veces, con números aleatorios, y se cuenta cuántas veces ocurre.

La probabilidad se aproxima con la **frecuencia relativa**. En este proyecto:

```math
\hat{p}_i = \frac{\text{carreras ganadas por el caballo } i}{N}
```

### De dónde viene el nombre

El método se formalizó en 1946–1949 en el Laboratorio de Los Álamos. El matemático **Stanisław Ulam**, mientras se
recuperaba de una enfermedad, se preguntó cuál era la probabilidad de ganar un solitario; en lugar de calcularla con
combinatoria, pensó que era más práctico jugar muchas partidas y contar. Con **John von Neumann** llevó la idea a
problemas de física (la difusión de neutrones) y la ejecutaron en la ENIAC, uno de los primeros computadores.
**Nicholas Metropolis** propuso el nombre *Monte Carlo* por el casino de Mónaco, porque el método, como la ruleta, se
basa en el azar. El primer artículo que lo presenta es *The Monte Carlo Method* (Metropolis y Ulam, 1949).

El nombre de este proyecto juega con las dos ideas: un *Gran Premio* (una carrera) que se analiza con el método que
lleva el nombre de un casino.

### Un ejemplo clásico: estimar π

Si se lanzan puntos al azar sobre un cuadrado de lado 1, la fracción que cae dentro del cuarto de círculo de radio 1
se acerca a su área, π/4. Multiplicando por 4 se obtiene π:

```python
import random

N = 1_000_000
dentro = 0
for _ in range(N):
    x, y = random.random(), random.random()
    if x * x + y * y <= 1:        # el punto cayó dentro del cuarto de círculo
        dentro += 1
print(4 * dentro / N)             # se acerca a 3,1416 a medida que N crece
```

Con 100 puntos el resultado puede equivocarse en más de 0,3; con un millón, el error típico baja a unas milésimas. Es
exactamente lo que hace el proyecto, cambiando “punto dentro del círculo” por “carrera ganada por el caballo *i*”.

### Los pasos del método, aplicados al proyecto

| Paso | En general | En este proyecto |
|---|---|---|
| 1. Modelar | Definir las variables aleatorias y las reglas del sistema. | El avance de cada caballo en cada segundo es aleatorio; gana el primero que cruza la meta. |
| 2. Generar azar | Usar un generador de números pseudoaleatorios con una semilla. | `random.Random(semilla)` de Python (algoritmo Mersenne Twister); semilla por defecto 2026. |
| 3. Simular una réplica | Ejecutar el modelo una vez. | Una carrera completa: seis tiempos de llegada. |
| 4. Repetir | Hacer N réplicas independientes. | 1.000, 10.000 o 50.000 carreras. |
| 5. Resumir | Calcular frecuencias, medias y desviaciones. | Probabilidad de ganar y de llegar al podio, tiempos medios, distribución de tiempos. |
| 6. Medir el error | Calcular un intervalo de confianza. | Intervalo de confianza del 95 % para cada probabilidad. |
| 7. Validar y decidir | Comparar con teoría o datos y usar el resultado. | Comparación con una fórmula teórica; cuotas justas y valor esperado de las apuestas. |

```mermaid
flowchart LR
    A["Modelo de una carrera<br/>avance = máx(0, Normal(μ, σ))"] --> B["Simular una carrera<br/>con números aleatorios"]
    B --> C{"¿Ya se hicieron<br/>N carreras?"}
    C -- No --> B
    C -- Sí --> D["Estimar p̂ = victorias ÷ N<br/>y su margen de error (IC 95 %)"]
    D --> E["Validar con la<br/>fórmula teórica"]
    E --> F["Decidir: cuotas<br/>y valor esperado"]
```

### Por qué funciona: la ley de los grandes números

Cada carrera es un experimento independiente en el que el caballo *i* gana con una probabilidad fija *pᵢ*. La **ley de
los grandes números** garantiza que la frecuencia observada se acerca a esa probabilidad a medida que se repite el
experimento:

```math
\lim_{N \to \infty} \hat{p}_N = p
```

Así se ve en el laboratorio del programa: al principio las estimaciones saltan mucho y, a medida que se simulan más
carreras, se estabilizan cerca del valor teórico (los triángulos de la derecha).

<p align="center">
  <img src="docs/capturas/convergencia.gif" alt="La estimación de cada caballo converge a medida que se simulan 10.000 carreras" width="760">
  <br>
  <sub>Animación ralentizada para que se aprecie: en el programa, estas 10.000 carreras se simulan en uno o dos
  segundos. Clásica 1.000 m, pista seca, semilla 2026.</sub>
</p>

### Qué tan exacta es la estimación: intervalo de confianza y error 1/√N

El número de victorias en *N* carreras sigue una distribución binomial. Para *N* grande, por el Teorema Central del
Límite, la estimación es aproximadamente normal y su **intervalo de confianza del 95 %** es:

```math
\hat{p} \;\pm\; 1{,}96\,\sqrt{\frac{\hat{p}\,(1-\hat{p})}{N}}
```

La consecuencia más importante es que **el error baja como 1/√N**: para reducirlo a la mitad hay que simular cuatro
veces más carreras, y para reducirlo diez veces, cien veces más. Para el favorito de la Clásica (p ≈ 28,5 %):

| Carreras simuladas (N) | Error máximo esperado (IC 95 %) |
|---:|---:|
| 100 | ± 8,84 puntos porcentuales |
| 1.000 | ± 2,80 puntos |
| 10.000 | ± 0,88 puntos |
| 50.000 | ± 0,40 puntos |
| 100.000 | ± 0,28 puntos |

Despejando *N* se obtiene cuántas carreras hacen falta para un error *E* deseado:

```math
N = \frac{1{,}96^2\; p\,(1-p)}{E^2}
```

Para un error de ± 1 punto se necesitan unas **7.824** carreras, y para ± 0,5 puntos, unas **31.294**. El programa
hace este cálculo y lo muestra en la pestaña de convergencia y en el informe.

### Números pseudoaleatorios y la semilla

Un computador no produce azar verdadero: usa un algoritmo que genera una secuencia de números que **se comportan como
aleatorios** (Python usa el Mersenne Twister, con un período de 2¹⁹⁹³⁷ − 1). Esa secuencia depende de un número
inicial, la **semilla**:

- con la **misma semilla** se obtienen exactamente los mismos resultados, lo que permite que cualquiera repita y
  verifique un experimento;
- con **otra semilla** salen otros números aleatorios y los resultados cambian un poco, dentro del margen de error.

**Una forma sencilla de verlo:** la semilla es como la forma de barajar un mazo de cartas. Si dos personas barajan
exactamente de la misma forma, les salen las mismas cartas en el mismo orden; si barajan de otra forma, el orden cambia,
pero las cartas siguen siendo las mismas y las probabilidades no cambian. La semilla **no elige al ganador ni
"arregla" el resultado**: solo fija la secuencia de números al azar para que el experimento se pueda repetir.

```python
import random

random.Random(2026).random(), random.Random(2026).random()   # (0.1191..., 0.1191...): misma semilla, mismo número
random.Random(7).random()                                    # 0.3238...: otra semilla, otro número
```

| Situación | Qué pasa |
|---|---|
| Se usa la **semilla 2026** en dos computadores distintos | Salen exactamente los mismos resultados: cualquiera puede verificar los números de este documento. |
| Se pulsa **Nueva semilla** | Salen otras carreras y los porcentajes cambian un poco, siempre dentro del margen de error; las conclusiones se mantienen. |
| Se juega una carrera en el **modo juego** o en el **modo salón** | No se usa semilla fija: cada carrera es distinta, como en la vida real. |

El laboratorio usa por defecto la **semilla 2026** (el año del proyecto, sin ningún significado especial), y con ella se
obtuvieron todos los números de este documento. El botón **Nueva semilla** permite comprobar que las conclusiones se
mantienen con otros números aleatorios. Las cuotas de la casa usan una semilla fija propia, para que sean iguales en
cada ejecución.

### Dónde se usa el método

Finanzas (valoración de opciones y riesgo de portafolios), ingeniería (confiabilidad de sistemas y tolerancias),
física (transporte de partículas, su origen), logística y colas, gestión de proyectos (riesgo de cronogramas),
meteorología, gráficos por computador (iluminación realista) e inteligencia artificial (búsqueda de árbol de Monte Carlo
en juegos como el Go).

---

## 6. El modelo de simulación

### 6.1 Los caballos: parámetros de entrada

Cada caballo tiene tres parámetros: **μ**, su velocidad media en metros por segundo; **σ**, la desviación estándar de su
avance en cada segundo (su irregularidad), y **b**, la fracción de velocidad que pierde con lluvia (su sensibilidad al
barro). Los caballos son ficticios: sus parámetros se eligieron para que cada uno tenga un carácter distinto y los
resultados sean interesantes de analizar.

| N.º | Caballo | Carácter | μ (m/s) | σ (m/s) | Barro *b* | μ con lluvia | σ con lluvia |
|:---:|---|---|---:|---:|---:|---:|---:|
| 1 | Relámpago | El velocista: rápido y explosivo | 16,40 | 3,50 | 4,5 % | 15,66 | 4,55 |
| 2 | Metrónomo | El reloj suizo: el mejor promedio y casi sin variación | 16,50 | 0,80 | 3,0 % | 16,00 | 1,04 |
| 3 | Canela | La equilibrada: le encanta el barro | 16,35 | 2,20 | 1,2 % | 16,15 | 2,86 |
| 4 | Huracán | El impredecible: a veces vuela y a veces se frena | 16,05 | 6,60 | 3,5 % | 15,49 | 8,58 |
| 5 | Trueno | El guerrero: la lluvia casi no lo afecta | 16,15 | 3,00 | 0,4 % | 16,09 | 3,90 |
| 6 | Tortuga | La sorpresa: la más lenta | 15,95 | 2,60 | 2,0 % | 15,63 | 3,38 |

### 6.2 Reglas de la carrera

La carrera avanza en **pasos de 1 segundo**. En cada paso *k*, el caballo *i* avanza una distancia aleatoria con
distribución normal; si el valor sale negativo se toma 0, porque un caballo no retrocede:

```math
d_{i,k} = \max\bigl(0,\; Z_{i,k}\bigr), \qquad Z_{i,k} \sim \mathcal{N}(\mu_i,\, \sigma_i)
```

La posición es la suma de los avances, y el instante exacto en que cruza la meta (a *L* metros) se **interpola** dentro
del último segundo:

```math
X_i(k) = \sum_{j=1}^{k} d_{i,j}, \qquad
T_i = k + \frac{L - X_i(k)}{d_{i,\,k+1}} \quad \text{donde } k+1 \text{ es el primer segundo con } X_i(k+1) \ge L
```

Gana el caballo con menor tiempo de llegada, y el podio son los tres menores. Este es el código real del modelo:

```python
def tiempo_llegada(mu, sigma, distancia, gauss):
    x = 0.0   # posición actual (metros)
    t = 0     # segundos completos transcurridos
    while True:
        d = gauss(mu, sigma)          # avance aleatorio de este segundo
        if d < 0.0:
            d = 0.0                   # un caballo no retrocede
        nx = x + d
        if nx >= distancia:
            return t + (distancia - x) / d   # cruzó la meta: se interpola el instante
        x = nx
        t += 1
```

### 6.3 El clima

Con lluvia, cada caballo pierde la fracción *b* de su velocidad media y todos se vuelven un 30 % más irregulares:

```math
\mu_i^{\text{lluvia}} = \mu_i\,(1 - b_i), \qquad \sigma_i^{\text{lluvia}} = 1{,}30\;\sigma_i
```

### 6.4 Variables de salida

| Variable | Cómo se calcula |
|---|---|
| Probabilidad de ganar | victorias ÷ carreras, con su intervalo de confianza del 95 % |
| Probabilidad de podio | veces entre los tres primeros ÷ carreras |
| Tiempo de llegada | media, desviación estándar e histograma (56 intervalos) |
| Finales de fotografía | porcentaje de carreras en que el primero le ganó al segundo por menos de 0,05 s |
| Ventaja media del ganador | diferencia promedio de tiempo entre el primero y el segundo |
| Cuota justa y valor esperado | a partir de la probabilidad estimada (sección 6.7) |

### 6.5 Supuestos y simplificaciones

- Los caballos son **independientes**: no se bloquean ni se ayudan entre sí.
- Los avances de cada segundo son **independientes y con la misma distribución**: no hay cansancio ni estrategia, y
  μ y σ no cambian durante la carrera.
- El avance se **trunca en 0** (un caballo no retrocede).
- El tiempo es **discreto** (pasos de 1 s), con interpolación lineal en el último segundo para el instante de llegada.
- El clima afecta a todos los caballos durante toda la carrera, según sus parámetros fijos.
- Los parámetros **no se calibraron con datos reales**; el objetivo es estudiar el método, no predecir carreras reales.

### 6.6 Validación con un modelo teórico independiente

Para comprobar que la simulación está bien programada, sus resultados se comparan con una **aproximación teórica**
calculada de otra forma.

Como un caballo no retrocede, su avance real por segundo, máx(0, Normal(μ, σ)), tiene una media *m* y una desviación
*s* un poco distintas de μ y σ (normal truncada):

```math
a = \frac{\mu}{\sigma}, \qquad
m = \mu\,\Phi(a) + \sigma\,\varphi(a), \qquad
E[d^2] = (\mu^2 + \sigma^2)\,\Phi(a) + \mu\,\sigma\,\varphi(a), \qquad
s = \sqrt{E[d^2] - m^2}
```

Por el **Teorema Central del Límite**, la posición tras *t* segundos (una suma de muchos avances independientes) es
aproximadamente normal, y de ahí sale la probabilidad de que el caballo ya haya llegado en el instante *t*:

```math
X_i(t) \approx \mathcal{N}\!\left(m_i\,t,\; s_i\sqrt{t}\right)
\quad\Longrightarrow\quad
F_i(t) = P(T_i \le t) \approx \Phi\!\left(\frac{m_i\,t - L}{s_i\sqrt{t}}\right)
```

El caballo *i* gana si llega en el instante *t* y los demás todavía no han llegado. Sumando sobre todos los instantes:

```math
P(i \text{ gana}) = \int_0^{\infty} f_i(t) \prod_{j \neq i} \bigl(1 - F_j(t)\bigr)\, dt
```

La integral se resuelve numéricamente con 900 puntos (`probabilidad_teorica()` en `simulacion.py`). La misma idea da
la media y la desviación del tiempo de llegada:

```math
E[T_i] \approx \frac{L}{m_i}, \qquad \mathrm{Desv}(T_i) \approx \frac{s_i}{m_i}\sqrt{\frac{L}{m_i}}
```

**Resultado de la validación** (50.000 carreras por escenario, semilla 2026):

| Escenario | Favorito simulado | Mayor diferencia con la teoría | Error máximo (IC 95 %) | Teoría dentro del IC |
|---|---|---:|---:|:---:|
| Sprint 300 m · seco | Huracán 28,5 % | 0,21 pts | ± 0,40 | 6 de 6 |
| Sprint 300 m · lluvia | Huracán 27,7 % | 0,38 pts | ± 0,39 | 6 de 6 |
| Clásica 1.000 m · seco | Relámpago 27,8 % | 0,40 pts | ± 0,39 | 5 de 6 |
| Clásica 1.000 m · lluvia | Canela 28,3 % | 0,26 pts | ± 0,39 | 5 de 6 |
| Maratón 3.000 m · seco | Metrónomo 40,9 % | 0,21 pts | ± 0,43 | 5 de 6 |
| Maratón 3.000 m · lluvia | Canela 41,3 % | 0,43 pts | ± 0,43 | 5 de 6 |

En los seis escenarios la diferencia máxima es de **0,43 puntos porcentuales**, y en 32 de las 36 comparaciones el
valor teórico cae dentro del intervalo de confianza. Las pocas que quedan fuera lo hacen por menos de medio punto: en
parte por azar (un intervalo del 95 % falla, en promedio, 1 de cada 20 veces) y en parte porque la fórmula teórica es
una aproximación, no un valor exacto. Los tiempos también coinciden: por ejemplo, la desviación del tiempo de
Metrónomo es 0,38 s tanto en la simulación como en la fórmula.

### 6.7 La casa de apuestas: cuotas y valor esperado

Una **cuota** es lo que se recibe por cada ficha apostada si se acierta (la ganancia neta es fichas × (cuota − 1); si
no se acierta, se pierden las fichas). La **cuota justa** es la que no deja ganancia a nadie: 1 ÷ probabilidad.

La casa no conoce las probabilidades reales: **las estimó con solo 300 carreras simuladas**, suavizó la estimación
para que ningún caballo tenga probabilidad cero (suavizado de Laplace) y descontó un margen del 8 %:

```math
\text{cuota justa}_i = \frac{1}{p_i}, \qquad
\text{cuota de la casa}_i = \frac{1 - 0{,}08}{\tilde{p}_i}, \qquad
\tilde{p}_i = \frac{\text{victorias en 300 carreras} + 1}{300 + 6}
```

Las cuotas se limitan entre 1,05 y 40 (para el podio, entre 1,02 y 40). El **valor esperado** (VE) de apostar una
ficha es:

```math
\mathrm{VE}_i = p_i \cdot \text{cuota}_i - 1
```

Si el VE es negativo, a la larga se pierde; si es positivo, la casa se equivocó a favor del apostador. Con 300 carreras
el error de la casa ronda ± 5 puntos, y eso se nota: en la Clásica con pista seca la casa cree que Huracán gana el
27,8 % de las veces (en realidad, 22,6 %) y que Relámpago gana el 22,2 % (en realidad, 28,5 %). Por eso paga por
Relámpago 4,14 cuando lo justo es 3,51:

```math
\mathrm{VE}_{\text{Relámpago}} = 0{,}285 \times 4{,}14 - 1 \approx +0{,}18 \qquad
\mathrm{VE}_{\text{Huracán}} = 0{,}226 \times 3{,}31 - 1 \approx -0{,}25
```

---

## 7. Funcionalidades del programa

El programa está organizado en cuatro partes, accesibles desde el menú principal:

![Menú principal del juego](docs/capturas/menu.png)

```mermaid
flowchart TB
    MENU(["Menú principal"]) --> J["Jugar: apostar y correr"]
    MENU --> S["Modo salón: todos apuestan (QR)"]
    MENU --> L["Laboratorio Monte Carlo"]
    MENU --> C["Cómo funciona"]
    J --> T["Taquilla de apuestas"] --> CA["Carrera animada"] --> R["Resultado y podio"]
    R -- "otra carrera" --> T
    S --> Q["Sala con código QR<br/>y apuestas de los celulares"] --> CA2["Carrera animada<br/>(los celulares la siguen en vivo)"] --> RS["Resultado del salón"]
    RS -- "otra carrera" --> Q
    L --> G["5 análisis con gráficas"] --> I["Informe automático"]
```

### 7.1 Modo juego: apostar y correr

El jugador empieza con **1.000 fichas ficticias**. En la **taquilla** elige la carrera (Sprint 300 m, Clásica 1.000 m
o Maratón 3.000 m), el clima, el tipo de apuesta (**Ganador**: tiene que llegar primero; **Podio**: tiene que llegar
entre los tres primeros), el caballo y las fichas. Cada tarjeta muestra el carácter del caballo, su μ, su σ y la cuota
de la casa, y la taquilla calcula cuánto recibiría si acierta.

Luego viene la carrera, que **sale del mismo modelo de simulación** (no es una animación preparada):

- **presentación tipo transmisión de TV** de cada caballo con su probabilidad teórica de ganar, su cuota, μ y σ;
- cuenta regresiva y salida; la cámara sigue a los caballos y se ve la **tabla de posiciones en vivo** y los metros
  que faltan;
- **dos comentaristas con voz**: Paco Galope narra lo que pasa en la pista y la Dra. Azar lo explica con probabilidad
  y estadística;
- la apuesta del jugador en vivo (*“Va 2.º. Si termina así: −200”*); velocidad x1, x2 o x4;
- **cámara lenta automática** cuando el final es cerrado, **foto de llegada** y **repetición** de los últimos metros;
- **podio con fuegos artificiales**, orden de llegada con tiempos y diferencias, resultado de la apuesta y un
  comentario que compara lo ocurrido con la probabilidad (*“Relámpago tenía 28 % de probabilidad de ganar…”*).

Si al terminar una carrera el jugador queda con menos de 10 fichas, el banco le **presta 500** para que siga jugando
(es la *ruina del jugador*). La pantalla **Cómo funciona** resume el modelo, el método, las apuestas y lo que se puede
descubrir en el laboratorio.

| | |
|:---:|:---:|
| ![Taquilla de apuestas](docs/capturas/taquilla.png) | ![Presentación de los caballos](docs/capturas/presentacion.png) |
| **Taquilla:** carrera, clima, tipo de apuesta, caballo y fichas | **Presentación** de cada caballo antes de la salida |
| ![Carrera en vivo](docs/capturas/carrera.png) | ![Repetición del final](docs/capturas/repeticion.png) |
| **Carrera** con la apuesta del jugador en vivo | **Repetición** del final en cámara lenta |
| ![Resultado y podio](docs/capturas/resultado.png) | ![Laboratorio](docs/capturas/lab_1_probabilidades.png) |
| **Resultado:** podio, tiempos y ganancia | **Laboratorio** Monte Carlo ([sección 8](#8-cómo-leer-las-gráficas-del-laboratorio)) |

<sub>La presentación y la repetición se capturaron en una carrera del modo salón: por eso a la izquierda se ven las
apuestas del salón.</sub>

### 7.2 Laboratorio Monte Carlo

Es el corazón académico del proyecto. En el panel izquierdo se configura el experimento y en el derecho se ven los
resultados **mientras se simula**: las gráficas crecen carrera a carrera.

| Control | Función |
|---|---|
| Distancia | 300, 1.000 o 3.000 m |
| Clima | Soleado o lluvia |
| Carreras a simular | 1.000, 10.000 o 50.000 |
| Semilla del azar | **Nueva semilla** (una al azar) o **Semilla 2026** (la de referencia) |
| SIMULAR / PAUSAR / CONTINUAR / REPETIR | Controla la simulación (también con la barra espaciadora) |
| Reiniciar | Borra los resultados para empezar otro experimento |
| Exportar | Guarda la tabla de resultados (CSV para Excel) y una imagen de la pantalla |
| DESCARGAR INFORME | Completa los cinco análisis y genera el informe ([sección 9](#9-informe-automático-y-exportación-de-datos)) |
| Barra de progreso y error máximo | Carreras hechas y margen de error (IC 95 %) en tiempo real |

Las cinco pestañas (teclas 1 a 5) son **Probabilidades**, **Convergencia**, **Tiempos**, **Distancias** y
**Apostador**. Cada una tiene abajo una **conclusión calculada con los resultados** y el botón *Ver explicación*, que
dice qué muestra la gráfica.

### 7.3 Modo salón: todos apuestan desde el celular

Convierte la clase en el experimento. El computador proyecta un **código QR**; cada persona lo escanea con la cámara
del celular, escribe su nombre y apuesta desde el navegador, **sin instalar nada**. Todos juegan la misma carrera.

![Modo salón: código QR, jugadores y apuestas del salón](docs/capturas/modo_salon.png)

1. En el menú, elegir **MODO SALÓN**. Aparece el QR con la dirección y el código de la sala.
2. Cada persona lo escanea, escribe su nombre y apuesta (empieza con 1.000 fichas). En la pantalla se ve quién entró,
   qué apostó y **cuánto apostó el salón a cada caballo**.
3. **¡CERRAR APUESTAS Y CORRER!** Cada celular sigue la carrera en vivo: en qué puesto va su caballo, cuánto ganaría si
   termina así y los comentarios.
4. Al final: podio, **tabla del salón** y cuánto ganó o perdió la casa. **OTRA CARRERA** abre una nueva ronda.

![Pantallas del celular: apuesta, carrera en vivo y resultado](docs/capturas/celular.png)

| | |
|:---:|:---:|
| ![Carrera del salón](docs/capturas/carrera_salon.png) | ![Resultado del salón](docs/capturas/resultado_salon.png) |
| **Carrera:** a la izquierda, cómo le va a cada persona | **Resultado del salón:** tabla, aciertos y balance de la casa |

**Funciones de la sala:**

| Función | Qué hace |
|---|---|
| Fichas acumuladas | Las fichas pasan de una carrera a otra, así se ve, carrera tras carrera, que la casa gana. |
| Préstamo | Quien queda con menos de 10 fichas recibe 500 del banco; en la tabla sus fichas se ven en dorado y su celular le avisa. |
| Tabla justa | Se ordena por lo ganado en total (fichas menos lo que se debe al banco): quien se arruinó y recibió un préstamo no queda por encima de quien nunca se arruinó. |
| Nueva partida | Todos vuelven a 1.000 fichas, sin deudas ni estadísticas, sin salir de la sala (pide confirmación). |
| Vaciar sala | Saca a todos y crea un **código de sala** nuevo: los enlaces anteriores dejan de funcionar y hay que escanear otra vez. |
| Cambio de red | Si el computador cambia de red, el QR se actualiza solo. **Otra dirección** alterna entre las direcciones del equipo. |
| Nombres únicos | No puede haber dos jugadores con el mismo nombre: “Julián”, “julian” y “JULIAN” cuentan como el mismo. Si alguien escribe un nombre que ya está en la sala, el celular (o la apuesta manual) le pide escribir otro, así nadie ocupa el lugar de otra persona. |
| Recarga segura | Si alguien recarga la página del celular, sigue siendo el mismo jugador. |
| Capacidad | Hasta **80 personas** por sala (el límite práctico suele ser la red Wi-Fi). |
| Plan B sin red | **+ APUESTA MANUAL** registra desde el computador la apuesta de quien no tenga celular o no logre conectarse. Entra a la misma carrera y a la misma tabla; si a alguien se le cae el celular, se hace clic en su nombre y se apuesta por esa persona conservando sus fichas. |
| Guardar para Excel | En el resultado del salón guarda la tabla (quién apostó, a qué caballo, cuánto ganó o perdió, su deuda y sus fichas). |

<p align="center"><img src="docs/capturas/apuesta_manual.png" alt="Formulario de apuesta manual" width="760"></p>

> [!IMPORTANT]
> El computador y los celulares deben estar en la **misma red Wi-Fi**. Si la red de la universidad no deja que los
> equipos se vean entre sí, se puede crear una red propia con la *Zona con cobertura inalámbrica móvil* de Windows o con
> el punto de acceso de un celular. Ver [Solución de problemas](#solución-de-problemas). Si el computador tiene Internet,
> también existe la opción experimental [Por Internet](#modo-salón-por-internet-opcional).

### 7.4 Otros detalles

- **Todo se genera por código:** los caballos, los jinetes, el hipódromo, las tribunas, los efectos, los sonidos y la
  música. No hay imágenes ni audios descargados, y por tanto tampoco problemas de licencias.
- **Voz de los comentaristas** con el sintetizador del sistema operativo (Windows, macOS o Linux). Si no hay voz, los
  comentarios se leen en pantalla.
- **Ventana adaptable:** se puede redimensionar y pasar a pantalla completa (F11) para proyectar.
- **Uso por consola:** el modelo se puede ejecutar sin gráficos desde la terminal ([sección 13](#13-guía-de-uso)).

---

## 8. Cómo leer las gráficas del laboratorio

Todas las gráficas de esta sección corresponden a la **Clásica (1.000 m), pista seca, 10.000 carreras y semilla
2026**, así que se pueden reproducir exactamente en el programa. Cada pestaña responde una pregunta distinta.

| Pestaña | Pregunta que responde | Concepto de la asignatura |
|---|---|---|
| 1. Probabilidades | ¿Qué probabilidad tiene cada caballo de ganar y con qué precisión la conocemos? | Estimación, intervalo de confianza, validación |
| 2. Convergencia | ¿Cuántas carreras hacen falta para confiar en el resultado? | Ley de los grandes números, error 1/√N |
| 3. Tiempos | ¿Cuánto tarda cada caballo y qué tan regular es? | Distribución de una variable aleatoria, media y desviación |
| 4. Distancias | ¿Cambia el favorito según el largo de la carrera? | Ley de los grandes números, Teorema Central del Límite |
| 5. Apostador | ¿Qué pasa con el dinero de un apostador a la larga? | Valor esperado, ruina del jugador |

### 8.1 Probabilidades

![Pestaña de probabilidades](docs/capturas/lab_1_probabilidades.png)

**Cómo se lee:**

| Elemento | Significado |
|---|---|
| Barra de color | Probabilidad estimada: fracción de las carreras simuladas que ganó el caballo. |
| Raya blanca ├─┤ | Intervalo de confianza del 95 %: con 95 % de confianza, la probabilidad real está dentro de la raya. |
| Rombo blanco ◆ | Probabilidad teórica, calculada con la fórmula independiente. |
| P(GANAR) | Probabilidad estimada de ganar. |
| ± IC 95 % | Margen de error (la mitad del intervalo). |
| PODIO | Probabilidad de llegar entre los tres primeros. |
| JUSTA | Cuota justa = 1 ÷ P(GANAR): lo que pagaría una casa sin ganancia. |
| CASA | Cuota que realmente paga la casa (en dorado). |
| VALOR ESP. | Valor esperado por ficha apostada: verde si favorece al apostador, rojo si lo perjudica. |
| Línea verde inferior | Indica dónde la casa paga de más (valor esperado positivo). |
| Pie de la gráfica | Porcentaje de finales de fotografía y ventaja media del ganador sobre el segundo. |

**Qué hay que mirar:** primero, si cada rombo cae dentro de su raya o muy cerca (la simulación coincide con la teoría);
segundo, comparar **CASA** con **JUSTA**: si la cuota de la casa es mayor que la justa, la apuesta tiene valor esperado
positivo.

**Qué muestra:**

- **Relámpago es el favorito:** 28,5 % (entre 27,6 % y 29,4 %), y la teoría da 27,7 %.
- **Huracán (22,6 %) y Metrónomo (22,5 %) están empatados:** sus intervalos se superponen, así que con 10.000 carreras no
  se puede decir cuál es mejor.
- **Metrónomo llega al podio el 88,6 % de las veces**, aunque gana solo el 22,5 %: la regularidad asegura el podio,
  pero no la victoria.
- **La casa paga de más solo en Relámpago:** cuota 4,14 contra una justa de 3,51, es decir, **+18 % por ficha**. Todas
  las demás apuestas pierden entre 9,6 % y 25,1 %.
- El 4,5 % de las carreras se definió por menos de 0,05 s (finales de fotografía) y el ganador sacó, en promedio,
  1,03 s de ventaja.

### 8.2 Convergencia

![Pestaña de convergencia](docs/capturas/lab_2_convergencia.png)

**Cómo se lee:**

| Elemento | Significado |
|---|---|
| Eje horizontal | Carreras simuladas hasta ese momento, en **escala logarítmica**: cada marca (10, 100, 1.000, 10.000) es diez veces la anterior. |
| Eje vertical | Probabilidad estimada de ganar con las carreras hechas hasta ese momento. |
| Línea de color | Cómo cambia la estimación de cada caballo a medida que avanza la simulación. |
| Embudo gris | Valor teórico del favorito (Relámpago) ± el error esperado, 1,96·√(p(1−p)/N). Se cierra como 1/√N. |
| Triángulos a la derecha | Valor teórico de cada caballo: hacia donde deberían llegar las líneas. |
| Leyenda | Estimación final de cada caballo. |

**Qué hay que mirar:** a la izquierda (pocas carreras) las líneas saltan mucho; a la derecha se aplanan y quedan junto
a sus triángulos. La línea de Relámpago debe mantenerse dentro del embudo.

**Qué muestra:**

- Con 10 carreras, Relámpago aparecía con **50 %** y Tortuga con **0 %**: con pocas carreras se llega a conclusiones
  falsas.
- Durante las primeras centenas de carreras el orden entre Metrónomo, Huracán y Canela cambia varias veces; desde unas
  1.000 carreras las líneas casi no se mueven.
- Con 10.000 carreras el error máximo es **± 0,88 puntos**. Para bajarlo a ± 0,5 harían falta unas 31.294 carreras: el
  error baja como 1/√N, así que reducirlo a la mitad cuesta cuatro veces más carreras.

### 8.3 Tiempos de llegada

![Pestaña de tiempos](docs/capturas/lab_3_tiempos.png)

**Cómo se lee:**

| Elemento | Significado |
|---|---|
| Eje horizontal | Tiempo de llegada en segundos. **Más a la izquierda = llega antes.** |
| Eje vertical | Porcentaje de las carreras en que el caballo llegó en ese intervalo de tiempo (el rango se divide en 56 intervalos). |
| Curva de color | Distribución (histograma) del tiempo de llegada de cada caballo. |
| Leyenda | Media ± desviación estándar del tiempo de cada caballo. |

**Qué hay que mirar:** la **posición** del pico es el tiempo típico del caballo y el **ancho** de la curva es su
irregularidad. Una curva angosta es alta porque concentra casi todas las carreras en pocos intervalos.

**Qué muestra:**

| Caballo | Tiempo medio (s) | Desviación (s) | Teoría: media ± desviación | P(ganar) |
|---|---:|---:|---:|---:|
| Relámpago | 60,98 | 1,66 | 60,98 ± 1,67 | 28,5 % |
| Metrónomo | **60,61** | **0,38** | 60,61 ± 0,38 | 22,5 % |
| Canela | 61,16 | 1,06 | 61,16 ± 1,05 | 15,0 % |
| Huracán | 62,34 | 3,19 | 62,24 ± 3,22 | 22,6 % |
| Trueno | 61,93 | 1,45 | 61,92 ± 1,46 | 9,4 % |
| Tortuga | 62,72 | 1,29 | 62,70 ± 1,29 | 1,9 % |

- **Metrónomo** es el más regular y el de **mejor tiempo medio**: su curva es un pico angosto y alto.
- **Huracán** es el más irregular: su curva es baja y ancha, desde unos 52 hasta unos 74 segundos.
- **La paradoja:** aunque Metrónomo tiene el mejor promedio, **Relámpago gana más**. Para ganar no basta con ser rápido
  en promedio: hay que ser el más rápido de los seis *en esa carrera*. Relámpago llega en menos de 59,5 s en el 18,8 %
  de las carreras; Metrónomo, casi nunca (0,2 %). La decisión depende de toda la distribución, no solo de la media.

### 8.4 Distancias: la ley de los grandes números

![Pestaña de distancias](docs/capturas/lab_4_distancias.png)

**Cómo se lee:**

| Elemento | Significado |
|---|---|
| Eje horizontal | Largo de la carrera en metros, en escala logarítmica de 100 a 5.000 m. Se simulan 10 distancias: 100, 200, 400, 700, 1.000, 1.500, 2.200, 3.000, 4.000 y 5.000 m. |
| Eje vertical | Probabilidad de ganar. |
| Puntos | Resultado de la simulación: 2.000 carreras por distancia (400 si se eligen 1.000 carreras y 6.000 si se eligen 50.000). |
| Líneas finas | Probabilidad teórica para cada distancia (la misma fórmula de validación). |
| Líneas punteadas | Las tres carreras del juego: Sprint (300 m), Clásica (1.000 m) y Maratón (3.000 m). |

**Qué hay que mirar:** seguir cada color de izquierda a derecha. Donde dos líneas se cruzan, cambia el favorito.

**Qué muestra:**

| Distancia | Relámpago | Metrónomo | Canela | Huracán | Trueno | Tortuga | Favorito |
|---|---:|---:|---:|---:|---:|---:|---|
| 100 m | 23,9 % | 8,8 % | 13,9 % | **28,3 %** | 16,1 % | 9,1 % | Huracán |
| 400 m | 26,2 % | 13,4 % | 15,0 % | **27,2 %** | 12,2 % | 5,9 % | Huracán |
| 1.000 m | **27,2 %** | 21,9 % | 15,4 % | 24,7 % | 8,6 % | 2,2 % | Relámpago |
| 2.200 m | 29,9 % | **35,8 %** | 13,0 % | 16,2 % | 5,1 % | 0,1 % | Metrónomo |
| 5.000 m | 27,4 % | **50,0 %** | 9,7 % | 11,7 % | 1,2 % | 0,0 % | Metrónomo |

En las carreras cortas gana seguido **Huracán**, el más irregular; en la distancia media, **Relámpago**; y desde unos
1.500 m domina **Metrónomo**, el más constante, que llega a ganar la mitad de las carreras de 5.000 m. Tortuga pasa de
9,1 % a 0 %.

**Por qué ocurre.** Tras *t* segundos, la ventaja que da la velocidad media crece proporcional a *t*, mientras que el
efecto del azar crece solo como √*t*:

```math
\frac{\text{ventaja por velocidad media}}{\text{efecto del azar}}
= \frac{(\mu_i - \mu_j)\,t}{\sqrt{(\sigma_i^2 + \sigma_j^2)\,t}}
= \frac{\mu_i - \mu_j}{\sqrt{\sigma_i^2 + \sigma_j^2}}\;\sqrt{t}
```

En una carrera corta la suerte (σ) pesa mucho y el irregular tiene buenas opciones; en una larga la suerte se compensa y
manda el promedio (μ). Es la **ley de los grandes números** vista en la pista.

### 8.5 Apostador: ¿qué estrategia sobrevive?

![Pestaña del apostador](docs/capturas/lab_5_apostador.png)

**El experimento:** 4 estrategias × 40 apostadores × 200 carreras. Cada apostador empieza con 1.000 fichas, apuesta
siempre 10 fichas al ganador y queda arruinado si le quedan menos de 10. Los cuatro grupos ven **las mismas carreras**,
así la comparación es justa (técnica de números aleatorios comunes).

| Estrategia | A quién apuesta |
|---|---|
| Siempre al favorito | Al caballo con la cuota más baja, es decir, el favorito *según la casa* (aquí, Huracán). |
| Siempre al menos probable | Al de la cuota más alta (aquí, Tortuga, que paga × 40). |
| Un caballo al azar | A uno distinto en cada carrera. |
| Mejor valor esperado | Al de mayor VE, calculado con las probabilidades de la simulación (si se simularon al menos 2.000 carreras; si no, con la fórmula teórica). |

**Cómo se lee:**

| Elemento | Significado |
|---|---|
| Eje horizontal | Carreras apostadas (0 a 200). |
| Eje vertical | Saldo en fichas. |
| Línea gruesa | Saldo promedio de los 40 apostadores de cada estrategia. |
| Líneas delgadas | Cinco apostadores individuales de cada estrategia, como muestra. Las que bajan en línea recta y de pronto saltan son de quien apuesta a Tortuga: pierde 10 fichas por carrera y, cuando acierta, gana 390. |
| Línea punteada | El saldo inicial (1.000): por encima se gana, por debajo se pierde. |
| Leyenda | Caballo elegido y su VE, saldo final promedio, porcentaje que termina con más de 1.000 y porcentaje que se arruina. |

**Qué muestra:**

| Estrategia | Apuesta a | Valor esperado | Saldo final promedio | Terminan ganando | Se arruinan |
|---|---|---:|---:|---:|---:|
| Siempre al favorito | Huracán | −25 % | 531 | 2 % | 2 % |
| Siempre al menos probable | Tortuga | −22 % | 615 | 18 % | 38 % |
| Un caballo al azar | uno al azar | — | 737 | 32 % | 2 % |
| **Mejor valor esperado** | **Relámpago** | **+18 %** | **1.285** | **88 %** | **0 %** |

- **Tres de las cuatro estrategias pierden**, porque apuestan con valor esperado negativo: el margen de la casa se
  cobra poco a poco, carrera tras carrera.
- **Apostar al favorito no es seguro:** la casa cree que el favorito es Huracán y le paga poco; es la peor estrategia.
- **Apostar al menos probable arruina** al 38 %: las rachas sin acertar son largas.
- **Solo sube la estrategia de mejor valor esperado**, porque aprovecha el error de la casa en Relámpago.
- El saldo final se puede **predecir con el VE**: 1.000 + 200 carreras × 10 fichas × VE. Para el favorito da unas 500
  fichas y para Relámpago unas 1.360; lo observado (531 y 1.285) se acerca, con la diferencia propia de una muestra de
  40 apostadores.

---

## 9. Informe automático y exportación de datos

El botón **DESCARGAR INFORME** del laboratorio completa lo que falte de los cinco análisis (con la distancia, el clima,
el número de carreras y la semilla elegidos), genera el informe y lo abre en el navegador. Desde ahí, el botón
**Guardar como PDF / imprimir** lo convierte en PDF.

![Informe automático](docs/capturas/informe.png)

**Contenido del informe:**

| Sección | Qué incluye |
|---|---|
| Portada | Carrera analizada, clima, carreras simuladas, semilla, error máximo e integrantes. |
| 1. Objetivo y modelo | Objetivo, reglas del modelo, validación y tabla de parámetros de los caballos. |
| 2. Probabilidad de ganar | Gráfica y tabla: victorias, probabilidad, IC 95 %, valor teórico, diferencia, podio, cuota justa, cuota de la casa y valor esperado. |
| 3. Convergencia | Gráfica y tabla del error esperado según el número de carreras. |
| 4. Tiempos de llegada | Gráfica y tabla de tiempo medio y desviación. |
| 5. Distancias | Gráfica y tabla de probabilidades en las 10 distancias. |
| 6. Estrategias de apuesta | Gráfica y tabla de las cuatro estrategias. |
| Carreras jugadas | Si se jugaron carreras en la sesión: ganador, probabilidad teórica del ganador y resultado de cada apuesta. |
| Modo salón | Si hubo sala: tabla final con apuestas, aciertos, ganancia neta y fichas de cada persona. |
| Conclusiones generales | Resumen de los hallazgos. |

Cada sección termina con **conclusiones calculadas con los resultados**: si se cambia la semilla, la distancia o el
clima, el texto cambia con los números. El informe es un solo archivo HTML con las gráficas incluidas, así que se puede
enviar por correo o abrir en cualquier navegador. Se guarda en la carpeta `resultados` con un nombre como
`informe_1000m_seco_20261201_103026.html`.

Hay un ejemplo completo en [`docs/informe_ejemplo.pdf`](docs/informe_ejemplo.pdf).

**Otras exportaciones** (también en la carpeta `resultados`, en formato CSV que Excel abre directamente: separador
punto y coma y coma decimal):

- **Exportar** (laboratorio): la tabla del experimento (parámetros, victorias, probabilidades, intervalos, valor
  teórico, podio, tiempos, cuotas y valor esperado) y una imagen PNG de la pantalla.
- **Guardar para Excel** (resultado del modo salón): la tabla del salón.
- **Consola:** `python simulacion.py ... --csv tabla.csv` ([sección 13](#13-guía-de-uso)).

---

## 10. Resultados principales

Con la semilla 2026:

1. **El método funciona y está validado.** En la Clásica con pista seca, Relámpago gana el 28,5 % ± 0,9 de las carreras
   (teoría: 27,7 %). En seis escenarios con 50.000 carreras, la diferencia máxima con la teoría es de 0,43 puntos.
2. **La precisión tiene un costo:** el error baja como 1/√N. Con 10.000 carreras es de ± 0,88 puntos; con 100, de más
   de 8 puntos.
3. **El mejor promedio no garantiza ganar:** Metrónomo tiene el mejor tiempo medio, pero Relámpago gana más porque
   tiene más carreras muy rápidas. La varianza importa tanto como la media.
4. **El favorito depende de la distancia** (ley de los grandes números): en carreras cortas manda el azar (Huracán), en
   las largas manda el promedio (Metrónomo, 50 % en 5.000 m).
5. **El clima cambia al favorito:** con lluvia, Canela, a la que el barro casi no afecta, pasa a ser la favorita en la
   Clásica y en el Maratón.
6. **La casa se equivoca cuando estima con pocos datos:** con 300 carreras sobrestimó a Huracán y subestimó a Relámpago.
   Es la única apuesta con valor esperado positivo (+18 %); las demás pierden entre 9,6 % y 25,1 % por ficha.
7. **A la larga, apostar con valor esperado negativo arruina**, sin importar la estrategia; solo gana quien aprovecha
   un error de la casa.

| Escenario | Seco | Lluvia |
|---|---|---|
| Sprint 300 m | Huracán (28,5 %) | Huracán (27,7 %) |
| Clásica 1.000 m | Relámpago (27,8 %) | Canela (28,3 %) |
| Maratón 3.000 m | Metrónomo (40,9 %) | Canela (41,3 %) |

<sub>Favorito y su probabilidad de ganar en cada escenario, con 50.000 carreras.</sub>

---

## 11. Desarrollo del proyecto

### 11.1 Tecnologías

| Tecnología | Uso |
|---|---|
| **Python 3** | Lenguaje de todo el proyecto. |
| `random`, `math` (biblioteca estándar) | Modelo, experimentos y fórmula teórica. El modelo no depende de ninguna biblioteca externa. |
| **Pygame 2** | Ventana, dibujo, animación y sonido del juego. |
| `http.server`, `threading`, `json` (biblioteca estándar) | Servidor web local del modo salón. |
| HTML, CSS y JavaScript, sin librerías | Página que se abre en el celular. |
| `qrcodegen` (Project Nayuki, MIT) | Generación del código QR, en Python puro. |
| `cloudflared` (Cloudflare, Apache 2.0) | Túnel opcional del modo salón por Internet; viene dentro del `.exe`. |
| `csv`, `html`, `webbrowser` (biblioteca estándar) | Exportación a Excel e informe automático. |
| Sintetizador de voz del sistema | Voz de los comentaristas (Windows, macOS y Linux). |
| **PyInstaller** y **GitHub Actions** | Creación del ejecutable `.exe` para Windows. |

### 11.2 Arquitectura

El programa sigue la misma organización en cuatro partes del documento de alcance. La regla principal es que **el
modelo no sabe nada de la interfaz**: `simulacion.py` no importa Pygame, se puede ejecutar solo desde la consola y todas
las demás partes lo usan.

```mermaid
flowchart TB
    MAIN["main.py<br/>ventana y ciclo principal a 60 FPS"]
    subgraph JUE["Juego y laboratorio"]
        ESC["escenas.py<br/>menú, taquilla, resultado y ayuda"]
        CAR["carrera.py<br/>carrera animada"]
        LAB["laboratorio.py<br/>cinco análisis"]
    end
    subgraph SAL["Modo salón"]
        ESA["escena_salon.py<br/>QR, sala y resultados"]
        SRV["salon.py<br/>servidor web local"]
        WEB["salon.html<br/>página de los celulares"]
    end
    subgraph INF["Informe"]
        REP["informe.py<br/>informe y conclusiones"]
    end
    subgraph MOD["Modelo (sin gráficos)"]
        SIM["simulacion.py<br/>modelo, experimentos, fórmula teórica y cuotas"]
    end
    MAIN --> JUE
    MAIN --> SAL
    ESA --> SRV
    WEB <-->|"HTTP / JSON"| SRV
    LAB --> REP
    JUE --> MOD
    SAL --> MOD
    INF --> MOD
```

Los módulos de apoyo visual y sonoro (`pista.py`, `arte.py`, `efectos.py`, `ui.py`, `sonido.py` y `comentarios.py`) los
usan las pantallas del juego, del laboratorio y del salón.

| Archivo | Responsabilidad | Líneas |
|---|---|---:|
| `simulacion.py` | Modelo matemático, experimentos Monte Carlo, fórmula teórica, cuotas y uso por consola | 695 |
| `main.py` | Ventana, escalado, teclado y ciclo principal | 272 |
| `escenas.py` | Menú, taquilla, resultado, préstamo y pantalla de ayuda | 635 |
| `carrera.py` | Carrera animada: presentación, cámara, foto de llegada, repetición y podio | 585 |
| `laboratorio.py` | Las cinco pestañas del laboratorio, explicaciones y exportación | 714 |
| `pista.py`, `arte.py`, `efectos.py`, `ui.py` | Hipódromo, caballos, fuegos artificiales, botones y gráficas, todo dibujado por código | 1.269 |
| `sonido.py`, `comentarios.py` | Sonidos y música sintetizados, voz y los dos comentaristas | 859 |
| `salon.py` | Sala, apuestas, pagos, préstamos y servidor web local | 664 |
| `salon.html` | Página del celular | 405 |
| `escena_salon.py` | Pantallas del modo salón y apuesta manual | 768 |
| `informe.py` | Informe automático y conclusiones calculadas | 422 |
| `rutas.py` | Ubicación de archivos, también dentro del `.exe` | 34 |

### 11.3 Cómo funciona el código

El código está escrito **en español** (variables, funciones y comentarios) para que cualquier persona del curso lo
pueda leer. Esta guía lo recorre siguiendo el camino de los datos: **del modelo matemático a la pantalla**. Los
fragmentos son del código real; donde dice `...` se omitieron líneas para abreviar.

**Mapa rápido para abrir el código:**

| Para ver… | Archivo | Busca |
|---|---|---|
| Cómo avanza un caballo y cuándo cruza la meta | `simulacion.py` | `tiempo_llegada()` |
| Cómo se repiten miles de carreras | `simulacion.py` | `Experimento.avanzar()` |
| El intervalo de confianza | `simulacion.py` | `intervalo_confianza()` |
| La fórmula teórica de validación | `simulacion.py` | `probabilidad_teorica()` |
| Cómo calcula la casa sus cuotas | `simulacion.py` | `cuotas_casa()` |
| El experimento de los apostadores | `simulacion.py` | `ExperimentoApostadores` |
| El ciclo de 60 cuadros por segundo | `main.py` | `Juego.cuadro()` |
| Cómo se anima la carrera | `carrera.py` | `EscenaCarrera.entrar()` y `actualizar()` |
| Qué dicen los comentaristas y cuándo | `comentarios.py` | `Narrador` y `Cabina` |
| Cómo se pagan las apuestas del salón | `salon.py` | `Sala.terminar()` |
| Cómo se escriben las conclusiones del informe | `informe.py` | funciones `conclusion_...()` |
| Cómo se fabrican los sonidos | `sonido.py` | `_tono()` |
| Parámetros fáciles de cambiar | `simulacion.py`, `salon.py` | constantes en mayúsculas al inicio del archivo |

#### 1. El modelo: `simulacion.py`

Es el único archivo que hace matemáticas y **no usa Pygame**: se puede ejecutar solo, desde la consola, y todo lo
demás lo usa. Cada caballo es un registro inmutable con sus parámetros, y `parametros()` aplica el efecto de la lluvia.
La función central, `tiempo_llegada()`, ya se mostró en la [sección 6.2](#62-reglas-de-la-carrera).

<details>
<summary><b>Ver código: el caballo y el clima</b></summary>

```python
@dataclass(frozen=True)
class Caballo:
    numero: int          # número en la manta (1..6) y carril
    nombre: str
    apodo: str
    mu: float            # velocidad media en pista seca (metros por segundo)
    sigma: float         # desviación estándar del avance en cada segundo
    barro: float         # fracción de velocidad que pierde con lluvia (0.03 = 3 %)
    ...                  # descripción y colores para dibujarlo


def parametros(caballo: Caballo, clima: str = "seco") -> tuple:
    """Devuelve (mu, sigma) del caballo según el clima."""
    if clima == "lluvia":
        return caballo.mu * (1.0 - caballo.barro), caballo.sigma * FACTOR_SIGMA_LLUVIA
    return caballo.mu, caballo.sigma
```

</details>

#### 2. El experimento Monte Carlo, por partes

La clase `Experimento` lleva los contadores: victorias, podios, sumas de tiempos (para la media y la desviación),
histograma y puntos para la gráfica de convergencia. Su método `avanzar(presupuesto)` simula carreras **durante 12
milisegundos y se detiene**; el laboratorio lo llama en cada cuadro, así la ventana nunca se congela y las gráficas se
ven crecer. Los puntos de convergencia se guardan cada vez que *N* crece un 6 %, lo que los reparte de forma pareja en
el eje logarítmico.

<details>
<summary><b>Ver código: <code>Experimento.avanzar()</code> e <code>intervalo_confianza()</code></b></summary>

```python
def avanzar(self, presupuesto: float = 0.012) -> int:
    """Simula carreras durante `presupuesto` segundos. Devuelve cuántas hizo."""
    inicio = time.perf_counter()
    limite = inicio + presupuesto
    ...
    while self.n < self.total:
        tiempos = [tiempo_llegada(mu, sigma, L, gauss) for mu, sigma in params]
        orden = sorted(range(k), key=tiempos.__getitem__)
        self.n += 1
        hechas += 1
        self.victorias[orden[0]] += 1
        ...                                   # podios, tiempos, histograma y finales de fotografía
        if self.n >= self._proximo_punto:
            self.convergencia.append((self.n, tuple(self.victorias)))
            self._proximo_punto = max(self.n + 1, int(self.n * 1.06))
        if time.perf_counter() >= limite:
            break
    ...
    return hechas


def intervalo_confianza(p: float, n: int, z: float = 1.96) -> tuple:
    """Intervalo de confianza del 95 % para una proporción estimada con n carreras."""
    if n <= 0:
        return 0.0, 1.0
    error = z * math.sqrt(max(p * (1.0 - p), 1e-12) / n)
    return max(0.0, p - error), min(1.0, p + error)
```

</details>

#### 3. La casa de apuestas

`cuotas_casa()` reutiliza el mismo `Experimento`, pero con solo 300 carreras y una semilla fija: por eso las cuotas
son iguales en cada ejecución y tienen el error propio de una muestra pequeña.

<details>
<summary><b>Ver código: <code>cuotas_casa()</code></b></summary>

```python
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
```

</details>

#### 4. El ciclo del juego y las escenas

`main.py` crea la ventana y repite el **ciclo principal** unas 60 veces por segundo. Cada pantalla es una **escena**:
una clase con los mismos métodos (`entrar`, `salir`, `clic`, `tecla`, `actualizar` y `dibujar`). En cada cuadro, el
juego entrega los eventos a la escena activa, la actualiza y la dibuja sobre un lienzo de 1280 × 720 que luego se
ajusta al tamaño de la ventana. Cambiar de pantalla es una línea: `self.j.cambiar("laboratorio")`.

```mermaid
flowchart LR
    A["Eventos<br/>(clic, teclado)"] --> B["escena.clic()<br/>escena.tecla()"]
    B --> C["escena.actualizar(dt)"]
    C --> D["escena.dibujar(lienzo)"]
    D --> E["Ajustar el lienzo<br/>a la ventana"]
    E -- "≈ 60 veces por segundo" --> A
```

<details>
<summary><b>Ver código: las escenas y el ciclo principal</b></summary>

```python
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

def ejecutar(self):
    while self.activo:
        dt = min(0.05, self.reloj.tick(FPS) / 1000.0)
        self.cuadro(dt, pygame.event.get())
    ...
```

</details>

#### 5. Una carrera, de principio a fin

Al pulsar **CORRER**, `EscenaCarrera.entrar()` **simula la carrera completa de una vez** con `simular_trayectorias()`,
que aplica las mismas reglas del modelo y guarda la posición de cada caballo en cada segundo. El programa ya sabe quién
gana antes de empezar a animar; la animación solo *reproduce* esa réplica, interpolando la posición entre un segundo y
el siguiente con `posiciones_en()`. La carrera avanza por fases:

```mermaid
flowchart LR
    P(["Presentación"]) --> C(["Cuenta<br/>3, 2, 1"]) --> R(["Carrera"])
    R -- "el ganador<br/>cruza la meta" --> F(["Foto de<br/>llegada"]) --> Re(["Repetición"]) --> L(["Llegada<br/>del resto"]) --> Res(["Resultado<br/>y podio"])
```

Durante la fase de carrera, si el final viene apretado (los dos primeros a menos de 3 m cerca de la meta), la velocidad
baja automáticamente: es la cámara lenta. Mientras tanto, el `Narrador` (en `comentarios.py`) decide qué decir según
las posiciones y las probabilidades, y la `Cabina` pone sus frases en fila para mostrarlas y decirlas con la voz del
sistema.

<details>
<summary><b>Ver código: la carrera se simula al entrar y se anima interpolando</b></summary>

```python
# carrera.py, EscenaCarrera.entrar()
self.cuotas = sim.cuotas_casa(j.caballos, self.distancia, self.clima)
self.params = [sim.parametros(c, self.clima) for c in j.caballos]
# La carrera completa se simula aquí, de una sola vez.
self.trayectorias, self.tiempos = sim.simular_trayectorias(self.params, self.distancia, random.Random())
self.orden = sim.orden_de_llegada(self.tiempos)
self.probs = sim.probabilidad_teorica(self.params, self.distancia)


# escenas.py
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
```

</details>

#### 6. El laboratorio

`laboratorio.py` maneja tres experimentos que se simulan por partes: `Experimento` (pestañas 1 a 3),
`ExperimentoDistancias` (pestaña 4) y `ExperimentoApostadores` (pestaña 5). En cada cuadro llama a `avanzar(0.012)`
del experimento de la pestaña activa y redibuja su gráfica. Las gráficas se dibujan con figuras básicas de Pygame
(líneas, rectángulos y círculos) en las funciones `_tab_probabilidades()` a `_tab_apostador()`; el informe usa esas
mismas funciones para obtener sus imágenes.

En el experimento de los apostadores, **cada carrera simulada sirve para las cuatro estrategias a la vez**: así se
comparan con la misma suerte (números aleatorios comunes).

<details>
<summary><b>Ver código: una carrera, cuatro estrategias</b></summary>

```python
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
    ...
```

</details>

#### 7. El modo salón

`salon.py` guarda la sala (jugadores, apuestas, fichas y préstamos) y levanta el servidor web; `salon.html` es la
página del celular; `escena_salon.py` dibuja la sala, el QR, la apuesta manual y el resultado. Cómo se comunican se
explica en la [sección 11.5](#115-el-modo-salón-por-dentro). Al terminar la carrera, `Sala.terminar()` paga las
apuestas con el orden de llegada real.

<details>
<summary><b>Ver código: el pago de las apuestas y el préstamo</b></summary>

```python
for jg in self.jugadores.values():
    a = jg["apuesta"]
    ...
    if a:
        acierto = orden[0] == a["caballo"] if a["tipo"] == "ganador" else a["caballo"] in orden[:3]
        ganancia = int(round(a["monto"] * (a["cuota"] - 1.0))) if acierto else -a["monto"]
        jg["saldo"] += ganancia
        ...
    ...
    if jg["saldo"] < 10:
        jg["saldo"] += PRESTAMO
        jg["prestamos"] += 1
        jg["prestamo"] = True
```

</details>

#### 8. El informe

`informe.py` arma un documento HTML con tablas, gráficas incrustadas y conclusiones. Las conclusiones **no están
escritas de antemano**: cada función `conclusion_...()` las redacta con los números del experimento, por eso cambian si
cambian la semilla, la distancia o el clima.

<details>
<summary><b>Ver código: una conclusión calculada</b></summary>

```python
def conclusion_convergencia(exp) -> list:
    k = exp.k
    probs = [exp.prob(i) for i in range(k)]
    peor = max(probs, key=lambda p: p * (1 - p))
    e = exp.error_maximo()
    n1 = carreras_para_error(peor, 0.01)
    n05 = carreras_para_error(peor, 0.005)
    return [f"Con {miles(exp.n)} carreras el error máximo de la estimación es ± {num(e * 100)} puntos porcentuales.",
            f"Para bajarlo a ± 1 punto se necesitan unas {miles(n1)} carreras y para ± 0,5 puntos unas {miles(n05)}: "
            f"el error baja como 1/√N, así que reducirlo a la mitad cuesta cuatro veces más carreras.",
            ...]
```

</details>

#### 9. Sonido sin archivos

No hay archivos de audio: `sonido.py` **fabrica** cada sonido con matemáticas. Una nota es una suma de ondas seno
(armónicos) multiplicada por una envolvente que se apaga con el tiempo; el galope y el público se hacen con ruido, y la
música se compone nota por nota. La voz de los comentaristas usa el sintetizador del sistema operativo.

<details>
<summary><b>Ver código: así se fabrica una nota</b></summary>

```python
for k in range(n):
    ...
    t = k / FRECUENCIA
    f = frecuencia if frecuencia_final is None else frecuencia + (frecuencia_final - frecuencia) * k / n
    fase += 2 * math.pi * f / FRECUENCIA
    env = math.exp(-caida * t) * min(1.0, t / ataque) * min(1.0, (duracion - t) / 0.01)
    v = 0.0
    for h, amp in enumerate(armonicos, start=1):
        v += amp * math.sin(fase * h)
    muestras[n0 + k] += v * env * volumen
```

</details>

#### Buenas prácticas del código

- **Separación de responsabilidades:** el modelo no sabe nada de la interfaz, y cada archivo tiene una sola tarea.
- **Parámetros en un solo lugar:** las constantes (parámetros de los caballos, margen de la casa, carreras de la casa,
  préstamo, capacidad del salón) están en mayúsculas al inicio de cada archivo; cambiar un valor cambia todo el
  programa.
- **Documentado:** cada módulo empieza con una explicación de lo que hace, y las funciones tienen *docstrings*, tipos y
  comentarios en español.
- **Se prueba por partes:** `python simulacion.py` ejecuta el modelo solo en la consola y `python sonido.py` prueba los
  sonidos.
- **Sin dependencias innecesarias:** fuera de Pygame, todo usa la biblioteca estándar de Python.

### 11.4 Decisiones de diseño

| Decisión | Por qué |
|---|---|
| Separar el modelo (`simulacion.py`) de la interfaz | Se puede probar y explicar solo, ejecutar desde la consola y reutilizar en el juego, el laboratorio, el salón y el informe. |
| Simular “por partes” (`avanzar(presupuesto)`) | El laboratorio simula durante unos milisegundos en cada cuadro y luego dibuja: la ventana sigue respondiendo a 60 cuadros por segundo y las gráficas se ven crecer. |
| Pasos de 1 s con interpolación del instante de llegada | Es fácil de explicar y de validar, y el tiempo exacto evita empates artificiales. |
| Truncar el avance en 0 y corregirlo en la teoría | Un caballo no retrocede; la fórmula teórica usa la media y la desviación de la normal truncada, lo que importa sobre todo para Huracán (σ = 6,6). |
| La carrera animada usa el mismo modelo | La animación sale de `simular_trayectorias()`, que aplica las mismas reglas: lo que se ve en pantalla es una réplica real del experimento. |
| Semilla 2026 por defecto y botón de nueva semilla | Los resultados se pueden reproducir y verificar, y también se puede comprobar que las conclusiones no dependen de una semilla en particular. |
| Cuotas de la casa con solo 300 carreras | Introduce un error realista y medible; permite mostrar el valor esperado positivo y la importancia del tamaño de la muestra. |
| Suavizado de Laplace en las cuotas | Evita que un caballo que no ganó ninguna de las 300 carreras tenga probabilidad 0 (cuota infinita). |
| Números aleatorios comunes en el experimento del apostador | Las cuatro estrategias apuestan sobre las mismas carreras: la diferencia entre ellas se debe a la estrategia y no a la suerte. |
| Validación teórica independiente | Si el código tuviera un error, la simulación y la fórmula no coincidirían. |
| Todo dibujado y sintetizado por código | No depende de archivos externos ni tiene problemas de licencias. |
| Servidor web de la biblioteca estándar y página sin librerías | Los celulares no instalan nada y el computador no necesita paquetes adicionales. |
| Código de sala dentro del QR | Al vaciar la sala, los enlaces viejos dejan de funcionar y nadie entra sin escanear el QR nuevo. |
| Nombres únicos en la sala | Evita que alguien, a propósito o por error, quede confundido con otra persona en la tabla. Para apostar por alguien que ya está (por ejemplo, si se le cayó el celular) se hace clic en su nombre en la lista. |
| Tabla del salón ordenada por ganancia neta | Quien se arruinó y recibió un préstamo no queda por encima de quien nunca se arruinó. |
| `rutas.py` | El mismo código funciona como programa de Python y dentro del ejecutable `.exe`. |

### 11.5 El modo salón por dentro

El computador levanta un **servidor web local** (en el primer puerto libre entre 8000 y 8010) que atiende a cada
celular en un hilo aparte; un candado (`threading.Lock`) protege los datos de la sala. Los celulares preguntan el
estado cada segundo (cada 0,45 s durante la carrera) y el juego publica las posiciones de los caballos y los
comentarios mientras corre. Otro hilo revisa cada 3 segundos si cambió la dirección de red, y si cambió, regenera el QR.

```mermaid
sequenceDiagram
    participant C as Celular (salon.html)
    participant S as Servidor (salon.py)
    participant J as Juego (Pygame)
    C->>S: GET /?s=CÓDIGO (abre la página)
    C->>S: POST /unirse (nombre)
    S-->>C: identificador del jugador (se guarda en el celular)
    loop cada segundo
        C->>S: GET /estado?s=CÓDIGO&id=...
        S-->>C: fase, cuotas, fichas, apuesta y carrera en vivo
    end
    C->>S: POST /apostar (caballo, fichas, tipo)
    J->>S: cerrar apuestas y correr
    J->>S: posiciones y comentarios en vivo
    J->>S: orden de llegada: pagos y préstamos
    S-->>C: resultado y tabla del salón
```

<details>
<summary><b>Rutas del servidor y validaciones</b></summary>

| Ruta | Método | Qué hace |
|---|---|---|
| `/` | GET | Entrega la página del celular. |
| `/estado?s=…&id=…` | GET | Estado de la sala para ese jugador. Si el código de sala no coincide, responde “sala cerrada”. |
| `/unirse` | POST | Registra a un jugador con su nombre y le asigna un identificador aleatorio. |
| `/apostar` | POST | Registra o cambia la apuesta (caballo, fichas, ganador o podio). |
| `/cancelar` | POST | Quita la apuesta mientras las apuestas están abiertas. |

Validaciones: el código de sala debe coincidir en cada petición; los nombres se limpian y se recortan a 18 caracteres
(no se aceptan nombres repetidos, sin distinguir mayúsculas, tildes ni espacios de más); las apuestas deben estar entre 1 y las fichas disponibles; el cuerpo de cada petición no
puede pasar de 4 KB; la sala admite hasta 80 jugadores.

</details>

### 11.6 Verificación y pruebas

| Qué se verificó | Cómo | Resultado |
|---|---|---|
| Modelo frente a teoría | 6 escenarios × 50.000 carreras, semilla 2026 | Diferencia máxima de 0,43 puntos; 32 de 36 valores teóricos dentro del IC 95 % |
| Tiempos de llegada | Media y desviación simuladas frente a la fórmula | Coinciden (por ejemplo, 60,61 ± 0,38 s para Metrónomo en ambos casos) |
| Reproducibilidad | Repetir los experimentos con la semilla 2026 | Mismos números en cada ejecución |
| Interfaz completa | Ejecución automática sin pantalla, recorriendo todas las escenas con clics simulados (así se tomaron las capturas de este documento) | Sin errores |
| Página del celular | Navegador automatizado en tamaño de celular: unirse, apostar, carrera en vivo, resultado y sala reiniciada | Sin errores |
| Capacidad del salón | 80 jugadores simulados apostando en la misma carrera | Correcto; el jugador 81 recibe “La sala está llena” |
| Apuesta manual | Apuestas manuales mezcladas con apuestas desde celulares y exportación a Excel | Misma carrera, misma tabla y archivo correcto |
| Nombres repetidos | Entrar desde el celular y desde la apuesta manual con “Samuel”, “samuel ”, “JULIÁN” y “Julian” cuando ya existían | Se rechazan con aviso; apostar por alguien desde la lista sigue funcionando |
| Prueba real | Portátil con Windows 11, red de datos móviles y dos celulares | Funcionó correctamente |
| Ejecutable | Compilación con PyInstaller y prueba de las rutas en modo empaquetado | Los resultados se guardan junto al `.exe` |

### 11.7 Etapas del desarrollo

El proyecto se construyó de forma **incremental**: primero el modelo y su validación en la consola, y después, una a
una, las partes que lo usan. Cada etapa se probó antes de pasar a la siguiente y, gracias a la separación entre el
modelo y la interfaz, cada parte nueva se apoyó en el mismo modelo ya validado.

1. **Diseño del modelo:** variables, reglas y parámetros de seis caballos con caracteres distintos.
2. **Motor de simulación:** experimento Monte Carlo, intervalos de confianza y uso por consola.
3. **Validación:** fórmula teórica con el Teorema Central del Límite e integración numérica.
4. **Juego:** taquilla, carrera animada, comentaristas, foto de llegada, repetición y podio.
5. **Laboratorio:** cinco análisis con explicación y conclusiones calculadas.
6. **Modo salón:** servidor local, código QR y página del celular.
7. **Informe automático:** gráficas, tablas y conclusiones en un solo archivo.
8. **Robustez para la presentación:** cambio de red, código de sala, nombres únicos, apuesta manual, préstamos,
   nueva partida y exportación a Excel. La apuesta manual se agregó después de la revisión del avance, siguiendo la
   recomendación del profesor de tener una alternativa por si falla la red.
9. **Distribución:** ejecutable `.exe`, compilación automática en GitHub y documentación.

### 11.8 Estructura del repositorio

```
gran-premio-montecarlo/
├── main.py                 inicio del programa y ciclo principal
├── simulacion.py           modelo matemático y experimentos Monte Carlo (sin gráficos)
├── escenas.py              menú, taquilla, resultados y ayuda
├── carrera.py              carrera animada
├── laboratorio.py          laboratorio con los cinco análisis
├── informe.py              informe automático y conclusiones
├── salon.py                modo salón: servidor web local y apuestas
├── salon.html              página que se abre en el celular
├── escena_salon.py         pantallas del modo salón y apuesta manual
├── pista.py                hipódromo y cámara
├── arte.py                 caballos, jinetes y tribunas dibujados por código
├── efectos.py              fuegos artificiales, flashes y reflector
├── sonido.py               sonidos y música sintetizados, voz del sistema
├── comentarios.py          los dos comentaristas
├── ui.py                   botones, textos y gráficas
├── qrcodegen.py            generador de códigos QR (Project Nayuki, licencia MIT)
├── rutas.py                ubicación de archivos (también dentro del .exe)
├── icono.png / icono.ico   ícono del juego y del .exe
├── ejecutar_windows.bat    abre el juego en Windows (instala Pygame si falta)
├── ejecutar_mac_linux.sh   abre el juego en macOS y Linux
├── crear_exe.bat           crea GranPremioMonteCarlo.exe en Windows
├── requirements.txt        dependencia: pygame
├── .github/workflows/      crea el .exe automáticamente en GitHub
├── docs/
│   ├── capturas/           imágenes de este documento
│   ├── documento_de_alcance.pdf  documento de alcance del proyecto
│   ├── informe_ejemplo.pdf informe generado por el programa
│   └── generar_figuras.py  figuras del documento de alcance
├── LICENSE
└── README.md
```

---

## 12. Instalación y ejecución

### Requisitos

| | Requisito |
|---|---|
| Sistema operativo | Windows 10 u 11, macOS o Linux |
| Python | 3.9 o superior (no hace falta si se usa el `.exe`) |
| Biblioteca | Pygame 2 (`pip install pygame`; si no instala, `pip install pygame-ce`) |
| Pantalla | 1280 × 720 o mayor recomendada; la ventana se adapta y admite pantalla completa |
| Modo salón | Computador y celulares en la misma red Wi-Fi; en los celulares, solo la cámara y un navegador |
| Voz (opcional) | Una voz en español instalada en el sistema |

### Obtener el proyecto

Repositorio: <https://github.com/JulianRodriguezLargo/gran-premio-montecarlo>

- **Descargar ZIP:** en la página del repositorio, botón verde **Code → Download ZIP**, y descomprimir.
- **Con git:**

  ```bash
  git clone https://github.com/JulianRodriguezLargo/gran-premio-montecarlo.git
  cd gran-premio-montecarlo
  ```

### Opción A — Ejecutable para Windows (sin instalar Python)

1. En la sección [Releases](https://github.com/JulianRodriguezLargo/gran-premio-montecarlo/releases/latest) del repositorio, en *Assets*, descargar `GranPremioMonteCarlo.exe`.
2. Abrirlo con doble clic. No hace falta instalar nada.

El ejecutable también se puede crear con `crear_exe.bat` o desde GitHub (ver abajo).

### Opción B — Windows con Python

1. Instalar Python desde <https://www.python.org/downloads/> marcando la casilla **Add Python to PATH**.
2. Doble clic en `ejecutar_windows.bat`. El archivo busca Python, instala Pygame la primera vez (o `pygame-ce` si
   Pygame no se puede instalar) y abre el juego.

### Opción C — macOS o Linux

```bash
sh ejecutar_mac_linux.sh
```

### Opción D — Manual (cualquier sistema)

```bash
pip install -r requirements.txt
python main.py
```

### Crear el ejecutable `.exe`

- **En un computador con Windows y Python:** doble clic en `crear_exe.bat`. Tarda unos minutos y deja
  `GranPremioMonteCarlo.exe` en la carpeta del proyecto. Ese archivo se puede copiar a cualquier computador con Windows.
  Si en la carpeta está cloudflared (`cloudflared.exe` o `cloudflared-windows-amd64.exe`), el `.bat` lo mete **dentro**
  del `.exe`, y el modo salón por Internet funciona sin nada aparte.
- **Desde GitHub, sin instalar nada:** pestaña **Actions → Crear .exe para Windows → Run workflow**. Al terminar, el
  `.exe` se descarga desde *Artifacts*. Al publicar un *release*, el `.exe` se adjunta solo. En GitHub, cloudflared se
  descarga de su página oficial y se incluye automáticamente dentro del `.exe`.

### La primera vez

- Windows puede mostrar **“Windows protegió su PC”**, porque el programa no tiene firma digital de una empresa:
  **Más información → Ejecutar de todas formas**.
- En el modo salón, Windows pregunta si permite que el programa use la red: **Permitir acceso**.
- Los informes y las tablas se guardan en la carpeta `resultados`, junto al programa. Conviene tenerlo en una carpeta
  normal (Escritorio o Documentos), no en *Archivos de programa*.
- **Voz:** en Windows, para que los comentaristas hablen en español debe haber una voz en español instalada
  (*Configuración → Hora e idioma → Voz*). En macOS se usa `say` y en Linux `espeak-ng`.

### Modo salón por Internet (opcional)

Si la red Wi-Fi no deja que los celulares vean al computador, o si los asistentes prefieren usar sus datos móviles, el
botón **Por Internet** del modo salón publica la sala con un *túnel rápido* gratuito de Cloudflare (Quick Tunnel). No
hace falta crear una cuenta ni configurar nada: el programa recibe una dirección `https://….trycloudflare.com` y **el
QR cambia solo** a esa dirección, que funciona desde cualquier red, incluso con datos móviles.

Para eso se usa el programa gratuito **cloudflared**, de Cloudflare.

> [!NOTE]
> **Con el `.exe` de [Releases](https://github.com/JulianRodriguezLargo/gran-premio-montecarlo/releases/latest) no hay
> que hacer nada:** cloudflared ya viene dentro del ejecutable. Basta con pulsar **Por Internet**. Los pasos de abajo
> son solo para ejecutar el juego con Python o para un `.exe` creado sin cloudflared.

1. Abrir la página de descargas de cloudflared: <https://github.com/cloudflare/cloudflared/releases/latest>.
2. En la sección **Assets**, descargar el archivo que corresponde al sistema:

   | Sistema | Qué descargar |
   |---|---|
   | Windows (casi todos los computadores) | `cloudflared-windows-amd64.exe` |
   | Windows de 32 bits | `cloudflared-windows-386.exe` |
   | Linux | `cloudflared-linux-amd64` |
   | macOS | No descargar: instalar con `brew install cloudflared` |

3. Copiar el archivo descargado **en la carpeta del juego**, junto a `main.py` o junto a `GranPremioMonteCarlo.exe`.
   No hace falta cambiarle el nombre. Si se deja en la carpeta **Descargas**, el programa también lo encuentra.
4. Abrir el **MODO SALÓN** y pulsar **Por Internet**. Abajo aparece *Conectando con Internet...* y, a los pocos
   segundos, *Dirección por Internet lista*: el QR ya muestra la dirección de Internet. Con **Otra dirección** se puede
   volver a la de la red local.

Tener en cuenta:

- El computador necesita Internet. La dirección es nueva cada vez y deja de funcionar al cerrar el juego.
- Es un servicio gratuito de Cloudflare pensado para pruebas, sin garantía: puede tardar o no conectarse si la red
  bloquea ese tipo de conexiones, y responde un poco más lento que la red local.
- Cualquiera que tenga el enlace puede entrar a la sala. **Vaciar sala** cambia el código y deja sin acceso los enlaces
  anteriores.
- Es una opción experimental que no forma parte del alcance comprometido. Lo recomendado es la red local (o el punto
  de acceso de un celular) y, si no hay red, la **apuesta manual**.
- El archivo de cloudflared no se sube a GitHub: está excluido en `.gitignore`. Tampoco viene en el ZIP del
  proyecto: al descargar una versión nueva o crear el `.exe` en otra carpeta, hay que volver a copiarlo junto al juego
  (o dejarlo en Descargas).

**Si no conecta**, el programa muestra el motivo debajo de los paneles (*Motivo: …*) y guarda todo lo que respondió
cloudflared en `resultados/cloudflared_log.txt`.

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| *No se encontró cloudflared* | El archivo no está junto al juego ni en Descargas. | Copiarlo en la misma carpeta del `.exe` o de `main.py`. |
| *El sistema no dejó abrir cloudflared* | El antivirus o Seguridad de Windows lo bloqueó. | En *Seguridad de Windows → Protección contra virus y amenazas → Historial de protección*, permitir cloudflared; o ejecutar el juego con `ejecutar_windows.bat`. |
| *failed to request quick Tunnel…*, *timeout* o *Tarda demasiado* | La red no deja que cloudflared se conecte con Cloudflare (común en redes de empresas y universidades). | Conectar el computador al punto de acceso de un celular, o usar la red local o la apuesta manual. |

### Solución de problemas

| Problema | Solución |
|---|---|
| “python no se reconoce como un comando” | Reinstalar Python marcando *Add Python to PATH*, o usar el `.exe`. |
| `pip install pygame` falla | Usar `pip install pygame-ce` (versión compatible con Python más recientes). |
| Los celulares no abren la página | Verificar que estén en la misma red Wi-Fi que el computador y que se permitió el acceso a la red en Windows. Si la red de la universidad aísla los equipos, usar la *Zona con cobertura inalámbrica móvil* de Windows o el punto de acceso de un celular. Probar **Otra dirección**. |
| El celular dice que la sala se reinició | Se vació la sala o se cerró el programa: escanear de nuevo el QR. |
| El computador cambió de red | El QR se actualiza solo: escanear el nuevo. |
| No hay red | Usar **+ APUESTA MANUAL** y registrar las apuestas desde el computador. |
| Aparece “No se encontró cloudflared” o “No se pudo abrir la conexión por Internet” | Ver el motivo y la solución en [Modo salón por Internet](#modo-salón-por-internet-opcional). |
| Los comentaristas no hablan | Instalar una voz en español o activar la voz con la tecla **V**. Los comentarios igual se leen en pantalla. |
| No se guardan los informes | Mover el programa a una carpeta con permiso de escritura (Escritorio o Documentos). |
| La ventana se ve pequeña | Presionar **F11** para pantalla completa o redimensionar la ventana. |

---

## 13. Guía de uso

### Controles

| Tecla | Acción |
|---|---|
| F11 | Pantalla completa |
| M | Encender o apagar el sonido y la música |
| V | Encender o apagar la voz de los comentaristas |
| ESC | Volver |
| 1 a 6 / ENTER (taquilla) | Elegir caballo / correr |
| ESPACIO (carrera) | Saltar la presentación o la repetición; cambiar la velocidad x1, x2, x4 |
| ESPACIO (laboratorio) | Simular, pausar o repetir |
| 1 a 5 (laboratorio) | Cambiar de pestaña |
| ENTER / ESC (apuesta manual) | Registrar la apuesta / cerrar el formulario |

### La simulación por consola

El modelo se puede usar sin gráficos. Opciones: `--carreras`, `--distancia`, `--clima` (`seco` o `lluvia`),
`--semilla` y `--csv` (archivo donde guardar la tabla).

```bash
python simulacion.py --carreras 10000 --distancia 1000 --clima seco
```

```
GRAN PREMIO MONTE CARLO  |  1000 m  |  clima: seco  |  10000 carreras  |  semilla 2026  |  0.77 s

 # Caballo         mu  sigma  P(ganar)           IC 95 %  Teórica  P(podio)  T. medio   Justa    Casa      VE
 1 Relámpago    16.40   3.50    28.47%   [27.59 - 29.35]%   27.71%    62.36%    60.98s    3.51    4.14  +17.9%
 2 Metrónomo    16.50   0.80    22.49%   [21.67 - 23.31]%   23.48%    88.62%    60.61s    4.45    4.02   -9.6%
 3 Canela       16.35   2.20    15.03%   [14.33 - 15.73]%   14.54%    60.04%    61.16s    6.65    5.75  -13.6%
 4 Huracán      16.05   6.60    22.63%   [21.81 - 23.45]%   23.31%    38.87%    62.34s    4.42    3.31  -25.1%
 5 Trueno       16.15   3.00     9.44%   [ 8.87 - 10.01]%    8.95%    35.32%    61.93s   10.59    9.38  -11.5%
 6 Tortuga      15.95   2.60     1.94%   [ 1.67 -  2.21]%    1.99%    14.79%    62.72s   51.55   40.00  -22.4%

Finales de fotografía (menos de 0.05 s): 4.5 %   |   margen medio: 1.03 s
```

### Guion sugerido para la demostración

| Tiempo | Qué mostrar | Mensaje |
|---|---|---|
| 1 min | Una carrera en el **modo juego**, apostando al favorito | Una sola carrera no dice quién es mejor: el azar decide. |
| 2 min | **Cómo funciona** y la taquilla (μ y σ de cada caballo) | El modelo: avance aleatorio normal por segundo. |
| 4 min | **Laboratorio**, 10.000 carreras: Probabilidades y Convergencia | Monte Carlo estima la probabilidad, mide su error y coincide con la teoría. |
| 3 min | Tiempos, Distancias y Apostador | El promedio no basta, la ley de los grandes números y el valor esperado. |
| 3 min | **Modo salón** con el profesor y los compañeros | Todos apuestan; la casa gana a la larga. |
| 1 min | **Descargar informe** | Resultados y conclusiones documentados automáticamente. |

**Antes de presentar:** probar la red (o llevar el punto de acceso de un celular), cargar el portátil, subir el
volumen, usar pantalla completa (F11), dejar la semilla en 2026 para que los números coincidan con este documento y
tener a mano la apuesta manual como plan B.

---

## 14. Alcance y limitaciones

### Lo que incluye (según el [documento de alcance](docs/documento_de_alcance.pdf))

| | Componente | Estado |
|---|---|:---:|
| A | **Motor de simulación:** modelo en Python (biblioteca estándar), miles de carreras con semilla reproducible, intervalos de confianza y comparación con el valor teórico | ✅ |
| B | **Modo juego:** seis caballos, tres distancias y dos climas; apuestas con fichas ficticias y carrera animada con comentaristas, foto de llegada y podio | ✅ |
| C | **Laboratorio:** 1.000, 10.000 o 50.000 carreras y cinco análisis con gráficas; exportación a CSV | ✅ |
| D | **Modo salón:** apuestas desde el navegador del celular con un código QR, en la misma carrera que se proyecta | ✅ |
| E | **Informe y código:** informe generado por el programa con gráficas y conclusiones; código en GitHub con instrucciones de instalación | ✅ |

**Complementos añadidos durante el desarrollo:** apuesta manual (plan B sin red), préstamo del banco, nueva partida y
vaciado de sala con código nuevo, tabla del salón para Excel y ejecutable `.exe` para Windows. El botón **Por
Internet** del modo salón es una opción experimental que requiere el programa externo `cloudflared` y no forma parte
del alcance comprometido ([cómo usarla](#modo-salón-por-internet-opcional)).

### Lo que no incluye

Dinero real (las fichas son ficticias y el fin es académico) · datos reales de carreras (los caballos son ficticios) ·
crear o editar caballos desde el juego · versión web o aplicación móvil del juego completo · guardar partidas entre
sesiones · jugar el modo salón por Internet (el botón **Por Internet** es solo la opción experimental mencionada arriba).

### Limitaciones del modelo

- Los caballos no interactúan entre sí y no se cansan: μ y σ son constantes durante toda la carrera.
- Los parámetros son inventados, no calibrados con datos reales.
- La fórmula teórica es una aproximación basada en el Teorema Central del Límite; es muy precisa aquí, pero no exacta.
- El modo salón depende de una red local que permita la comunicación entre equipos.
- La voz depende de las voces instaladas en el sistema operativo.

### Posibles mejoras

Calibrar los parámetros con datos reales, incluir cansancio o estrategia (μ variable en el tiempo), modelar la
interacción entre caballos, aplicar técnicas de reducción de varianza (como variables antitéticas) y agregar más tipos
de apuesta.

---

## 15. Preguntas frecuentes

<details>
<summary><b>¿Por qué usar Monte Carlo si existe una fórmula teórica?</b></summary>

La fórmula es una **aproximación** que solo funciona porque el modelo es sencillo; sirve para **validar** la
simulación. Monte Carlo, en cambio, funciona aunque el modelo se complique (cansancio, interacción entre caballos,
reglas nuevas), casos en los que ya no habría fórmula. Además, la simulación entrega toda la distribución de resultados
(tiempos, podios, finales de fotografía), no solo la probabilidad de ganar.

</details>

<details>
<summary><b>¿Qué es la semilla 2026?</b></summary>

Es el número con el que arranca el generador de números aleatorios. Con la misma semilla se obtienen exactamente los
mismos resultados, así que cualquiera puede verificar los números de este documento. Se eligió 2026 por el año del
proyecto; no tiene nada especial. Con otra semilla los resultados cambian un poco, siempre dentro del margen de error.

</details>

<details>
<summary><b>¿Cuántas carreras son suficientes?</b></summary>

Depende del error que se acepte: N = 1,96² · p(1 − p) / E². Para ± 1 punto porcentual hacen falta unas 7.800 carreras
y para ± 0,5 puntos, unas 31.300. Con 10.000 carreras el error es de ± 0,88 puntos.

</details>

<details>
<summary><b>¿Por qué a veces el valor teórico queda fuera del intervalo de confianza?</b></summary>

Un intervalo del 95 % falla, por definición, en promedio 1 de cada 20 veces. Además, la fórmula teórica es una
aproximación. Lo importante es que las diferencias son muy pequeñas (menos de medio punto con 50.000 carreras).

</details>

<details>
<summary><b>¿Por qué el caballo con mejor promedio no es el favorito?</b></summary>

Porque para ganar hay que ser el más rápido de los seis en esa carrera. Un caballo irregular tiene carreras muy
rápidas que el regular nunca alcanza. En la Clásica, Relámpago baja de 59,5 s en casi 1 de cada 5 carreras y Metrónomo
casi nunca, aunque el promedio de Metrónomo es mejor.

</details>

<details>
<summary><b>¿Por qué la casa se equivoca? ¿No debería ganar siempre?</b></summary>

La casa gana gracias a su margen del 8 %, pero calculó sus cuotas con solo 300 carreras, y con tan pocas el error es de
unos ± 5 puntos. Por eso en algunos caballos paga de más. En la vida real ocurre algo parecido: una estimación hecha con
pocos datos puede tener errores grandes.

</details>

<details>
<summary><b>¿La carrera animada es la misma simulación?</b></summary>

Sí. La animación se genera con `simular_trayectorias()`, que aplica exactamente las mismas reglas del modelo y guarda
la posición de cada caballo en cada segundo. Cada carrera que se ve es una réplica real del experimento.

</details>

<details>
<summary><b>¿Es un juego de apuestas?</b></summary>

No. Las fichas son ficticias y el fin es académico. De hecho, el programa muestra con números por qué apostar contra
una casa con margen a favor hace perder dinero a la larga.

</details>

<details>
<summary><b>¿Cuántas personas pueden jugar en el modo salón?</b></summary>

Hasta 80 por sala (se puede cambiar en `salon.py`). En la práctica, el límite suele ponerlo la red: por ejemplo, la
zona con cobertura inalámbrica móvil de Windows admite hasta 8 dispositivos.

</details>

---

## 16. Glosario

| Término | Significado |
|---|---|
| **Variable aleatoria** | Cantidad cuyo valor depende del azar, como el avance de un caballo en un segundo. |
| **Distribución normal** N(μ, σ) | Distribución en forma de campana con media μ y desviación estándar σ. |
| **μ (mu)** | Velocidad media del caballo, en metros por segundo. |
| **σ (sigma)** | Desviación estándar del avance por segundo: la irregularidad del caballo. |
| **Réplica** | Una ejecución completa del modelo; aquí, una carrera. |
| **Probabilidad estimada (p̂)** | Frecuencia relativa observada: victorias ÷ carreras. |
| **Intervalo de confianza (IC 95 %)** | Rango que contiene el valor real con 95 % de confianza. |
| **Ley de los grandes números** | Al repetir un experimento muchas veces, la frecuencia observada se acerca a la probabilidad real. |
| **Teorema Central del Límite (TCL)** | La suma de muchas variables aleatorias independientes se aproxima a una distribución normal. |
| **Semilla** | Número inicial del generador de números aleatorios; la misma semilla produce los mismos resultados. |
| **Cuota** | Lo que paga la casa por cada ficha si se acierta. |
| **Cuota justa** | 1 ÷ probabilidad: la cuota sin ganancia para la casa. |
| **Margen de la casa** | Porción que la casa se queda en promedio (aquí, 8 %). |
| **Valor esperado (VE)** | Ganancia o pérdida promedio por ficha apostada: probabilidad × cuota − 1. |
| **Ruina del jugador** | Quedarse sin fichas para seguir apostando. |
| **Números aleatorios comunes** | Usar las mismas carreras para comparar estrategias, de modo que la diferencia no se deba a la suerte. |

---

## 17. Equipo, licencia y créditos

### Integrantes

| Integrante |
|---|
| Samuel Serrano Riascos |
| Samantha Elena De Aguas Sabalza |
| Julián Andrés Rodríguez Largo |

**Asignatura:** Modelos y Simulación · **Profesor:** Julián Ramiro Rodríguez Sánchez · **Programa:** Ingeniería de
Sistemas, noveno semestre · 2026.

### Licencia y créditos

- Código del proyecto bajo licencia [MIT](LICENSE).
- Generador de códigos QR `qrcodegen.py`: Project Nayuki, licencia MIT.
- [cloudflared](https://github.com/cloudflare/cloudflared): Cloudflare, Inc., licencia Apache 2.0. No está en el
  repositorio; se incluye sin cambios dentro del ejecutable para el modo salón por Internet.
- [Pygame](https://www.pygame.org/): biblioteca de código abierto (licencia LGPL), usada para los gráficos y el sonido.
- Los gráficos, sonidos y música del juego se generan por código y son originales del proyecto.

---

## 18. Referencias

1. Metropolis, N., y Ulam, S. (1949). The Monte Carlo Method. *Journal of the American Statistical Association*,
   44(247), 335–341.
2. Eckhardt, R. (1987). Stan Ulam, John von Neumann, and the Monte Carlo Method. *Los Alamos Science*, 15, 131–137.
3. Law, A. M. (2015). *Simulation Modeling and Analysis* (5.ª ed.). McGraw-Hill.
4. Banks, J., Carson, J. S., Nelson, B. L., y Nicol, D. M. (2010). *Discrete-Event System Simulation* (5.ª ed.).
   Pearson.
5. Ross, S. M. (2013). *Simulation* (5.ª ed.). Academic Press.
6. Rubinstein, R. Y., y Kroese, D. P. (2016). *Simulation and the Monte Carlo Method* (3.ª ed.). Wiley.
7. Matsumoto, M., y Nishimura, T. (1998). Mersenne Twister: A 623-dimensionally equidistributed uniform pseudo-random
   number generator. *ACM Transactions on Modeling and Computer Simulation*, 8(1), 3–30.
8. Python Software Foundation. *random — Generate pseudo-random numbers*. <https://docs.python.org/3/library/random.html>
9. Pygame. *Documentación de Pygame*. <https://www.pygame.org/docs/>
10. Nayuki. *QR Code generator library*. <https://www.nayuki.io/page/qr-code-generator-library>
