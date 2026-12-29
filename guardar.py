import json
import math
import os
import tempfile
from rcommon import calibrar
from datetime import datetime
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
REGLA = "v1"
V1_DESDE = "2026-11-23T15:40"   # primera pasada con la regla v1
RESTR_EV = 0.15   # EV minimo en mercados/ligas restringidos
FH = "historial.json"
FR = "radar-data.json"
CAMPOS = ["tid", "hid", "aid", "lid", "pid", "num", "pos", "serie",
          "media", "minmed", "por90", "tit", "sentido", "duda",
          "serieL", "serieV", "nota", "arb", "serieD", "serieDL",
          "serieDV", "corta", "serieS", "serie20", "serieL20", "serieV20",
          "prob_arb3", "riv", "prob_riv"]


def cargar(f, vacio):
    try:
        return json.load(open(f))
    except Exception:
        return vacio


def inicio_de(hora, ahora):
    try:
        d, h = hora.split(" ")
        dd, mm = d.split("/")
        hh, mi = h.split(":")
        a = ahora.year
        t = datetime(a, int(mm), int(dd), int(hh), int(mi), tzinfo=MAD)
        if (ahora - t).days > 200:
            t = t.replace(year=a + 1)
        return t
    except Exception:
        return None


def clave_linea(r):
    """Clave de la linea del pick en el detector, o None si no se puede saber (p. ej. mas corners que el rival)."""
    try:
        f, m = r["fixture"], r["mercado"]
        if r["tipo"] == "jugador":
            return "%s|jug|%s|%s|%s" % (f, m, r["pid"], r["linea"]) if r.get("pid") is not None else None
        if r.get("sentido") not in ("over", "under"):
            return None
        if r["tipo"] == "total":
            return "%s|tot|%s|total|%s|%s" % (f, m, r["linea"], r["sentido"])
        lado = {r["hid"]: "home", r["aid"]: "away"}.get(r["tid"])
        return "%s|eq|%s|%s|%s|%s" % (f, m, lado, r["linea"], r["sentido"]) if lado else None
    except Exception:
        return None


def poner_cierres(sel):
    """r["cierre"] = mejor cuota de la ultima pasada con cuota antes del partido, aunque el pick ya no salga
    en el radar. Solo cuotas leidas de verdad: si no hay, no se pone. No toca primera / max / ultima."""
    pasada = cargar(os.path.join(tempfile.gettempdir(), "cierre_pasada.json"), {})
    n = pend = 0
    for r in sel.values():
        if r.get("estado") != "pendiente":
            continue
        pend += 1
        o = pasada.get(clave_linea(r))
        if o and datetime.fromisoformat(o["t"]) < datetime.fromisoformat(r["inicio"]):
            r["cierre"] = o
            n += 1
    # una sola vez: cierres de picks antiguos sacados de las copias de cuotas que habia en GitHub ("rec")
    rec = 0
    for k, o in cargar("cierres_recuperados.json", {}).items():
        r = sel.get(k)
        if r and not r.get("cierre") and o["t"] > r["ultima"]["t"]:
            r["cierre"] = dict(o, rec=True)
            rec += 1
    print("cierre de picks: apuntados", n, "de", pend, "pendientes | lineas leidas", len(pasada), "| antiguos recuperados", rec)


def recalcular_arbitro(sel):
    """29/12/2026: el ajuste del arbitro pasa de fuerza 3 a 1 y se aplica igual a los picks ya guardados.
    Solo donde la cuenta es exacta: calibrar(prob_modelo, cuotas) + arbitro da la probabilidad guardada; el resto no se toca.
    La probabilidad publicada se conserva en prob_arb3. Cada pick se recalcula una sola vez (arb.b = 1)."""
    n = otros = 0
    for r in sel.values():
        a = r.get("arb") or {}
        f = a.get("f")
        if not f or "b" in a or r.get("regla") != "v1":
            continue
        cs = [q["c"] for q in r.get("cuotas") or [] if q.get("c")]
        if not cs or not r.get("prob_modelo") or not 0 < r["prob"] < 1:
            otros += 1
            continue
        d = (-1 if r.get("sentido") == "under" else 1) * math.log(f)
        lg = lambda p: math.log(p / (1 - p))
        if abs(lg(calibrar(r["prob_modelo"], cs)) + 3 * d - lg(r["prob"])) > 0.02:
            otros += 1
            continue
        r["prob_arb3"] = r["prob"]
        r["prob"] = round(1 / (1 + math.exp(-(lg(r["prob"]) - 2 * d))), 4)
        a["b"] = 1.0
        if "restr" in r:
            r["restr_arb3"] = r["restr"]
            r["restr"] = bool((r.get("mercado") == "drawn" or r.get("liga") == "Championship")
                              and r["prob"] * r["max"]["c"] - 1 < RESTR_EV)
        n += 1
    print("arbitro suavizado en picks guardados:", n, "| sin tocar por no poder recalcularlos exactos:", otros)


def mejor(c):
    q = max(c["cuotas"], key=lambda o: o["c"])
    return q["c"], q["b"]


radar = cargar(FR, None)
if not radar or not radar.get("days"):
    print("sin radar-data.json")
    raise SystemExit
H = cargar(FH, {"meta": {}, "sel": {}})
meta = H.setdefault("meta", {})
sel = H.setdefault("sel", {})
recalcular_arbitro(sel)
BORRAR = (
    "1550194|Edoardo Corvi 2+ paradas",
    "1550187|Arijanet Muric 3+ paradas",
    "1575217|Harry Kane 3+ remates",
    "1653456|Roberto Carlos de la Rosa González 1+ entradas",
)
quitadas = 0
sin_regla = 0
for r0 in sel.values():
    if "regla" not in r0:
        r0["regla"] = "v0"
        sin_regla += 1
for kb in BORRAR:
    if sel.pop(kb, None) is not None:
        quitadas += 1
if meta.get("updated_at") == radar.get("updated_at"):
    if meta.get("v") == 9:
        print("sin cambios desde la ultima vez")
        raise SystemExit
props_ok = bool(radar.get("props_ok"))
ahora = datetime.now(MAD)
ts = ahora.isoformat(timespec="minutes")
nuevas = 0
act = 0
recalif = 0
vistas = set()
for c in radar["days"][-1]["candidatos"]:
    ini = inicio_de(c.get("hora", ""), ahora)
    if ini is None or ahora >= ini:
        continue
    cu, b = mejor(c)
    obs = {"c": cu, "b": b, "t": ts}
    k = str(c["fixture"]) + "|" + c["suceso"]
    vistas.add(k)
    extra = {
        "hora": c.get("hora"),
        "l20": c.get("l20"),
        "l10": c.get("l10"),
        "cond": c.get("cond"),
        "rival": c.get("rival"),
        "cuotas": c["cuotas"],
        "dia": ini.strftime("%Y-%m-%d"),
        "aus": 0,
        "vigente": True,
    }
    qs = sorted([o["c"] for o in c["cuotas"]], reverse=True)
    if len(qs) > 1 and qs[0] > 1.25 * qs[1]:
        extra["err"] = True
    for campo in CAMPOS:
        extra[campo] = c.get(campo)
    r = sel.get(k)
    if r is None:
        r = {
            "fixture": c["fixture"],
            "pais": c["pais"],
            "liga": c["liga"],
            "local": c["local"],
            "visitante": c["visitante"],
            "inicio": ini.isoformat(timespec="minutes"),
            "suceso": c["suceso"],
            "mercado": c.get("mercado"),
            "linea": c.get("linea"),
            "tipo": c.get("tipo", "equipo"),
            "equipo": c.get("equipo"),
            "condTxt": c.get("condTxt"),
            "prob": c["prob"],
            "prob0": c["prob"],
            "prob_modelo": c.get("prob_modelo"),
            "primera": obs,
            "ultima": obs,
            "max": obs,
            "estado": "pendiente",
            "regla": REGLA,
        }
        r.update(extra)
        sel[k] = r
        nuevas += 1
        continue
    if r["estado"] != "pendiente":
        continue
    r.update(extra)
    if r.get("regla") != "v1":
        # estaba medida con v0 y sigue pendiente de jugarse: se recalifica con v1
        r["regla_orig"] = r.get("regla", "v0")
        r["prob_v0"] = r.get("prob")
        r["prob0"] = c["prob"]
        r["regla"] = REGLA
        recalif += 1
    r["prob"] = c["prob"]
    r["ultima"] = obs
    if cu > r["max"]["c"]:
        r["max"] = obs
    act += 1
ocultas = 0
for k, r in sel.items():
    r.setdefault("dia", str(r["inicio"])[:10])
    # pendiente de jugarse, medida con v0 y que ya no aparece como candidata: se recalifica con v1
    if (r.get("regla", "v0") != "v1" and r["estado"] == "pendiente" and k not in vistas
            and ahora < datetime.fromisoformat(r["inicio"])):
        qs_r = [o.get("c") for o in r.get("cuotas", []) if o.get("c")]
        r["regla_orig"] = r.get("regla", "v0")
        r["prob_v0"] = r["prob"]
        # si se actualizo despues de estrenar v1 (23/11 15:46) su probabilidad ya viene calibrada
        if qs_r and str(r["ultima"].get("t", "")) < V1_DESDE:
            r["prob"] = calibrar(r["prob"], qs_r)
        r["prob0"] = r["prob"]
        r["regla"] = REGLA
        recalif += 1
    # Restriccion v1: faltas recibidas y Championship solo cuentan con EV >= 15 %
    # (con la mejor cuota vista). Se recalcula mientras la ficha esta pendiente.
    if r.get("regla") == "v1" and r["estado"] == "pendiente":
        r["restr"] = bool((r.get("mercado") == "drawn" or r.get("liga") == "Championship")
                          and r["prob"] * r["max"]["c"] - 1 < RESTR_EV)
    if k in vistas or r["estado"] != "pendiente":
        continue
    if ahora >= datetime.fromisoformat(r["inicio"]):
        continue
    if r.get("tipo") == "jugador" and not props_ok:
        continue
    r["aus"] = r.get("aus", 0) + 1
    r["vigente"] = r["aus"] < 2
    if not r["vigente"]:
        ocultas += 1
# limpieza unica: cuotas de Kirolbet mal leidas antes del arreglo de Juegging
FIX_TS = "2026-11-10T20:20"
limpiadas = 0
if not meta.get("limpieza_kirolbet"):
    for k, r in sel.items():
        if r.get("estado") != "pendiente":
            continue
        tiene_k = any(q.get("b") == "Kirolbet" for q in r.get("cuotas", []))
        if k in vistas:
            for o in ("primera", "max"):
                x = r.get(o) or {}
                if x.get("b") == "Kirolbet" and str(x.get("t", "")) < FIX_TS:
                    r[o] = dict(r["ultima"])
                    limpiadas += 1
        elif tiene_k and ahora < datetime.fromisoformat(r["inicio"]):
            r["aus"] = 2
            r["vigente"] = False
            limpiadas += 1
    meta["limpieza_kirolbet"] = True
try:
    poner_cierres(sel)
except Exception as e:
    print("cierre de picks: fallo controlado", repr(e)[:100])
meta["updated_at"] = radar.get("updated_at")
meta["v"] = 9
json.dump(H, open(FH, "w"), ensure_ascii=False)
print("pasada de props completa:", props_ok)
print("selecciones nuevas:", nuevas, "| actualizadas:", act)
print("ocultas por dejar de cumplir:", ocultas)
print("recalificadas de v0 a v1 (pendientes de jugarse):", recalif)
print("quitadas por cuota mal leida:", quitadas)
print("limpiadas por Kirolbet mal leido:", limpiadas)
print("regla vigente:", REGLA, "| fichas antiguas etiquetadas v0:", sin_regla)
print("total en historial:", len(sel))
# fin
