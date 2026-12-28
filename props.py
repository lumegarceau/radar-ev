import difflib
import json
import os
import sys
import statistics
ALLJ = {}  # todas las cuotas de jugador (para la pestaña Racha)
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from rcommon import api, gasto, calibrar, pasa_cuota, CUOTA_MIN_L20
import rvalue as rv
import rwina as rw
import rbway
import rjug
import rnivel
import conv
import detector as det

MAD = ZoneInfo("Europe/Madrid")
# Pasada rapida de errores de cuota (errores_rapido.yml): solo lee cuotas y alimenta el detector, sin modelo ni publicacion
RAPIDO = bool(os.environ.get("RAPIDO"))
TEMP = 2026
DIAS = 3
LIGAS = {
    2: ("Europa", "Champions League"),
    3: ("Europa", "Europa League"),
    140: ("España", "LaLiga"),
    141: ("España", "Segunda División"),
    39: ("Inglaterra", "Premier League"),
    40: ("Inglaterra", "Championship"),
    135: ("Italia", "Serie A"),
    547: ("Italia", "Supercopa de Italia"),
    61: ("Francia", "Ligue 1"),
    78: ("Alemania", "Bundesliga"),
    88: ("Países Bajos", "Eredivisie"),
    94: ("Portugal", "Primeira Liga"),
    253: ("Estados Unidos", "MLS"),
    5: ("Europa", "Nations League"),
    71: ("Brasil", "Brasileirão"),
    144: ("Bélgica", "Jupiler Pro League"),
    79: ("Alemania", "2. Bundesliga"),
    203: ("Turquía", "Süper Lig"),
    119: ("Dinamarca", "Superliga"),
    128: ("Argentina", "Liga Argentina"),
    13: ("Sudamérica", "Copa Libertadores"),
    307: ("Arabia Saudí", "Saudi Pro League"),
    179: ("Escocia", "Scottish Premiership"),
    207: ("Suiza", "Super League Suiza"),
    218: ("Austria", "Bundesliga Austria"),
    262: ("México", "Liga MX"),
    197: ("Grecia", "Super League Grecia"),
    188: ("Australia", "A-League"),
    106: ("Polonia", "Ekstraklasa"),
    103: ("Noruega", "Eliteserien"),
}
PAIS_API = {128: "Argentina", 307: "Saudi-Arabia", 179: "Scotland", 207: "Switzerland",
            218: "Austria", 262: "Mexico", 197: "Greece", 13: "World",
            188: "Australia", 106: "Poland", 103: "Norway"}
SRIDS = set([
    "sr:tournament:8", "sr:tournament:54", "sr:tournament:17",
    "sr:tournament:18", "sr:tournament:23", "sr:tournament:34",
    "sr:tournament:35", "sr:tournament:37", "sr:tournament:238",
    "sr:tournament:7", "sr:tournament:679", "sr:tournament:23755",
    "sr:tournament:242",
    "sr:tournament:341",
    "sr:tournament:325", "sr:tournament:38", "sr:tournament:44",
    "sr:tournament:52", "sr:tournament:39",
    "sr:tournament:155",
    "sr:tournament:384", "sr:tournament:955", "sr:tournament:36",
    "sr:tournament:215", "sr:tournament:45", "sr:tournament:27464",
    "sr:tournament:185",
    "sr:tournament:136", "sr:tournament:202", "sr:tournament:20",
])
NOM = {
    "shots": "remates",
    "sot": "remates a puerta",
    "fouls": "faltas cometidas",
    "drawn": "faltas recibidas",
    "saves": "paradas",
    "tk": "entradas",
    "goals": "goles",
}
# Cuotas que una casa asigna al jugador equivocado en ValueStats: (casa, nombre normalizado).
# Se compara con el nombre que da ValueStats y con el de API-Football. Para anadir uno, solo hay que
# poner otra pareja en esta lista.
EXCLUIR_CASA_JUGADOR = set([
    ("Daznbet", "gavi"),
    ("Daznbet", "pedri"),
    ("Daznbet", "pedro gonzalez lopez"),
    ("Daznbet", "gonzalez lopez pedro"),
    ("Codere", "pedro guilherme abreu"),
    ("Codere", "pedro guilherme"),
    ("Codere", "pedro"),
    # Gran Casino Madrid no ofrece los remates a puerta de Mbappe en su web (confirmado a mano el 07/12/2026)
    ("Gran Casino Madrid", "kylian mbappe"),
    ("Gran Casino Madrid", "k mbappe"),
    ("Gran Casino Madrid", "mbappe"),
])


# Mercados que ValueStats da para una casa y que no existen en su web: (casa, mercado).
# Daznbet "faltas recibidas" SI existe (se llama "Faltas ganadas por el jugador"), asi que esta vacia.
EXCLUIR_CASA_STAT = set([
    # William Hill da "entradas ganadas", que no es lo mismo que "entradas" (siempre salen mas altas).
    ("William Hill", "tk"),
])


# Casas cuyos precios siguen de cerca a las demas: si una de ellas se dispara en varios mercados de un
# mismo jugador, casi seguro es que ValueStats le ha asignado las cuotas de OTRO jugador (nombres
# del tipo "Gonzalez Lopez, Pedro" = Pedri). Bet365, Betsson, Kirolbet, Winamax, Bwin... suelen ir altas
# en las colas largas, asi que no se vigilan.
CASAS_VIGILADAS = set(["Daznbet", "Codere", "Eldorado", "Gran Casino Madrid", "Betinia",
                       "Sportium", "Marcaapuestas", "Betway"])


def _pm_jug(g, stat, n, es_local):
    """Probabilidad del modelo del radar (la misma que usa la lista) para el detector de errores."""
    try:
        r = rjug.prob_jug(g or [], stat, n, es_local)
        return r["prob"] if r else None
    except Exception:
        return None

def casas_sospechosas(cu):
    """(casa, pid) con >= 4 mercados del jugador a >= 1,6 veces la mediana de las demas casas
    (y al menos el 65 % de los comparados)."""
    por = {}
    for key, d in cu.items():
        if key[1] < 0:
            continue
        for casa, c in d.items():
            if casa not in CASAS_VIGILADAS:
                continue
            otros = [v for b, v in d.items() if b != casa]
            if len(otros) < 3:
                continue
            m = statistics.median(otros)
            if m > 0:
                por.setdefault((casa, key[1]), []).append(c / m)
    malos = set()
    for k, L in por.items():
        altos = sum(1 for r in L if r >= 1.6)
        if altos >= 4 and altos >= 0.65 * len(L):
            malos.add(k)
    return malos


def excluida(casa, *nombres):
    for n in nombres:
        if (casa, rjug.norm(n)) in EXCLUIR_CASA_JUGADOR:
            return True
    return False


memo = {}
sqm = {}
conv_memo = {}
conv_diag = {}
dbg = {}


def cuenta(k):
    dbg[k] = dbg.get(k, 0) + 1


def hist(tid):
    if tid not in memo:
        memo[tid] = rjug.hist_jug(tid)
    return memo[tid]


def squad(tid):
    if tid not in sqm:
        sqm[tid] = rjug.plantilla(tid)
    return sqm[tid]


def bajas(fid):
    out = {}
    if RAPIDO:
        return out
    for i in api("/injuries", fixture=fid) or []:
        p = i.get("player") or {}
        if p.get("id") is None:
            continue
        out[p["id"]] = (p.get("type") or "", p.get("reason") or "")
    return out


def buscar_wina(loc, vis, dt, lista):
    mejor = None
    pm = 0
    for w in lista:
        if not w.get("inicio"):
            continue
        if abs(w["inicio"] - dt.timestamp()) > 10800:
            continue
        s1 = rv.sim(loc, w["c1"])
        s2 = rv.sim(vis, w["c2"])
        if min(s1, s2) < 0.5:
            continue
        p = (s1 + s2) / 2
        if p > pm:
            mejor = w
            pm = p
    if pm >= 0.62:
        return mejor
    return None


def leer_winamax(ts):
    for i in range(3):
        try:
            return rw.partidos(SRIDS, ts, ts + (DIAS + 1) * 86400)
        except Exception as e:
            print("winamax intento", i + 1, "fallo", repr(e)[:100])
            time.sleep(30)
    return None


hoy = datetime.now(MAD).date()
fechas = [str(hoy + timedelta(days=i)) for i in range(DIAS + 1)]
rango = {"from": fechas[0], "to": fechas[-1]}
vo = {}
for f in fechas:
    for o in rv.listar(f):
        vo[rv.idde(o)] = o
vo = list(vo.values())
print("valueodds:", len(vo), "partidos")
ts = datetime.now(MAD).timestamp()
wm = leer_winamax(ts)
wina_ok = wm is not None
if not wina_ok:
    wm = []
    print("SIN WINAMAX en esta pasada: solo valueodds")
print("winamax:", len(wm), "partidos")
bw = rbway.cargar()
print("betway:", len(bw), "partidos")
# Kirolbet y Juegging comparten cuotas: se leen en Juegging y se muestran como Kirolbet
BETFAIR = rbway.cargar("betfair.json", 5)
ESP = [("Sportium", rbway.cargar("sportium.json")),
       ("Marcaapuestas", rbway.cargar("marca.json")),
       ("Kirolbet", rbway.cargar("juegging.json")),
       ("Betsson", rbway.cargar("betsson.json", 5)),
       ("Betfair", BETFAIR),
       ("PokerStars", BETFAIR),
       ("Eldorado", rbway.cargar("eldorado.json", 5)),  # PokerStars = misma plataforma y cuotas que Betfair
       ("Betinia", rbway.cargar("betinia.json", 8)),
       ("Betano", rbway.cargar("betano.json", 10))]  # se lee una vez al dia (12:00) fuera del radar; pasadas 10 h no se usa
print("sportium:", len(ESP[0][1]), "partidos | marca:", len(ESP[1][1]),
      "partidos | kirolbet:", len(ESP[2][1]), "partidos | betsson:",
      len(ESP[3][1]), "partidos | betfair:", len(ESP[4][1]), "partidos | eldorado:", len(ESP[6][1]), "partidos")

nuevos = []
sin_u = {}
sin_v = set()
con_u = set()
n_part = 0
n_vo = 0
n_inj = 0
omit_baja = 0
for lid, (pais, liga) in LIGAS.items():
    fx = api("/fixtures", league=lid, season=TEMP, **rango) or []
    if lid in PAIS_API and fx and fx[0]["league"].get("country") != PAIS_API[lid]:
        print(liga + ": id", lid, "no es de", PAIS_API[lid], ", se ignora:", fx[0]["league"])
        fx = []
    for x in fx:
        if x["fixture"]["status"]["short"] != "NS":
            continue
        loc = x["teams"]["home"]
        vis = x["teams"]["away"]
        iso = x["fixture"]["date"]
        dt = datetime.fromisoformat(iso).astimezone(MAD)
        w = buscar_wina(loc["name"], vis["name"], dt, wm)
        pv = {}
        o = rv.emparejar(loc["name"], vis["name"], dt, vo)
        if o:
            ruta = "/api/v1/fixtures/" + str(rv.idde(o))
            j = rv.vget(ruta + "/odds?format=compact")
            if j:
                pv = rv.leer(j)[2]
        bwp = buscar_wina(loc["name"], vis["name"], dt, bw)
        esp = []
        for casa_es, lista_es in ESP:
            z = buscar_wina(loc["name"], vis["name"], dt, lista_es)
            if z:
                esp.append((casa_es, z))
        if not w and not pv and not bwp and not esp:
            continue
        n_part += 1
        inj = bajas(x["fixture"]["id"])
        n_inj += len(inj)
        jl, nl = hist(loc["id"])
        jv, nv = hist(vis["id"])
        cu = {}
        disp = {}
        if w:
            for stat, nom, sr, lado, n, c in w["jugador"]:
                jug = jl if lado == "home" else jv
                eqx = loc if lado == "home" else vis
                pid = rjug.buscar(nom, jug)
                if pid is None:
                    sin_u[(eqx["name"], nom)] = jug
                    continue
                disp.setdefault(pid, nom)
                d = cu.setdefault((stat, pid, n, lado), {})
                if c > d.get("Winamax", 0):
                    d["Winamax"] = c
        for (stat, nom, ln), q in pv.items():
            n = int(ln + 0.5)
            a = rjug.buscar(nom, jl)
            b = rjug.buscar(nom, jv)
            if (a is None) == (b is None):
                sin_v.add(nom)
                continue
            lado = "home"
            pid = a
            if a is None:
                lado = "away"
                pid = b
            n_vo += 1
            disp.setdefault(pid, nom)
            d = cu.setdefault((stat, pid, n, lado), {})
            nom_api = (jl if lado == "home" else jv).get(pid, {}).get("n", "")
            for casa, c in q.items():
                if (casa, stat) in EXCLUIR_CASA_STAT or excluida(casa, nom, nom_api):
                    cuenta("excluidas_casa_jugador")
                    continue
                if casa == "Winamax" and "Winamax" in d:
                    continue    # ya la trae nuestro lector: prevalece sobre la de valueodds
                if c > d.get(casa, 0):
                    d[casa] = c
        if bwp:
            for stat, nom, n, c in bwp["jugador"]:
                if stat == "saves_eq":
                    cuenta("bw_filas")
                    lado = rbway.lado_de(nom, bwp["c1"], bwp["c2"])
                    if lado is None:
                        cuenta("bw_sin_lado")
                        continue
                    eqx = loc if lado == "home" else vis
                    pid = -eqx["id"]
                    jug = jl if lado == "home" else jv
                    if pid not in jug:
                        cuenta("bw_sin_portero_equipo")
                        continue
                    cuenta("bw_ok")
                    disp.setdefault(pid, jug[pid]["n"])
                    d = cu.setdefault(("saves", pid, n, lado), {})
                    if c > d.get("Betway", 0):
                        d["Betway"] = c
                    continue
                a = rjug.buscar(nom, jl)
                b = rjug.buscar(nom, jv)
                if (a is None) == (b is None):
                    sin_v.add(nom)
                    continue
                lado = "home"
                pid = a
                if a is None:
                    lado = "away"
                    pid = b
                disp.setdefault(pid, nom)
                d = cu.setdefault((stat, pid, n, lado), {})
                if c > d.get("Betway", 0):
                    d["Betway"] = c
        for casa_es, z in esp:
            for stat, nom, n, c in z["jugador"]:
                a = rjug.buscar(nom, jl)
                b = rjug.buscar(nom, jv)
                if (a is None) == (b is None):
                    cuenta("es_sin_pareja")
                    continue
                lado = "home"
                pid = a
                if a is None:
                    lado = "away"
                    pid = b
                cuenta("es_ok")
                disp.setdefault(pid, nom)
                d = cu.setdefault((stat, pid, n, lado), {})
                if c > d.get(casa_es, 0):
                    d[casa_es] = c
        for casa_m, pid_m in casas_sospechosas(cu):
            cuenta("casa_jugador_sospechoso")
            print("   patron sospechoso, se ignora:", casa_m, "|",
                  disp.get(pid_m) or pid_m, "|", loc["name"], "-", vis["name"])
            for key_m, d_m in cu.items():
                if key_m[1] == pid_m:
                    d_m.pop(casa_m, None)
        # Daznbet en faltas recibidas: cuando se dispara mas de un 35 % sobre la mejor de las demas casas
        # suele ser la cuota de "faltas cometidas" mal etiquetada (Pedri, Gavi, Vitinho). Se ignora solo esa cuota.
        for key_d, d_d in cu.items():
            if key_d[0] == "drawn" and key_d[1] > 0 and "Daznbet" in d_d:
                otros_d = [v for b_, v in d_d.items() if b_ != "Daznbet"]
                if len(otros_d) >= 3 and d_d["Daznbet"] > 1.35 * max(otros_d):
                    cuenta("daznbet_drawn_descartada")
                    d_d.pop("Daznbet", None)
        notas = {}
        for key in list(cu):
            if key[0] != "saves" or key[1] >= 0:
                continue
            _, pid0, n0, lado0 = key
            jg0 = jl if lado0 == "home" else jv
            otros = [k for k in cu if k[0] == "saves" and k[1] > 0
                     and k[2] == n0 and k[3] == lado0]
            if not otros:
                notas[key] = ("Esta cuota cuenta a cualquiera de los "
                              "porteros del equipo, también si juega el "
                              "suplente.")
                continue
            tgt = max(otros, key=lambda k: len(jg0[k[1]]["g"]))
            for casa, c in cu[key].items():
                if c > cu[tgt].get(casa, 0):
                    cu[tgt][casa] = c
            notas[tgt] = ("Betway cuenta a cualquiera de los porteros del "
                          "equipo, también si juega el suplente. En las "
                          "demás casas cuenta solo a este portero.")
            del cu[key]
        try:
            for (stat_d, pid_d, n_d, lado_d), q_d in cu.items():
                jg_d = jl if lado_d == "home" else jv
                eq_d = loc if lado_d == "home" else vis
                if pid_d < 0:
                    nom_d = "Porteros de " + eq_d["name"]
                else:
                    nom_d = disp.get(pid_d) or (jg_d.get(pid_d) or {}).get("n", "")
                det.registrar(
                    "%s|jug|%s|%s|%s" % (x["fixture"]["id"], stat_d, pid_d, n_d),
                    {"tipo": "jugador", "fixture": x["fixture"]["id"],
                     "pais": pais, "liga": liga, "local": loc["name"],
                     "visitante": vis["name"], "equipo": eq_d["name"],
                     "inicio": dt.isoformat(timespec="minutes"),
                     "mercado": stat_d, "linea": n_d, "sentido": "over",
                     "suceso": nom_d + " " + str(n_d) + "+ " + NOM[stat_d],
                     "pm": _pm_jug((jg_d.get(pid_d) or {}).get("g"), stat_d, n_d, lado_d == "home"),
                     "hist": {"jug": rjug.referencia(
                         (jg_d.get(pid_d) or {}).get("g") or [], stat_d, n_d,
                         lado_d == "home")}},
                    # Betano se lee una sola vez al dia: una cuota de hace horas no puede dar por buena una errata
                    {b_: c_ for b_, c_ in q_d.items() if b_ != "Betano"})
        except Exception as e_det:
            print("detector (jugador) fallo:", repr(e_det)[:100])
        try:
            ALLJ[str(x["fixture"]["id"])] = {
                "%s|%d|%d" % (k[0], k[1], k[2]): {c_: v_ for c_, v_ in q_.items()}
                for k, q_ in cu.items() if k[1] >= 0}
        except Exception as e_all:
            print("cuotas_j fallo:", repr(e_all)[:80])
        if RAPIDO:
            continue    # la pasada rapida no calcula candidatas
        for key in sorted(cu, key=str):
            stat, pid, n, lado = key
            q = cu[key]
            if pid < 0:
                cuenta("eq_claves")
            if not q or max(q.values()) < CUOTA_MIN_L20:
                if pid < 0:
                    cuenta("eq_cuota_baja")
                continue
            es_local = lado == "home"
            jug = jl if es_local else jv
            eq = loc if es_local else vis
            e = jug[pid]
            if lid == 5 and pid >= 0:
                if eq["id"] not in conv_memo:
                    conv_memo[eq["id"]] = conv.pids(eq["name"], jug, hoy)
                    conv_diag[eq["name"]] = (
                        len([k for k in jug if k >= 0]),
                        len(conv_memo[eq["id"]]),
                        conv.faltan(eq["name"], jug, hoy))
                if pid not in conv_memo[eq["id"]]:
                    cuenta("nl_sin_convocatoria")
                    continue
                cuenta("nl_convocado")
            con_u.add((eq["name"], pid))
            if stat == "saves" and e["pos"] != "G":
                continue
            duda = None
            ib = inj.get(pid)
            if ib:
                if "Missing" in ib[0]:
                    omit_baja += 1
                    continue
                duda = ib[1] or "en duda"
            riv = vis if es_local else loc
            if lid in (2, 3) and rnivel.bloquea(
                    eq["id"], riv["id"], stat, "over"):
                continue
            r = rjug.prob_jug(e["g"], stat, n, es_local)
            if r is None or r["hits"] < 0.7 * r["N"]:
                if pid < 0:
                    cuenta("eq_sin_prob" if r is None else "eq_hist_bajo")
                continue
            if not pasa_cuota(max(q.values()), "%d/%d" % (r["hits"], r["N"])):
                if pid < 0:
                    cuenta("eq_cuota_baja")
                continue
            # Una sola casa con una cuota mucho mas alta que la justa del modelo: casi seguro es un
            # jugador distinto con nombre parecido (ej. dos "De la Rosa", uno en cada equipo).
            if pid >= 0 and len(q) == 1 and max(q.values()) * r["prob"] > 2.5:
                cuenta("cuota_sospechosa")
                print("cuota sospechosa descartada:", e["n"], stat, n, q, round(r["prob"], 2))
                continue
            if pid < 0:
                cuenta("eq_publicada")
            ex = rjug.extras(e["g"], stat)
            tpct, tn, tN = (None, 0, 0) if pid < 0 else rjug.titularidad(jug, e)
            sq = squad(eq["id"])
            num = (sq.get(str(pid)) or {}).get("num")
            nombre = disp.get(pid, e["n"])
            suc = nombre + " " + str(n) + "+ " + NOM[stat]
            nuevos.append({
                "tipo": "jugador",
                "pais": pais,
                "liga": liga,
                "lid": lid,
                "fixture": x["fixture"]["id"],
                "equipo": eq["name"],
                "tid": eq["id"],
                "hid": loc["id"],
                "aid": vis["id"],
                "pid": pid,
                "num": num,
                "pos": e["pos"],
                "duda": duda,
                "mercado": stat,
                "linea": n,
                "local": loc["name"],
                "visitante": vis["name"],
                "hora": dt.strftime("%d/%m %H:%M"),
                "suceso": suc,
                "l20": str(r["hits"]) + "/" + str(r["N"]),
                "corta": True if r.get("corta") else None,
                "l10": str(r["h10"]) + "/10",
                "cond": str(r["hc"]) + "/" + str(r["nc"]),
                "condTxt": "local" if es_local else "visitante",
                "rival": None,
                "prob": calibrar(r["prob"], q),
                "prob_modelo": r["prob"],
                "serie": ex["serie"],
                "serie20": ex.get("serie20"),
                "serieD": ex["det"],
                "serieS": ex.get("serieS"),
                "media": ex["media"],
                "minmed": ex["minmed"],
                "por90": ex["por90"],
                "tit": tpct,
                "titd": ("%d de los ultimos %d partidos del equipo" % (tn, tN)) if tpct is not None else None,
                "nota": notas.get(key),
                "cuotas": [{"b": b, "c": c} for b, c in q.items()],
            })

if RAPIDO:
    try:
        det.guardar(("jugador",))
    except Exception as e_det:
        print("detector (guardar) fallo:", repr(e_det)[:100])
    print("pasada rapida: partidos con cuotas de jugador:", n_part, "| peticiones API-Football:", gasto[0])
    sys.exit(0)
try:
    if ALLJ:
        json.dump(ALLJ, open("cuotas_j.json", "w"), separators=(",", ":"))
except Exception as e_all:
    print("cuotas_j no se guarda:", repr(e_all)[:80])
fn = "radar-data.json"
try:
    data = json.load(open(fn))
except Exception:
    data = None
ahora = datetime.now(MAD).isoformat(timespec="minutes")
if not data or not data.get("days"):
    dia = {"fecha": str(hoy), "candidatos": []}
    data = {"updated_at": ahora, "days": [dia]}
dia = data["days"][-1]
dia["candidatos"] = [c for c in dia["candidatos"]
                     if c.get("tipo") != "jugador"] + nuevos
data["updated_at"] = ahora
data["props_ok"] = wina_ok
json.dump(data, open(fn, "w"), ensure_ascii=False)
try:
    det.guardar(("jugador",))
except Exception as e_det:
    print("detector (guardar) fallo:", repr(e_det)[:100])
por = {}
for c in nuevos:
    por[c["mercado"]] = por.get(c["mercado"], 0) + 1
print("pasada completa (con Winamax):", wina_ok)
print("partidos con cuotas de jugador:", n_part)
print("props de jugador:", len(nuevos), por)
print("lesionados o sancionados detectados:", n_inj)
print("props omitidos por baja confirmada:", omit_baja)
print("props con duda:", sum(1 for c in nuevos if c.get("duda")))
print("con dorsal:", sum(1 for c in nuevos if c.get("num")))
print("cuotas de valueodds emparejadas:", n_vo)
try:
    print("valueodds: mercados de fueras de juego / goles vistos:",
          {t: n for t, n in sorted(rv.tipos.items())
           if "offside" in str(t) or "goal" in str(t) or "score" in str(t)})
except Exception as e_log:
    print("log de mercados valueodds fallo:", repr(e_log)[:80])
print("jugadores emparejados:", len(con_u))
print("sin emparejar Winamax:", len(sin_u))
for (eqn, nom), jug in list(sin_u.items())[:12]:
    alvo = rjug.norm(nom)
    cands = sorted(
        jug.values(),
        key=lambda e: -difflib.SequenceMatcher(
            None, alvo, rjug.norm(e["n"])).ratio())[:2]
    print("  ", eqn, "|", nom, "->", [c["n"] for c in cands])
print("sin emparejar valueodds:", len(sin_v), sorted(sin_v)[:15])
print("descartados por nivel de liga:", rnivel.bloqueadas[0])
print("props Nations League:", sum(1 for c in nuevos if c.get("lid") == 5))
for en, (nh, nc, fl) in sorted(conv_diag.items()):
    print("  convocatoria", en, "| en historial:", nh, "| convocados con historial:", nc, "| sin historial:", fl)
print("peticiones API-Football:", gasto[0])
bwn = [c for c in nuevos if any(q["b"] == "Betway" for q in c["cuotas"])]
mej = [c for c in bwn if max(c["cuotas"], key=lambda q: q["c"])["b"] == "Betway"]
print("props con cuota de Betway:", len(bwn), "| Betway mejor cuota:", len(mej))
for casa_es in ("Sportium", "Marcaapuestas", "Kirolbet", "Betsson", "Betfair", "PokerStars", "Eldorado", "Betinia", "Betano"):
    ces = [c for c in nuevos if any(q["b"] == casa_es for q in c["cuotas"])]
    mes = [c for c in ces if max(c["cuotas"], key=lambda q: q["c"])["b"] == casa_es]
    print("props con cuota de", casa_es + ":", len(ces), "| mejor cuota:", len(mes))
print("depuracion paradas de equipo Betway:", dbg)
for c in nuevos:
    if c["mercado"] == "saves":
        print("  PARADAS:", c["suceso"], "|", c["equipo"], "|",
              [(q["b"], q["c"]) for q in c["cuotas"]], "| nota:", bool(c.get("nota")))
# fin
