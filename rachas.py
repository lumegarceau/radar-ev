"""Rachas vivas de jugadores y equipos (no necesita cuotas).
Escribe rachas.json. Usa la cache de API-Football de props.py/radar.py."""
import ast
import json
import math
import os
import re
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import probradar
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


def prob(h, base, M, st=None):
    s = 0
    while s < len(h) and h[-1 - s]:
        s += 1
    f = [logit(base), min(s, 10) / 10,
         sum(h[-5:]) / len(h[-5:]), sum(h[-10:]) / len(h[-10:]),
         sum(h[-20:]) / len(h[-20:])]
    z = M["inter"] + sum(a * b for a, b in zip(M["coef"], f))
    p = calibrar(sig(z), M["cal"])
    aj = (M.get("aj") or {}).get(st)     # correccion propia del mercado, medida con partidos ya jugados
    return sig(aj[0] + aj[1] * logit(p)) if aj else p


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


def tramo(h, base, patron):
    """Mejor tramo reciente: el mas largo que termina en el ultimo partido
    y mantiene el porcentaje exigido del nivel (p.ej. 14/15 mejor que 9/10)."""
    if not patron:
        return patron
    lvl, minviva, k, w = nivel(base)
    thr = min(k / w, 0.85)
    mejor_ = None
    for L in range(w, len(h) + 1):
        a = sum(h[-L:])
        if a < L and a / L >= thr - 1e-9:
            mejor_ = "%d/%d" % (a, L)
    return mejor_ or patron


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

CUO_F = {}
for k_ in cuo:
    CUO_F.setdefault(k_[1], []).append(k_)

MJ = MOD["jug"]
ME = MOD["eq"]
STATS_J = ["sot", "shots", "drawn", "fouls", "tk", "goals"]
STATS_2 = ["fouls"]          # mercados que tambien ensenan el escalon de debajo
STATS_G = ["saves"]          # porteros: solo paradas
STATS_E = ["corners", "cards", "shots", "sot", "fouls", "goals", "offsides"]
memo_j = {}
memo_e = {}
items = []
procesados = []
PRAD = {}     # probabilidad del modelo del radar de cada apuesta con cuota (la usa h2h.py)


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


STATS_MAS = ["corners", "fouls", "cards", "offsides"]
MAS_BASE = 0.45     # proporcion tipica de partidos en que un equipo tiene MAS que el rival (sin contar empates)
MAS_MIN_COND, MAS_MIN_TOT, MAS_UMBRAL = 8, 12, 0.75
memo_odds = {}


def corners_1x2_lado(fid, lado):
    """Cuotas de 'Corners 1x2' (gana local / gana visitante en corners): [{'b':casa,'c':cuota}]."""
    import rvalue as rv
    if fid not in memo_odds:
        try:
            memo_odds[fid] = api("/odds", fixture=fid) or []
        except Exception:
            memo_odds[fid] = []
    out = {}
    for o in memo_odds[fid]:
        for bk in o.get("bookmakers", []):
            casa = rv.canon(bk.get("name", ""))
            if not casa:      # solo casas que operan en Espana (Marathonbet, Pinnacle... fuera)
                continue
            for b in bk.get("bets", []):
                if b.get("name") != "Corners 1x2":
                    continue
                for v in b.get("values", []):
                    if str(v.get("value", "")).lower() != lado:
                        continue
                    try:
                        c = float(v["odd"])
                    except Exception:
                        continue
                    if c > out.get(casa, 0):
                        out[casa] = c
    return [{"b": b_, "c": c_} for b_, c_ in out.items()]


def racha_mas(hs, st, es_local):
    """'Mas que el rival': lista 0/1 (1 = el equipo tuvo MAS que su rival).
    Vale si como local/visitante (ultimos 12) o en total (ultimos 20) llega al umbral."""
    rows = [x for x in hs if st in x["pro"] and st in x["contra"]]

    def pack(r):
        return ([1 if x["pro"][st] > x["contra"][st] else 0 for x in r],
                [x["pro"][st] for x in r], [x["contra"][st] for x in r])
    hc, pc_, cc = pack([x for x in rows if x["local"] == es_local][-12:])
    ht, pt, ct = pack(rows[-20:])

    def bayes(h):
        return (sum(h) + MAS_BASE * 6) / (len(h) + 6)
    ok_c = len(hc) >= MAS_MIN_COND and sum(hc) / len(hc) >= MAS_UMBRAL
    ok_t = len(ht) >= MAS_MIN_TOT and sum(ht) / len(ht) >= MAS_UMBRAL
    if ok_c:
        h, pv, cv, txt = hc, pc_, cc, ("local" if es_local else "visitante")
    elif ok_t:
        h, pv, cv, txt = ht, pt, ct, None
    else:
        return None
    return h, pv, cv, txt, (bayes(hc) + bayes(ht)) / 2


for f in fixtures:
    if agotado():
        print("presupuesto de API agotado, se corta")
        break
    procesados.append(f["fid"])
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
            if pid is None or pid < 0:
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
            todos = val
            for st in (STATS_G if e.get("pos") == "G" else STATS_J):
                # remates: los partidos en los que faltan los bloqueados no cuentan
                val = [x for x in todos if st != "shots" or x.get(st) is not None][-20:]
                if len(val) < 10:
                    continue
                vals = [(x.get(st) or 0) for x in val]
                pasan = []
                for n in (1, 2, 3, 4, 5):
                    b = MJ["base"].get("%s%d" % (st, n))
                    if b is None:
                        continue
                    h = [1 if v >= n else 0 for v in vals]
                    r = evaluar(h, b)
                    if r:
                        pasan.append((n, b, h, r))
                # Sale el escalon mas alto. En faltas cometidas, tambien el de debajo si va por racha viva
                # (si no, un 2+ con 5/6 taparia un 1+ con 10 seguidos).
                salen = pasan[-1:]
                if st in STATS_2:
                    salen = [z for z in pasan[:-1] if z[3][0] >= nivel(z[1])[1]] + salen
                for n, b, h, (s, patron, lvl) in salen:
                    p = prob(h, b, MJ, st)
                    cs = cuo.get(("j", f["fid"], pid, st, n)) or []
                    m, cm = mejor(cs)
                    # Una sola casa con cuota muy superior a la justa: casi seguro es otro jugador (mismo nombre)
                    if cm and len(cs) == 1 and cm * p > 2.5:
                        cs, m, cm = [], None, None
                    it = dict(base_f)
                    it.update({
                        "tipo": "jugador", "tid": tid, "equipo": eq["name"], "pid": pid,
                        "nombre": e["n"], "pos": e.get("pos"), "num": (sq.get(str(pid)) or {}).get("num"),
                        "mercado": st, "n": n, "viva": s, "patron": tramo(h, b, patron), "nivel": lvl,
                        "hist": h[-20:], "vals": vals[-20:], "base": round(b, 3),
                        "prob": round(p, 3), "justa": round(1 / p, 2),
                        "cuotas": cs, "mejor": cm, "casa": m["b"] if m else None,
                        "ev": round(p * cm - 1, 3) if cm else None,
                        "frio": frio(h, s, patron), "duda": tipo_baja or None,
                        "local_eq": es_local})
                    try:
                        probradar.pon(it, probradar.jug(g, st, n, es_local))
                    except Exception as e_pr:
                        print("prob radar fallo", repr(e_pr)[:60])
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
                p = prob(h, b, ME, st)
                cs = cuo.get(("e", f["fid"], tid, st, n)) or []
                m, cm = mejor(cs)
                it = dict(base_f)
                it.update({
                    "tipo": "equipo", "tid": tid, "equipo": eq["name"],
                    "nombre": eq["name"], "mercado": st, "n": n, "viva": s,
                    "patron": tramo(h, b, patron), "nivel": lvl, "hist": h[-20:],
                    "vals": vals[-20:], "base": round(b, 3), "prob": round(p, 3),
                    "justa": round(1 / p, 2), "cuotas": cs, "mejor": cm,
                    "casa": m["b"] if m else None,
                    "ev": round(p * cm - 1, 3) if cm else None,
                    "frio": frio(h, s, patron), "local_eq": es_local})
                try:
                    hr = hist_e((f["a"] if es_local else f["h"])["id"])
                    probradar.pon(it, probradar.eq(hs, hr, st, n, es_local))
                except Exception as e_pr:
                    print("prob radar fallo", repr(e_pr)[:60])
                items.append(it)

            # ---- MAYOR NUMERO: mas corners/faltas/tarjetas/fueras de juego que el rival
            for st in STATS_MAS:
                try:
                    rm = racha_mas(hs, st, es_local)
                except Exception as e_m:
                    print("mas rival fallo", repr(e_m)[:60])
                    rm = None
                if not rm:
                    continue
                h, pv, cv, txt, p = rm
                viva = 0
                while viva < len(h) and h[-1 - viva]:
                    viva += 1
                cs = corners_1x2_lado(f["fid"], lado) if st == "corners" else []
                m, cm = mejor(cs)
                it = dict(base_f)
                it.update({
                    "tipo": "equipo", "tid": tid, "rid": (f["a"] if es_local else f["h"])["id"],
                    "equipo": eq["name"], "nombre": eq["name"], "mercado": "mas_" + st, "n": 0, "mas": 1,
                    "viva": viva, "patron": "%d/%d" % (sum(h), len(h)), "condTxt": txt, "nivel": "medio",
                    "hist": h, "vals": pv, "rival": cv, "base": MAS_BASE, "prob": round(p, 3), "justa": round(1 / p, 2),
                    "cuotas": cs, "mejor": cm, "casa": m["b"] if m else None,
                    "ev": round(p * cm - 1, 3) if cm else None, "frio": False, "local_eq": es_local})
                if cs:
                    it["pr"] = p        # el radar usa esta misma probabilidad
                items.append(it)

    # ---- probabilidad del radar de todas las apuestas con cuota de este partido (para H2H)
    try:
        for tp_, fid_, idx_, st_, n_ in CUO_F.get(f["fid"], []):
            for es_l_, eq_, ri_ in ((True, f["h"], f["a"]), (False, f["a"], f["h"])):
                if tp_ == "j":
                    e_ = hist_j(eq_["id"]).get(idx_)
                    r_ = probradar.jug(e_["g"], st_, n_, es_l_) if e_ else None
                    k_ = "j|%d|%d|%s|%s|%d" % (fid_, eq_["id"], idx_, st_, n_)
                elif idx_ == eq_["id"]:
                    r_ = probradar.eq(hist_e(idx_), hist_e(ri_["id"]), st_, n_, es_l_)
                    k_ = "e|%d|%d|%s|%s|%d" % (fid_, idx_, idx_, st_, n_)
                else:
                    continue
                if r_:
                    PRAD[k_] = r_
        for es_l_, eq_ in ((True, f["h"]), (False, f["a"])):
            r_ = probradar.mas(hist_e(eq_["id"]), "corners", es_l_)
            if r_:
                PRAD["m|%d|%d|corners" % (f["fid"], eq_["id"])] = r_
    except Exception as e_pr:
        print("tabla prob radar fallo", repr(e_pr)[:80])


def alineacion(fid):
    f = "cache/L" + str(fid) + ".json"
    if os.path.exists(f):
        return json.load(open(f))
    r = api("/fixtures/lineups", fixture=fid)
    if not r:
        return None
    d = {"xi": {}, "sub": {}, "n": {}}
    for t in r:
        tid = str(t["team"]["id"])
        xi = t.get("startXI") or []
        sb = t.get("substitutes") or []
        d["xi"][tid] = [p["player"]["id"] for p in xi]
        d["sub"][tid] = [p["player"]["id"] for p in sb]
        for p in xi + sb:
            d["n"][str(p["player"]["id"])] = p["player"]["name"]
    if not (len(d["xi"]) == 2 and all(d["xi"].values())):
        return None
    json.dump(d, open(f, "w"))
    return d

probradar.guardar(PRAD)
print("prob radar: rachas con dato %d de %d | tabla para H2H: %d apuestas" % (
    sum(1 for i_ in items if i_.get("pr") is not None), sum(1 for i_ in items if not i_.get("mas")), len(PRAD)))

# ---------------- archivo y correccion de las rachas ya jugadas
ARCH = {}
try:
    ARCH = json.load(open("rachas_archivo.json"))
except Exception:
    pass
completos = set(procesados[:-1] if agotado() and procesados else procesados)
ARCH = {k: v for k, v in ARCH.items() if v["fixture"] not in completos}
for it in items:
    k = "%s|%s|%s|%s|%s" % (it["fixture"], it["tipo"], it.get("pid") or it["tid"], it["mercado"], it["n"])
    ARCH[k] = it
ahora_ts = datetime.now(MAD).timestamp()
ARCH = {k: v for k, v in ARCH.items() if ahora_ts - v["ts"] < 10 * 86400}
# La correccion tiene su propio presupuesto de peticiones y de tiempo: antes se gastaba todo
# generando las rachas y nunca se llegaba a corregir.
import rcommon
rcommon.LIMITE = gasto[0] + 300
rcommon.t0 = time.time()
# Una sola vez: las de jugadores corregidas con la logica antigua (sin mirar el once inicial) se
# vuelven a corregir.
for v in ARCH.values():
    if v["tipo"] == "jugador" and "res" in v and v["res"].get("v") != 2 \
            and v["res"].get("estado") in ("acierto", "fallo", "no jugó"):
        del v["res"]
# fixtures ya empezados hace mas de 3 horas y sin corregir
pend = sorted({v["fixture"] for v in ARCH.values()
               if "res" not in v and ahora_ts - v["ts"] > 3 * 3600})
estado = {}
goles = {}   # goles de cada equipo segun el marcador: la API no los da en las estadisticas
for i in range(0, len(pend), 20):
    if agotado():
        break
    try:
        r = api("/fixtures", ids="-".join(str(x) for x in pend[i:i + 20])) or []
    except Exception:
        r = []
    for x in r:
        estado[x["fixture"]["id"]] = x["fixture"]["status"]["short"]
        for lado in ("home", "away"):
            goles[(x["fixture"]["id"], x["teams"][lado]["id"])] = (x.get("goals") or {}).get(lado)
for fid_ in pend:
    est = estado.get(fid_)
    claves = [k for k, v in ARCH.items() if v["fixture"] == fid_ and "res" not in v]
    if est in ("FT", "AET", "PEN"):
        try:
            pj = rjug.jugadores_fixture(fid_, True)
            ps = rmodelo.stats(fid_, True)
        except Exception as e_:
            print("no se pudo corregir", fid_, repr(e_)[:60])
            continue
        for k in claves:
            v = ARCH[k]
            if v["tipo"] == "jugador":
                if not pj.get(str(v["tid"])):
                    continue   # sin datos de jugadores (limite de API): no se corrige, se reintenta
                lista = pj.get(str(v["tid"]), [])
                p_ = next((q for q in lista if q["id"] == v["pid"]), None)
                if p_ is None:
                    # el mismo jugador a veces tiene otro id en la API: se busca por nombre
                    pid2 = rjug.buscar(v["nombre"], {q["id"]: {"n": q["n"]} for q in lista})
                    p_ = next((q for q in lista if q["id"] == pid2), None) if pid2 is not None else None
                if not p_ or not (p_.get("min") or 0):
                    v["res"] = {"estado": "no jugó", "motivo": "no convocado", "v": 2}
                    continue
                al = alineacion(fid_)
                if al is not None:
                    xi = al["xi"].get(str(v["tid"])) or []
                    if p_["id"] not in xi and v["pid"] not in xi:
                        v["res"] = {"estado": "no jugó", "motivo": "suplente", "v": 2}
                        continue
                elif p_.get("sub"):
                    v["res"] = {"estado": "no jugó", "motivo": "suplente", "v": 2}
                    continue
                elif p_.get("sub") is None and al is None:
                    continue   # sin once inicial todavia: se reintenta
                val = p_.get(v["mercado"]) or 0
                if v["mercado"] == "shots":
                    val = rjug.remates_seguros(p_, v["n"])
                    if val is None:
                        continue   # faltan los bloqueados: se espera a TheStatsAPI
            elif v.get("mas"):
                st_m = v["mercado"][4:]
                a_ = (ps.get(str(v["tid"])) or {}).get(st_m)
                b_ = (ps.get(str(v.get("rid"))) or {}).get(st_m)
                if a_ is None or b_ is None:
                    continue
                v["res"] = {"estado": "acierto" if a_ > b_ else "fallo", "valor": "%s-%s" % (a_, b_), "v": 2}
                continue
            else:
                if v["mercado"] == "goals":
                    val = goles.get((fid_, v["tid"]))
                else:
                    val = (ps.get(str(v["tid"])) or {}).get(v["mercado"])
                if val is None:
                    continue
            v["res"] = {"estado": "acierto" if val >= v["n"] else "fallo", "valor": val, "v": 2}
    elif est in ("PST", "CANC", "ABD", "AWD", "WO"):
        for k in claves:
            ARCH[k]["res"] = {"estado": "aplazado"}
json.dump(ARCH, open("rachas_archivo.json", "w"), ensure_ascii=False, separators=(",", ":"))
# ---------------- historial de rachas con EV positivo ya corregidas (no caduca)
try:
    RES = {r["k"]: r for r in json.load(open("rachas_resultados.json"))["items"]}
except Exception:
    RES = {}
nuevos = 0
for k, v in ARCH.items():
    if "res" not in v or (k in RES and (RES[k].get("res") or {}).get("v") == 2):
        continue
    if v["res"]["estado"] not in ("acierto", "fallo", "no jugó", "aplazado"):
        continue
    if not v.get("mejor") or (v.get("ev") or 0) <= 0:
        continue
    RES[k] = {c: v.get(c) for c in ("fixture", "pais", "liga", "dia", "hora", "ts", "local", "visitante", "tipo",
                                     "equipo", "nombre", "mercado", "n", "viva", "patron", "nivel", "prob", "justa",
                                     "mejor", "casa", "ev")}
    RES[k]["res"] = v["res"]
    RES[k]["k"] = k
    nuevos += 1
json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "items": list(RES.values())},
          open("rachas_resultados.json.tmp", "w"), ensure_ascii=False, separators=(",", ":"))
os.replace("rachas_resultados.json.tmp", "rachas_resultados.json")
print("resultados EV+: %d (nuevos %d)" % (len(RES), nuevos))
ayer = (datetime.now(MAD) - timedelta(days=1)).strftime("%Y-%m-%d")
lista_ayer = []
for v in ARCH.values():
    if v["dia"] != ayer:
        continue
    w = dict(v)
    w.setdefault("res", {"estado": "pendiente"})
    lista_ayer.append(w)
json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "dia": ayer, "items": lista_ayer},
          open("rachas_ayer.json", "w"), ensure_ascii=False, separators=(",", ":"))
# Rachas de hoy que ya han empezado, con su resultado cuando ya esta corregido (pestana Hoy)
hoy_s = datetime.now(MAD).strftime("%Y-%m-%d")
lista_hoy = []
for v in ARCH.values():
    if v["dia"] != hoy_s or v["ts"] > ahora_ts:
        continue
    w = dict(v)
    w.setdefault("res", {"estado": "pendiente"})
    lista_hoy.append(w)
json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "dia": hoy_s, "items": lista_hoy},
          open("rachas_hoy.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("archivo:", len(ARCH), "| de ayer:", len(lista_ayer), "| partidos por corregir:", len(pend),
      "| corregidos ahora:", sum(1 for v in ARCH.values() if "res" in v), "| peticiones:", gasto[0])

out = {"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"),
       "n_partidos": len(fixtures), "items": items}
json.dump(out, open("rachas.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("rachas:", len(items), "(jugadores", sum(1 for i in items if i["tipo"] == "jugador"),
      ", equipos", sum(1 for i in items if i["tipo"] == "equipo"), ") peticiones API:", gasto[0])
