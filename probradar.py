"""Probabilidad del modelo del Radar para CUALQUIER apuesta de Racha y H2H.
Son las mismas cuentas que rjug.prob_jug (jugador) y rmodelo.analizar (equipo), pero sin los filtros de acierto minimo
que deciden que apuestas entran en el Radar. Si no hay partidos suficientes devuelve None: nunca se rellena nada.
Devuelve (probabilidad, media, ultimos 10 valores). La calibracion con las cuotas la hace la app, igual que en el Radar."""
import json
import os
import tempfile

import rjug
import rmas
import rmodelo

# rachas.py la escribe y h2h.py la lee en la misma pasada (disco temporal: no se guarda en el repositorio)
TABLA = os.path.join(tempfile.gettempdir(), "prob_radar.json")


def jug(juegos, stat, n, es_local):
    jj = rjug.validos(juegos or [], stat)
    N = len(jj)
    if N < rjug.N_MIN_CORTA:
        return None
    hits = sum(1 for g in jj if g[stat] >= n)
    cond = [g for g in jj if g["local"] == es_local][-10:]
    nc = len(cond)
    hc = sum(1 for g in cond if g[stat] >= n)
    p = hits / N if N >= rjug.N_LARGO else (hits + 1) / (N + 2)
    if nc:
        w = nc / (nc + 10)
        p = ((1 - w) * p + w * hc / nc)
    vals = [g[stat] for g in jj]
    return round(p, 3), round(sum(vals) / N, 2), vals[-10:]


def eq(h, hr, stat, n, es_local):
    """n: '3+' = mas de 2,5."""
    linea = n - 0.5
    a = [(x["local"], x["pro"][stat]) for x in h or [] if stat in x["pro"]]
    b = [x["contra"][stat] for x in hr or [] if stat in x["contra"]]
    if len(a) < 14 or len(b) < 10:
        return None
    vals = [v for _, v in a]
    cond = [v for lc, v in a if lc == es_local][-10:]
    p = rmodelo.mezcla(rmodelo.tasa(vals, linea, "over"), len(a), rmodelo.tasa(cond, linea, "over"), len(cond))
    r10 = rmodelo.tasa(b[-10:], linea, "over")
    wr = 0.45 if stat == "offsides" else 0.25
    if 5 <= r10 <= 7:
        wr = 0.30 if stat == "offsides" else 0.15
    p = (1 - wr) * p + wr * rmodelo.tasa(b, linea, "over") / len(b)
    return round(p, 3), round(sum(vals) / len(vals), 2), vals[-10:]


def mas(h, stat, es_local):
    """'Mas que el rival': la misma cuenta que rmas.racha_mas, sin el filtro de acierto. Minimo 12 partidos."""
    rows = [x for x in h or [] if stat in x["pro"] and stat in x["contra"]]
    ht = [1 if x["pro"][stat] > x["contra"][stat] else 0 for x in rows[-20:]]
    hc = [1 if x["pro"][stat] > x["contra"][stat] else 0 for x in [y for y in rows if y["local"] == es_local][-12:]]
    if len(ht) < rmas.MAS_MIN_TOT:
        return None
    p = sum((sum(v) + rmas.MAS_BASE * 6) / (len(v) + 6) for v in (hc, ht)) / 2
    return p, None, None


def pon(it, r):
    """Anade a una racha o un H2H la probabilidad del modelo del Radar; pr = None si faltan partidos."""
    if r:
        it["pr"], it["pm"], it["ps"] = r
    else:
        it["pr"] = None
    return it


def guardar(t):
    try:
        json.dump(t, open(TABLA, "w"))
    except OSError as e:
        print("prob_radar: no se pudo guardar", repr(e)[:60])


def leer():
    try:
        return json.load(open(TABLA))
    except (OSError, ValueError) as e:
        print("prob_radar: sin tabla, los H2H van sin EV del radar", repr(e)[:60])
        return {}
