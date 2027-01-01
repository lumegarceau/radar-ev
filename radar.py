import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from rcommon import api, gasto, calibrar, pasa_cuota, CUOTA_MIN, CUOTA_MIN_L20
from rmodelo import historial, analizar, analizar_total, tot_vals, referencia
import rvalue as rv
import rwina as rw
import rnivel
import rbway
import rmas
import detector as det

MAD = ZoneInfo("Europe/Madrid")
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
    "corners": "córners",
    "cards": "tarjetas",
    "fouls": "faltas",
    "shots": "tiros",
    "sot": "tiros a puerta",
    "goals": "goles",
    "offsides": "fueras de juego",
}
memo = {}
C1 = {}   # cuotas de la 1a PARTE por partido (mismas claves que las normales). Solo Errores, Surebets y H2H: nunca crean picks
F1 = []   # partidos de la pasada, para la 1a parte en pruebas (primera.py)
NOM1 = {"goals1": "goles", "corners1": "córners", "cards1": "tarjetas"}
AF1 = {"Goals Over/Under First Half": ("tot", "goals1", "total"),
       "Home Team Total Goals(1st Half)": ("eq", "goals1", "home"),
       "Away Team Total Goals(1st Half)": ("eq", "goals1", "away"),
       "Total Corners (1st Half)": ("tot", "corners1", "total")}


def _pm_eq(kind, hl0, hv0, stat, ln, sent, lado):
    """Probabilidad del modelo del radar (la misma que usa la lista) para el detector de errores."""
    try:
        if kind == "eq":
            es_l = lado == "home"
            r = analizar(hl0 if es_l else hv0, hv0 if es_l else hl0, stat, ln, es_l, sent)
        else:
            r = analizar_total(hl0, hv0, stat, ln, sent)
        return r["prob"] if r else None
    except Exception:
        return None


def hist(tid):
    if tid not in memo:
        memo[tid] = historial(tid)
    return memo[tid]


def dd(y):
    """Detalle de un partido para la ficha: rival, sede, fecha e id del rival (escudo)."""
    return {"r": y.get("rv") or "", "l": 1 if y["local"] else 0, "f": y.get("fe"), "i": y.get("ri")}


def fl(n):
    return str(n).replace(".", ",")


def cuotas_af(fid):
    """Cuotas de corners de API-Football: equipo (local/visitante) y total, mas y menos de."""
    out = {}
    for o in api("/odds", fixture=fid) or []:
        for bk in o["bookmakers"]:
            can = rv.canon(bk["name"])
            if not can:
                continue
            for b in bk["bets"]:
                if b["name"] == "Home Corners Over/Under":
                    kind, lado = "eq", "home"
                elif b["name"] == "Away Corners Over/Under":
                    kind, lado = "eq", "away"
                elif b["name"] == "Corners Over Under":
                    kind, lado = "tot", "total"
                elif b["name"] in AF1:
                    kind, lado = "1a", None
                else:
                    continue
                for v in b["values"]:
                    t = str(v["value"]).split()
                    if len(t) != 2 or t[0] not in ("Over", "Under"):
                        continue
                    try:
                        ln = float(t[1])
                        c = float(v["odd"])
                    except Exception:
                        continue
                    if abs(ln % 1 - 0.5) > 0.001:
                        continue
                    if kind == "1a":
                        d = C1.setdefault(fid, {}).setdefault(AF1[b["name"]] + (ln, t[0].lower()), {})
                    else:
                        k = (kind, "corners", lado, ln, t[0].lower())
                        d = out.setdefault(k, {})
                    if c > d.get(can, 0):
                        d[can] = c
    return out


def unir(a, b):
    """a = valueodds (mas fresco). De b (API-Football) solo se anaden las casas que a no trae en esa linea."""
    for k, q in b.items():
        d = a.setdefault(k, {})
        for casa, c in q.items():
            if casa not in d:
                d[casa] = c
    return a


def desde_vo(eqv, totv):
    cu = {}
    for (stat, lado, ln, s), q in eqv.items():
        cu[("eq", stat, lado, ln, s)] = dict(q)
    for (stat, ln, s), q in totv.items():
        cu[("tot", stat, "total", ln, s)] = dict(q)
    return cu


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


def anadir_wina(cu, w):
    """Nuestro lector de Winamax prevalece sobre el 'Winamax ES' de valueodds."""
    propias = set()
    for stat, lado, ln, c, s in w["equipo"]:
        k = ("eq", stat, lado, ln, s)
        d = cu.setdefault(k, {})
        if k not in propias or c > d.get("Winamax", 0):
            d["Winamax"] = c
            propias.add(k)
    for stat, ln, c, s in w["total"]:
        k = ("tot", stat, "total", ln, s)
        d = cu.setdefault(k, {})
        if k not in propias or c > d.get("Winamax", 0):
            d["Winamax"] = c
            propias.add(k)


hoy = datetime.now(MAD).date()
fechas = [str(hoy + timedelta(days=i)) for i in range(DIAS + 1)]
vo = {}
for f in fechas:
    for o in rv.listar(f):
        vo[rv.idde(o)] = o
vo = list(vo.values())
print("valueodds:", len(vo), "partidos")

ts = datetime.now(MAD).timestamp()
try:
    wm = rw.partidos(SRIDS, ts, ts + (DIAS + 1) * 86400)
except Exception as e:
    print("winamax fallo general", repr(e)[:150])
    wm = []
ne = sum(len(w["equipo"]) for w in wm)
nt = sum(len(w["total"]) for w in wm)
print("winamax:", len(wm), "partidos;", ne, "de equipo;", nt, "de totales")

bw = rbway.cargar()
print("betway:", len(bw), "partidos")
BETFAIR = rbway.cargar("betfair.json", 5)
ESP = [("Sportium", rbway.cargar("sportium.json")),
       ("Marcaapuestas", rbway.cargar("marca.json")),
       ("Kirolbet", rbway.cargar("juegging.json")),
       ("Betsson", rbway.cargar("betsson.json", 5)),
       ("Betfair", BETFAIR),
       ("PokerStars", BETFAIR),
       ("Eldorado", rbway.cargar("eldorado.json", 5)),  # PokerStars = misma plataforma y cuotas que Betfair
       ("Betinia", rbway.cargar("betinia.json", 8))]
print("sportium:", len(ESP[0][1]), "partidos | marca:", len(ESP[1][1]),
      "partidos | kirolbet:", len(ESP[2][1]), "partidos | betsson:",
      len(ESP[3][1]), "partidos | betfair:", len(ESP[4][1]), "partidos | eldorado:", len(ESP[6][1]), "partidos")
con_es = 0
res = []
sin_par = []
ALLE = {}  # cuotas de equipo para la pestaña Racha
ORS = {}   # fueras de juego de equipo (mas/menos) para la pestana Orsay
# Ligas de Orsay: las que tienen historico suficiente para comprobar la formula de orsay.py (MEDIA_LIGA)
ORS_LIGAS = (140, 39, 61, 135, 2, 3, 40, 78, 141, 79, 144, 203, 307, 253, 71, 179, 119, 197, 188)
SURE = []  # cruces mas/menos de entre casas distintas (vigilancia de surebets)
con_bw = 0
con_vo = 0
con_wi = 0
rango = {"from": fechas[0], "to": fechas[-1]}
for lid, (pais, liga) in LIGAS.items():
    fx = api("/fixtures", league=lid, season=TEMP, **rango) or []
    if lid in PAIS_API and fx and fx[0]["league"].get("country") != PAIS_API[lid]:
        print(liga + ": id", lid, "no es de", PAIS_API[lid], ", se ignora:", fx[0]["league"])
        fx = []
    print(liga, len(fx), "partidos")
    for x in fx:
        if x["fixture"]["status"]["short"] != "NS":
            continue
        loc = x["teams"]["home"]
        vis = x["teams"]["away"]
        iso = x["fixture"]["date"]
        dt = datetime.fromisoformat(iso).astimezone(MAD)
        F1.append({"h": loc, "a": vis, "m": {
            "fixture": x["fixture"]["id"], "hid": loc["id"], "aid": vis["id"], "lid": lid, "pais": pais, "liga": liga,
            "dia": dt.strftime("%Y-%m-%d"), "hora": dt.strftime("%d/%m %H:%M"), "ts": int(dt.timestamp()),
            "local": loc["name"], "visitante": vis["name"]}})
        cu = {}
        vo1 = {}
        o = rv.emparejar(loc["name"], vis["name"], dt, vo)
        if o:
            ruta = "/api/v1/fixtures/" + str(rv.idde(o))
            j = rv.vget(ruta + "/odds?format=compact")
            if j:
                eqv, totv, _ = rv.leer(j)
                cu = desde_vo(eqv, totv)
                try:
                    vo1 = rv.leer_1a(j)
                except Exception as e_1a:
                    print("valueodds 1a parte fallo:", repr(e_1a)[:80])
                con_vo += 1
        else:
            sin_par.append(loc["name"] + " v " + vis["name"])
        cu = unir(cu, cuotas_af(x["fixture"]["id"]))
        if vo1 or x["fixture"]["id"] in C1:      # como arriba: manda valueodds y API-Football solo anade las casas que faltan
            C1[x["fixture"]["id"]] = unir(vo1, C1.get(x["fixture"]["id"], {}))
        w = buscar_wina(loc["name"], vis["name"], dt, wm)
        if w:
            con_wi += 1
            anadir_wina(cu, w)
        bwp = buscar_wina(loc["name"], vis["name"], dt, bw)
        if bwp:
            con_bw += 1
            rbway.anadir(cu, bwp)
        for casa_es, lista_es in ESP:
            z = buscar_wina(loc["name"], vis["name"], dt, lista_es)
            if z:
                con_es += 1
                rbway.anadir(cu, z, casa_es)
        if not cu:
            continue
        try:
            hl0 = hist(loc["id"])
            hv0 = hist(vis["id"])
        except Exception:
            hl0 = hv0 = []
        try:
            _g = {}
            for (kind_, stat_, lado_, ln_, sent_), q_ in list(cu.items()) + list(C1.get(x["fixture"]["id"], {}).items()):
                if sent_ in ("over", "under") and kind_ in ("eq", "tot") and q_:
                    _g.setdefault((kind_, stat_, lado_, ln_), {})[sent_] = q_
            for (kind_, stat_, lado_, ln_), v_ in _g.items():
                if "over" not in v_ or "under" not in v_:
                    continue
                o_ = sorted(v_["over"].items(), key=lambda t_: -t_[1])[:6]
                u_ = sorted(v_["under"].items(), key=lambda t_: -t_[1])[:6]
                mejor_ = None
                for co_, co_c in o_:
                    for cu_, cu_c in u_:
                        if co_ == cu_:
                            continue
                        m_ = 1 / co_c + 1 / cu_c
                        if mejor_ is None or m_ < mejor_:
                            mejor_ = m_
                if mejor_ is not None and mejor_ < 1.02:
                    SURE.append({
                        "k": "%s|%s|%s|%s|%s" % (x["fixture"]["id"], kind_, stat_, lado_, ln_),
                        "fixture": x["fixture"]["id"], "vid": rv.idde(o) if o else None, "partido": loc["name"] + " - " + vis["name"],
                        "liga": liga, "hora": dt.strftime("%d/%m %H:%M"), "inicio": dt.isoformat(timespec="minutes"),
                        "tipo": kind_, "mercado": stat_, "lado": lado_,
                        "equipo": (loc["name"] if lado_ == "home" else vis["name"]) if kind_ == "eq" else "",
                        "linea": ln_, "o": [[a_, b_] for a_, b_ in o_], "u": [[a_, b_] for a_, b_ in u_]})
        except Exception as e_sb:
            print("surebets fallo:", repr(e_sb)[:80])
        try:
            if lid in ORS_LIGAS:
                _c = {}
                for (kind_, stat_, lado_, ln_, sent_), q_ in cu.items():
                    if kind_ == "eq" and stat_ == "offsides" and sent_ in ("over", "under") and q_:
                        _c["%d|%d|%s" % (loc["id"] if lado_ == "home" else vis["id"], int(ln_ + 0.5), sent_)] = dict(q_)
                if _c:
                    ORS[str(x["fixture"]["id"])] = {
                        "lid": lid, "liga": liga, "hora": dt.strftime("%d/%m %H:%M"), "ts": int(dt.timestamp()),
                        "local": loc["name"], "visitante": vis["name"], "hid": loc["id"], "aid": vis["id"], "c": _c}
        except Exception as e_or:
            print("orsay cuotas fallo:", repr(e_or)[:80])
        try:
            ALLE[str(x["fixture"]["id"])] = {
                "%s|%d|%d" % (k[1], loc["id"] if k[2] == "home" else vis["id"], int(k[3] + 0.5)): dict(q_)
                for k, q_ in list(cu.items()) + list(C1.get(x["fixture"]["id"], {}).items())
                if k[0] == "eq" and k[4] == "over"}
        except Exception as e_all:
            print("cuotas_e fallo:", repr(e_all)[:80])
        try:
            for (kind, stat, lado, ln, sent), q in cu.items():
                if kind == "eq":
                    nombre_e = loc["name"] if lado == "home" else vis["name"]
                    es_l0 = lado == "home"
                    hist0 = {"eq": referencia(hl0 if es_l0 else hv0, stat, ln, sent, es_l0)}
                else:
                    nombre_e = "Total del partido"
                    hist0 = {"loc": referencia(hl0, stat, ln, sent, True, True),
                             "vis": referencia(hv0, stat, ln, sent, False, True)}
                frase_e = " +" if sent == "over" else " menos de "
                det.registrar(
                    "%s|%s|%s|%s|%s|%s" % (x["fixture"]["id"], kind, stat,
                                           lado, ln, sent),
                    {"tipo": "equipo" if kind == "eq" else "total",
                     "fixture": x["fixture"]["id"], "pais": pais,
                     "liga": liga, "local": loc["name"],
                     "visitante": vis["name"],
                     "inicio": dt.isoformat(timespec="minutes"),
                     "mercado": stat, "linea": ln, "sentido": sent,
                     "suceso": nombre_e + frase_e + fl(ln) + " " + NOM[stat],
                     "pm": _pm_eq(kind, hl0, hv0, stat, ln, sent, lado),
                     "hist": hist0},
                    q)
        except Exception as e_det:
            print("detector (equipo) fallo:", repr(e_det)[:100])
        # ---- PRIMERA PARTE (en pruebas): goles, corners y tarjetas; solo registro de errores, no crea picks ni se publica solo
        try:
            for (kind, stat, lado, ln, sent), q in C1.get(x["fixture"]["id"], {}).items():
                es_l0 = lado == "home"
                nombre_e = "Total del partido" if kind == "tot" else (loc if es_l0 else vis)["name"]
                ctx = {"tipo": "equipo" if kind == "eq" else "total", "fixture": x["fixture"]["id"], "pais": pais,
                       "liga": liga, "local": loc["name"], "visitante": vis["name"],
                       "inicio": dt.isoformat(timespec="minutes"),
                       "mercado": stat, "linea": ln, "sentido": sent, "pruebas": True,
                       "suceso": nombre_e + (" +" if sent == "over" else " menos de ") + fl(ln) + " " + NOM1[stat] + " en la 1ª parte"}
                if stat == "goals1":      # de corners y tarjetas aun no hay historial de 1a parte: no se pone referencia
                    if kind == "eq":
                        ctx["hist"] = {"eq": referencia(hl0 if es_l0 else hv0, stat, ln, sent, es_l0)}
                    else:
                        ctx["hist"] = {"loc": referencia(hl0, stat, ln, sent, True, True),
                                       "vis": referencia(hv0, stat, ln, sent, False, True)}
                det.registrar("%s|%s|%s|%s|%s|%s" % (x["fixture"]["id"], kind, stat, lado, ln, sent), ctx, q)
        except Exception as e_g1:
            print("detector (1a parte) fallo:", repr(e_g1)[:100])
        hl = hist(loc["id"])
        hv = hist(vis["id"])
        if not hl or not hv:
            continue
        # ---- MAS CORNERS QUE EL RIVAL (mercado 'Corners 1x2'): solo si el equipo cumple la racha
        try:
            for lado_m, eqp_m, h_m in (("home", loc, hl), ("away", vis, hv)):
                es_l_m = lado_m == "home"
                rm = rmas.racha_mas(h_m, "corners", es_l_m)
                if not rm:
                    continue
                hh, pv_m, cv_m, txt_m, p_m = rm
                q_m = rmas.corners_1x2_lado(api, x["fixture"]["id"], lado_m)
                if not q_m:
                    continue
                rows_m = [y for y in h_m if "corners" in y["pro"] and "corners" in y["contra"]]
                bin_ = lambda r: [1 if y["pro"]["corners"] > y["contra"]["corners"] else 0 for y in r]
                b20, b10 = bin_(rows_m[-20:]), bin_(rows_m[-10:])
                bc = bin_([y for y in rows_m if y["local"] == es_l_m][-12:])
                res.append({
                    "tipo": "equipo", "sentido": "mas", "pais": pais, "liga": liga, "lid": lid,
                    "fixture": x["fixture"]["id"], "equipo": eqp_m["name"], "tid": eqp_m["id"],
                    "rid": (vis if es_l_m else loc)["id"], "hid": loc["id"], "aid": vis["id"],
                    "mercado": "mas_corners", "linea": 0.5, "mas": 1,
                    "local": loc["name"], "visitante": vis["name"], "hora": dt.strftime("%d/%m %H:%M"),
                    "suceso": eqp_m["name"] + " más córners que el rival",
                    "l20": "%d/%d" % (sum(b20), len(b20)), "l10": "%d/%d" % (sum(b10), len(b10)),
                    "cond": "%d/%d" % (sum(bc), len(bc)), "condTxt": "local" if es_l_m else "visitante",
                    "rival": None, "prob": calibrar(p_m, q_m), "prob_modelo": round(p_m, 4),
                    "serie": list(reversed(bin_(rows_m)))[:10], "serieL": None, "serieV": None,
                    "serie20": list(reversed(bin_(rows_m)))[:20],
                    "serieD": list(reversed([dd(y) for y in rows_m]))[:20],
                    "serieDL": None, "serieDV": None, "media": round(sum(pv_m) / len(pv_m), 2),
                    "cuotas": [{"b": b_, "c": c_} for b_, c_ in q_m.items()]})
        except Exception as e_mas:
            print("mas corners fallo:", repr(e_mas)[:100])
        orden = sorted(cu.items(), key=lambda kv: str(kv[0]))
        for (kind, stat, lado, ln, sent), q in orden:
            if max(q.values()) < CUOTA_MIN_L20:
                continue
            if kind == "eq":
                es_local = lado == "home"
                eqp = loc if es_local else vis
                riv = vis if es_local else loc
                if lid in (2, 3) and rnivel.bloquea(
                        eqp["id"], riv["id"], stat, sent):
                    continue
                h = hl if es_local else hv
                ho = hv if es_local else hl
                r = analizar(h, ho, stat, ln, es_local, sent)
                if r is None or not pasa_cuota(max(q.values()), r["l20"]):
                    continue
                vals = [y["pro"][stat] for y in h if stat in y["pro"]]
                serie = list(reversed(vals))[:10]
                serie20 = list(reversed(vals))[:20]
                dets = [dd(y) for y in h if stat in y["pro"]]
                serie_d = list(reversed(dets))[:20]
                serie_dl = None
                serie_dv = None
                media = round(sum(vals) / len(vals), 2)
                nombre = eqp["name"]
                tid = eqp["id"]
                cond_txt = "local" if es_local else "visitante"
                serie_l = None
                serie_v = None
                serie_l20 = None
                serie_v20 = None
            else:
                r = analizar_total(hl, hv, stat, ln, sent)
                if r is None or max(q.values()) < CUOTA_MIN:
                    continue
                serie = []
                serie20 = None
                media = None
                nombre = "Total del partido"
                tid = None
                cond_txt = "local y visitante"
                vl = [v for _, v in tot_vals(hl, stat)]
                vv = [v for _, v in tot_vals(hv, stat)]
                serie_l = list(reversed(vl))[:10]
                serie_v = list(reversed(vv))[:10]
                serie_l20 = list(reversed(vl))[:20]
                serie_v20 = list(reversed(vv))[:20]
                dl = [dd(y) for y in hl if stat in y["pro"] and stat in y["contra"]]
                dv = [dd(y) for y in hv if stat in y["pro"] and stat in y["contra"]]
                serie_d = None
                serie_dl = list(reversed(dl))[:20]
                serie_dv = list(reversed(dv))[:20]
            frase = " +" if sent == "over" else " menos de "
            suceso = nombre + frase + fl(ln) + " " + NOM[stat]
            res.append({
                "tipo": "equipo" if kind == "eq" else "total",
                "sentido": sent,
                "pais": pais,
                "liga": liga,
                "lid": lid,
                "fixture": x["fixture"]["id"],
                "equipo": nombre,
                "tid": tid,
                "hid": loc["id"],
                "aid": vis["id"],
                "mercado": stat,
                "linea": ln,
                "local": loc["name"],
                "visitante": vis["name"],
                "hora": dt.strftime("%d/%m %H:%M"),
                "suceso": suceso,
                "l20": r["l20"],
                "l10": r.get("l10"),
                "cond": r["cond"],
                "condTxt": cond_txt,
                "rival": r.get("rival"),
                "prob": calibrar(r["prob"], q),
                "prob_modelo": r["prob"],
                "serie": serie,
                "serie20": serie20,
                "serieL": serie_l,
                "serieV": serie_v,
                "serieL20": serie_l20,
                "serieV20": serie_v20,
                "serieD": serie_d,
                "serieDL": serie_dl,
                "serieDV": serie_dv,
                "media": media,
                "cuotas": [{"b": b, "c": c} for b, c in q.items()],
            })

try:
    for _st in NOM1:
        _con = [m for m in C1.values() if any(k[1] == _st for k in m)]
        _cs = {}
        for _m in _con:
            for _c in {c for k, q in _m.items() if k[1] == _st for c in q}:
                _cs[_c] = _cs.get(_c, 0) + 1
        print("1a parte", NOM1[_st], "| partidos con cuota", len(_con), "| por casa", dict(sorted(_cs.items(), key=lambda t: -t[1])),
              "| en registro de errores", sum(1 for k in det.PASADA if "|%s|" % _st in k),
              "| cruces de surebet", sum(1 for s in SURE if s["mercado"] == _st))
except Exception as e_g1:
    print("1a parte: resumen fallo", repr(e_g1)[:80])
try:
    import primera
    primera.main(F1, C1)
except Exception as e_p1:
    print("1a parte EN PRUEBAS fallo:", repr(e_p1)[:120])
try:
    det.guardar(("equipo", "total"))
except Exception as e_det:
    print("detector (guardar) fallo:", repr(e_det)[:100])
if res:
    ahora = datetime.now(MAD).isoformat(timespec="minutes")
    dia = {"fecha": str(hoy), "candidatos": res}
    out = {"updated_at": ahora, "days": [dia]}
    json.dump(out, open("radar-data.json", "w"), ensure_ascii=False)
else:
    print("Sin selecciones: no se toca radar-data.json")
cnt = {}
for c in res:
    k = c["tipo"] + "_" + c["sentido"]
    cnt[k] = cnt.get(k, 0) + 1
print(len(res), "selecciones;", gasto[0], "peticiones API-Football")
print("Por tipo:", cnt)
print("Descartadas por nivel de liga:", rnivel.bloqueadas[0])
print("Partidos con cuotas de valueodds:", con_vo)
print("Partidos con cuotas de Winamax:", con_wi)
print("Partidos con cuotas de Betway:", con_bw)
print("Partidos con cuotas de Sportium/Marca/Kirolbet:", con_es)
print("Sin pareja en valueodds:", len(sin_par), sin_par[:6])
print("Tarjetas omitidas (formato distinto):", rv.omitidas["tarjetas"])
sa = sorted(rv.saltadas.items(), key=lambda kv: -kv[1])
print("Casas sin afiliado:", sa[:20])
# surebets: se guardan los mejores precios de cada lado; la app y los avisos calculan el margen
try:
    json.dump({"ts": datetime.now(MAD).isoformat(timespec="seconds"), "n": len(SURE), "sure": SURE},
              open("surebets.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("surebets: mercados guardados:", len(SURE))
except Exception as e_sb:
    print("surebets no se guarda:", repr(e_sb)[:80])
# fin
try:
    if ORS:
        json.dump({"ts": datetime.now(MAD).isoformat(timespec="seconds"), "f": ORS}, open("orsay_cuotas.json", "w"), ensure_ascii=False, separators=(",", ":"))
        _nl = {}
        for _o in ORS.values():
            _nl[_o["liga"]] = _nl.get(_o["liga"], 0) + 1
        print("orsay: partidos con cuotas de fueras de juego:", len(ORS), _nl)
except Exception as e_or:
    print("orsay_cuotas no se guarda:", repr(e_or)[:80])
try:
    if ALLE:
        json.dump(ALLE, open("cuotas_e.json", "w"), separators=(",", ":"))
except Exception as e_all:
    print("cuotas_e no se guarda:", repr(e_all)[:80])
