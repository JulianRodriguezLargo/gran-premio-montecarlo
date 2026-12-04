"""
Figuras del documento de alcance, generadas con el modelo del proyecto (simulacion.py).

    Fig. 0 (portada): estimación de P(ganar) de cada caballo al aumentar las carreras (12 repeticiones).
    Fig. 1: una carrera de 1.000 m: ventaja de cada caballo sobre el promedio del grupo.
    Fig. 2: probabilidad teórica de ganar según la distancia.

Uso, desde la carpeta del proyecto:   python docs/generar_figuras.py
Las figuras (SVG) quedan en docs/figuras/.
"""
import math, random, sys, os, json
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import simulacion as sim
OUT = os.path.join(AQUI, "figuras")
os.makedirs(OUT, exist_ok=True)
COL = ['#D19A0E', '#2F6FDB', '#D64545', '#1F9D55', '#8A4FD3', '#E2741B']
CAB = sim.CABALLOS
params = [sim.parametros(c, 'seco') for c in CAB]
teo = sim.probabilidad_teorica(params, 1000)

# ---------- 1. Portada: convergencia de Monte Carlo (varias semillas) ----------
W, H = 1000, 560
x0, x1, y0, y1 = 40, 960, 30, 520
NMAX = 4000
def X(n): return x0 + (math.log10(n) - math.log10(5)) / (math.log10(NMAX) - math.log10(5)) * (x1 - x0)
def Y(p): return y1 - p / 0.6 * (y1 - y0)
muestras = sorted(set(int(round(5 * (NMAX / 5) ** (k / 160))) for k in range(161)))
caminos = {i: [] for i in range(6)}
for semilla in range(1, 13):
    rng = random.Random(1000 + semilla)
    gan = [0] * 6; serie = {i: [] for i in range(6)}; s_i = 0
    for n in range(1, NMAX + 1):
        t = sim.simular_carrera(params, 1000, rng)
        gan[min(range(6), key=t.__getitem__)] += 1
        if s_i < len(muestras) and n == muestras[s_i]:
            for i in range(6): serie[i].append((X(n), Y(gan[i] / n)))
            s_i += 1
    for i in range(6): caminos[i].append(serie[i])
partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">']
# rejilla
for p in (0, 0.1, 0.2, 0.3, 0.4, 0.5):
    partes.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="#14201B" stroke-opacity=".08" stroke-width="1"/>')
    partes.append(f'<text x="{x1+6}" y="{Y(p)+4:.1f}" font-family="monospace" font-size="12" fill="#14201B" fill-opacity=".45">{int(p*100)}%</text>')
for n in (10, 100, 1000):
    partes.append(f'<line x1="{X(n):.1f}" x2="{X(n):.1f}" y1="{y0}" y2="{y1}" stroke="#14201B" stroke-opacity=".08" stroke-dasharray="3 5"/>')
    partes.append(f'<text x="{X(n):.1f}" y="{y1+22}" text-anchor="middle" font-family="monospace" font-size="12" fill="#14201B" fill-opacity=".5">N = {n:,}</text>'.replace(",", "."))
for i in range(6):
    for k, serie in enumerate(caminos[i]):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in serie)
        fuerte = k == 0
        partes.append(f'<path d="{d}" fill="none" stroke="{COL[i]}" stroke-width="{2.4 if fuerte else 1}" '
                      f'stroke-opacity="{0.95 if fuerte else 0.28}" stroke-linejoin="round"/>')
    partes.append(f'<line x1="{X(NMAX)-6:.1f}" x2="{X(NMAX)+4:.1f}" y1="{Y(teo[i]):.1f}" y2="{Y(teo[i]):.1f}" stroke="{COL[i]}" stroke-width="3"/>')
partes.append('</svg>')
open(f'{OUT}/portada.svg', 'w').write("\n".join(partes))

# ---------- 2. Una carrera: ventaja sobre el promedio del grupo ----------
mejor = None
for semilla in range(1, 300):
    pos, tiempos = sim.simular_trayectorias(params, 1000, random.Random(semilla), extra=0)
    T = min(len(p) for p in pos)
    lideres = [max(range(6), key=lambda i: pos[i][t]) for t in range(5, T)]
    cambios = sum(1 for a, b in zip(lideres, lideres[1:]) if a != b)
    margen = sorted(tiempos)[1] - sorted(tiempos)[0]
    if cambios >= 5 and margen < 0.4:
        mejor = (semilla, pos, tiempos, T); break
semilla, pos, tiempos, T = mejor
W, H = 1000, 420; x0, x1, y0, y1 = 64, 850, 20, 370
vent = [[pos[i][t] - sum(pos[j][t] for j in range(6)) / 6 for t in range(T)] for i in range(6)]
lim = max(abs(v) for fila in vent for v in fila) * 1.1
def X2(t): return x0 + t / (T - 1) * (x1 - x0)
def Y2(v): return (y0 + y1) / 2 - v / lim * (y1 - y0) / 2
partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H+40}">']
for v in range(-int(lim) // 10 * 10, int(lim) + 1, 10):
    partes.append(f'<line x1="{x0}" x2="{x1}" y1="{Y2(v):.1f}" y2="{Y2(v):.1f}" stroke="#14201B" stroke-opacity="{.25 if v == 0 else .07}"/>')
    partes.append(f'<text x="{x0-10}" y="{Y2(v)+4:.1f}" text-anchor="end" font-family="monospace" font-size="13" fill="#5E6B66">{v:+d} m</text>'.replace("+0", "0"))
for t in range(0, T, 10):
    partes.append(f'<text x="{X2(t):.1f}" y="{y1+24}" text-anchor="middle" font-family="monospace" font-size="13" fill="#5E6B66">{t} s</text>')
orden = sim.orden_de_llegada(tiempos)
for i in range(6):
    d = "M" + " L".join(f"{X2(t):.1f},{Y2(vent[i][t]):.1f}" for t in range(T))
    partes.append(f'<path d="{d}" fill="none" stroke="{COL[i]}" stroke-width="{3.2 if i == orden[0] else 2}" stroke-linejoin="round"/>')
etiquetas = sorted(range(6), key=lambda i: -vent[i][T-1])
ys = []
for i in etiquetas:
    y = Y2(vent[i][T-1]); 
    if ys and y - ys[-1] < 19: y = ys[-1] + 19
    ys.append(y)
    partes.append(f'<circle cx="{x1}" cy="{Y2(vent[i][T-1]):.1f}" r="4.5" fill="{COL[i]}"/>')
    partes.append(f'<text x="{x1+14}" y="{y+5:.1f}" font-family="sans-serif" font-weight="600" font-size="15" fill="#14201B">{orden.index(i)+1}º {CAB[i].nombre}</text>')
partes.append('</svg>')
open(f'{OUT}/carrera.svg', 'w').write("\n".join(partes))

# ---------- 3. Probabilidad teórica de ganar según la distancia ----------
ds = [100, 150, 200, 300, 400, 600, 800, 1000, 1500, 2000, 3000, 4000, 5000]
curvas = [sim.probabilidad_teorica(params, d) for d in ds]
W, H = 1000, 400; x0, x1, y0, y1 = 60, 860, 16, 350
def X3(d): return x0 + (math.log10(d) - 2) / (math.log10(5000) - 2) * (x1 - x0)
pmax = 0.55
def Y3(p): return y1 - p / pmax * (y1 - y0)
partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H+36}">']
for p in (0, .1, .2, .3, .4, .5):
    partes.append(f'<line x1="{x0}" x2="{x1}" y1="{Y3(p):.1f}" y2="{Y3(p):.1f}" stroke="#14201B" stroke-opacity=".07"/>')
    partes.append(f'<text x="{x0-10}" y="{Y3(p)+4:.1f}" text-anchor="end" font-family="monospace" font-size="13" fill="#5E6B66">{int(p*100)} %</text>')
for d in (100, 300, 1000, 3000, 5000):
    partes.append(f'<line x1="{X3(d):.1f}" x2="{X3(d):.1f}" y1="{y0}" y2="{y1}" stroke="#14201B" stroke-opacity="{.18 if d in (300,1000,3000) else .06}" stroke-dasharray="3 5"/>')
    partes.append(f'<text x="{X3(d):.1f}" y="{y1+24}" text-anchor="middle" font-family="monospace" font-size="13" fill="#5E6B66">{d:,} m</text>'.replace(",", "."))
for i in range(6):
    d = "M" + " L".join(f"{X3(dd):.1f},{Y3(c[i]):.1f}" for dd, c in zip(ds, curvas))
    partes.append(f'<path d="{d}" fill="none" stroke="{COL[i]}" stroke-width="2.6" stroke-linejoin="round"/>')
ultimos = sorted(range(6), key=lambda i: -curvas[-1][i]); ys = []
for i in ultimos:
    y = Y3(curvas[-1][i])
    if ys and y - ys[-1] < 18: y = ys[-1] + 18
    ys.append(y)
    partes.append(f'<text x="{x1+12}" y="{y+5:.1f}" font-family="sans-serif" font-weight="600" font-size="15" fill="#14201B">{CAB[i].nombre}</text>')
partes.append('</svg>')
open(f'{OUT}/distancias.svg', 'w').write("\n".join(partes))
json.dump({"semilla_carrera": semilla, "ganador": CAB[orden[0]].nombre, "teo1000": teo,
           "fav": {d: CAB[max(range(6), key=lambda i: c[i])].nombre for d, c in zip(ds, curvas)}},
          open(f'{OUT}/datos.json', 'w'), ensure_ascii=False, indent=1)
print('Figuras guardadas en', OUT)
