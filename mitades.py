"""Historial por mitades: estadisticas de equipo de la 1a y la 2a parte de los ultimos partidos de cada equipo.
Lo guarda todo en mitades.json.gz. Sirve para comprobar si un mercado de primera parte se puede calcular bien.
Continua donde lo dejo: cada pasada descarga lo que falta, de lo mas reciente a lo mas antiguo, y para sola cuando
quedan pocas peticiones del dia (RESERVA). No rellena nada: un dato que la API no da se guarda como null.
No usa proxy y no toca el radar, los picks ni la calibracion."""
import gzip
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import rcommon as rc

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

ARCH = "mitades.json.gz"
MAD = ZoneInfo("Europe/Madrid")
POR_EQUIPO = int(os.environ.get("POR_EQUIPO", "20"))
MAX_INTENTOS = 3     # partidos sin datos: se vuelven a pedir en otras pasadas, 3 como mucho
FIN = ("FT", "AET", "PEN")
# orden de los valores guardados en cada lista
CAMPOS = ["corners", "shots", "sot", "blocked", "fouls", "offsides", "yc", "rc"]
API = {"Corner Kicks": "corners", "Total Shots": "shots", "Shots on Goal": "sot", "Blocked Shots": "blocked",
       "Fouls": "fouls", "Offsides": "offsides", "Yellow Cards": "yc", "Red Cards": "rc"}


def cargar():
    if not os.path.exists(ARCH):
        return {}
    with gzip.open(ARCH, "rt", encoding="utf-8") as f:   # si esta danado, falla y no se machaca
        return json.load(f)["p"]


def guardar(p):
    with gzip.open(ARCH + ".tmp", "wt", encoding="utf-8") as f:
        json.dump({"v": 1, "actualizado": datetime.now(MAD).isoformat(timespec="minutes"), "campos": CAMPOS, "p": p},
                  f, ensure_ascii=False, separators=(",", ":"))
    os.replace(ARCH + ".tmp", ARCH)


def valores(lista):
    d = {API[s["type"]]: s.get("value") for s in lista or [] if s.get("type") in API}
    return [d.get(c) for c in CAMPOS]


def partidos_api():
    """Todos los partidos terminados de la temporada actual y la anterior de cada liga."""
    temps = {}
    for it in rc.api("/leagues", current="true") or []:
        for s in it.get("seasons") or []:
            if s.get("current"):
                temps[it["league"]["id"]] = s["year"]
    out, mal = {}, []
    for lid in LIGAS:
        t = temps.get(lid)
        if t is None:
            mal.append(LIGAS[lid][1])
            continue
        for y in (t, t - 1, t - 2):
            if y == t - 2 and any(x["league"]["id"] == lid and x["league"]["season"] == t - 1 for x in out.values()):
                break
            r = rc.api("/fixtures", league=lid, season=y)
            if r is None:
                mal.append("%s %d" % (LIGAS[lid][1], y))
                continue
            for x in r:
                if x["fixture"]["status"]["short"] in FIN:
                    out[str(x["fixture"]["id"])] = x
    return out, mal


def main():
    p = cargar()
    antes = len(p)
    fx, mal = partidos_api()
    if mal:
        print("OJO, no he podido leer el calendario de:", mal)
    # ultimos POR_EQUIPO partidos de cada equipo, de mas reciente a mas antiguo
    cuantos, quiero = {}, []
    for fid, x in sorted(fx.items(), key=lambda kv: kv[1]["fixture"]["date"], reverse=True):
        h, a = x["teams"]["home"]["id"], x["teams"]["away"]["id"]
        if cuantos.get(h, 0) >= POR_EQUIPO and cuantos.get(a, 0) >= POR_EQUIPO:
            continue
        cuantos[h] = cuantos.get(h, 0) + 1
        cuantos[a] = cuantos.get(a, 0) + 1
        quiero.append(fid)

    def falta(fid):
        r = p.get(fid)
        return r is None or (not r["ok"] and r["n"] < MAX_INTENTOS)
    faltan = [f for f in quiero if falta(f)]
    print("Equipos: %d | partidos que hacen falta: %d | por descargar: %d" % (len(cuantos), len(quiero), len(faltan)), flush=True)
    hechos = 0
    for fid in faltan:
        if rc.agotado():
            break
        r = rc.api("/fixtures/statistics", fixture=fid, half="true")
        if r is None:
            continue        # fallo de la consulta: se reintenta en la proxima pasada, sin contar intento
        x = fx[fid]
        ht, ft = x["score"]["halftime"], x["score"]["fulltime"]
        eq = {str(e["team"]["id"]): [valores(e.get("statistics_1h")), valores(e.get("statistics_2h")),
                                    valores(e.get("statistics"))] for e in r}
        ok = len(eq) == 2 and all(v[0][0] is not None for v in eq.values())   # hay corners de 1a parte de los dos
        p[fid] = {"f": x["fixture"]["date"][:10], "l": x["league"]["id"], "s": x["fixture"]["status"]["short"],
                  "h": x["teams"]["home"]["id"], "a": x["teams"]["away"]["id"],
                  "g1": [ht["home"], ht["away"]], "g": [ft["home"], ft["away"]],
                  "e": eq, "ok": ok, "n": (p.get(fid) or {}).get("n", 0) + 1}
        hechos += 1
        if hechos % 200 == 0:
            guardar(p)
            print("  ...", hechos, "descargados", flush=True)
    if hechos:
        guardar(p)
    quedan = sum(falta(f) for f in quiero)
    print("\n================ RESUMEN ================")
    print("Descargados en esta pasada: %d | en el archivo: %d (antes %d)" % (hechos, len(p), antes))
    print("Con corners de 1a parte: %d | sin ellos: %d" % (sum(r["ok"] for r in p.values()), sum(not r["ok"] for r in p.values())))
    print("QUEDAN POR DESCARGAR: %d" % quedan)
    print("Peticiones gastadas:", "limite o reserva alcanzados" if rc.gasto[0] >= rc.LIMITE else rc.gasto[0])


if __name__ == "__main__":
    main()
