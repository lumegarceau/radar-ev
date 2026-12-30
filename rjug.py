import difflib
import glob
import gzip
import html
import json
import os
import time
import unicodedata
from datetime import date, timedelta
from rcommon import api, agotado

REFRESCOS_J = [0]
MAX_REFRESCOS_J = int(os.environ.get("MAX_REFRESCOS_JUG", "100"))

CORTE = str(date.today() - timedelta(days=5))
VARIANTES = {
    "sam": "samuel", "joe": "joseph", "joey": "joseph",
    "danny": "daniel", "dan": "daniel", "rob": "robert",
    "robbie": "robert", "bob": "robert", "leo": "leonardo",
    "ben": "benjamin", "tom": "thomas", "tommy": "thomas",
    "jim": "james", "jimmy": "james", "will": "william",
    "bill": "william", "matt": "matthew", "mike": "michael",
    "nick": "nicholas", "alex": "alexander", "andy": "andrew",
    "tony": "anthony", "chris": "christopher", "ed": "edward",
    "eddie": "edward", "fred": "frederick", "josh": "joshua",
    "zach": "zachary", "mo": "mohamed", "mohammed": "mohamed",
    "muhammad": "mohamed", "mohammad": "mohamed",
}
ESPECIAL = str.maketrans({
    "ø": "o", "đ": "d", "ł": "l", "ß": "ss", "æ": "ae", "œ": "oe",
    "ı": "i", "ð": "d", "þ": "th",
})


def arreglar(s):
    if "Ã" in s or "Ä" in s or "Å" in s:
        try:
            return s.encode("latin-1").decode("utf-8")
        except Exception:
            return s
    return s


def norm(s):
    s = arreglar(html.unescape(str(s or "")))
    s = unicodedata.normalize("NFD", s.lower().translate(ESPECIAL))
    s = "".join(c for c in s if c.isalnum() or c == " ")
    return " ".join(s.split())


def canon_nombre(n):
    t = norm(n).split()
    if t:
        t[0] = VARIANTES.get(t[0], t[0])
    return t


# ================= REMATES COMPLETOS (con los bloqueados) =================
# API-Football no siempre cuenta los remates bloqueados de cada jugador (desde el 10/12/2026, casi nunca). remates.py baja
# los completos de TheStatsAPI a cache/rb<mes>.json.gz. Aqui se ponen en lugar de los de API-Football:
#   - si TheStatsAPI tiene el partido, manda su numero;
#   - si no, valen los de API-Football solo cuando la suma de los jugadores llega al total del equipo (no falta ninguno);
#   - si no se puede saber, "shots" queda en None: ese partido no cuenta para los remates. Nunca se estima.
# "shotsAF" guarda lo que decia API-Football cuando es distinto. REMATES=0 en el workflow lo desactiva.
REMATES_ON = os.environ.get("REMATES", "1") != "0"
RB = {}
RB_N = {"tsa": 0, "af": 0, "sin": 0}
RB_VISTOS = set()


def _rb():
    if not RB:
        RB["ok"] = True
        for f in glob.glob("cache/rb*.json.gz"):
            try:
                with gzip.open(f, "rt", encoding="utf-8") as h:
                    RB.update(json.load(h))
            except (OSError, ValueError, EOFError) as e:
                print("aviso: no se pudo leer", f, repr(e)[:60])
    return RB


def rb_partido(fid):
    """Lo guardado de TheStatsAPI para un partido, o None si no lo hay o no es fiable."""
    x = _rb().get(str(fid))
    if not x or x.get("e") not in ("ok", "st", "nc"):
        return None
    if x["e"] == "nc" and max(abs(a - b) for a, b in x.get("s") or [[0, 99]]) > 3:
        return None
    return x


def completar_remates(fid, d):
    if not REMATES_ON or not d or len(_rb()) <= 1:
        return d
    x = rb_partido(fid)
    st = None
    out = {}
    for t, lista in d.items():
        if t == "v":
            out[t] = lista
            continue
        entero = None
        nueva = []
        for p in lista:
            k = str(p["id"])
            if x and k not in map(str, x.get("f") or ()):
                v = x["j"].get(k, p["shots"])
            elif not (p.get("min") or 0):
                v = p["shots"]
            else:
                if entero is None:
                    if st is None:
                        try:
                            with open("cache/s" + str(fid) + ".json") as h:
                                st = json.load(h)
                        except (OSError, ValueError):
                            st = {}
                    tot = (st.get(t) or {}).get("shots")
                    entero = tot is not None and sum(q["shots"] for q in lista) >= tot
                v = p["shots"] if entero else None
            nueva.append(p if v == p["shots"] else dict(p, shots=v, shotsAF=p["shots"]))
        out[t] = nueva
        if fid not in RB_VISTOS:
            RB_N["tsa" if x else "af" if entero else "sin"] += 1
    RB_VISTOS.add(fid)
    return out


def remates_seguros(p, linea):
    """Remates de un jugador para resolver una apuesta de "linea o mas". Si faltan los bloqueados pero lo que ya cuenta
    API-Football llega a la linea, esta cumplida (los bloqueados solo pueden sumar). None = hay que esperar al dato."""
    v = p.get("shots")
    if v is None and (p.get("shotsAF") or 0) >= linea:
        return p["shotsAF"]
    return v


def jugadores_fixture(fid, viejo):
    return completar_remates(fid, _jugadores_api(fid, viejo))


def _jugadores_api(fid, viejo):
    f = "cache/p" + str(fid) + ".json"
    ant = None
    if os.path.exists(f):
        ant = json.load(open(f))
        # v3 = incluye goles del jugador. Los v2 se rehacen poco a poco.
        if ant.get("v") == 3 or REFRESCOS_J[0] >= MAX_REFRESCOS_J or agotado():
            return ant
        REFRESCOS_J[0] += 1
    r = api("/fixtures/players", fixture=fid)
    if r is None:
        return ant or {}
    d = {"v": 3}
    for eq in r:
        lista = []
        for p in eq["players"]:
            st = (p.get("statistics") or [{}])[0]
            g = st.get("games") or {}
            sh = st.get("shots") or {}
            fo = st.get("fouls") or {}
            go = st.get("goals") or {}
            tk = st.get("tackles") or {}
            lista.append({
                "id": p["player"]["id"],
                "n": p["player"]["name"],
                "min": g.get("minutes") or 0,
                "pos": g.get("position"),
                "sub": g.get("substitute"),
                "shots": sh.get("total") or 0,
                "sot": sh.get("on") or 0,
                "fouls": fo.get("committed") or 0,
                "drawn": fo.get("drawn") or 0,
                "saves": go.get("saves") or 0,
                "goals": go.get("total") or 0,
                "tk": tk.get("total") or 0,
            })
        d[str(eq["team"]["id"])] = lista
    if len(d) == 3 or viejo:
        json.dump(d, open(f, "w"))
    return d


import atexit


def _diag():
    if EVENTOS[0] or DIAG_CAMBIOS["pares"]:
        print("DIAG cambios: peticiones de eventos %d | parejas %d, validas %d, sin dato %d" % (
            EVENTOS[0], DIAG_CAMBIOS["pares"], DIAG_CAMBIOS["valid"], DIAG_CAMBIOS["sin_datos"]))


atexit.register(_diag)


def _diag_rb():
    if sum(RB_N.values()):
        print("DIAG remates completos: equipos-partido con TheStatsAPI %d | completos en API-Football %d | sin dato completo (no cuentan) %d" % (
            RB_N["tsa"], RB_N["af"], RB_N["sin"]))


atexit.register(_diag_rb)
MAX_EVENTOS = int(os.environ.get("MAX_EVENTOS", "500"))
EVENTOS = [0]
DIAG_CAMBIOS = {"pares": 0, "valid": 0, "sin_datos": 0}


def cambios_fixture(fid):
    """Parejas de cambios de un partido: lista [saliente, entrante, minuto]. Cache en cache/e<fid>.json.
    Devuelve None si no hay dato (sin presupuesto de peticiones, error de la API...)."""
    f = "cache/e" + str(fid) + ".json"
    if os.path.exists(f):
        try:
            return json.load(open(f)).get("p")
        except Exception:
            pass
    if EVENTOS[0] >= MAX_EVENTOS or agotado():
        return None
    EVENTOS[0] += 1
    r = api("/fixtures/events", fixture=fid)
    if r is None:
        return None
    pares = []
    for e in r:
        if e.get("type") != "subst":
            continue
        sale = (e.get("player") or {}).get("id")
        entra = (e.get("assist") or {}).get("id")
        if sale and entra:
            pares.append([sale, entra, (e.get("time") or {}).get("elapsed")])
    json.dump({"v": 1, "p": pares}, open(f, "w"))
    return pares


def plantilla(tid):
    f = "cache/sq" + str(tid) + ".json"
    if os.path.exists(f):
        try:
            d = json.load(open(f))
            if d.get("t", 0) > time.time() - 7 * 86400:
                return d.get("p", {})
        except Exception:
            pass
    r = api("/players/squads", team=tid)
    if r is None:
        return {}
    p = {}
    for eq in r:
        for pl in eq.get("players") or []:
            p[str(pl["id"])] = {
                "num": pl.get("number"),
                "pos": pl.get("position"),
            }
    json.dump({"t": time.time(), "p": p}, open(f, "w"))
    return p


HIST_MAX = 40
STATS_SS = ("shots", "sot", "fouls", "drawn", "saves", "goals", "tk")
PARAR = 11
MIN_JUEGO = 45


def calif(p):
    m = p.get("min") or 0
    s = p.get("sub")
    if s is False:
        return m >= MIN_JUEGO
    if s is None:
        return m >= 60
    return False


def validos(juegos, stat):
    jj = [g for g in juegos if calif(g) and g.get(stat) is not None]
    return jj[-20:]


def amistoso(x):
    n = str((x.get("league") or {}).get("name") or "").lower()
    return "friendl" in n or "amistos" in n


MAX_TRASPASOS = int(os.environ.get("MAX_TRASPASOS", "80"))     # consultas /transfers nuevas por pasada
MAX_TRASP_FIX = int(os.environ.get("MAX_TRASP_FIX", "250"))    # partidos nuevos del club anterior por pasada
TR = {"cand": 0, "consultas": 0, "completados": 0, "juegos": 0, "sin_traspaso": 0, "sin_presupuesto": 0, "fix": 0}
PREV_MEMO = {}


def _diag_tr():
    if TR["cand"]:
        print("DIAG traspasos: candidatos %d | consultas nuevas %d | completados %d (partidos anadidos %d) | "
              "sin traspaso a este equipo %d | sin presupuesto %d | partidos nuevos del club anterior %d" % (
                  TR["cand"], TR["consultas"], TR["completados"], TR["juegos"], TR["sin_traspaso"],
                  TR["sin_presupuesto"], TR["fix"]))


atexit.register(_diag_tr)


def traspasos(pid):
    """Traspasos de un jugador: lista [fecha, id_equipo_destino, id_equipo_origen]. Cache 14 dias en cache/tr<pid>.json.
    None si no hay presupuesto o la API falla."""
    f = "cache/tr" + str(pid) + ".json"
    if os.path.exists(f):
        try:
            d = json.load(open(f))
            if d.get("t", 0) > time.time() - 14 * 86400:
                return d.get("d", [])
        except Exception:
            pass
    if TR["consultas"] >= MAX_TRASPASOS or agotado():
        return None
    TR["consultas"] += 1
    r = api("/transfers", player=pid)
    if r is None:
        return None
    out = []
    for blk in r:
        for t in blk.get("transfers") or []:
            tm = t.get("teams") or {}
            a = (tm.get("in") or {}).get("id")
            b = (tm.get("out") or {}).get("id")
            if t.get("date") and a and b:
                out.append([t["date"][:10], a, b])
    json.dump({"t": time.time(), "d": out}, open(f, "w"))
    return out


def _fixtures_prev(prev):
    if prev not in PREV_MEMO:
        lista = api("/fixtures", team=prev, last=HIST_MAX) or []
        PREV_MEMO[prev] = sorted(lista, key=lambda x: x["fixture"]["date"], reverse=True)
    return PREV_MEMO[prev]


def completar_traspasos(jug, tid, usados):
    """Un jugador fichado hace poco solo tiene partidos con su equipo actual. Si es habitual (3 de sus 5 ultimas
    apariciones con 45+ min), le faltan partidos respecto a su equipo y tiene menos de 20 validos, se miran sus traspasos y,
    si llego a este equipo, se le anaden (al principio) sus partidos del club anterior anteriores al traspaso.
    Esos partidos llevan "ex": True (no cuentan para la titularidad del equipo actual)."""
    for pid, e in list(jug.items()):
        if pid < 0:
            continue
        g = e["g"]
        ncal = sum(1 for x in g if calif(x))
        if ncal >= 20 or ncal < 3:
            continue
        ap = [x for x in g if (x.get("min") or 0) > 0][-5:]
        if len(ap) < 3 or sum(1 for x in ap if (x.get("min") or 0) >= MIN_JUEGO) < 3:
            continue
        if len(g) >= usados - 3:
            continue
        TR["cand"] += 1
        tr = traspasos(pid)
        if tr is None:
            TR["sin_presupuesto"] += 1
            continue
        mios = [t for t in tr if t[1] == tid and t[2] != tid]
        if not mios:
            TR["sin_traspaso"] += 1
            continue
        fecha_t, _a, prev = max(mios, key=lambda t: t[0])
        nuevos = []
        calif_n = ncal
        mirados = 0
        for x in _fixtures_prev(prev):
            if calif_n >= 20 or mirados >= 30:
                break
            if x["fixture"]["status"]["short"] not in ("FT", "AET", "PEN") or amistoso(x):
                continue
            fecha = x["fixture"]["date"][:10]
            if fecha >= fecha_t:
                continue
            fid = x["fixture"]["id"]
            if not os.path.exists("cache/p" + str(fid) + ".json"):
                if TR["fix"] >= MAX_TRASP_FIX or agotado():
                    TR["sin_presupuesto"] += 1
                    break
                TR["fix"] += 1
            mirados += 1
            d = jugadores_fixture(fid, fecha < CORTE)
            fila = [q for q in (d.get(str(prev)) or []) if q["id"] == pid]
            if not fila:
                continue
            es_h = x["teams"]["home"]["id"] == prev
            rival = x["teams"]["away" if es_h else "home"].get("name") or ""
            gg = dict(fila[0], local=es_h, rv=rival, ri=x["teams"]["away" if es_h else "home"].get("id"), fe=fecha, fid=fid, ex=True)
            nuevos.append(gg)
            if calif(gg):
                calif_n += 1
        if nuevos:
            TR["completados"] += 1
            TR["juegos"] += len(nuevos)
            nuevos.reverse()  # de mas antiguo a mas reciente
            e["g"] = nuevos + g


def hist_jug(tid):
    jug = {}
    usados = 0
    eqsaves = []
    tname = ""
    cnt = {}
    lista = api("/fixtures", team=tid, last=HIST_MAX) or []
    lista = sorted(lista, key=lambda x: x["fixture"]["date"])
    for x in reversed(lista):
        if usados >= HIST_MAX:
            break
        if x["fixture"]["status"]["short"] not in ("FT", "AET", "PEN"):
            continue
        if amistoso(x):
            continue
        fid = x["fixture"]["id"]
        viejo = x["fixture"]["date"][:10] < CORTE
        d = jugadores_fixture(fid, viejo)
        mis = d.get(str(tid))
        if not mis:
            continue
        usados += 1
        es_h = x["teams"]["home"]["id"] == tid
        tname = x["teams"]["home" if es_h else "away"].get("name") or tname
        rival = x["teams"]["away" if es_h else "home"].get("name") or ""
        rival_id = x["teams"]["away" if es_h else "home"].get("id")
        fecha = x["fixture"]["date"][:10]
        gk = [p for p in mis if p.get("pos") == "G"]
        if gk:
            eqsaves.append({
                "min": 90, "saves": sum(p["saves"] for p in gk),
                "local": es_h, "sub": False, "rv": rival, "fe": fecha})
        # supersub: hace falta en los 20 partidos mas recientes (L20)
        sal = None
        if usados <= 22:
            pares = cambios_fixture(fid)
            if pares is not None:
                sal = {}
                por_id = {q["id"]: q for q in mis}
                for a, b, _m in pares:
                    if a in por_id:
                        DIAG_CAMBIOS["pares"] += 1
                        if b in por_id and por_id[b].get("sub") is True and (por_id[b].get("min") or 0) > 0:
                            sal[a] = {k: por_id[b].get(k) or 0 for k in STATS_SS if k != "shots" or por_id[b].get(k) is not None}
                            DIAG_CAMBIOS["valid"] += 1
                        else:
                            sal[a] = None  # pareja que no cuadra: sin dato
                            DIAG_CAMBIOS["sin_datos"] += 1
        for p in mis:
            e = jug.setdefault(
                p["id"], {"n": p["n"], "pos": p["pos"], "g": []})
            g = dict(p, local=es_h, rv=rival, ri=rival_id, fe=fecha, fid=fid)
            if sal is not None and (p.get("min") or 0) > 0:
                # {} = no le sustituyeron; dict = lo que hizo quien entro; sin clave = sin dato
                if p["id"] in sal:
                    if sal[p["id"]] is not None:
                        g["ss"] = sal[p["id"]]
                else:
                    g["ss"] = {}
            e["g"].append(g)
            if calif(p):
                cnt[p["id"]] = cnt.get(p["id"], 0) + 1
        if sum(1 for v in cnt.values() if v >= 20) >= PARAR:
            break
    if eqsaves:
        jug[-tid] = {"n": "Porteros de " + tname, "pos": "G",
                     "g": eqsaves}
    for e in jug.values():
        e["g"].reverse()
    try:
        completar_traspasos(jug, tid, usados)
    except Exception as ex:
        print("aviso: completar_traspasos fallo:", str(ex)[:120])
    return jug, usados


def unico(c):
    if len(c) == 1:
        return c[0]
    return None


def compat(f1, f2):
    if f1 == f2:
        return True
    if len(f2) == 1 and f1[:1] == f2:
        return True
    if len(f1) == 1 and f2[:1] == f1:
        return True
    return difflib.SequenceMatcher(None, f1, f2).ratio() >= 0.75


def inic(t, u):
    com = [w for w in t if len(w) >= 4 and w in u]
    if len(com) != 1:
        return False
    w = com[0]
    rt = list(t)
    ru = list(u)
    rt.remove(w)
    ru.remove(w)
    if not rt or not ru:
        return False
    if not all(len(x) == 1 for x in ru):
        return False
    letras = set(x[0] for x in rt)
    return any(x in letras for x in ru)


def buscar(nombre, jug):
    jug = {k: v for k, v in jug.items() if k >= 0}
    full = norm(nombre)
    if not full:
        return None
    for pid, e in jug.items():
        if norm(e["n"]) == full:
            return pid
    t = canon_nombre(nombre)
    items = [(pid, canon_nombre(e["n"])) for pid, e in jug.items()]
    items = [(p, u) for p, u in items if u]
    c = [p for p, u in items if sorted(u) == sorted(t)]
    if c:
        return unico(c)
    f2 = " ".join(t)
    c = [p for p, u in items
         if difflib.SequenceMatcher(None, f2, " ".join(u)).ratio() >= 0.9
         and (len(u) != len(t) or compat(t[0], u[0]))]
    if c:
        return unico(c)
    if len(t) >= 2:
        k = "".join(t[1:])
        if len(k) >= 4:
            c = [p for p, u in items if len(u) >= 2
                 and "".join(u[1:]) == k and compat(t[0], u[0])]
            if c:
                return unico(c)
        c = [p for p, u in items if len(u) >= 2
             and (inic(t, u) or inic(u, t))]
        if c:
            return unico(c)
        c = [p for p, u in items if len(u) >= 2
             and (set(t) <= set(u) or set(u) <= set(t))]
        if c:
            return unico(c)
        unos = [p for p, u in items
                if len(u) == 1 and len(u[0]) >= 4 and u[0] == t[-1]]
        if len(unos) == 1:
            return unos[0]
    ape = t[-1]
    cs = [(p, u) for p, u in items if u[-1] == ape]
    if len(cs) == 1:
        p, u = cs[0]
        if len(t) == 1 or len(u) == 1:
            if len(ape) >= 4:
                return p
        elif compat(t[0], u[0]) or (len(ape) >= 6 and min(len(t[0]), len(u[0])) < 4
                                    and len(t[0]) > 1 and len(u[0]) > 1):
            # con inicial (S. Esposito vs F. Esposito) la inicial tiene que coincidir
            # mismo apellido pero nombres de pila distintos (Matheus Silva Duarte vs Bruno Duarte) = otro jugador
            return p
    elif len(cs) > 1 and len(t) > 1:
        c = [p for p, u in cs if len(u) > 1 and compat(t[0], u[0])]
        return unico(c)
    if len(t) == 1 and len(t[0]) >= 5:
        c = [p for p, u in items if len(u) >= 2 and u[0] == t[0]]
        if len(c) == 1:
            return c[0]
    return None


def referencia(juegos, stat, n, es_local):
    """Referencia L20 / L10 / L10 como local o visitante del jugador, sin
    umbrales. Solo informativa (registro de errores de cuota)."""
    try:
        jj = validos(juegos, stat)
        if not jj:
            return None
        ult = jj[-10:]
        cond = [g for g in jj if g["local"] == es_local][-10:]
        return {"l20": "%d/%d" % (sum(1 for g in jj if g[stat] >= n), len(jj)),
                "l10": "%d/%d" % (sum(1 for g in ult if g[stat] >= n), len(ult)),
                "cond": "%d/%d" % (sum(1 for g in cond if g[stat] >= n), len(cond)),
                "condTxt": "local" if es_local else "visitante"}
    except Exception:
        return None


N_LARGO = 14        # con 14 o mas partidos validos se aplica la regla normal
N_MIN_CORTA = 10    # muestra corta: de 10 a 13 partidos validos...
UMBRAL_CORTA = 0.81  # ...siempre que acierte al menos el 81 % de ellos (9/11 entra)


def prob_jug(juegos, stat, n, es_local):
    jj = validos(juegos, stat)
    N = len(jj)
    if N < N_MIN_CORTA:
        return None
    corta = N < N_LARGO
    hits = sum(1 for g in jj if g[stat] >= n)
    if corta and hits < UMBRAL_CORTA * N:
        return None
    cond = [g for g in jj if g["local"] == es_local][-10:]
    nc = len(cond)
    hc = sum(1 for g in cond if g[stat] >= n)
    ult = jj[-10:]
    h10 = sum(1 for g in ult if g[stat] >= n)
    if len(ult) < 10 or h10 < 7:
        return None
    if nc and hc < 0.7 * nc:
        return None
    p = hits / N
    if corta:
        p = (hits + 1) / (N + 2)   # muestra corta: se suma un acierto y un fallo ficticios (mas prudente)
    if nc:
        w = nc / (nc + 10)
        p = ((1 - w) * p + w * hc / nc)
    return {"N": N, "hits": hits, "h10": h10, "hc": hc, "nc": nc,
            "prob": round(p, 3), "corta": corta}


def extras(juegos, stat):
    jj = validos(juegos, stat)
    vacio = {"serie": [], "serie20": [], "media": None, "minmed": None,
             "por90": None, "tit": None, "det": [], "serieS": None}
    if not jj:
        return vacio
    vals = [g[stat] for g in jj]
    mins = sum(g["min"] for g in jj)
    por90 = None
    if mins > 0:
        por90 = round(sum(vals) * 90 / mins, 2)
    det = [{"r": g.get("rv") or "", "l": 1 if g.get("local") else 0,
            "m": g["min"], "f": g.get("fe"), "i": g.get("ri")} for g in jj]
    ss = []
    for g in jj:
        if "ss" not in g:
            ss.append(None)
        elif g["ss"] and stat not in g["ss"]:
            ss.append(None)     # le sustituyeron, pero no se sabe cuantos remates hizo quien entro
        else:
            ss.append(g["ss"].get(stat) or 0)
    ss = list(reversed(ss))[:20]
    return {
        "serieS": ss if any(v is not None for v in ss) else None,
        "serie": list(reversed(vals))[:10],
        "serie20": list(reversed(vals))[:20],
        "media": round(sum(vals) / len(vals), 2),
        "minmed": round(mins / len(jj)),
        "por90": por90,
        "tit": None,
        "det": list(reversed(det))[:20],
    }

TIT_N = 8


def titularidad(jug, e):
    """Estimacion por historial: en cuantos de los ultimos 8 partidos del equipo fue titular.
    Devuelve (porcentaje, titular, partidos) o (None, 0, 0) si no hay base."""
    if e is None:
        return None, 0, 0
    fechas = set()
    for v in jug.values():
        for g in v.get("g", []):
            if g.get("fe") and not g.get("ex"):
                fechas.add(g["fe"])
    fechas = sorted(fechas)[-TIT_N:]
    if len(fechas) < 4:
        return None, 0, 0
    tit = 0
    for g in e.get("g", []):
        if g.get("fe") in fechas and not g.get("ex") and g.get("sub") is False and (g.get("min") or 0) > 0:
            tit += 1
    return round(100 * tit / len(fechas)), tit, len(fechas)
# fin
