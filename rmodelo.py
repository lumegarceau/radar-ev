import json
import os
from datetime import date, timedelta
from rcommon import api, agotado

CORTE = str(date.today() - timedelta(days=5))
STATS = {
    "Corner Kicks": "corners",
    "Fouls": "fouls",
    "Total Shots": "shots",
    "Shots on Goal": "sot",
    "Yellow Cards": "yc",
    "Red Cards": "rc",
    "Offsides": "offsides",
}
SIN_NULO = ("corners", "fouls", "shots", "offsides")
REFRESCOS = [0]
MAX_REFRESCOS = int(os.environ.get("MAX_REFRESCOS_STATS", "150"))


def stats(fid, viejo):
    f = "cache/s" + str(fid) + ".json"
    ant = None
    if os.path.exists(f):
        ant = json.load(open(f))
        # "_o": ya se pidieron tambien los fueras de juego. Los ficheros antiguos
        # no los tienen: se vuelven a pedir poco a poco (maximo por pasada).
        if ant.get("_o") or REFRESCOS[0] >= MAX_REFRESCOS or agotado():
            return {k: v for k, v in ant.items() if k != "_o"}
        REFRESCOS[0] += 1
    r = api("/fixtures/statistics", fixture=fid)
    if r is None:
        return {k: v for k, v in (ant or {}).items() if k != "_o"}
    d = {}
    for t in r:
        e = {}
        for s in t["statistics"]:
            k = STATS.get(s["type"])
            if not k:
                continue
            v = s["value"]
            if v is None:
                if k in SIN_NULO:
                    continue
                v = 0
            e[k] = v
        if "yc" in e:
            e["cards"] = e["yc"] + e.get("rc", 0)
        d[str(t["team"]["id"])] = e
    if len(d) == 2 or viejo:
        d2 = dict(d)
        d2["_o"] = 1
        json.dump(d2, open(f, "w"))
    return d


def amistoso(x):
    n = str((x.get("league") or {}).get("name") or "").lower()
    return "friendl" in n or "amistos" in n


def historial(tid):
    out = []
    lista = api("/fixtures", team=tid, last=40) or []
    lista = sorted(lista, key=lambda x: x["fixture"]["date"])
    for x in reversed(lista):
        if len(out) >= 20:
            break
        est = x["fixture"]["status"]["short"]
        if est not in ("FT", "AET", "PEN"):
            continue
        if amistoso(x):
            continue
        h = x["teams"]["home"]["id"]
        a = x["teams"]["away"]["id"]
        viejo = x["fixture"]["date"][:10] < CORTE
        c = stats(x["fixture"]["id"], viejo)
        es_h = h == tid
        rival = a
        if not es_h:
            rival = h
        if str(tid) not in c or str(rival) not in c:
            continue
        gh = x["goals"]["home"]
        ga = x["goals"]["away"]
        if gh is None or ga is None:
            continue
        pro = dict(c[str(tid)])
        con = dict(c[str(rival)])
        for k in SIN_NULO:
            if pro.get(k) == 0 and con.get(k) == 0:
                pro.pop(k, None)
                con.pop(k, None)
        pro["goals"] = gh if es_h else ga
        con["goals"] = ga if es_h else gh
        ht = (x.get("score") or {}).get("halftime") or {}
        if ht.get("home") is not None and ht.get("away") is not None:   # goles al descanso (viene en la misma peticion)
            pro["goals1"] = ht["home"] if es_h else ht["away"]
            con["goals1"] = ht["away"] if es_h else ht["home"]
        rname = x["teams"]["away" if es_h else "home"].get("name") or ""
        out.append({"local": es_h, "pro": pro, "contra": con, "rv": rname,
                    "fe": x["fixture"]["date"][:10], "ri": rival})
    out.reverse()
    if agotado():
        return []
    return out


def tasa(vals, linea, sentido):
    if sentido == "under":
        return sum(1 for v in vals if v < linea)
    return sum(1 for v in vals if v > linea)


def mezcla(hits, n, hc, nc):
    p = hits / n
    if nc:
        w = nc / (nc + 10)
        p = (1 - w) * p + w * hc / nc
    return p


def analizar(h, hr, stat, linea, es_local, sentido="over"):
    a = [(x["local"], x["pro"][stat]) for x in h if stat in x["pro"]]
    b = [x["contra"][stat] for x in hr if stat in x["contra"]]
    n = len(a)
    nr = len(b)
    if n < 14 or nr < 10:
        return None
    hits = tasa([v for _, v in a], linea, sentido)
    umbral = 0.75 if sentido == "under" else 0.7
    if hits < umbral * n:
        return None
    ult = [v for _, v in a][-10:]
    h10 = tasa(ult, linea, sentido)
    if len(ult) < 10 or h10 < 7:
        return None
    cond = [v for lc, v in a if lc == es_local][-10:]
    nc = len(cond)
    hc = tasa(cond, linea, sentido)
    if nc and hc < 0.7 * nc:
        return None
    p = mezcla(hits, n, hc, nc)
    r20 = tasa(b, linea, sentido)
    r10 = tasa(b[-10:], linea, sentido)
    # En fueras de juego manda la linea defensiva del rival (si adelanta la defensa,
    # provoca muchos): su peso es casi el doble que en el resto de mercados.
    wr = 0.45 if stat == "offsides" else 0.25
    if 5 <= r10 <= 7:
        wr = 0.30 if stat == "offsides" else 0.15
    pf = (1 - wr) * p + wr * r20 / nr
    return {
        "n": n,
        "hits": hits,
        "l20": str(hits) + "/" + str(n),
        "l10": str(h10) + "/" + str(len(ult)),
        "cond": str(hc) + "/" + str(nc),
        "rival": str(r20) + "/" + str(nr),
        "prob": round(pf, 3),
    }


def tot_vals(h, stat):
    out = []
    for x in h:
        if stat in x["pro"] and stat in x["contra"]:
            out.append((x["local"], x["pro"][stat] + x["contra"][stat]))
    return out


def analizar_total(hl, hv, stat, linea, sentido):
    a = tot_vals(hl, stat)
    b = tot_vals(hv, stat)
    if len(a) < 14 or len(b) < 14:
        return None
    ha = tasa([v for _, v in a], linea, sentido)
    hb = tasa([v for _, v in b], linea, sentido)
    if ha < 0.75 * len(a) or hb < 0.75 * len(b):
        return None
    ua = [v for _, v in a][-10:]
    ub = [v for _, v in b][-10:]
    h10a = tasa(ua, linea, sentido)
    h10b = tasa(ub, linea, sentido)
    if len(ua) < 10 or len(ub) < 10 or h10a < 7 or h10b < 7:
        return None
    ca = [v for lc, v in a if lc][-10:]
    cb = [v for lc, v in b if not lc][-10:]
    hca = tasa(ca, linea, sentido)
    hcb = tasa(cb, linea, sentido)
    if (ca and hca < 0.7 * len(ca)) or (cb and hcb < 0.7 * len(cb)):
        return None
    pa = mezcla(ha, len(a), hca, len(ca))
    pb = mezcla(hb, len(b), hcb, len(cb))
    l20 = "%d/%d y %d/%d" % (ha, len(a), hb, len(b))
    cond = "%d/%d y %d/%d" % (hca, len(ca), hcb, len(cb))
    l10 = "%d/10 y %d/10" % (h10a, h10b)
    return {
        "n": len(a),
        "hits": ha,
        "l20": l20,
        "l10": l10,
        "cond": cond,
        "rival": None,
        "prob": round((pa + pb) / 2, 3),
    }
# fin


def referencia(h, stat, linea, sentido, es_local, total=False):
    """Referencia L20 / L10 / L10 como local o visitante de una linea, sin los
    umbrales de analizar(). Solo informativa (registro de errores de cuota)."""
    try:
        if total:
            vals = [(x["local"], x["pro"][stat] + x["contra"][stat]) for x in h
                    if stat in x["pro"] and stat in x["contra"]]
        else:
            vals = [(x["local"], x["pro"][stat]) for x in h if stat in x["pro"]]
        if not vals:
            return None
        v = [a for _, a in vals]
        ult = v[-10:]
        cond = [a for lc, a in vals if lc == es_local][-10:]
        return {"l20": "%d/%d" % (tasa(v, linea, sentido), len(v)),
                "l10": "%d/%d" % (tasa(ult, linea, sentido), len(ult)),
                "cond": "%d/%d" % (tasa(cond, linea, sentido), len(cond)),
                "condTxt": "local" if es_local else "visitante"}
    except Exception:
        return None
