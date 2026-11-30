"""Rachas vivas de jugadores y equipos (no necesita cuotas).
Escribe rachas.json. Usa la cache de API-Football de props.py/radar.py."""
import ast
import json
import math
import os
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import rjug
import rmodelo
from rcommon import api, agotado, gasto

MAD = ZoneInfo("Europe/Madrid")
TEMP = 2026
DIAS = 4
MOD = json.load(open("modelo_rachas.json"))


def cargar_ligas():
    src = open("radar.py", encoding="utf-8").read()
    m = re.search(r"^LIGAS = (\{.*?^\})", src, re.S | re.M)
    return ast.literal_eval(m.group(1))


def sig(z):
    return 1 / (1 + math.exp(-z))


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def calibrar(p, cal):
    if p <= cal[0][0]:
        return cal[0][1]
    for (x0, y0), (x1, y1) in zip(cal, cal[1:]):
        if p <= x1:
            return y0 + (y1 - y0) * (p - x0) / (x1 - x0 or 1)
    return cal[-1][1]


def prob(h, base, M):
    s = 0
    while s < len(h) and h[-1 - s]:
        s += 1
    f = [logit(base), min(s, 10) / 10,
         sum(h[-5:]) / len(h[-5:]), sum(h[-10:]) / len(h[-10:]),
         sum(h[-20:]) / len(h[-20:])]
    z = M["inter"] + sum(a * b for a, b in zip(M["coef"], f))
    return calibrar(sig(z), M["cal"])


def nivel(base):
    if base <= 0.30:
        return "dificil", 5, 5, 6
    if base <= 0.50:
        return "medio", 6, 6, 7
    return "facil", 8, 9, 10


def evaluar(h, base):
    """h: lista 0/1 cronologica. Devuelve (viva, patron, nivel) o None."""
    lvl, minviva, k, w = nivel(base)
    s = 0
    while s < len(h) and h[-1 - s]:
        s += 1
    patron = None
    if len(h) >= w and sum(h[-w:]) >= k and sum(h[-w:]) < w:
        patron = "%d/%d" % (sum(h[-w:]), w)
    if s >= minviva or patron:
        return s, patron, lvl
    return None


def frio(h, s, patron):
    w = max(s, int(patron.split("/")[1]) if patron else 0)
    ant = h[-(w + 12):-w] if len(h) > w else []
    if len(ant) >= 8 and sum(ant) / len(ant) < 0.40:
        return True
    return False


# ---------------- calendario
ligas = cargar_ligas()
hoy = date.today()
rango = {"from": str(hoy), "to": str(hoy + timedelta(days=DIAS))}
fixtures = []
for lid, (pais, liga) in ligas.items():
    fx = api("/fixtures", league=lid, season=TEMP, **rango) or []
    for x in fx:
        if x["fixture"]["status"]["short"] != "NS":
            continue
        dt = datetime.fromisoformat(x["fixture"]["date"]).astimezone(MAD)
        if dt < datetime.now(MAD) - timedelta(minutes=5):
            continue
        fixtures.append({
            "fid": x["fixture"]["id"], "lid": lid, "pais": pais, "liga": liga,
            "dt": dt, "h": x["teams"]["home"], "a": x["teams"]["away"]})
fixtures.sort(key=lambda f: f["dt"])
print("partidos:", len(fixtures))

# ---------------- cuotas ya calculadas por el radar
cuo = {}
try:
    rd = json.load(open("radar-data.json"))
    for day in rd.get("days", []):
        for c in day.get("candidatos", []):
            if not c.get("cuotas"):
                continue
            if c.get("tipo") == "jugador":
                k = ("j", c["fixture"], c["pid"], c["mercado"], int(c["linea"]))
            elif c.get("tipo") == "equipo" and c.get("sentido") == "over":
                k = ("e", c["fixture"], c["tid"], c["mercado"], int(c["linea"] + 0.5))
            else:
                continue
            cuo[k] = c["cuotas"]
except Exception as e:
    print("sin cuotas del radar:", e)

# todas las cuotas de las casas (las guardan props.py y radar.py), no solo las del radar
for fn_, tp_ in (("cuotas_j.json", "j"), ("cuotas_e.json", "e")):
    try:
        for fid_, d_ in json.load(open(fn_)).items():
            for k_, q_ in d_.items():
                st_, idx_, n_ = k_.split("|")
                cs_ = [{"b": b_, "c": c_} for b_, c_ in q_.items() if c_ and c_ > 1]
                if cs_:
                    cuo[(tp_, int(fid_), int(idx_), st_, int(n_))] = cs_
    except Exception as e_:
        print("sin", fn_, repr(e_)[:60])

MJ = MOD["jug"]
ME = MOD["eq"]
STATS_J = ["sot", "shots", "drawn", "tk", "goals"]
STATS_E = ["corners", "cards", "shots", "sot", "fouls"]
memo_j = {}
memo_e = {}
items = []


def mejor(cs):
    if not cs:
        return None, None
    m = max(cs, key=lambda x: x["c"])
    return m, m["c"]


def hist_j(tid):
    if tid not in memo_j:
        memo_j[tid] = rjug.hist_jug(tid)[0]
    return memo_j[tid]


def hist_e(tid):
    if tid not in memo_e:
        memo_e[tid] = rmodelo.historial(tid)
    return memo_e[tid]


for f in fixtures:
    if agotado():
        print("presupuesto de API agotado, se corta")
        break
    base_f = {
        "fixture": f["fid"], "hid": f["h"]["id"], "aid": f["a"]["id"], "lid": f["lid"], "pais": f["pais"], "liga": f["liga"],
        "dia": f["dt"].strftime("%Y-%m-%d"), "hora": f["dt"].strftime("%d/%m %H:%M"),
        "ts": int(f["dt"].timestamp()),
        "local": f["h"]["name"], "visitante": f["a"]["name"]}
    bj = {}
    try:
        for i in api("/injuries", fixture=f["fid"]) or []:
            p = i.get("player") or {}
            if p.get("id") is not None:
                bj[p["id"]] = (i.get("player") or {}).get("type") or ""
    except Exception:
        pass
    for lado, eq in (("home", f["h"]), ("away", f["a"])):
        tid = eq["id"]
        es_local = lado == "home"
        # ---- jugadores
        try:
            jug = hist_j(tid)
            sq = rjug.plantilla(tid)
        except Exception as e:
            print("fallo jugadores", eq["name"], repr(e)[:80])
            jug, sq = {}, {}
        for pid, e in jug.items():
            if pid is None or pid < 0 or e.get("pos") == "G":
                continue
            if sq and str(pid) not in sq:
                continue
            tipo_baja = bj.get(pid)
            if tipo_baja and "missing" in tipo_baja.lower():
                continue
            g = e["g"]
            ap = [x for x in g if (x.get("min") or 0) > 0][-5:]
            if len(ap) < 3 or sum(1 for x in ap if (x.get("min") or 0) >= 60) < 3:
                continue
            val = [x for x in g if rjug.calif(x)]
            if len(val) < 10:
                continue
            val = val[-20:]
            for st in STATS_J:
                vals = [(x.get(st) or 0) for x in val]
                mejor_n = None
                for n in (1, 2, 3, 4):
                    b = MJ["base"].get("%s%d" % (st, n))
                    if b is None:
                        continue
                    h = [1 if v >= n else 0 for v in vals]
                    r = evaluar(h, b)
                    if r:
                        mejor_n = (n, b, h, r)
                if not mejor_n:
                    continue
                n, b, h, (s, patron, lvl) = mejor_n
                p = prob(h, b, MJ)
                cs = cuo.get(("j", f["fid"], pid, st, n)) or []
                m, cm = mejor(cs)
                it = dict(base_f)
                it.update({
                    "tipo": "jugador", "tid": tid, "equipo": eq["name"], "pid": pid,
                    "nombre": e["n"], "pos": e.get("pos"), "num": (sq.get(str(pid)) or {}).get("num"),
                    "mercado": st, "n": n, "viva": s, "patron": patron, "nivel": lvl,
                    "hist": h[-12:], "vals": vals[-12:], "base": round(b, 3),
                    "prob": round(p, 3), "justa": round(1 / p, 2),
                    "cuotas": cs, "mejor": cm, "casa": m["b"] if m else None,
                    "ev": round(p * cm - 1, 3) if cm else None,
                    "frio": frio(h, s, patron), "duda": tipo_baja or None,
                    "local_eq": es_local})
                items.append(it)
        # ---- equipos
        try:
            hs = hist_e(tid)
        except Exception as e:
            print("fallo equipo", eq["name"], repr(e)[:80])
            hs = []
        if len(hs) >= 10:
            for st in STATS_E:
                vals = [x["pro"].get(st) for x in hs]
                vals = [v for v in vals if v is not None]
                if len(vals) < 10:
                    continue
                best = None
                for k, b in ME["base"].items():
                    m_ = re.match(r"([a-z]+)(\d+)$", k)
                    if not m_ or m_.group(1) != st:
                        continue
                    n = int(m_.group(2))
                    h = [1 if v >= n else 0 for v in vals]
                    r = evaluar(h, b)
                    if r and (best is None or n > best[0]):
                        best = (n, b, h, r)
                if not best:
                    continue
                n, b, h, (s, patron, lvl) = best
                p = prob(h, b, ME)
                cs = cuo.get(("e", f["fid"], tid, st, n)) or []
                m, cm = mejor(cs)
                it = dict(base_f)
                it.update({
                    "tipo": "equipo", "tid": tid, "equipo": eq["name"],
                    "nombre": eq["name"], "mercado": st, "n": n, "viva": s,
                    "patron": patron, "nivel": lvl, "hist": h[-12:],
                    "vals": vals[-12:], "base": round(b, 3), "prob": round(p, 3),
                    "justa": round(1 / p, 2), "cuotas": cs, "mejor": cm,
                    "casa": m["b"] if m else None,
                    "ev": round(p * cm - 1, 3) if cm else None,
                    "frio": frio(h, s, patron), "local_eq": es_local})
                items.append(it)

out = {"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"),
       "n_partidos": len(fixtures), "items": items}
json.dump(out, open("rachas.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("rachas:", len(items), "(jugadores", sum(1 for i in items if i["tipo"] == "jugador"),
      ", equipos", sum(1 for i in items if i["tipo"] == "equipo"), ") peticiones API:", gasto[0])
