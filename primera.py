"""Primera parte (EN PRUEBAS, solo administrador): Racha y Radar de goles, corners y tarjetas de la 1a parte.
Lo llama radar.py al terminar, con las cuotas que ya ha leido: no hace ninguna peticion y no usa proxy.
Lee mitades.json.gz (historial por mitades) y modelo_1a.json (coeficientes) y escribe:
  primera.json           lo que se ve en la app
  primera_registro.json  cada suceso con cuota y su resultado, para saber si acierta
No toca radar-data.json, rachas.json, historial.json ni la calibracion."""
import gzip
import json
import math
import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from rmodelo import analizar, analizar_total

MAD = ZoneInfo("Europe/Madrid")
MIN_CUOTA = 1.40
MIN_HIST = 10
IDX = {"corners1": 0}
NOM = {"goals1": "goles en la 1ª parte", "corners1": "córners en la 1ª parte", "cards1": "tarjetas en la 1ª parte"}
# (los corners totales de la 1a parte no estan: con partidos ya jugados el modelo no mejoraba a la media)
RADAR = {("eq", "goals1"), ("eq", "corners1"), ("eq", "cards1"), ("tot", "goals1"), ("tot", "cards1")}


def lgt(p):
    return math.log(p / (1 - p))


def stats_1a(r, t):
    """Datos de la 1a parte de un equipo en un partido. Lo que la API no da, no se pone."""
    e = r["e"].get(str(t))
    if not e or not e[0]:
        return {}
    d = {k: e[0][i] for k, i in IDX.items() if e[0][i] is not None}
    if e[0][6] is not None:
        d["cards1"] = e[0][6] + (e[0][7] or 0)
    return d


def valido(r):
    return bool(r.get("ok") and r.get("g1") and None not in r["g1"])


def lados(r):
    a, b = stats_1a(r, r["h"]), stats_1a(r, r["a"])
    a["goals1"], b["goals1"] = r["g1"]
    if a.get("corners1") == 0 and b.get("corners1") == 0:     # 0-0 en corners: igual que rmodelo, no se fia
        a.pop("corners1")
        b.pop("corners1")
    return a, b


def historiales(p):
    """Ultimos 20 partidos de cada equipo, del mas antiguo al mas reciente."""
    H = {}
    for fid, r in sorted(p.items(), key=lambda kv: (kv[1]["f"], kv[0])):
        if not valido(r):
            continue
        a, b = lados(r)
        H.setdefault(r["h"], []).append({"local": True, "pro": a, "contra": b, "fe": r["f"]})
        H.setdefault(r["a"], []).append({"local": False, "pro": b, "contra": a, "fe": r["f"]})
    return {t: h[-20:] for t, h in H.items()}


def propios(h, st):
    return [x["pro"][st] for x in h if st in x["pro"]]


def concedidos(h, st):
    return [x["contra"][st] for x in h if st in x["contra"]]


def totales(h, st):
    return [x["pro"][st] + x["contra"][st] for x in h if st in x["pro"] and st in x["contra"]]


def prob(M, kind, st, ln, A, C, es_local):
    """Probabilidad de superar la linea. A y C: valores pasados (equipo y concedidos por el rival; o totales de cada uno)."""
    m = M["%s|%s" % (kind, st)]
    b = m["base"].get(str(ln))
    if b is None or len(A) < MIN_HIST or len(C) < MIN_HIST:
        return None

    def enc(v):
        return lgt((sum(1 for i in v if i > ln) + 6 * b) / (len(v) + 6)) - lgt(b)
    w = m["coef"]
    z = w[0] + w[1] * lgt(b) + w[2] * enc(A) + w[3] * enc(C) + w[4] * (1.0 if es_local and kind == "eq" else 0.0)
    return 1 / (1 + math.exp(-z))


# ---- reglas de la pestaña Racha (las mismas que rachas.py, que no se puede importar porque se ejecuta entero)
def nivel(base):
    if base <= 0.30:
        return "dificil", 5, 5, 6
    if base <= 0.50:
        return "medio", 6, 6, 7
    return "facil", 8, 9, 10


def evaluar(h, base):
    lvl, minviva, k, w = nivel(base)
    s = 0
    while s < len(h) and h[-1 - s]:
        s += 1
    patron = None
    if len(h) >= w and k <= sum(h[-w:]) < w:
        patron = "%d/%d" % (sum(h[-w:]), w)
        thr = min(k / w, 0.85)
        for n in range(w, len(h) + 1):
            a = sum(h[-n:])
            if a < n and a / n >= thr - 1e-9:
                patron = "%d/%d" % (a, n)
    if s >= minviva or patron:
        return s, patron, lvl
    return None


def frio(h, s, patron):
    w = max(s, int(patron.split("/")[1]) if patron else 0)
    ant = h[-(w + 12):-w] if len(h) > w else []
    return len(ant) >= 8 and sum(ant) / len(ant) < 0.40


def con_cuota(it, p, q):
    cs = [{"b": b, "c": c} for b, c in sorted((q or {}).items(), key=lambda t: -t[1])]
    it.update({"prob": round(p, 3), "justa": round(1 / p, 2), "cuotas": cs, "mejor": cs[0]["c"] if cs else None,
               "casa": cs[0]["b"] if cs else None, "ev": round(p * cs[0]["c"] - 1, 3) if cs else None})
    return it


def coma(n):
    return str(n).replace(".", ",")


def rachas(M, partidos, C1, H):
    out = []
    for f in partidos:
        for lado, eq, riv in (("home", f["h"], f["a"]), ("away", f["a"], f["h"])):
            hs, hr = H.get(eq["id"], []), H.get(riv["id"], [])
            for st in NOM:
                vals, con = propios(hs, st), concedidos(hr, st)
                mejor = None
                for k in sorted(M["eq|" + st]["base"], key=float):
                    ln = float(k)
                    p = prob(M, "eq", st, ln, vals, con, lado == "home")
                    if p is None:
                        continue
                    h = [1 if v > ln else 0 for v in vals]
                    r = evaluar(h, M["eq|" + st]["base"][k])
                    if r:
                        mejor = (ln, h, r, p)
                if not mejor:
                    continue
                ln, h, (s, patron, lvl), p = mejor
                it = dict(f["m"])
                it.update({"tipo": "equipo", "tid": eq["id"], "equipo": eq["name"], "nombre": eq["name"], "mercado": st,
                           "n": int(ln + 0.5), "linea": ln, "sentido": "over", "viva": s, "patron": patron, "nivel": lvl,
                           "hist": h, "vals": vals, "frio": frio(h, s, patron), "local_eq": lado == "home", "pruebas": True})
                out.append(con_cuota(it, p, C1.get(f["m"]["fixture"], {}).get(("eq", st, lado, ln, "over"))))
    return out


def radar(M, partidos, C1, H):
    out = []
    for f in partidos:
        hl, hv = H.get(f["h"]["id"], []), H.get(f["a"]["id"], [])
        for (kind, st, lado, ln, sent), q in sorted(C1.get(f["m"]["fixture"], {}).items(), key=lambda kv: str(kv[0])):
            if (kind, st) not in RADAR or not q or max(q.values()) < MIN_CUOTA:
                continue
            es_l = lado == "home"
            if kind == "eq":
                eq, h, ho = (f["h"], hl, hv) if es_l else (f["a"], hv, hl)
                r = analizar(h, ho, st, ln, es_l, sent)
                A, C = propios(h, st), concedidos(ho, st)
                filas = [(eq["name"], A)]
                nombre = eq["name"]
            else:
                eq = None
                r = analizar_total(hl, hv, st, ln, sent)
                A, C = totales(hl, st), totales(hv, st)
                filas = [("Partidos de " + f["h"]["name"], A), ("Partidos de " + f["a"]["name"], C)]
                nombre = "Total del partido"
            if r is None:
                continue
            p = prob(M, kind, st, ln, A, C, es_l)
            if p is None:
                continue
            if sent == "under":
                p = 1 - p
            tb = [["L20", r["l20"]], ["L10", r["l10"]],
                  ["Local / visitante" if kind == "tot" else "Como " + ("local" if es_l else "visitante"), r["cond"]]]
            if r.get("rival"):
                tb.append(["Lo que permite el rival", r["rival"]])
            it = dict(f["m"])
            it.update({"tipo": "equipo" if eq else "total", "tid": eq["id"] if eq else None, "equipo": nombre, "nombre": nombre,
                       "mercado": st, "linea": ln, "sentido": sent, "lado": lado,
                       "txt": ("Más de " if sent == "over" else "Menos de ") + coma(ln) + " " + NOM[st], "tb": tb,
                       "series": [{"t": t, "vals": v, "hist": [int((x > ln) == (sent == "over")) for x in v]} for t, v in filas],
                       "nivel": "medio", "pruebas": True})
            out.append(con_cuota(it, p, q))
    return out


def registrar(items, tipo, reg, ahora):
    """Guarda cada suceso con cuota: la probabilidad de la ultima pasada antes del partido y la cuota maxima detectada."""
    for it in items:
        if not it["mejor"] or it["ts"] <= ahora:
            continue
        k = "%s|%s|%s|%s|%s|%s" % (tipo, it["fixture"], it["tid"] or "tot", it["mercado"], it["linea"], it["sentido"])
        v = reg.setdefault(k, {"e": "pendiente", "c": 0})
        if v["e"] != "pendiente":
            continue
        v.update({"ts": it["ts"], "dia": it["dia"], "liga": it["liga"], "par": it["local"] + " - " + it["visitante"],
                  "eq": it["equipo"], "p": it["prob"], "t": tipo, "tid": it["tid"], "st": it["mercado"], "ln": it["linea"],
                  "s": it["sentido"], "fid": it["fixture"]})
        if it["mejor"] > v["c"]:
            v["c"], v["b"] = it["mejor"], it["casa"]


def resolver(reg, p, ahora):
    """Resultado real, del historial por mitades. Sin dato de la API a los 7 dias: nula (nunca se rellena)."""
    n = 0
    for v in reg.values():
        if v["e"] != "pendiente" or v["ts"] > ahora - 3 * 3600:
            continue
        r = p.get(str(v["fid"]))
        val = None
        if r and valido(r):
            a, b = lados(r)
            if v["tid"] is None:
                if v["st"] in a and v["st"] in b:
                    val = a[v["st"]] + b[v["st"]]
            elif v["tid"] in (r["h"], r["a"]):
                val = (a if v["tid"] == r["h"] else b).get(v["st"])
        if val is not None:
            v["v"] = val
            v["e"] = "ganada" if (val > v["ln"]) == (v["s"] == "over") else "perdida"
            n += 1
        elif v["ts"] < ahora - 7 * 86400:
            v["e"] = "nula"
    return n


def resumen(reg):
    out = []
    for t in ("radar", "racha"):
        for st in [None] + list(NOM):
            L = [v for v in reg.values() if v["t"] == t and (st is None or v["st"] == st)]
            R = [v for v in L if v["e"] in ("ganada", "perdida")]
            g = [v for v in R if v["e"] == "ganada"]
            P = [v for v in R if v["p"] * v["c"] > 1]
            out.append({"t": t, "st": st, "pend": sum(v["e"] == "pendiente" for v in L), "n": len(R), "g": len(g),
                        "prev": round(sum(v["p"] for v in R), 2),
                        "nev": len(P), "bev": round(sum(v["c"] - 1 if v["e"] == "ganada" else -1 for v in P), 2)})
    return out


def escribir(f, d):
    json.dump(d, open(f + ".tmp", "w"), ensure_ascii=False, separators=(",", ":"))
    os.replace(f + ".tmp", f)


def main(partidos, C1):
    """partidos: [{"m": datos del partido, "h": {"id","name"}, "a": {...}}]"""
    with gzip.open("mitades.json.gz", "rt", encoding="utf-8") as f:
        mit = json.load(f)
    M = json.load(open("modelo_1a.json"))
    ahora = time.time()
    H = historiales(mit["p"])
    ra, rd = rachas(M, partidos, C1, H), radar(M, partidos, C1, H)
    reg = json.load(open("primera_registro.json")) if os.path.exists("primera_registro.json") else {}
    registrar(rd, "radar", reg, ahora)
    registrar(ra, "racha", reg, ahora)
    n = resolver(reg, mit["p"], ahora)
    escribir("primera_registro.json", reg)
    escribir("primera.json", {"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "historial": mit["actualizado"],
                              "radar": rd, "racha": ra, "resumen": resumen(reg)})
    print("1a parte EN PRUEBAS | radar", len(rd), "| rachas", len(ra), "(con cuota", str(sum(1 for i in ra if i["mejor"])) + ")",
          "| registro", len(reg), "| resueltos ahora", n, "| historial del", mit["actualizado"])
