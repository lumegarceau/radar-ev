"""Sonda 62: ¿sirve TheStatsAPI para los remates de jugador en las ligas que faltan por medir?
1) En cada liga: suma los remates de los jugadores (TheStatsAPI) en 3 partidos recientes y la compara con el total de
   remates del partido en API-Football (que SI incluye los bloqueados). Si cuadra, los datos estan completos.
2) Historico: mira 1 partido de hace un año y otro de hace dos, para ver si tambien traen bloqueados.
No estima nada: lo que no viene se escribe como "sin datos". Guarda sonda62.json. Tope de peticiones: TOPE (150)."""
import datetime
import json
import os
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import rcommon as rc

KEY = os.environ.get("THESTATSAPI_KEY", "")
BASE = "https://api.thestatsapi.com/api"
PAUSA = float(os.environ.get("PAUSA", "6"))
TOPE = int(os.environ.get("TOPE", "150"))
gasto = [0]
parado = [""]

# id API-Football: (nombre, busquedas, pais, desde, hasta)
FALTAN = {
    262: ("Liga MX", ["Liga MX"], "Mexico", "2026-11-01", "2026-12-14"),
    94: ("Primeira Liga", ["Liga Portugal", "Primeira Liga"], "Portugal", "2026-12-12", "2026-12-22"),
    141: ("Segunda División", ["LaLiga 2", "Segunda Division"], "Spain", "2026-12-13", "2026-12-21"),
    71: ("Brasileirão", ["Brasileirao", "Serie A"], "Brazil", "2026-10-15", "2026-12-10"),
    203: ("Süper Lig", ["Super Lig", "Süper Lig"], "Turkey", "2026-12-12", "2026-12-21"),
    197: ("Super League Grecia", ["Super League"], "Greece", "2026-12-12", "2026-12-20"),
    13: ("Copa Libertadores", ["Libertadores"], None, "2026-09-15", "2026-12-05"),
    188: ("A-League", ["A-League"], "Australia", "2026-12-06", "2026-12-21"),
    106: ("Ekstraklasa", ["Ekstraklasa"], "Poland", "2026-11-28", "2026-12-17"),
    103: ("Eliteserien", ["Eliteserien"], "Norway", "2026-11-15", "2026-12-21"),
}
# ligas ya vistas (sonda 60): aqui solo se mira el historico
VISTAS = {"Premier League": "comp_3039", "LaLiga": "comp_8814", "Serie A": "comp_5840", "Championship": "comp_8321"}
PAISES = {"Turkey": ("turkey", "turkiye"), "Mexico": ("mexico",)}
NO = ("women", "femen", "u19", "u20", "u21", "u23", "youth", "cup", "copa do", "serie b", "serie c", "federacion")


def norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def api(ruta, **p):
    url = BASE + ruta + ("?" + urllib.parse.urlencode(p) if p else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    for intento in range(3):
        if parado[0]:
            return None
        if gasto[0] >= TOPE:
            parado[0] = "tope de %d peticiones de esta sonda" % TOPE
            return None
        time.sleep(PAUSA)
        gasto[0] += 1
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            cuerpo = e.read()[:200]
            print("  HTTP", e.code, ruta, cuerpo, flush=True)
            if e.code in (401, 402, 403):
                parado[0] = "la API rechaza la clave o el plan (HTTP %d)" % e.code
                return None
            if e.code == 429:
                if intento == 2:
                    parado[0] = "cuota agotada (HTTP 429)"
                    return None
                time.sleep(PAUSA * 5)
                continue
            return None
        except Exception as e:
            print("  fallo", ruta, str(e)[:100], flush=True)
    return None


def partidos(cid, d0, d1):
    r = api("/football/matches", competition_id=cid, status="finished", date_from=d0, date_to=d1, per_page=100)
    return None if r is None else (r.get("data") or [])


def remates(mid):
    """Suma de los jugadores de un partido. None = no se pudo preguntar. 'con_bloq' = jugadores con el campo relleno."""
    r = api("/football/matches/%s/player-stats" % mid)
    if r is None:
        return None
    sh = [(p.get("shooting") or {}) for p in r.get("data") or [] if (p.get("minutes_played") or 0) > 0]
    tot = [s["total_shots"] for s in sh if s.get("total_shots") is not None]
    blo = [s["blocked_shots"] for s in sh if s.get("blocked_shots") is not None]
    return {"jug": len(sh), "con_total": len(tot), "con_bloq": len(blo),
            "total": sum(tot) if tot else None, "bloq": sum(blo) if blo else None}


def buscar(busqs, pais):
    ok = PAISES.get(pais, (norm(pais),)) if pais else None
    vistos = []
    for b in busqs:
        for x in (api("/football/competitions", search=b, per_page=20) or {}).get("data") or []:
            n = norm(x.get("name"))
            if x.get("id") in VISTAS.values() or any(t in n for t in NO):
                continue
            if ok and norm(x.get("country")) not in ok:
                continue
            if x["id"] not in [v["id"] for v in vistos]:
                vistos.append(x)
        if vistos:
            break
    return vistos


VACIAS = {"fc", "cf", "sc", "ac", "cd", "sk", "club", "de", "the", "real", "united", "city", "atletico", "sporting"}


def parecido(a, b):
    def t(s):
        w = {x for x in norm(s).replace("-", " ").replace(".", " ").split() if len(x) > 2}
        return (w - VACIAS) or w
    return bool(t(a) & t(b))


def del_af(lista_af, m):
    """El mismo partido en API-Football: dia igual (o contiguo, por la hora) y los dos equipos se parecen."""
    d = datetime.date.fromisoformat(m["utc_date"][:10])
    c = [x for x in lista_af
         if abs((datetime.date.fromisoformat(x["fixture"]["date"][:10]) - d).days) <= 1
         and parecido(x["teams"]["home"]["name"], m["home_team"]["name"])
         and parecido(x["teams"]["away"]["name"], m["away_team"]["name"])]
    return c[0] if len(c) == 1 else None


def total_af(fid):
    st = rc.api("/fixtures/statistics", fixture=fid) or []
    v = [s["value"] for e in st for s in e.get("statistics") or [] if s["type"] == "Total Shots"]
    b = [s["value"] for e in st for s in e.get("statistics") or [] if s["type"] == "Blocked Shots"]
    return (sum(v) if len(v) == 2 and None not in v else None, sum(b) if len(b) == 2 and None not in b else None)


def historico(cid):
    h = {}
    for año in (2025, 2024):
        ms = partidos(cid, "%d-10-15" % año, "%d-11-10" % año)
        if ms is None:
            h[año] = "sin comprobar"
        elif not ms:
            h[año] = "sin partidos"
        else:
            r = remates(ms[0]["id"])
            h[año] = "sin comprobar" if r is None else ("SI" if r["con_bloq"] and r["con_bloq"] == r["jug"] else
                                                        "parcial %d/%d jugadores" % (r["con_bloq"], r["jug"]) if r["con_bloq"] else "sin datos")
    return h


res = {}


def guardar():
    json.dump(res, open("sonda62.json", "w"), ensure_ascii=False, indent=1)


for lid, (nombre, busqs, pais, d0, d1) in FALTAN.items():
    print("\n=== %s" % nombre, flush=True)
    r = res[nombre] = {"partidos": [], "historico": {}}
    cands = buscar(busqs, pais)
    print("  candidatas:", [(c["id"], c.get("name")) for c in cands], flush=True)
    af = [x for x in (rc.api("/fixtures", league=lid, season=2026, **{"from": d0, "to": d1}) or [])
          if x["fixture"]["status"]["short"] in ("FT", "AET", "PEN")]
    pares, cid = [], None
    for c in cands[:3]:
        ms = partidos(c["id"], d0, d1) or []
        pares = [(m, x) for m in ms for x in [del_af(af, m)] if x]
        print("  %s: %d partidos, %d emparejados con API-Football (%d)" % (c.get("name"), len(ms), len(pares), len(af)), flush=True)
        if pares:
            cid = c["id"]
            r["comp"] = {"id": cid, "name": c.get("name")}
            break
    if not cid:
        r["veredicto"] = "SIN COMPROBAR (%s)" % parado[0] if parado[0] else ("LIGA ENCONTRADA, PERO SIN PARTIDOS EMPAREJADOS" if cands else "NO ENCONTRADA")
        guardar()
        continue
    pares.sort(key=lambda p: p[0]["utc_date"], reverse=True)
    for m, x in pares[:3]:
        t = remates(m["id"])
        if t is None:
            continue
        t["af_total"], t["af_bloq"] = total_af(x["fixture"]["id"])
        t["partido"] = "%s %s-%s" % (m["utc_date"][:10], m["home_team"]["name"], m["away_team"]["name"])
        r["partidos"].append(t)
        print("  %s | jugadores %s (bloq %s) | API-Football %s (bloq %s)" % (
            t["partido"], t["total"], t["bloq"], t["af_total"], t["af_bloq"]), flush=True)
    ps = r["partidos"]
    comp = [t for t in ps if t["total"] is not None and t["con_bloq"] and t["af_total"] is not None]
    r["cuadran"] = sum(1 for t in comp if abs(t["total"] - t["af_total"]) <= 1)
    r["veredicto"] = ("SIN COMPROBAR (%s)" % (parado[0] or "fallo de conexion") if not ps else
                      "con bloqueados en %d de %d; cuadran con el total (±1) %d de %d comparables" % (
                          sum(1 for t in ps if t["con_bloq"]), len(ps), r["cuadran"], len(comp)))
    r["historico"] = historico(cid)
    guardar()

for nombre, cid in VISTAS.items():
    res[nombre] = {"veredicto": "(solo historico)", "historico": historico(cid)}
    guardar()

print("\n================ RESUMEN ================")
for n, r in res.items():
    print("%-20s %s | hace 1 año: %s | hace 2: %s" % (n, r["veredicto"], r["historico"].get(2025, "-"), r["historico"].get(2024, "-")))
print("Peticiones TheStatsAPI:", gasto[0], "| API-Football:", rc.gasto[0], "| parada:", parado[0] or "no")
