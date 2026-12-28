import atexit
import gzip
import json
import os
import random
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

KEY = os.environ.get("API_FOOTBALL_KEY", "")
BASE = "https://v3.football.api-sports.io"
PAUSA = float(os.environ.get("PAUSA", "0.15"))
LIMITE = int(os.environ.get("LIMITE", "6800"))
RESERVA = int(os.environ.get("RESERVA", "200"))  # peticiones del dia que se dejan sin gastar
TIEMPO = int(os.environ.get("TIEMPO", "2700"))
t0 = time.time()
gasto = [0]
os.makedirs("cache", exist_ok=True)


def agotado():
    if gasto[0] >= LIMITE:
        return True
    return time.time() - t0 > TIEMPO


# ================= NUESTRA BASE DE PARTIDOS =================
# Los partidos de cada equipo se guardan en cache/ y NO se vuelven a pedir. Para ponerlos al dia basta con una consulta
# por dia de calendario ("que partidos hay ese dia en todo el mundo"): los terminados se anaden a cada equipo.
#   cache/mt<equipo>.json      ultimos partidos de un equipo
#   cache/mh<a>-<b>.json       enfrentamientos directos
#   cache/md<fecha>.json.gz    partidos terminados de un dia ya cerrado
#   cache/my<liga>-<temp>.json.gz  temporada ya acabada de una liga (arbitros)
# Si falta algo o una consulta falla se pide como siempre: nunca se rellena nada.
# BASE=0 en el workflow lo desactiva y vuelve a la forma antigua.
BASE_ON = os.environ.get("BASE", "1") != "0"
MEMO_MIN = int(os.environ.get("MEMO_MIN", "60"))
TMP = os.path.join(tempfile.gettempdir(), "base_af")
# el bucle de errores (RAPIDO) no guarda en el repositorio: escribe solo en el disco temporal
DESTINO = TMP if os.environ.get("RAPIDO") else "cache"
REPASO = 14 * 86400        # cada 14-20 dias se vuelve a pedir la lista entera de un equipo, por si algo cambio
VERIF = [int(os.environ.get("VERIF_BASE", "3"))]   # equipos por programa que se comparan con la API para vigilar la base
FIN = ("FT", "AET", "PEN")
ahorro = [0]
BD = {"base": 0, "nuevas": 0, "dias": 0, "comprobados": 0, "distintos": 0}
_dias = {}


def _leer(f):
    try:
        with (gzip.open(f, "rt", encoding="utf-8") if f.endswith(".gz") else open(f, encoding="utf-8")) as h:
            return json.load(h)
    except (OSError, ValueError, EOFError):
        return None


def _escribir(f, d):
    try:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        tx = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if f.endswith(".gz"):
            tx = gzip.compress(tx, 9, mtime=0)
        tmp = "%s.%d" % (f, os.getpid())
        with open(tmp, "wb") as h:
            h.write(tx)
        os.replace(tmp, f)
    except OSError as e:
        print("base: no se pudo guardar", f, str(e)[:60])


def _guardado(nombre):
    """Lo guardado con ese nombre (en el repositorio o en el disco temporal, lo mas reciente)."""
    c = [d for d in (_leer(os.path.join(x, nombre)) for x in {"cache", DESTINO}) if isinstance(d, dict) and "h" in d]
    return max(c, key=lambda d: d["h"]) if c else None


def _corto(x):
    f, l, t, g = x["fixture"], x.get("league") or {}, x["teams"], x.get("goals") or {}
    m = (x.get("score") or {}).get("halftime") or {}
    e = (x.get("score") or {}).get("fulltime") or {}
    return [f["id"], f["date"], f["status"]["short"], f.get("referee"), l.get("id"), l.get("name"), l.get("country"),
            l.get("season"), t["home"]["id"], t["home"].get("name"), t["away"]["id"], t["away"].get("name"),
            g.get("home"), g.get("away"), m.get("home"), m.get("away"), e.get("home"), e.get("away")]


def _largo(m):
    return {"fixture": {"id": m[0], "date": m[1], "status": {"short": m[2]}, "referee": m[3]},
            "league": {"id": m[4], "name": m[5], "country": m[6], "season": m[7]},
            "teams": {"home": {"id": m[8], "name": m[9]}, "away": {"id": m[10], "name": m[11]}},
            "goals": {"home": m[12], "away": m[13]}, "score": {"halftime": {"home": m[14], "away": m[15]}, "fulltime": {"home": m[16], "away": m[17]}}}


def _dia(d):
    """Todos los partidos del dia d (UTC), en corto. None si no se han podido conseguir."""
    if d in _dias:
        return _dias[d]
    ahora = datetime.now(timezone.utc)
    cerrado = ahora >= datetime(d.year, d.month, d.day, 12, tzinfo=timezone.utc) + timedelta(days=1)
    nombre = "md%s.json.gz" % d
    if cerrado:
        for x in ("cache", DESTINO):
            r = _leer(os.path.join(x, nombre))
            if r:
                _dias[d] = r
                return r
    f = os.path.join(TMP, "hoy%s.json" % d)
    vale = 3600 if d > ahora.date() else 300      # el dia en curso caduca a los 5 minutos
    try:
        r = _leer(f) if not cerrado and time.time() - os.path.getmtime(f) < vale else None
    except OSError:
        r = None
    if not r:
        r = _pedir("/fixtures", date=str(d))
        BD["dias"] += 1
        r = [_corto(x) for x in r] if r else None
        if r and cerrado:
            r = [m for m in r if m[2] in FIN]
            if r:
                _escribir(os.path.join(DESTINO, nombre), r)
        elif r:
            _escribir(f, r)
    _dias[d] = r or None
    return _dias[d]


def _entera(nombre, ruta, p, tope):
    """Pide la lista completa y la guarda (solo partidos terminados)."""
    ahora = int(time.time())
    r = _pedir(ruta, **p)
    if r is None:
        return None
    ms = sorted((m for m in map(_corto, r) if m[2] in FIN), key=lambda m: m[1], reverse=True)[:tope]
    if ms or ruta != "/fixtures":
        _escribir(os.path.join(DESTINO, nombre), {"c": ahora, "h": ahora, "m": ms})
    BD["nuevas"] += 1
    return ms


def _lista(nombre, ruta, p, tope, equipos):
    """Partidos terminados de un equipo (o entre dos), leidos de nuestra base y puestos al dia con el calendario."""
    g = _guardado(nombre)
    ahora = time.time()
    if g is None or ahora - g["c"] > REPASO + (sum(equipos) % 7) * 86400:
        ms = _entera(nombre, ruta, p, tope)
        return None if ms is None else [_largo(m) for m in ms]
    hoy = datetime.now(timezone.utc).date()
    d = datetime.fromtimestamp(g["h"], timezone.utc).date() - timedelta(days=2)
    ms = {m[0]: m for m in g["m"]}
    cambia = False
    while d <= hoy:
        x = _dia(d)
        if x is None:        # sin calendario de ese dia no se sabe si jugo: se pide la lista entera, como antes
            ms = _entera(nombre, ruta, p, tope)
            return None if ms is None else [_largo(m) for m in ms]
        for m in x:
            if m[2] in FIN and equipos <= {m[8], m[10]} and ms.get(m[0]) != m:
                ms[m[0]] = m
                cambia = True
        d += timedelta(days=1)
    ms = sorted(ms.values(), key=lambda m: m[1], reverse=True)[:tope]
    if VERIF[0] > 0 and ruta == "/fixtures" and random.random() < 0.1 and not agotado():
        VERIF[0] -= 1
        r = _pedir(ruta, **p)
        if r is not None:
            BD["comprobados"] += 1
            v = sorted((m for m in map(_corto, r) if m[2] in FIN), key=lambda m: m[1], reverse=True)[:tope]
            n = min(20, len(v))
            if [(m[0], m[12:]) for m in v[:n]] != [(m[0], m[12:]) for m in ms[:n]]:
                BD["distintos"] += 1
                print("OJO base: el equipo", sorted(equipos), "no coincide con la API; se usa la API")
                ms, cambia = v, True
    if cambia or ahora - g["h"] > 5 * 86400:
        _escribir(os.path.join(DESTINO, nombre), {"c": g["c"], "h": int(ahora), "m": ms})
    BD["base"] += 1
    ahorro[0] += 1
    return [_largo(m) for m in ms]


def _calendario(p):
    """Partidos de una liga entre dos fechas, sacados del calendario mundial de cada dia. None si falta algun dia."""
    d, fin = date.fromisoformat(p["from"]), date.fromisoformat(p["to"])
    out = []
    while d <= fin:
        x = _dia(d)
        if x is None:
            return None
        out += [m for m in x if m[4] == p["league"] and m[7] == p["season"]]
        d += timedelta(days=1)
    ahorro[0] += 1
    return [_largo(m) for m in sorted(out, key=lambda m: m[1])]


def _temporada(p):
    """Temporada ya acabada de una liga: no cambia, se guarda para siempre."""
    nombre = "my%s-%s.json.gz" % (p["league"], p["season"])
    r = _leer(os.path.join("cache", nombre)) or _leer(os.path.join(DESTINO, nombre))
    if r:
        ahorro[0] += 1
    else:
        r = _pedir("/fixtures", **p)
        if r is None:
            return None
        r = [_corto(x) for x in r]
        if r:
            _escribir(os.path.join(DESTINO, nombre), r)
    return [_largo(m) for m in r]


def _de_base(ruta, p):
    """(True, respuesta) si la consulta se resuelve con nuestra base; (False, None) si hay que ir a la API."""
    k = set(p)
    if ruta == "/fixtures" and k == {"team", "last"}:
        return True, _lista("mt%s.json" % p["team"] if p["last"] == 40 else "mt%s-%s.json" % (p["team"], p["last"]),
                            ruta, p, p["last"], {p["team"]})
    if ruta == "/fixtures/headtohead" and k == {"h2h", "last"}:
        ids = [int(x) for x in p["h2h"].split("-")]
        return True, _lista("mh%d-%d.json" % (min(ids), max(ids)), ruta, p, p["last"], set(ids))
    if ruta == "/fixtures" and k == {"league", "season", "from", "to"}:
        r = _calendario(p)
        return r is not None, r
    if ruta == "/fixtures" and k == {"league", "season"}:
        h = date.today()
        if p["season"] < (h.year if h.month >= 8 else h.year - 1):
            return True, _temporada(p)
    if ruta == "/transfers" and not p.get("player"):
        return True, []
    return False, None


def _memo(ruta, p):
    """Cuotas y bajas: cambian, pero dentro de la misma pasada no se piden dos veces."""
    if MEMO_MIN > 0 and ruta in ("/odds", "/injuries"):
        return os.path.join(TMP, urllib.parse.quote(ruta + "?" + urllib.parse.urlencode(sorted(p.items())), safe="") + ".json")
    return None


def api(ruta, **p):
    if BASE_ON:
        hecho, r = _de_base(ruta, p)
        if hecho:
            return r
    f = _memo(ruta, p)
    if f:
        try:
            if time.time() - os.path.getmtime(f) < MEMO_MIN * 60:
                r = _leer(f)
                if r is not None:
                    ahorro[0] += 1
                    return r
        except OSError:
            pass
    r = _pedir(ruta, **p)
    if f and r is not None:
        _escribir(f, r)
    return r


def _diag_memo():
    if gasto[0] or ahorro[0]:
        print("DIAG consultas: API-Football %d | ahorradas %d" % (gasto[0], ahorro[0]))
        print("DIAG base: listas leidas de nuestra base %d | listas pedidas enteras %d | dias de calendario pedidos %d | "
              "comprobados con la API %d, distintos %d" % (
                  BD["base"], BD["nuevas"], BD["dias"], BD["comprobados"], BD["distintos"]))


atexit.register(_diag_memo)


def _pedir(ruta, **p):
    q = urllib.parse.urlencode(p)
    hd = {"x-apisports-key": KEY}
    req = urllib.request.Request(BASE + ruta + "?" + q, headers=hd)
    for i in range(3):
        if agotado():
            return None
        time.sleep(PAUSA)
        gasto[0] += 1
        try:
            resp = urllib.request.urlopen(req, timeout=30)
            quedan = resp.headers.get("x-ratelimit-requests-remaining")
            j = json.load(resp)
        except Exception as e:
            print("fallo conexion", ruta, str(e)[:60])
            time.sleep(5)
            continue
        err = j.get("errors")
        if err:
            print("error API", ruta, err)
            if isinstance(err, dict) and "requests" in err:
                gasto[0] = LIMITE
                return None
            if "rateLimit" in str(err):
                time.sleep(30)
                continue
            return None
        if quedan and str(quedan).isdigit() and int(quedan) < RESERVA:
            print("API-Football: quedan", quedan, "peticiones hoy; se para para no agotarlas")
            gasto[0] = LIMITE
        return j["response"]
    return None


# ---- Regla v1: probabilidad calibrada + anclaje al mercado -------------------
# El modelo v0 (rachas L20/L10/cond) sobreestimaba la probabilidad real (con 2000
# apuestas resueltas). v1 la corrige y la mezcla con lo que dice el mercado:
#   logit(p) = -0.24 + 0.33*logit(p_modelo) + 0.52*logit(1/cuota_mediana)
import math as _m


def _logit(p):
    p = min(max(p, 0.02), 0.98)
    return _m.log(p / (1 - p))


CUOTA_MIN = 1.40           # cuota minima del radar
CUOTA_MIN_L20 = 1.30       # de 1,30 a 1,40 solo entra quien ha cumplido el 90 % en sus ultimos 20 partidos


def pasa_cuota(cuota, l20):
    """l20: texto "aciertos/partidos". Por debajo de 1,40 exige el 90 % con 14 partidos o mas."""
    if cuota >= CUOTA_MIN:
        return True
    if cuota < CUOTA_MIN_L20:
        return False
    try:
        a, n = (int(z) for z in str(l20).split("/"))
    except ValueError:
        return False
    return n >= 14 and 10 * a >= 9 * n


def calibrar(p_modelo, cuotas):
    """p_modelo: 0-1. cuotas: dict casa->cuota o lista de cuotas. Devuelve prob calibrada."""
    try:
        cs = sorted(float(c) for c in (cuotas.values() if hasattr(cuotas, "values") else cuotas) if c and float(c) > 1)
        if not cs:
            return p_modelo
        med = cs[len(cs) // 2] if len(cs) % 2 else (cs[len(cs) // 2 - 1] + cs[len(cs) // 2]) / 2
        z = -0.24 + 0.33 * _logit(p_modelo) + 0.52 * _logit(1 / med)
        return round(1 / (1 + _m.exp(-z)), 4)
    except Exception:
        return p_modelo
