"""
GRAN PREMIO MONTE CARLO - Informe automático
============================================
Genera un informe en HTML (se abre en el navegador y se puede guardar como
PDF con un botón) con:
    * el objetivo y el modelo,
    * las cinco gráficas del laboratorio (las mismas que se ven en el programa),
    * las tablas con las métricas medidas,
    * conclusiones escritas AUTOMÁTICAMENTE a partir de los números,
    * las carreras jugadas en la sesión y la tabla del modo salón.

Las funciones conclusion_*() también las usa el laboratorio para mostrar la
conclusión de cada pestaña en pantalla.
"""

from __future__ import annotations

import base64
import html
import io
import math
import os
import time

import pygame

import rutas
import simulacion as sim
import ui

CARPETA = rutas.carpeta_resultados()


# ---------------------------------------------------------------------------
# Formatos
# ---------------------------------------------------------------------------

def pct(p: float, dec: int = 1) -> str:
    return f"{p * 100:.{dec}f} %".replace(".", ",")


def num(x: float, dec: int = 2) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x: float) -> str:
    return ui.miles(x)


def _nombre(caballos, i) -> str:
    return caballos[i].nombre


# ---------------------------------------------------------------------------
# CONCLUSIONES AUTOMÁTICAS (una por pestaña del laboratorio)
# ---------------------------------------------------------------------------

def carreras_para_error(p: float, error: float) -> int:
    """Carreras necesarias para que el IC 95 % de una proporción p mida ± error."""
    return int(math.ceil(1.96 ** 2 * p * (1 - p) / error ** 2))


def conclusion_probabilidades(exp, cuotas) -> list:
    cab = exp.caballos
    k = exp.k
    probs = [exp.prob(i) for i in range(k)]
    fav = max(range(k), key=lambda i: probs[i])
    lo, hi = exp.ic95(fav)
    frases = [f"Con {miles(exp.n)} carreras simuladas, el caballo con más probabilidad de ganar es "
              f"{_nombre(cab, fav)}: {pct(probs[fav])} (entre {pct(lo)} y {pct(hi)} con 95 % de confianza)."]
    difs = [abs(probs[i] - exp.teorica[i]) for i in range(k)]
    dentro = sum(1 for i in range(k) if exp.ic95(i)[0] <= exp.teorica[i] <= exp.ic95(i)[1])
    texto = (f"Validación: la mayor diferencia con la fórmula teórica es de {num(max(difs) * 100)} puntos, y en "
             f"{dentro} de {k} caballos el valor teórico cae dentro del margen de error")
    if dentro == k:
        texto += ". La simulación coincide con la teoría."
    else:
        texto += (". Es normal que alguno quede fuera: un intervalo del 95 % falla, en promedio, "
                  "1 de cada 20 veces.")
    frases.append(texto)
    ve = [probs[i] * cuotas["ganador"][i] - 1 for i in range(k)]
    positivos = [i for i in range(k) if ve[i] > 0]
    if positivos:
        lista = ", ".join(f"{_nombre(cab, i)} ({'+' if ve[i] > 0 else ''}{pct(ve[i], 0)} por ficha)"
                          for i in positivos)
        frases.append(f"La casa calculó sus cuotas con solo {sim.CARRERAS_CASA} carreras y se equivocó: paga de más en "
                      f"{lista}. Es la única apuesta que a la larga gana dinero.")
    else:
        frases.append("Ninguna apuesta tiene valor esperado positivo: a la larga la casa siempre gana.")
    return frases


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
            "Con pocas carreras (por ejemplo 100) la estimación puede equivocarse en más de 8 puntos: "
            "por eso una sola carrera, o unas pocas, no dicen cuál caballo es mejor."]


def conclusion_tiempos(exp) -> list:
    cab = exp.caballos
    k = exp.k
    medias = [exp.tiempo_medio(i) for i in range(k)]
    desv = [exp.tiempo_desv(i) for i in range(k)]
    regular = min(range(k), key=lambda i: desv[i])
    irregular = max(range(k), key=lambda i: desv[i])
    rapido = min(range(k), key=lambda i: medias[i])
    probs = [exp.prob(i) for i in range(k)]
    fav = max(range(k), key=lambda i: probs[i])
    frases = [f"El más regular es {_nombre(cab, regular)} (desviación de {num(desv[regular])} s) y el más irregular es "
              f"{_nombre(cab, irregular)} ({num(desv[irregular])} s).",
              f"El de menor tiempo medio es {_nombre(cab, rapido)} ({num(medias[rapido])} s)."]
    if fav != rapido:
        frases.append(f"Aun así, el que más gana es {_nombre(cab, fav)}: no basta con el mejor promedio, también "
                      f"importa la variación. Los irregulares ganan cuando les toca un día rápido.")
    else:
        frases.append("En esta distancia el mejor promedio coincide con el que más gana.")
    return frases


def conclusion_distancias(exp) -> list:
    cab = exp.caballos
    k = exp.k
    ds = exp.DISTANCIAS
    corto, largo = 0, len(ds) - 1
    fav_c = max(range(k), key=lambda i: exp.prob(corto, i))
    fav_l = max(range(k), key=lambda i: exp.prob(largo, i))
    frases = [f"En {ds[corto]} m el favorito es {_nombre(cab, fav_c)} ({pct(exp.prob(corto, fav_c))}); "
              f"en {miles(ds[largo])} m es {_nombre(cab, fav_l)} ({pct(exp.prob(largo, fav_l))})."]
    if fav_c != fav_l:
        frases.append("En carreras cortas pesa la suerte (σ) y gana seguido el irregular; en las largas la suerte "
                      "se compensa y domina la mejor velocidad media (μ): es la ley de los grandes números.")
    else:
        frases.append("El favorito es el mismo en todas las distancias, pero su ventaja cambia con el largo.")
    return frases


def conclusion_apostador(exp) -> list:
    cab = exp.caballos
    nombres = dict(sim.ESTRATEGIAS)
    finales = {c: exp.promedio(c)[-1] for c, _ in sim.ESTRATEGIAS}
    mejor = max(finales, key=finales.get)
    ganan = [c for c in finales if finales[c] > exp.saldo_inicial]
    frases = [f"Después de {exp.carreras} carreras apostando {miles(exp.apuesta)} fichas cada vez, empezando con "
              f"{miles(exp.saldo_inicial)}:"]
    for clave, nombre in sim.ESTRATEGIAS:
        frases.append(f"«{nombre}» termina con {miles(finales[clave])} fichas en promedio; "
                      f"el {pct(exp.porcentaje_ganadores(clave), 0)} termina ganando y el "
                      f"{pct(exp.porcentaje_arruinados(clave), 0)} se arruina.")
    if ganan:
        elegido = exp.eleccion[mejor]
        detalle = f" (apuesta a {_nombre(cab, elegido)})" if elegido is not None else ""
        frases.append(f"Solo sube «{nombres[mejor]}»{detalle}: la única forma de ganarle a la casa es apostar "
                      f"donde su cuota paga más de lo justo.")
    else:
        frases.append("Ninguna estrategia gana: con cuotas que pagan menos de lo justo, apostar más solo hace "
                      "perder más rápido.")
    return frases


# ---------------------------------------------------------------------------
# GRÁFICAS: se dibujan con el mismo código del laboratorio
# ---------------------------------------------------------------------------

def grafica_png(lab, pestana: int) -> str:
    """Dibuja una pestaña del laboratorio fuera de pantalla y la devuelve en base64 (PNG)."""
    lienzo = pygame.Surface((ui.ANCHO, ui.ALTO))
    lienzo.fill(ui.FONDO)
    area = pygame.Rect(312, 60, 956, 540)
    ui.panel(lienzo, area, ui.PANEL, ui.BORDE, 14, grosor=1)
    antes = lab.pestana
    lab.pestana = pestana
    try:
        [lab._tab_probabilidades, lab._tab_convergencia, lab._tab_tiempos,
         lab._tab_distancias, lab._tab_apostador][pestana](lienzo, area)
    finally:
        lab.pestana = antes
    recorte = lienzo.subsurface(area).copy()
    buf = io.BytesIO()
    pygame.image.save(recorte, buf, "png")
    return base64.b64encode(buf.getvalue()).decode("ascii")


# ---------------------------------------------------------------------------
# EL DOCUMENTO
# ---------------------------------------------------------------------------

def _tabla(encabezados, filas, destacar=None) -> str:
    h = "".join(f"<th>{html.escape(str(x))}</th>" for x in encabezados)
    cuerpo = []
    for n, fila in enumerate(filas):
        clase = ' class="dest"' if destacar is not None and n in destacar else ""
        cuerpo.append(f"<tr{clase}>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in fila) + "</tr>")
    return f"<table><thead><tr>{h}</tr></thead><tbody>{''.join(cuerpo)}</tbody></table>"


def _lista(frases) -> str:
    return "<ul>" + "".join(f"<li>{html.escape(f)}</li>" for f in frases) + "</ul>"


ESTILO = """
:root { --oro: #b8860b; --texto: #1d2333; --gris: #5c6478; --borde: #d9dde8; --fondo: #ffffff; }
* { box-sizing: border-box; }
body { margin: 0; background: #eef0f5; color: var(--texto); font: 15px/1.55 system-ui, -apple-system, "Segoe UI",
       Roboto, sans-serif; }
main { max-width: 980px; margin: 24px auto; background: var(--fondo); padding: 40px 48px; border-radius: 10px;
       box-shadow: 0 2px 18px rgba(0,0,0,.08); }
h1 { font-size: 30px; margin: 0; line-height: 1.15; }
h1 span { color: var(--oro); }
h2 { font-size: 21px; margin: 36px 0 8px; padding-top: 14px; border-top: 2px solid var(--borde); }
h2 small { color: var(--gris); font-weight: 500; font-size: 14px; }
.sub { color: var(--gris); margin: 6px 0 0; }
.ficha { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin: 18px 0; }
.ficha div { background: #f5f6fa; border: 1px solid var(--borde); border-radius: 8px; padding: 8px 12px; }
.ficha b { display: block; font-size: 12px; color: var(--gris); font-weight: 600; }
img { width: 100%; border-radius: 8px; display: block; margin: 10px 0; }
table { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 13.5px; }
th { text-align: left; background: #f1f2f7; color: var(--gris); font-weight: 700; font-size: 12.5px; }
th, td { padding: 6px 8px; border-bottom: 1px solid var(--borde); }
td { white-space: nowrap; }
td:first-child { white-space: normal; }
td:not(:first-child), th:not(:first-child) { text-align: right; }
tr.dest td { background: #fff6d6; font-weight: 700; }
.concl { background: #fbf7e8; border-left: 4px solid var(--oro); padding: 10px 16px 10px 4px; border-radius: 6px;
         margin: 12px 0; }
.concl ul { margin: 4px 0; }
.concl h3 { margin: 0 0 0 16px; font-size: 13px; letter-spacing: .08em; color: var(--oro); }
.boton { position: fixed; right: 20px; top: 20px; background: #f5c242; color: #241a04; border: none; padding: 12px 18px;
         border-radius: 10px; font-weight: 800; font-size: 15px; cursor: pointer; box-shadow: 0 2px 8px rgba(0,0,0,.2); }
.pie { color: var(--gris); font-size: 12.5px; margin-top: 36px; }
@media (max-width: 700px) { main { padding: 22px 16px; margin: 0; border-radius: 0; } }
@media print {
  body { background: #fff; } main { box-shadow: none; margin: 0; padding: 0; max-width: none; }
  .boton { display: none; } h2 { break-after: avoid; } img, table, .concl { break-inside: avoid; }
}
"""


def generar(juego, lab) -> str:
    """Escribe el informe en la carpeta 'resultados' y devuelve la ruta del archivo."""
    exp, dist, apos = lab.exp, lab.exp_dist, lab.exp_apos
    cab = juego.caballos
    cuotas = sim.cuotas_casa(cab, lab.distancia, lab.clima)
    clima = "lluvia" if lab.clima == "lluvia" else "pista seca (soleado)"
    fecha = time.strftime("%d/%m/%Y %H:%M")
    k = exp.k
    probs = [exp.prob(i) for i in range(k)]

    partes = [f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Informe - Gran Premio Monte Carlo</title><style>{ESTILO}</style></head><body>
<button class="boton" onclick="window.print()">Guardar como PDF / imprimir</button>
<main>
<h1>Gran Premio Monte Carlo<br><span>Informe de la simulación</span></h1>
<p class="sub">Proyecto final de Modelos y Simulación · Generado automáticamente por el programa el {fecha}</p>"""]
    if juego.autores:
        partes.append(f'<p class="sub"><b>Integrantes:</b> {html.escape(juego.autores)}</p>')
    partes.append(f"""<div class="ficha">
<div><b>Carrera analizada</b>{sim.nombre_distancia(lab.distancia)} · {miles(lab.distancia)} m</div>
<div><b>Clima</b>{clima}</div>
<div><b>Carreras simuladas</b>{miles(exp.n)}</div>
<div><b>Semilla del azar</b>{lab.semilla}</div>
<div><b>Error máximo (IC 95 %)</b>± {num(exp.error_maximo() * 100)} puntos</div>
</div>""")

    # ---- 1. objetivo y modelo ----
    partes.append("""<h2>1. Objetivo y modelo</h2>
<p><b>Objetivo:</b> estimar con el método de Monte Carlo la probabilidad de que cada caballo gane una carrera en la
que su avance es aleatorio; con esas probabilidades calcular las cuotas justas y el valor esperado de apostar, y
estudiar cómo cambia el resultado con la distancia de la carrera.</p>
<p><b>Lenguaje:</b> Python 3 con Pygame para los gráficos y el sonido. La simulación usa solo la biblioteca estándar
(<code>random</code> y <code>math</code>).</p>
<p><b>Reglas:</b> la carrera avanza en pasos de 1 segundo. En cada paso, el caballo <i>i</i> avanza
d = Normal(μ<sub>i</sub>, σ<sub>i</sub>) metros (si sale negativo se toma 0). Gana el primero que cruza la meta;
el instante exacto se interpola dentro del último segundo. La lluvia baja μ y sube σ.</p>
<p><b>Validación:</b> cada probabilidad simulada se compara con una aproximación teórica independiente
(Teorema Central del Límite e integración numérica).</p>""")
    filas = []
    for i, c in enumerate(cab):
        mu, sigma = exp.params[i]
        filas.append([f"{c.numero}. {c.nombre}", c.apodo, num(mu), num(sigma)])
    partes.append(_tabla(["Caballo", "Carácter", "μ (m/s)", "σ (m/s)"], filas))

    # ---- 2. probabilidades ----
    fav = max(range(k), key=lambda i: probs[i])
    partes.append(f"<h2>2. Probabilidad de ganar <small>· {miles(exp.n)} carreras</small></h2>")
    partes.append(f'<img alt="Probabilidades" src="data:image/png;base64,{grafica_png(lab, 0)}">')
    filas = []
    for i, c in enumerate(cab):
        lo, hi = exp.ic95(i)
        ve = probs[i] * cuotas["ganador"][i] - 1
        filas.append([c.nombre, miles(exp.victorias[i]), pct(probs[i]), f"{pct(lo)} – {pct(hi)}",
                      pct(exp.teorica[i]), num((probs[i] - exp.teorica[i]) * 100) + " pts", pct(exp.prob_podio(i)),
                      num(1 / probs[i]) if probs[i] > 0 else "—", num(cuotas["ganador"][i]),
                      ("+" if ve > 0 else "") + pct(ve)])
    partes.append(_tabla(["Caballo", "Victorias", "P(ganar)", "IC 95 %", "Teórica", "Diferencia", "P(podio)",
                          "Cuota justa", "Cuota casa", "Valor esperado"], filas, {fav}))
    partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista(conclusion_probabilidades(exp, cuotas)) +
                  "</div>")

    # ---- 3. convergencia ----
    partes.append("<h2>3. Convergencia <small>· el error baja como 1/√N</small></h2>")
    partes.append(f'<img alt="Convergencia" src="data:image/png;base64,{grafica_png(lab, 1)}">')
    filas = []
    peor = max(probs, key=lambda p: p * (1 - p))
    for n in (100, 1000, 10000, 100000):
        filas.append([miles(n), "± " + num(1.96 * math.sqrt(peor * (1 - peor) / n) * 100) + " pts"])
    partes.append(_tabla(["Carreras simuladas (N)", "Error máximo esperado (IC 95 %)"], filas))
    partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista(conclusion_convergencia(exp)) + "</div>")

    # ---- 4. tiempos ----
    partes.append("<h2>4. Tiempos de llegada</h2>")
    partes.append(f'<img alt="Tiempos" src="data:image/png;base64,{grafica_png(lab, 2)}">')
    filas = [[c.nombre, num(exp.tiempo_medio(i)), num(exp.tiempo_desv(i)), pct(probs[i])]
             for i, c in enumerate(cab)]
    partes.append(_tabla(["Caballo", "Tiempo medio (s)", "Desviación (s)", "P(ganar)"], filas))
    partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista(conclusion_tiempos(exp)) + "</div>")

    # ---- 5. distancias ----
    partes.append(f"<h2>5. Distancias: ley de los grandes números <small>· {miles(dist.por_distancia)} carreras "
                  f"por distancia</small></h2>")
    partes.append(f'<img alt="Distancias" src="data:image/png;base64,{grafica_png(lab, 3)}">')
    filas, dest = [], set()
    for j, d in enumerate(dist.DISTANCIAS):
        fila_p = [dist.prob(j, i) for i in range(k)]
        filas.append([f"{miles(d)} m"] + [pct(p) for p in fila_p] +
                     [cab[max(range(k), key=lambda i: fila_p[i])].nombre])
        if d == lab.distancia:
            dest.add(j)
    partes.append(_tabla(["Distancia"] + [c.nombre for c in cab] + ["Favorito"], filas, dest))
    partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista(conclusion_distancias(dist)) + "</div>")

    # ---- 6. apostador ----
    partes.append(f"<h2>6. ¿Qué estrategia de apuesta sobrevive? <small>· {apos.apostadores} apostadores × "
                  f"{apos.carreras} carreras</small></h2>")
    partes.append(f'<img alt="Apostador" src="data:image/png;base64,{grafica_png(lab, 4)}">')
    filas = []
    for clave, nombre in sim.ESTRATEGIAS:
        elegido = apos.eleccion[clave]
        filas.append([nombre, "uno al azar" if elegido is None else cab[elegido].nombre,
                      "—" if elegido is None else ("+" if apos.valor_esperado[elegido] > 0 else "") +
                      pct(apos.valor_esperado[elegido], 0),
                      miles(apos.promedio(clave)[-1]), pct(apos.porcentaje_ganadores(clave), 0),
                      pct(apos.porcentaje_arruinados(clave), 0)])
    partes.append(_tabla(["Estrategia", "Apuesta a", "Valor esperado", "Saldo final promedio", "Terminan ganando",
                          "Se arruinan"], filas))
    partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista(conclusion_apostador(apos)) + "</div>")

    # ---- 7. sesión de juego ----
    seccion = 7
    if juego.historial:
        partes.append(f"<h2>{seccion}. Carreras jugadas en esta sesión</h2>")
        seccion += 1
        filas = []
        fav_gano = 0
        for n, h in enumerate(juego.historial, start=1):
            params = [sim.parametros(c, h["clima"]) for c in cab]
            p_teo = sim.probabilidad_teorica(params, h["distancia"], 300)
            g = h["ganador"]
            if g == max(range(k), key=lambda i: p_teo[i]):
                fav_gano += 1
            a = h.get("apuesta")
            if h.get("ganancia") is not None:
                apuesta = f"{miles(a['monto'])} a {cab[a['caballo']].nombre}: " + \
                          (("+" if h["ganancia"] > 0 else "−") + miles(abs(h["ganancia"])))
            else:
                apuesta = "salón" if h.get("salon") else "—"
            filas.append([str(n), f"{sim.nombre_distancia(h['distancia'])} {miles(h['distancia'])} m",
                          "Lluvia" if h["clima"] == "lluvia" else "Soleado", cab[g].nombre, pct(p_teo[g]), apuesta])
        partes.append(_tabla(["N.º", "Carrera", "Clima", "Ganador", "Prob. teórica del ganador", "Apuesta"], filas))
        total = len(juego.historial)
        partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista([
            f"En {total} {'carrera jugada' if total == 1 else 'carreras jugadas'}, el favorito ganó {fav_gano} "
            f"{'vez' if fav_gano == 1 else 'veces'}.",
            "Con tan pocas carreras el resultado depende mucho del azar: para saber de verdad quién es mejor "
            "hay que simular miles, como en las secciones anteriores."]) + "</div>")
    jugadores = juego.sala.jugadores_lista() if getattr(juego, "sala", None) else []
    if jugadores:
        partes.append(f"<h2>{seccion}. Modo salón: tabla final</h2>")
        seccion += 1
        jugadores.sort(key=lambda j: (-j["neto"], j["llegada"]))
        filas = [[f"{n}. {j['nombre']}", miles(j["apuestas_hechas"]), miles(j["aciertos"]),
                  ("+" if j["neto"] > 0 else "") + miles(j["neto"]), miles(j["saldo"])]
                 for n, j in enumerate(jugadores, start=1)]
        partes.append(_tabla(["Jugador", "Apuestas", "Aciertos", "Neto", "Fichas"], filas, {0}))
        neto_total = sum(j["neto"] for j in jugadores)
        rondas = max(1, juego.sala.ronda - (1 if juego.sala.fase == "apuestas" else 0))
        partes.append('<div class="concl"><h3>CONCLUSIONES</h3>' + _lista([
            f"Entre todos, el salón {'ganó' if neto_total > 0 else 'perdió'} {miles(abs(neto_total))} fichas "
            f"frente a la casa en {rondas} {'carrera' if rondas == 1 else 'carreras'}.",
            "Como las cuotas tienen un margen del 8 % a favor de la casa, lo esperable a la larga es que el "
            "salón pierda, aunque en pocas carreras alguien pueda tener suerte."]) + "</div>")

    # ---- conclusiones generales ----
    fav_d = max(range(k), key=lambda i: probs[i])
    partes.append(f"<h2>{seccion}. Conclusiones generales</h2>")
    generales = [
        f"El método de Monte Carlo permitió estimar la probabilidad de ganar de cada caballo sin resolver el problema "
        f"a mano: en la {sim.nombre_distancia(lab.distancia)} el favorito es {cab[fav_d].nombre} con {pct(probs[fav_d])}.",
        conclusion_probabilidades(exp, cuotas)[1],
        conclusion_convergencia(exp)[1],
        conclusion_distancias(dist)[-1],
        conclusion_apostador(apos)[-1],
        f"Los resultados son reproducibles: con la semilla {lab.semilla} el programa vuelve a dar exactamente "
        f"los mismos números.",
    ]
    partes.append(_lista(generales))
    partes.append('<p class="pie">Informe generado por Gran Premio Monte Carlo. Las tablas también se pueden exportar '
                  'a CSV desde el laboratorio (botón Exportar).</p></main></body></html>')

    os.makedirs(CARPETA, exist_ok=True)
    ruta = os.path.join(CARPETA, f"informe_{lab.distancia}m_{lab.clima}_{time.strftime('%Y%m%d_%H%M%S')}.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(partes))
    return ruta
