"""Avisos push de Radar EV: tras cada pasada, manda al servidor de avisos las selecciones
cuyo EV ha subido (el servidor decide a quién avisar segun el umbral de cada usuario).
Necesita los secretos PUSH_URL y PUSH_SECRETO. Sin ellos no hace nada."""
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
URL = os.environ.get("PUSH_URL", "").rstrip("/")
SECRETO = os.environ.get("PUSH_SECRETO", "")
FR = "radar-data.json"
FE = "alertas_estado.json"
MIN_EV = 0.05      # por debajo no se avisa nunca (el usuario puede pedir 5 % como minimo)
CUOTA_MIN = 1.40   # igual que en la pestana Radar
OBJETIVO = 1.83    # igual que en la pestana Radar: una linea por partido
MAX_ALERTAS = 30
# Se envian TODAS las lineas con EV >= MIN_EV (no solo la cercana a 1,83): el servidor filtra segun el umbral de cada usuario
ALTO_EV = float(os.environ.get("ALTO_EV", str(MIN_EV)))
SB_MIN = 1.0       # surebets: margen minimo (%) para avisar
SB_MIN_1XBET = 5.0  # con 1XBET solo se avisa desde este margen (se equivoca mucho)
FS = os.environ.get("SB_ARCHIVO", "surebets.json")
SOLO_ERR = bool(os.environ.get("SOLO_ERR"))   # lo lanza errores_rapido.yml: solo avisos de errores de cuota, leidos de ERR_ARCHIVO
ERR_ARCHIVO = os.environ.get("ERR_ARCHIVO", "errores.json")
SOLO_SB = bool(os.environ.get("SOLO_SB"))   # lo lanza el lector rapido de surebets: solo avisos de surebet
SB_EDAD_MAX = 30   # minutos: solo se avisa con cuotas actualizadas hace menos de esto
DIAS_ESTADO = 3
WEB = os.environ.get("WEB_URL", "https://lumegarceau.github.io/radar-ev").rstrip("/")
ESPERA_MAX = int(os.environ.get("ESPERA_MAX", "480"))   # segundos como maximo esperando a la web
ESPERA_PASO = int(os.environ.get("ESPERA_PASO", "20"))

if not URL or not SECRETO:
    print("avisos push sin configurar (faltan PUSH_URL / PUSH_SECRETO)")
    sys.exit(0)


def inicio_de(hora, ahora):
    try:
        d, h = hora.split(" ")
        dd, mm = d.split("/")
        hh, mi = h.split(":")
        t = datetime(ahora.year, int(mm), int(dd), int(hh), int(mi), tzinfo=MAD)
        if (ahora - t).days > 200:
            t = t.replace(year=ahora.year + 1)
        return t
    except Exception:
        return None


def grupo(c):
    t = c.get("tipo") or "equipo"
    if t == "jugador":
        q = "p%s" % c.get("pid")
    elif t == "total":
        q = "tot"
    else:
        q = "e%s" % (c.get("tid") or c.get("equipo"))
    return "|".join(map(str, [c["fixture"], t, q, c["mercado"], c.get("sentido") or "over"]))


def mejor(c):
    q = max((o for o in c.get("cuotas") or [] if o.get("c")), key=lambda o: o["c"], default=None)
    return (q["c"], q["b"]) if q else (0, "")


# Mismo EV que ensena el Radar (app49.js). Si alli cambian EV_AJUSTE, P2_COEF o P2_MK, hay que cambiarlos tambien aqui.
EV_AJUSTE = 0.08
P2_COEF = (-0.4130, 1.0317, 0.2374)
P2_MK = {"equipo|shots", "equipo|corners", "equipo|sot", "jugador|fouls", "jugador|tk"}


def acota(p):
    return min(0.98, max(0.02, p))


def lgt(p):
    p = acota(p)
    return math.log(p / (1 - p))


def p2de(c):
    """Segunda estimacion (Poisson) del Radar, o None si en ese mercado no se aplica."""
    if "%s|%s" % (c.get("tipo") or "equipo", c.get("mercado")) not in P2_MK or c.get("sentido") == "under" or c.get("mas"):
        return None
    ln, m, sr = c.get("linea"), c.get("media"), c.get("serie")
    if ln is None or not m or m <= 0 or not sr or len(sr) < 5:
        return None
    lam = (m + sum(sr) / len(sr)) / 2
    if lam <= 0:
        pp = 0.02
    else:
        t, ac = math.exp(-lam), 0.0
        for i in range(math.ceil(ln)):
            ac += t
            t = t * lam / (i + 1)
        pp = 1 - ac
    return acota(1 / (1 + math.exp(-(P2_COEF[0] + P2_COEF[1] * lgt(c["prob"]) + P2_COEF[2] * lgt(pp)))))


def ev_radar(c, cu):
    """(EV, probabilidad) tal como salen en la tarjeta del Radar con esa cuota."""
    p2 = p2de(c)
    ev = p2 * cu - 1 if p2 is not None else c["prob"] * cu - 1 - EV_AJUSTE
    p = acota((1 + ev) / cu)
    return p * cu - 1, p


def post(ruta, cuerpo):
    req = urllib.request.Request(
        URL + ruta,
        data=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + SECRETO,
                 "User-Agent": "Mozilla/5.0 (compatible; RadarEV-avisos/1.0)", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


ahora = datetime.now(MAD)
try:
    radar = json.load(open(FR))
    cands = [] if (SOLO_SB or SOLO_ERR) else radar["days"][-1]["candidatos"]
except Exception as e:
    print("sin datos del radar:", e)
    sys.exit(0)

def nkc(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


def surebets():
    """Avisos de surebet: cruza mas-de de una casa con menos-de de otra. Solo partidos sin empezar."""
    if not SOLO_SB:
        return []
    try:
        sj = json.load(open(FS))
        filas = sj.get("sure") or []
    except Exception:
        return []
    out = []
    for r in filas:
        try:
            ini = datetime.fromisoformat(r["inicio"]) if r.get("inicio") else None
        except Exception:
            ini = None
        if ini is not None and ini.tzinfo is None:
            ini = ini.replace(tzinfo=MAD)
        if ini is None or ahora >= ini:
            continue
        mej = None
        for ca, qa, ea in [x for x in (r.get("o") or []) if len(x) >= 3]:
            if ea > SB_EDAD_MAX:
                continue
            for cb, qb, eb in [x for x in (r.get("u") or []) if len(x) >= 3]:
                if eb > SB_EDAD_MAX or nkc(ca) == nkc(cb) or not qa or not qb:
                    continue
                m = (1 / (1 / qa + 1 / qb) - 1) * 100
                x1 = "1xbet" in (nkc(ca), nkc(cb))
                if m < (SB_MIN_1XBET if x1 else SB_MIN):
                    continue
                if mej is None or m > mej[0]:
                    mej = (m, ca, qa, cb, qb)
        if not mej:
            continue
        m, ca, qa, cb, qb = mej
        mk = {"corners": "córners", "cards": "tarjetas", "shots": "remates", "sot": "remates a puerta",
              "fouls": "faltas", "offsides": "fueras de juego", "goals": "goles", "goals1": "goles 1ª parte",
              "corners1": "córners 1ª parte", "cards1": "tarjetas 1ª parte"}.get(r.get("mercado"), r.get("mercado"))
        quien = ("%s de %s" % (mk, r.get("equipo"))) if r.get("tipo") == "eq" else ("%s del partido" % mk)
        ln = ("%g" % r.get("linea")).replace(".", ",")
        out.append({
            "id": "sb|%s|%s|%s" % (r.get("k"), nkc(ca), nkc(cb)),
            "sb": round(m, 1), "ev": round(m, 1), "_m": m,
            "cuota": round(min(qa, qb), 2), "prob": 0,
            "casa": "%s %s · %s %s" % (ca, ("%.2f" % qa).replace(".", ","), cb, ("%.2f" % qb).replace(".", ",")),
            "suceso": "Surebet · %s · más/menos %s" % (quien, ln),
            "partido": r.get("partido", ""), "hora": r.get("hora", ""), "liga": r.get("liga", ""),
            "cs": [nkc(ca), nkc(cb)],
        })
    return out


# una linea por jugador/equipo y mercado (la de cuota mas cercana a 1,83), solo partidos sin empezar
lineas = {}
for c in cands:
    ini = inicio_de(c.get("hora", ""), ahora)
    if ini is None or ahora >= ini:
        continue
    cu, casa = mejor(c)
    if cu < CUOTA_MIN or not c.get("prob"):
        continue
    k = grupo(c)
    d = abs(cu - OBJETIVO)
    if k not in lineas or d < lineas[k][0] - 1e-9 or (abs(d - lineas[k][0]) < 1e-9 and c["prob"] > lineas[k][1]["prob"]):
        lineas[k] = (d, c, cu, casa, ini)

# lineas con EV alto: aunque no sea la linea "mas cercana a 1,83" de su mercado, se avisan igualmente
for c in cands:
    ini = inicio_de(c.get("hora", ""), ahora)
    if ini is None or ahora >= ini:
        continue
    cu, casa = mejor(c)
    if cu < CUOTA_MIN or not c.get("prob") or ev_radar(c, cu)[0] < ALTO_EV:
        continue
    kk = grupo(c) + "|L" + str(c.get("linea"))
    lineas.setdefault(kk, (0, c, cu, casa, ini))

try:
    estado = json.load(open(FE))
    ORIG = json.dumps(estado, sort_keys=True)
    primera_vez = False
except Exception:
    estado = {"evs": {}}
    ORIG = None
    primera_vez = True
evs = estado.setdefault("evs", {})

hoy = ahora.isoformat(timespec="minutes")
REFRESCO = (ahora - timedelta(hours=6)).isoformat(timespec="minutes")   # la fecha de un aviso ya conocido solo se renueva cada 6 h (asi no hay un commit por pasada)


def guarda():
    """Escribe el estado SOLO si hay algo nuevo. Si lo unico que cambia es que caducan entradas viejas
    (menos de 20), no se escribe: asi no hay un commit cada 15 minutos."""
    if ORIG is not None:
        nuevo = json.loads(json.dumps(estado))
        if json.dumps(nuevo, sort_keys=True) == ORIG:
            return
        viejo = json.loads(ORIG)
        solo_caducan = all(k in viejo["evs"] and viejo["evs"][k] == v for k, v in nuevo["evs"].items())
        if solo_caducan and len(viejo["evs"]) - len(nuevo["evs"]) < 20:
            return
    json.dump(estado, open(FE, "w"), ensure_ascii=False)


if cands and not primera_vez and estado.get("calc") != "radar":
    # primera pasada con el EV del Radar: los EV guardados eran sin ajustar y no se pueden comparar con los nuevos.
    # Lo ya avisado que sigue en el Radar se apunta con su EV nuevo, sin volver a avisar.
    ahora_ev = {"%s|%s" % (c["fixture"], c["suceso"]): ev_radar(c, cu)[0] for _d, c, cu, _b, _i in lineas.values()}
    for clave in [x for x in evs if not x.startswith(("err|", "sb|"))]:
        if clave in ahora_ev:
            evs[clave]["ev"] = ahora_ev[clave]
        else:
            del evs[clave]
if cands:
    estado["calc"] = "radar"

alertas = []
claves_vistas = set()
for k, (d, c, cu, casa, ini) in lineas.items():
    ev, p_radar = ev_radar(c, cu)
    if ev < MIN_EV:
        continue
    clave = "%s|%s" % (c["fixture"], c["suceso"])
    if clave in claves_vistas:
        continue
    claves_vistas.add(clave)
    previo = (evs.get(clave) or {}).get("ev")
    qs = sorted((o["c"] for o in (c.get("cuotas") or []) if o.get("c")), reverse=True)
    sospechosa = len(qs) > 1 and qs[0] > 1.25 * qs[1]   # misma regla que "error de cuota" en la app
    if previo is None or ev > previo + 1e-6:
        alertas.append({
            "id": clave,
            "ev": round(ev * 100, 1),
            "prev": None if previo is None else round(previo * 100, 1),
            "cuota": cu,
            "casa": casa,
            "suceso": c["suceso"] + (" · posible error de cuota" if sospechosa else ""),
            "partido": "%s v %s" % (c.get("local", ""), c.get("visitante", "")),
            "hora": c.get("hora", ""),
            "prob": round(p_radar * 100),
            "liga": c.get("liga", ""),
        })
        alertas[-1]["_ev"] = max(ev, previo or 0)
    elif clave in evs:
        if str(evs[clave].get("t", "")) < REFRESCO:
            evs[clave]["t"] = hoy

for a in surebets():
    previo = (evs.get(a["id"]) or {}).get("ev")
    m = a.pop("_m") / 100
    a["prev"] = None if previo is None else round(previo * 100, 1)
    if previo is None or m > previo + 0.01:
        a["_ev"] = max(m, previo or 0)
        alertas.append(a)
    elif a["id"] in evs:
        if str(evs[a["id"]].get("t", "")) < REFRESCO:
            evs[a["id"]]["t"] = hoy

# ---------- errores de cuota: aviso en cuanto se detectan (cuota >= ERR_RATIO veces la del resto) ----------
ERR_RATIO = float(os.environ.get("ERR_RATIO", "2.0"))
ERR_REF_MAX = 2.5
ERR_RATIO_MIN = 1.25   # desde aqui (la misma diferencia que en la pestana Errores) se manda al servidor: cada usuario elige su minimo en Ajustes
FRESCO_H = 12          # un error por debajo de ERR_RATIO o una atipica solo se avisa si se detecto hace menos de estas horas
SH_DESDE = datetime.fromisoformat("2026-12-28T15:31:00+01:00")   # igual que app56.js
ERR_EV_MIN = float(os.environ.get("ERR_EV_MIN", "0.10"))   # con estimacion propia, solo se avisa si el EV estimado llega a este minimo
KAMBI = {"Paf", "Speedybet", "EnRacha", "Yosports"}
# casas que suelen pagar por DEBAJO en ciertos mercados: si la "referencia" viene solo de ellas, puede no ser un error
BAJAS = {"*": set()}   # sin exclusiones por ahora: cuando haya datos se decide
NOMBRE_ST = {"shots": "remates", "sot": "remates a puerta", "fouls": "faltas", "tk": "entradas",
             "drawn": "faltas recibidas", "goals": "goles", "saves": "paradas", "cards": "tarjetas",
             "corners": "córners"}


def fnum(x):
    return ("%.2f" % x).replace(".", ",").rstrip("0").rstrip(",") if x < 10 else ("%.1f" % x).replace(".", ",").rstrip("0").rstrip(",")


def prob_historial(h):
    """Probabilidad estimada SOLO con el historial (media de la tasa de los ultimos 10 y 20 partidos), sin mirar
    las cuotas de las casas: en un error de cuota, mezclarla con el mercado la inflaba. None si hay menos de 10 partidos."""
    try:
        ps = [h.get("eq") or h.get("jug")] if (h.get("eq") or h.get("jug")) else [h.get("loc"), h.get("vis")]
        t10, t20 = [], []
        for p in ps:
            a, b = str(p["l10"]).split("/")
            c, d = str(p["l20"]).split("/")
            if int(b) < 10 or int(d) < 10:
                return None
            t10.append(int(a) / int(b))
            t20.append(int(c) / int(d))
        return (min(t10) + min(t20)) / 2
    except Exception:
        return None


def fresco(x):
    try:
        t = datetime.fromisoformat(x["primera"]["t"])
        return (ahora - (t if t.tzinfo else t.replace(tzinfo=MAD))).total_seconds() < FRESCO_H * 3600
    except Exception:
        return False


def atipicas():
    """Avisos de Errores > Atipicas (statshub.json), con el mismo criterio que app56.js."""
    if SOLO_SB:
        return []
    try:
        sel = json.load(open("statshub.json")).get("sel") or {}
    except Exception:
        return []

    def llega(a, mn):
        p, q = map(int, (a or ["0/0"])[0].split("/"))
        return q >= mn and p / q >= 0.7
    out = []
    for k, x in sel.items():
        try:
            ini = datetime.fromisoformat(x["inicio"])
            if ini.tzinfo is None:
                ini = ini.replace(tzinfo=MAD)
            if x.get("estado") != "pendiente" or not x.get("activo") or x.get("filtro") or ahora >= ini:
                continue
            h, u = x.get("sh") or {}, x["ultima"]
            if datetime.fromisoformat(x["primera"]["t"]) < SH_DESDE and not (llega(h.get("temp"), 7) and llega(h.get("sede"), 3)):
                continue
            alta = u.get("casas") or []
            otras = sorted((o for o in u.get("cuotas") or [] if o["b"] not in alta), key=lambda o: -o["c"])[:5]
            out.append({
                "id": "at|" + k, "_ev": 0.01, "_fresco": fresco(x), "tipo": "at", "ev": 0, "prob": 0, "cuota": u["c"],
                "casa": ", ".join(alta),
                "suceso": x["suceso"] + (" · resto: " + ", ".join("%s %s" % (o["b"], fnum(o["c"])) for o in otras) if otras else ""),
                "partido": "%s v %s" % (x.get("local", ""), x.get("visitante", "")),
                "hora": ini.astimezone(MAD).strftime("%d/%m %H:%M"), "liga": x.get("liga", ""),
            })
        except Exception:
            continue
    return out


def errores_cuota():
    if SOLO_SB:
        return []
    try:
        sel = json.load(open(ERR_ARCHIVO)).get("sel") or {}
    except Exception:
        return []
    out = []
    for k, x in sel.items():
        try:
            if x.get("estado") != "pendiente" or not x.get("activo") or x.get("aus") or x.get("pruebas"):
                continue
            ini = datetime.fromisoformat(x["inicio"])
            if ini.tzinfo is None:
                ini = ini.replace(tzinfo=MAD)
            if ahora >= ini or (ini - ahora).total_seconds() > 86400 * 4:
                continue
            u = x.get("ultima") or x.get("primera") or {}
            if (ahora - datetime.fromisoformat(u["t"])).total_seconds() > 3 * 3600 + 900:
                continue      # ya no se ve en la ultima pasada
            c = float(u["c"])
            alta = set(u.get("casas") or [])
            otras = [(o["b"], float(o["c"])) for o in (u.get("cuotas") or []) if o.get("b") not in alta and o.get("c")]
            if len(otras) < 3:
                continue
            bajas = BAJAS["*"] | BAJAS.get(x.get("mercado"), set())
            normales = [q for b, q in otras if b not in bajas]
            ref_all = sorted(q for _, q in otras)[len(otras) // 2]
            ref = sorted(normales)[len(normales) // 2] if normales else ref_all
            if ref >= ERR_REF_MAX or c / ref < ERR_RATIO_MIN:
                continue
            ratio = c / ref
            if ratio < ERR_RATIO and not (x.get("auto") or {}).get("ok"):
                continue      # los menores solo si la app los publica en Errores
            lineas_i = []
            for v in (x.get("hist") or {}).values():
                if isinstance(v, dict) and v.get("l10"):
                    lineas_i.append("lo ha cumplido: últ.10 %s · últ.20 %s%s" % (
                        v.get("l10"), v.get("l20"), (" · %s %s" % (v.get("condTxt"), v.get("cond"))) if v.get("cond") else ""))
                    break
            prob = prob_historial(x.get("hist") or {})
            ev_mod = (prob * c - 1) if prob is not None else None
            if ev_mod is not None and ev_mod < ERR_EV_MIN:
                continue
            info = []
            info.append("resto: " + ", ".join("%s %s" % (b, fnum(q)) for b, q in sorted(otras, key=lambda t: -t[1])[:5]))
            if not normales:
                info.append("⚠ el resto son casas que suelen pagar bajo (posible falso error)")
            elif len(normales) < len(otras):
                info.append("(ref. sin %s)" % "/".join(sorted(b for b, _ in otras if b in bajas)))
            if prob:
                info.append("según su historial: cuota justa %s (EV %+.0f %%)" % (fnum(1 / prob), ev_mod * 100))
            if lineas_i and not prob:
                info.append(lineas_i[0])
            ev_push = min(ratio - 1, 5.0)   # el aviso sale siempre (tambien con EV propio negativo): el EV propio va en el texto
            out.append({
                "id": "err|" + k, "_ev": ev_push, "cuota": c, "tipo": "err", "dif": round(ev_push * 100, 1),
                # "ev" es lo que miran los moviles que aun no han elegido minimo: siguen recibiendo solo los de ERR_RATIO o mas
                "ev": round(ev_push * 100, 1) if ratio >= ERR_RATIO else 0, "_fresco": ratio >= ERR_RATIO or fresco(x),
                "casa": ", ".join(sorted(alta)) or "", "prob": round((prob or 0) * 100), "err": round(ratio, 2),
                "suceso": "%s · error de cuota x%s · %s" % (x["suceso"], fnum(ratio), " · ".join(info)),
                "partido": "%s v %s" % (x.get("local", ""), x.get("visitante", "")),
                "hora": ini.astimezone(MAD).strftime("%d/%m %H:%M"), "liga": x.get("liga", ""),
            })
        except Exception:
            continue
    return out


for a in errores_cuota() + atipicas():
    previo = (evs.get(a["id"]) or {}).get("ev")
    a["difa"] = None if previo is None else round(previo * 100, 1)
    a["prev"] = a["difa"] if previo is not None and previo >= ERR_RATIO - 1 else None
    nuevo = a.pop("_fresco")
    if previo is None and not nuevo:
        evs[a["id"]] = {"ev": a["_ev"], "t": hoy}      # ya llevaba tiempo publicado: se apunta sin avisar
    elif previo is None or (a["tipo"] == "err" and a["_ev"] >= previo + 0.10):   # nuevo, o la diferencia ha crecido 10 puntos
        alertas.append(a)
    elif a["id"] in evs:
        if str(evs[a["id"]].get("t", "")) < REFRESCO:
            evs[a["id"]]["t"] = hoy

todas = list(alertas)
alertas.sort(key=lambda a: -a["ev"])
alertas = alertas[:MAX_ALERTAS]
for a in alertas:
    estado["evs"][a["id"]] = {"ev": a.pop("_ev"), "t": hoy}
corte = (ahora - timedelta(days=DIAS_ESTADO)).isoformat(timespec="minutes")
estado["evs"] = {k: v for k, v in estado["evs"].items() if str(v.get("t", "")) >= corte}

if primera_vez:
    # primera pasada: se guarda lo que ya hay para no avisar de todo de golpe
    for a in todas:
        if "_ev" in a:
            estado["evs"][a["id"]] = {"ev": a.pop("_ev"), "t": hoy}
    guarda()
    print("primera pasada: estado guardado sin enviar avisos (%d lineas)" % len(estado["evs"]))
    sys.exit(0)

if not alertas:
    guarda()
    print("sin cambios que avisar")
    sys.exit(0)

def esperar_web():
    """Los avisos salen despues de que la web ya muestre los datos de esta pasada, para que
    al abrir un aviso la ficha ya este actualizada. Si no se publica a tiempo, se envian igual."""
    if SOLO_SB or SOLO_ERR:
        return
    try:
        objetivo = json.load(open(FR)).get("updated_at")
    except Exception:
        return
    if not objetivo:
        return
    t0 = time.time()
    while True:
        try:
            req = urllib.request.Request(
                "%s/%s?t=%d" % (WEB, FR, int(time.time())),
                headers={"User-Agent": "Mozilla/5.0 (compatible; RadarEV-avisos/1.0)", "Cache-Control": "no-cache"},
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                if json.loads(r.read().decode("utf-8")).get("updated_at") == objetivo:
                    print("la web ya muestra los datos nuevos (esperados %d s)" % (time.time() - t0))
                    return
        except Exception as e:
            print("esperando a la web:", repr(e)[:80])
        if time.time() - t0 + ESPERA_PASO > ESPERA_MAX:
            print("la web no se actualizo en %d s: se envian los avisos igualmente" % ESPERA_MAX)
            return
        time.sleep(ESPERA_PASO)


def quitar_enviados(lista):
    """El radar, el bucle de errores y el de surebets avisan por separado. Justo antes de enviar se mira el estado mas
    reciente del repositorio y se quita lo que otro ya ha avisado mientras tanto, para no mandarlo dos veces."""
    try:
        subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", "main"], timeout=60, check=True)
        r = subprocess.run(["git", "show", "FETCH_HEAD:" + FE], timeout=30, check=True, capture_output=True)
        otros = json.loads(r.stdout.decode("utf-8")).get("evs") or {}
    except Exception as e:
        print("no se pudo mirar si ya estaban avisados:", repr(e)[:80])
        return lista
    quedan = [a for a in lista if a["id"] not in otros or otros[a["id"]]["ev"] < estado["evs"][a["id"]]["ev"] - 1e-6]
    for k, v in otros.items():
        if str(v.get("t", "")) >= corte and (k not in estado["evs"] or v["ev"] > estado["evs"][k]["ev"]):
            estado["evs"][k] = v
    if len(quedan) < len(lista):
        print("ya avisados por otra lectura: %d" % (len(lista) - len(quedan)))
    return quedan


esperar_web()
alertas = quitar_enviados(alertas)
if not alertas:
    guarda()
    print("sin cambios que avisar")
    sys.exit(0)
try:
    cursor = None
    total = 0
    for i in range(300):
        r = post("/enviar", {"alertas": alertas, "cursor": cursor, "nuevo": i == 0})
        total += r.get("enviados", 0)
        cursor = r.get("cursor")
        if not cursor:
            break
    guarda()
    print("avisos: %d selecciones nuevas, %d notificaciones enviadas" % (len(alertas), total))
except Exception as e:
    # no se guarda el estado: en la proxima pasada se vuelve a intentar
    print("no se pudieron enviar los avisos:", e)
