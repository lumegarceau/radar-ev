"""Remates de jugador COMPLETOS (con los bloqueados), de TheStatsAPI.
API-Football dejo de contar los bloqueados de cada jugador en los partidos desde el 10/12/2026 (antes los contaba en
muchos partidos, no en todos). Este programa baja los remates completos de los partidos que ya
tenemos en cache/p<partido>.json y los guarda aparte, en nuestra base. rjug.py los usa en los picks.

  cache/rb<año-mes>.json.gz  {"<partido>": {"e": estado, "mid": id en TheStatsAPI, "t": dia en que se miro,
                                            "j": {jugador: remates}, "f": [jugadores sin emparejar],
                                            "d": [jugadores en los que lo nuestro no es ni el total ni el total menos bloqueados]}}
      e = "ok"   la suma de cada equipo coincide con el total del equipo en API-Football (que si incluye bloqueados)
          "nc"   comparado y NO coincide
          "st"   no tenemos el total del equipo para comparar
          "pend" TheStatsAPI aun no tiene el detalle (se reintenta) | "nd" no lo tiene | "nf" partido no encontrado
      j = solo los jugadores cuyo total es distinto del que ya teniamos; los demas estaban bien
  cache/rbeq.json            equipo de API-Football -> equipo de TheStatsAPI
  remates_estado.json        resumen para comprobar que todo cuadra
Nunca se estima nada: lo que no viene o no se puede emparejar queda apuntado como que falta."""
import collections
import datetime
import glob
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import rjug

KEY = os.environ.get("THESTATSAPI_KEY", "")
BASE = "https://api.thestatsapi.com/api"
TOPE = int(os.environ.get("TOPE", "9000"))              # consultas como maximo en esta ejecucion
RESERVA = int(os.environ.get("RESERVA_TSA", "10000"))   # consultas del mes que se dejan sin gastar
TIEMPO = int(os.environ.get("TIEMPO_TSA", "16200"))     # segundos
CORTO = 1500            # con menos consultas que estas (la prueba gratuita) solo se hace una muestra
HOY = datetime.datetime.now(datetime.timezone.utc)
FIN = ("FT", "AET", "PEN")
T0 = time.time()
G = {"n": 0, "pausa": 0.6, "quedan": None, "limite": None, "para": ""}

# liga de API-Football -> competicion de TheStatsAPI (comprobadas en las sondas 60 y 62)
COMPS = {39: "comp_3039", 140: "comp_8814", 135: "comp_5840", 78: "comp_4643", 61: "comp_0256", 40: "comp_8321",
         2: "comp_3498", 3: "comp_7739", 141: "comp_0976", 94: "comp_8385", 88: "comp_3809", 144: "comp_8531",
         79: "comp_0406", 253: "comp_9799", 203: "comp_9235", 119: "comp_7938", 128: "comp_4540", 307: "comp_45025",
         179: "comp_6387", 207: "comp_4084", 218: "comp_4893", 262: "comp_298265", 197: "comp_4008", 13: "comp_0499",
         188: "comp_6151", 106: "comp_9711", 103: "comp_1992"}


# ---------------------------------------------------------------- TheStatsAPI
def api(ruta, **p):
    url = BASE + ruta + ("?" + urllib.parse.urlencode(p) if p else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    for intento in range(4):
        if G["para"]:
            return None
        if G["n"] >= TOPE:
            G["para"] = "tope de %d consultas de esta ejecucion" % TOPE
        elif time.time() - T0 > TIEMPO:
            G["para"] = "tiempo agotado"
        if G["para"]:
            return None
        time.sleep(G["pausa"])
        G["n"] += 1
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                cab, d = r.headers, json.load(r)
            cuota(cab)
            return d
        except urllib.error.HTTPError as e:
            cuerpo = e.read()[:300].decode("utf-8", "replace")
            if e.code == 429 and "USAGE_LIMIT" not in cuerpo:
                time.sleep(min(90, entero(e.headers.get("Retry-After")) or 30))
                continue
            if e.code == 429:
                G["para"] = "no quedan consultas en el plan"
            elif e.code in (401, 402, 403):
                G["para"] = "TheStatsAPI rechaza la clave o el plan (HTTP %d)" % e.code
            elif e.code >= 500:
                time.sleep(10)
                continue
            print("  HTTP", e.code, ruta, cuerpo[:150], flush=True)
            return None
        except Exception as e:
            print("  fallo", ruta, str(e)[:100], flush=True)
            time.sleep(5)
    return None


def entero(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def cuota(cab):
    """El ritmo y el tope salen de lo que dice la propia API en cada respuesta."""
    m = entero(cab.get("X-RateLimit-Limit"))
    if m and m > 0:
        G["pausa"] = max(0.05, 60 / m * 1.08)
    lim, q = entero(cab.get("X-Monthly-Quota-Limit")), entero(cab.get("X-Monthly-Quota-Remaining"))
    if lim and lim > 0 and q is not None:
        G["limite"], G["quedan"] = lim, q
        if q <= (RESERVA if lim > 3 * RESERVA else 5):
            G["para"] = "quedan %d consultas del mes; se guardan de reserva" % q


# ---------------------------------------------------------------- nuestra base
def leer(f, vacio):
    try:
        with (gzip.open(f, "rt", encoding="utf-8") if f.endswith(".gz") else open(f, encoding="utf-8")) as h:
            return json.load(h)
    except (OSError, ValueError, EOFError):
        return vacio


def escribir(f, d):
    tx = json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    if f.endswith(".gz"):
        tx = gzip.compress(tx, 9, mtime=0)
    with open(f + ".tmp", "wb") as h:
        h.write(tx)
    os.replace(f + ".tmp", f)


def fichero_mes(m):
    return "cache/rb%s.json.gz" % m[1][:7]


def cargar():
    base = {}
    for f in glob.glob("cache/rb*.json.gz"):
        base[f] = leer(f, {})
    return base


SUCIO = set()


def apuntar(base, m, reg):
    f = fichero_mes(m)
    reg["t"] = str(HOY.date())
    base.setdefault(f, {})[str(m[0])] = reg
    SUCIO.add(f)


def guardar(base):
    for f in SUCIO:
        escribir(f, base[f])
    SUCIO.clear()


def nuestros():
    """Partidos terminados de nuestra base que tienen estadisticas de jugador guardadas."""
    ms = {}
    # picks de remates por resolver: su partido puede no estar aun en la lista de ningun equipo (sin marcador: no se compara)
    for r in ((leer("historial.json", {}) or {}).get("sel") or {}).values():
        if (r.get("tipo") == "jugador" and r.get("mercado") == "shots" and r.get("estado") == "pendiente" and r.get("hid")
                and r.get("aid") and os.path.exists("cache/p%d.json" % r["fixture"])):
            ini = hora(r["inicio"]).astimezone(datetime.timezone.utc)
            if ini < HOY - datetime.timedelta(hours=2):
                ms[r["fixture"]] = [r["fixture"], ini.isoformat(), "FT", None, r.get("lid"), r.get("liga"), r.get("pais"), None,
                                    r["hid"], r["local"], r["aid"], r["visitante"]] + [None] * 6
    # calendario de los ultimos dias
    for f in sorted(glob.glob("cache/md*.json.gz"))[-10:]:
        for m in leer(f, None) or []:
            if m[2] in FIN and "riendl" not in (m[5] or "") and os.path.exists("cache/p%d.json" % m[0]):
                ms[m[0]] = m
    # partidos de cada equipo (mt) y enfrentamientos directos de anos anteriores (mh, los usa H2H)
    for f in glob.glob("cache/mt*.json") + glob.glob("cache/mh*.json"):
        for m in (leer(f, {}) or {}).get("m") or []:
            if m[2] in FIN and "riendl" not in (m[5] or "") and os.path.exists("cache/p%d.json" % m[0]):
                ms[m[0]] = m
    return ms


# ---------------------------------------------------------------- emparejar partidos
VACIAS = {"fc", "cf", "sc", "ac", "cd", "sk", "club", "de", "the", "real", "united", "city", "atletico", "sporting"}


def trozos(s):
    w = {x for x in rjug.norm((s or "").replace("-", " ").replace(".", " ")).split() if len(x) > 2}
    return (w - VACIAS) or w


def hora(s):
    d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def encaja(m, x, eq):
    """¿Es el mismo partido? Equipos (ya conocidos o de nombre parecido), hora y marcador.
    Si solo se reconoce a uno de los dos (Wolves / Wolverhampton), hace falta la misma hora y el mismo marcador."""
    dudas = 0
    for tid, nom, lado in ((m[8], m[9], "home_team"), (m[10], m[11], "away_team")):
        t = x.get(lado) or {}
        if str(tid) in eq:
            if eq[str(tid)] != t.get("id"):
                return False
        elif not (trozos(nom) & trozos(t.get("name"))):
            dudas += 1
    if dudas > 1:
        return False
    try:
        if abs((hora(m[1]) - hora(x["utc_date"])).total_seconds()) > (5400 if dudas else 26 * 3600):
            return False
    except (KeyError, ValueError, AttributeError):
        return False
    # el marcador puede venir con o sin prorroga; si ninguno coincide, no es el mismo partido
    s = x.get("score") or {}
    r = s.get("regulation") if isinstance(s.get("regulation"), dict) else {}
    dados = {(a, b) for a, b in ((s.get("home"), s.get("away")), (r.get("home"), r.get("away"))) if a is not None and b is not None}
    if m[12] is None or not dados:
        return not dudas
    return bool(dados & {(m[12], m[13]), (m[16], m[17])})


class Indice:
    """Partidos de TheStatsAPI vistos en esta ejecucion y que partido nuestro es cada uno."""

    def __init__(self, faltan, eq):
        self.eq, self.par, self.usados, self.votos = eq, {}, set(), collections.defaultdict(collections.Counter)
        self.dia = collections.defaultdict(list)
        self.faltan = faltan
        for m in faltan.values():
            self.dia[m[1][:10]].append(m)

    def meter(self, xs):
        n = 0
        for x in xs:
            if not x.get("id") or x["id"] in self.usados or not x.get("utc_date"):
                continue
            d = datetime.date.fromisoformat(x["utc_date"][:10])
            c = [m for k in (-1, 0, 1) for m in self.dia.get(str(d + datetime.timedelta(days=k)), ())
                 if m[0] not in self.par and encaja(m, x, self.eq)]
            if len(c) != 1:
                continue
            m = c[0]
            self.par[m[0]] = x["id"]
            self.usados.add(x["id"])
            n += 1
            for tid, lado in ((m[8], "home_team"), (m[10], "away_team")):
                self.votos[str(tid)][x[lado]["id"]] += 1
        for tid, v in self.votos.items():
            (a, na), total = v.most_common(1)[0], sum(v.values())
            if tid not in self.eq and na >= 2 and na >= 0.8 * total and a not in self.eq.values():
                self.eq[tid] = a
        return n


def paginas(desde, tope_pag, **p):
    pag = 1
    while pag <= tope_pag:
        r = api("/football/matches", status="finished", per_page=100, page=pag, **p)
        if r is None:
            return
        d = r.get("data") or []
        yield d
        if not d or pag >= ((r.get("meta") or {}).get("total_pages") or 1) or d[-1].get("utc_date", "")[:10] < desde:
            return
        pag += 1


def indexar(ix, corto):
    """Primero las competiciones conocidas; despues, equipo a equipo, lo que siga sin aparecer (copas, otras ligas, Brasil)."""
    porliga = collections.defaultdict(list)
    for m in ix.faltan.values():
        porliga[m[4]].append(m)
    orden = [l for l in sorted(COMPS, key=lambda l: -len(porliga[l])) if porliga[l]]
    for lid in orden[:3] if corto else orden:
        f = sorted(m[1][:10] for m in porliga[lid])
        a = str(datetime.date.fromisoformat(f[0]) - datetime.timedelta(days=1))
        b = str(datetime.date.fromisoformat(f[-1]) + datetime.timedelta(days=1))
        n = sum(ix.meter(d) for d in paginas(a, 1 if corto else 30, competition_id=COMPS[lid], date_from=a, date_to=b))
        print("  %s: %d de %d partidos encontrados" % (porliga[lid][0][5], n, len(f)), flush=True)
    if corto:
        return
    vistos = set()
    while not G["para"]:
        cola = collections.Counter()
        for k, m in ix.faltan.items():
            if k not in ix.par:
                cola.update(t for t in (str(m[8]), str(m[10])) if t in ix.eq and t not in vistos)
        if not cola:
            break
        t = cola.most_common(1)[0][0]
        vistos.add(t)
        f = sorted(m[1][:10] for k, m in ix.faltan.items() if k not in ix.par and int(t) in (m[8], m[10]))
        a = str(datetime.date.fromisoformat(f[0]) - datetime.timedelta(days=1))
        b = str(datetime.date.fromisoformat(f[-1]) + datetime.timedelta(days=1))
        for d in paginas(a, 5, team_id=ix.eq[t], date_from=a, date_to=b):
            ix.meter(d)
    print("  equipos mirados uno a uno: %d | partidos encontrados en total: %d de %d" % (len(vistos), len(ix.par), len(ix.faltan)), flush=True)


# ---------------------------------------------------------------- emparejar jugadores
def cruzar(nos, ell):
    """nos: jugadores de API-Football que jugaron. ell: los de TheStatsAPI. Devuelve {id nuestro: jugador de ellos}.
    Solo por el nombre; los minutos y los remates (los nuestros = total, con o sin bloqueados) sirven para confirmar o desempatar."""
    def igual(a, b):
        s = b["shooting"]
        return a["shots"] in (s["total_shots"], s["total_shots"] - (s.get("blocked_shots") or 0))

    def cerca(a, b, margen):
        return abs((a["min"] or 0) - (b.get("minutes_played") or 0)) <= margen
    libres, out, quedan = {a["id"]: a for a in nos}, {}, list(ell)
    for vuelta in (1, 2, 3):
        resto, props = [], collections.defaultdict(list)
        for b in quedan:
            c = {i: a for i, a in libres.items() if (vuelta == 1 and cerca(a, b, 12)) or (vuelta > 1 and cerca(a, b, 3) and igual(a, b))}
            if vuelta < 3:
                i = rjug.buscar(b.get("player_name"), {k: {"n": a["n"]} for k, a in c.items()})
            else:
                t = {w for w in rjug.norm(b.get("player_name")).split() if len(w) >= 4}
                z = [k for k, a in c.items() if t & set(rjug.norm(a["n"]).split())]
                i = z[0] if len(z) == 1 else None
            if i is None:
                resto.append(b)
            else:
                props[i].append(b)
        for i, bs in props.items():
            if len(bs) == 1:
                out[i] = bs[0]
                del libres[i]
            else:
                resto += bs
        quedan = resto
    return out, quedan


def equipos_de(pj, cr):
    """Que equipo de ellos es cada uno de los nuestros, segun los jugadores emparejados."""
    r = {}
    for tid, lista in pj.items():
        v = collections.Counter(cr[p["id"]].get("team_id") for p in lista if p["id"] in cr)
        if v:
            r[tid] = v.most_common(1)[0][0]
    return r


def partido(m, mid, cuenta):
    """Baja un partido y devuelve lo que se guarda (None = no se pudo preguntar)."""
    r = api("/football/matches/%s/player-stats" % mid)
    if r is None:
        return None
    ell = [p for p in r.get("data") or [] if (p.get("minutes_played") or 0) > 0 and (p.get("shooting") or {}).get("total_shots") is not None]
    det = (r.get("meta") or {}).get("detailed_stats")
    if det != "available" or len(ell) < 20:
        viejo = (HOY.date() - datetime.date.fromisoformat(m[1][:10])).days > 10
        return {"e": "nd" if viejo else "pend", "mid": mid}
    d = leer("cache/p%d.json" % m[0], {})
    pj = {t: [p for p in l if (p.get("min") or 0) > 0] for t, l in d.items() if t != "v"}
    nos = [p for l in pj.values() for p in l]
    cr, sobran = cruzar(nos, ell)
    if len(cr) < 0.6 * len(nos) or not nos:
        return {"e": "nf", "mid": mid}          # demasiados nombres distintos: no parece el mismo partido
    j, dist = {}, []
    for p in nos:
        b = cr.get(p["id"])
        if not b:
            continue
        s = b["shooting"]
        cuenta["jug"] += 1
        igual = p["shots"] in (s["total_shots"], s["total_shots"] - (s.get("blocked_shots") or 0))
        cuenta["exactos" if igual else "distintos"] += 1
        if not igual:
            dist.append(p["id"])
        if s["total_shots"] != p["shots"]:
            j[str(p["id"])] = s["total_shots"]
            cuenta["corregidos"] += 1
    falta = [p["id"] for p in nos if p["id"] not in cr]
    cuenta["sin_pareja"] += len(falta)
    st = leer("cache/s%d.json" % m[0], {})
    te = equipos_de(pj, cr)
    sumas = {t: sum(b["shooting"]["total_shots"] for b in ell if b.get("team_id") == te.get(t)) for t in (str(m[8]), str(m[10]))}
    tot = {t: (st.get(t) or {}).get("shots") for t in sumas}
    e = "st" if None in tot.values() or len(set(te.values())) != 2 else "ok" if sumas == tot else "nc"
    reg = {"e": e, "mid": mid, "j": j}
    if falta:
        reg["f"] = falta
    if dist:
        reg["d"] = dist
    if e == "nc":
        reg["s"] = [[sumas[t], tot[t]] for t in sumas]
    return reg


# ---------------------------------------------------------------- resumen
def resumen(base, ms, cuenta):
    todo = {k: r for f in base.values() for k, r in f.items()}
    est = collections.Counter(r["e"] for r in todo.values())
    ligas = collections.defaultdict(collections.Counter)
    for k, m in ms.items():
        ligas["%s (%s)" % (m[5], m[6])][(todo.get(str(k)) or {"e": "falta"})["e"]] += 1
    sel = (leer("historial.json", {}) or {}).get("sel") or {}
    pk = collections.Counter()
    for r in sel.values():
        if r.get("tipo") != "jugador" or r.get("mercado") != "shots" or r.get("estado") not in ("ganada", "perdida"):
            continue
        x = todo.get(str(r.get("fixture")))
        pk[r["estado"]] += 1
        if not x or x["e"] not in ("ok", "st", "nc") or r.get("pid") is None or r["pid"] in x.get("f", ()):
            pk[r["estado"] + "_sin_comprobar"] += 1
        elif r["estado"] == "perdida" and x["j"].get(str(r["pid"]), -1) >= r["linea"]:
            pk["perdida_que_cumplio"] += 1
    ok, nc = est["ok"], est["nc"]
    d = {"actualizado": HOY.isoformat(timespec="minutes"), "consultas": G["n"], "quedan_mes": G["quedan"], "limite_mes": G["limite"],
         "parada": G["para"], "partidos_nuestros": len(ms), "estados": est, "jugadores_esta_vez": cuenta, "picks": pk,
         "ligas": {k: v for k, v in sorted(ligas.items(), key=lambda z: -sum(z[1].values()))[:60]},
         "no_cuadran": [[k, r["mid"], r.get("s")] for k, r in todo.items() if r["e"] == "nc"][-60:]}
    with open("remates_estado.json", "w", encoding="utf-8") as h:
        json.dump(d, h, ensure_ascii=False, indent=1)
    print("\n================ RESUMEN ================")
    print("DIAG remates: consultas %d (quedan %s de %s este mes) | parada: %s" % (G["n"], G["quedan"], G["limite"], G["para"] or "no"))
    print("DIAG remates: partidos nuestros %d | completos %d | sin total para comparar %d | no cuadran %d | pendientes %d | "
          "no lo tienen %d | no encontrados %d" % (len(ms), ok, est["st"], nc, est["pend"], est["nd"], est["nf"]))
    print("DIAG remates: jugadores de esta vez %d | cuadran con lo nuestro (con o sin bloqueados) %d, distintos %d | corregidos %d | sin pareja %d" % (
        cuenta["jug"], cuenta["exactos"], cuenta["distintos"], cuenta["corregidos"], cuenta["sin_pareja"]))
    print("DIAG remates: picks de remates perdidos %d | de ellos cumplieron con los bloqueados %d | sin comprobar %d (no se ha cambiado ninguno)" % (
        pk["perdida"], pk["perdida_que_cumplio"], pk["perdida_sin_comprobar"]))


def main():
    if not KEY:
        sys.exit("falta THESTATSAPI_KEY")
    ms, base = nuestros(), cargar()
    eq = leer("cache/rbeq.json", {})
    hechos = {k: r for f in base.values() for k, r in f.items()}

    def toca(k, m):
        r = hechos.get(str(k))
        if r is None:
            return True
        reciente = (HOY.date() - datetime.date.fromisoformat(m[1][:10])).days <= 14
        if r["e"] == "nf" and "mid" not in r and not r.get("v"):
            return True             # no encontrado con la version anterior: se busca una vez mas
        return reciente and (r["e"] == "pend" or r["e"] == "nf" and r["t"] != str(HOY.date()))
    faltan = {k: m for k, m in ms.items() if toca(k, m)}
    print("partidos nuestros: %d | por completar: %d" % (len(ms), len(faltan)), flush=True)
    cuenta = collections.Counter()
    if faltan:
        api("/football/competitions", per_page=1)         # una consulta para saber cuantas quedan
        corto = G["quedan"] is not None and G["quedan"] < CORTO
        if corto:
            print("quedan solo %d consultas: se hace una muestra" % G["quedan"])
        ix = Indice(faltan, eq)
        indexar(ix, corto)
        escribir("cache/rbeq.json", eq)
        completo = not corto and not G["para"]
        picks = {r.get("fixture") for r in ((leer("historial.json", {}) or {}).get("sel") or {}).values()
                 if r.get("tipo") == "jugador" and r.get("mercado") == "shots"}
        # primero los partidos con picks de remates; despues, del mas nuevo al mas antiguo
        n = 0
        for k in sorted(ix.par, key=lambda k: (k in picks, faltan[k][1]), reverse=True):
            try:
                reg = partido(faltan[k], ix.par[k], cuenta)
            except Exception as e:
                print("  aviso: partido", k, repr(e)[:120], flush=True)
                continue
            if G["para"] and reg is None:
                break
            if reg is None:
                continue
            apuntar(base, faltan[k], reg)
            n += 1
            if n % 250 == 0:
                guardar(base)
                print("  %d de %d partidos (%d min)" % (n, len(ix.par), (time.time() - T0) / 60), flush=True)
        if completo:
            for k, m in faltan.items():
                if k not in ix.par:
                    apuntar(base, m, {"e": "nf", "v": 2})
        guardar(base)
    resumen(base, ms, cuenta)


if __name__ == "__main__":
    main()
