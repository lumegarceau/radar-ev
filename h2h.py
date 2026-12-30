"""H2H: comportamiento de jugadores y equipos contra un rival concreto. Escribe h2h.json.
Reglas: minimo 4 partidos, 75 % de exito, vale el total o solo como local/visitante (el que cumpla),
y si hay escalones (1+, 2+, 3+...) se da solo el mas alto que cumpla. Solo con cuota disponible."""
import ast
import json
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
DIAS = 3
MIN_PARTIDOS = 4
MIN_ACIERTO = 0.75
MIN_CUOTA = 1.20
MAX_H2H = 10               # ultimos enfrentamientos que se miran
MAX_ANOS = 6
STATS_J = ["sot", "shots", "drawn", "fouls", "tk", "goals"]
STATS_G = ["saves"]          # porteros: solo paradas
STATS_E = ["corners", "cards", "shots", "sot", "fouls", "goals", "offsides"]
MAXN = {"corners": 16, "cards": 8, "shots": 25, "sot": 12, "fouls": 25, "goals": 6, "offsides": 8, "goals1": 4}
PRUEBAS = ("goals1",)      # mercados en pruebas: en la app solo los ve el administrador


def cargar_ligas():
    src = open("radar.py", encoding="utf-8").read()
    m = re.search(r"^LIGAS = (\{.*?^\})", src, re.S | re.M)
    return ast.literal_eval(m.group(1))


def mejor_escalon(vals, maxn, es_local):
    """vals: lista de (valor, fue_local). Devuelve (n, aciertos, total, alcance) con el n mas alto
    que cumple minimo de partidos y porcentaje, o None."""
    mejor = None
    for alcance, sub in (("total", vals),
                         ("local" if es_local else "visitante", [v for v in vals if v[1] == es_local])):
        if len(sub) < MIN_PARTIDOS:
            continue
        for n in range(maxn, 0, -1):
            a = sum(1 for v in sub if v[0] >= n)
            if a / len(sub) >= MIN_ACIERTO:
                c = (n, a, len(sub), alcance)
                if mejor is None or (c[0], c[2]) > (mejor[0], mejor[2]):
                    mejor = c
                break
    return mejor


STATS_MAS = ["corners", "fouls", "cards", "offsides"]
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


# ---------------- cuotas ya guardadas por el radar
cuo = {}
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

ligas = cargar_ligas()
hoy = date.today()
rango = {"from": str(hoy), "to": str(hoy + timedelta(days=DIAS))}
fixtures = []
for lid, (pais, liga) in ligas.items():
    for x in api("/fixtures", league=lid, season=TEMP, **rango) or []:
        if x["fixture"]["status"]["short"] != "NS":
            continue
        dt = datetime.fromisoformat(x["fixture"]["date"]).astimezone(MAD)
        if dt < datetime.now(MAD) - timedelta(minutes=5):
            continue
        fixtures.append({"fid": x["fixture"]["id"], "lid": lid, "pais": pais, "liga": liga, "dt": dt,
                         "h": x["teams"]["home"], "a": x["teams"]["away"]})
fixtures.sort(key=lambda f: f["dt"])
# solo partidos con cuotas guardadas (si no, no habria nada que publicar)
con_cuota = {k[1] for k in cuo}
fixtures = [f for f in fixtures if f["fid"] in con_cuota]
print("partidos con cuotas:", len(fixtures))

items = []
PRAD = probradar.leer()     # probabilidad del modelo del radar (la acaba de calcular rachas.py)
corte = str(date.today() - timedelta(days=365 * MAX_ANOS))
for f in fixtures:
    if agotado():
        print("presupuesto agotado")
        break
    hid, aid = f["h"]["id"], f["a"]["id"]
    lista = api("/fixtures/headtohead", h2h="%d-%d" % (hid, aid), last=15) or []
    ok = []
    for x in sorted(lista, key=lambda x: x["fixture"]["date"], reverse=True):
        if x["fixture"]["status"]["short"] not in ("FT", "AET", "PEN"):
            continue
        if rjug.amistoso(x) or x["fixture"]["date"][:10] < corte:
            continue
        ok.append(x)
    ok = ok[:MAX_H2H]
    if len(ok) < MIN_PARTIDOS:
        continue
    pj, st = {}, {}
    for x in ok:
        fid = x["fixture"]["id"]
        viejo = x["fixture"]["date"][:10] < rjug.CORTE
        pj[fid] = rjug.jugadores_fixture(fid, viejo)
        st[fid] = rmodelo.stats(fid, viejo)
    bj = {}
    for i in api("/injuries", fixture=f["fid"]) or []:
        p = i.get("player") or {}
        if p.get("id") is not None:
            bj[p["id"]] = (p.get("type") or "")
    base = {"fixture": f["fid"], "lid": f["lid"], "pais": f["pais"], "liga": f["liga"],
            "hora": f["dt"].strftime("%d/%m %H:%M"), "ts": int(f["dt"].timestamp()),
            "local": f["h"]["name"], "visitante": f["a"]["name"], "hid": hid, "aid": aid}
    for lado, eq in (("home", f["h"]), ("away", f["a"])):
        tid = eq["id"]
        es_local = lado == "home"
        sq = rjug.plantilla(tid)
        # ---- jugadores: solo partidos en los que jugo (>=45 min de titular) con este equipo
        reg = {}
        for x in ok:
            fid = x["fixture"]["id"]
            fue_local = x["teams"]["home"]["id"] == tid
            for p in pj.get(fid, {}).get(str(tid), []):
                if not rjug.calif(p):
                    continue
                reg.setdefault(p["id"], {"n": p["n"], "pos": p.get("pos"), "g": []})["g"].append(
                    (x, fue_local, p))
        for pid, e in reg.items():
            if len(e["g"]) < MIN_PARTIDOS or (sq and str(pid) not in sq):
                continue
            if "missing" in (bj.get(pid) or "").lower():
                continue
            for s in (STATS_G if e["pos"] == "G" else STATS_J):
                # remates: los partidos en los que faltan los bloqueados no cuentan
                gs = [z for z in e["g"] if s != "shots" or z[2].get(s) is not None]
                vals = [(p.get(s) or 0, fl) for _, fl, p in gs]
                r = mejor_escalon(vals, 10 if s == "saves" else 6, es_local)
                if not r:
                    continue
                n, a, t, alc = r
                cs = cuo.get(("j", f["fid"], pid, s, n)) or []
                if not cs:
                    continue
                m = max(cs, key=lambda q: q["c"])
                if m["c"] < MIN_CUOTA:
                    continue
                it = dict(base)
                it.update({"tipo": "jugador", "tid": tid, "equipo": eq["name"], "pid": pid, "nombre": e["n"],
                           "num": (sq.get(str(pid)) or {}).get("num"), "mercado": s, "n": n, "aciertos": a,
                           "total": t, "alcance": alc, "cuotas": cs, "mejor": m["c"], "casa": m["b"],
                           "serie": [{"v": p.get(s) or 0, "l": 1 if fl else 0, "f": x["fixture"]["date"][:10]}
                                     for x, fl, p in reversed(gs) if alc == "total" or fl == es_local],
                           "duda": bj.get(pid) or None})
                probradar.pon(it, PRAD.get("j|%d|%d|%s|%s|%d" % (f["fid"], tid, pid, s, n)))
                items.append(it)
        # ---- equipo
        for s in STATS_E + ["goals1"]:
            vals = []
            for x in ok:
                if s == "goals1":      # goles al descanso: vienen en el propio partido
                    v = ((x.get("score") or {}).get("halftime") or {}).get("home" if x["teams"]["home"]["id"] == tid else "away")
                elif s == "goals":     # goles del partido: tambien vienen en el propio partido
                    v = (x.get("goals") or {}).get("home" if x["teams"]["home"]["id"] == tid else "away")
                else:
                    d_ = st.get(x["fixture"]["id"]) or {}
                    v = d_.get(str(tid), {}).get(s)
                    # 0 en los dos equipos = la API no trajo el dato (igual que en el radar)
                    if s == "offsides" and not any(e_.get(s) for e_ in d_.values() if isinstance(e_, dict)):
                        v = None
                if v is not None:
                    vals.append((v, x["teams"]["home"]["id"] == tid, x["fixture"]["date"][:10]))
            r = mejor_escalon([(a, b) for a, b, _ in vals], MAXN[s], es_local)
            if not r:
                continue
            n, a, t, alc = r
            cs = cuo.get(("e", f["fid"], tid, s, n)) or []
            if not cs:
                continue
            m = max(cs, key=lambda q: q["c"])
            if m["c"] < MIN_CUOTA:
                continue
            it = dict(base)
            it.update({"tipo": "equipo", "tid": tid, "equipo": eq["name"], "nombre": eq["name"],
                       "mercado": s, "n": n, "aciertos": a, "total": t, "alcance": alc, "cuotas": cs,
                       "mejor": m["c"], "casa": m["b"],
                       "serie": [{"v": v, "l": 1 if fl else 0, "f": fe} for v, fl, fe in reversed(vals)
                                 if alc == "total" or fl == es_local]})
            if s in PRUEBAS:
                it["pruebas"] = 1
            else:
                probradar.pon(it, PRAD.get("e|%d|%d|%s|%s|%d" % (f["fid"], tid, tid, s, n)))
            items.append(it)
        # ---- MAYOR NUMERO: mas corners/faltas/tarjetas/fueras de juego que el rival en los H2H
        rid = (f["a"] if es_local else f["h"])["id"]
        for s in STATS_MAS:
            vals = []
            for x in ok:
                d_ = st.get(x["fixture"]["id"]) or {}
                a_, b_ = (d_.get(str(tid)) or {}).get(s), (d_.get(str(rid)) or {}).get(s)
                if a_ is not None and b_ is not None:
                    vals.append((a_, b_, x["teams"]["home"]["id"] == tid, x["fixture"]["date"][:10]))
            r = mejor_escalon([(1 if a_ > b_ else 0, fl) for a_, b_, fl, _ in vals], 1, es_local)
            if not r:
                continue
            n, a, t, alc = r
            cs = corners_1x2_lado(f["fid"], lado) if s == "corners" else []
            m = max(cs, key=lambda q: q["c"]) if cs else None
            it = dict(base)
            it.update({"tipo": "equipo", "tid": tid, "rid": rid, "equipo": eq["name"], "nombre": eq["name"],
                       "mercado": "mas_" + s, "mas": 1, "n": 0, "aciertos": a, "total": t, "alcance": alc,
                       "cuotas": cs, "mejor": m["c"] if m else None, "casa": m["b"] if m else None,
                       "serie": [{"v": "%s-%s" % (a_, b_), "g": 1 if a_ > b_ else 0, "l": 1 if fl else 0, "f": fe}
                                 for a_, b_, fl, fe in reversed(vals) if alc == "total" or fl == es_local]})
            if cs:
                probradar.pon(it, PRAD.get("m|%d|%d|%s" % (f["fid"], tid, s)))
            items.append(it)

items.sort(key=lambda i: (-(i["aciertos"] / i["total"]), -i["total"], i["ts"]))
json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "n_partidos": len(fixtures),
           "items": items}, open("h2h.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("h2h: goles 1a parte (en pruebas):", sum(1 for i in items if i["mercado"] == "goals1"))
print("h2h: con probabilidad del radar", sum(1 for i in items if i.get("pr") is not None), "de", sum(1 for i in items if "pr" in i))
print("h2h:", len(items), "peticiones API:", gasto[0])
