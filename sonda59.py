"""Sonda 59: TheStatsAPI (prueba gratuita). ¿Da los remates de jugador como ValueStats/Sofascore (con bloqueados)?
Para 7 jugadores: busca su equipo, baja sus ultimos partidos terminados y los remates del jugador en cada uno.
Guarda sonda59.json y escribe una tabla comparada con ValueStats (de las capturas del usuario)."""
import json
import os
import time
import unicodedata
import urllib.parse
import urllib.request

KEY = os.environ.get("THESTATSAPI_KEY", "")
BASE = "https://api.thestatsapi.com/api"
gasto = [0]
PAUSA = float(os.environ.get("PAUSA", "7"))  # la prueba gratuita limita las peticiones por minuto


def api(ruta, **p):
    url = BASE + ruta + ("?" + urllib.parse.urlencode(p) if p else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    for intento in range(6):
        time.sleep(PAUSA)
        gasto[0] += 1
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            cuerpo = e.read()[:200]
            if e.code == 429:
                espera = 30 * (intento + 1)
                print("  429 limite por minuto; espero %ss" % espera, flush=True)
                time.sleep(espera)
                continue
            print("  HTTP", e.code, ruta, p, cuerpo)
            return None
        except Exception as e:
            print("  fallo", ruta, str(e)[:100])
            return None
    return None


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return s


# (jugador, busqueda de equipo, apellido a buscar, remates en ValueStats/Sofascore del mas nuevo al mas antiguo con rival)
OBJ = [
    ("Bruno Fernandes", "Manchester United", "fernandes",
     [("Arsenal", 5), ("Crystal Palace", 2), ("Leipzig", 1), ("Coventry", 6), ("Newcastle", 3), ("Brentford", 5), ("Sporting", 3)]),
    ("Rafik El Arguioui", "Cambuur", "arguioui",
     [("Groningen", 2), ("Ajax", 8), ("Heerenveen", 4), ("RKC", 2), ("Sparta", 3), ("Utrecht", 1), ("PSV", 1)]),
    ("Leandro Antunes", "Al Riyadh", "antunes",
     [("Al-Hilal", 3), ("Al-Ittihad", 2), ("Abha", 1), ("(4)", 4), ("Al-Fateh", 4), ("Al-Ahli", 3), ("NEOM", 1)]),
    ("Jules Ahoka", "Sunderland", "ahoka",
     [("Crystal Palace (casa)", 1), ("Crystal Palace (fuera)", 0), ("Forest", 4), ("Milan", 2), ("Newcastle", 1), ("Liverpool", 1)]),
    ("Carlos Hernandez", "Ceuta", "hernandez",
     [("Leganes", 0), ("Albacete", 1), ("Granada", 1), ("Almeria", 1), ("Tenerife", 4), ("Cordoba", 2)]),
    ("Dayot Upamecano", "Bayern", "upamecano",
     [("Werder", 1), ("Hoffenheim", 0), ("Slavia", 2), ("Hertha", 2), ("Lille", 2), ("Colonia", 1)]),
]
res = []
for jug, eqb, ap, ref in OBJ:
    print("\n=== %s (%s)" % (jug, eqb), flush=True)
    t = api("/football/teams", search=eqb, per_page=3)
    eqs = (t or {}).get("data") or []
    print("  equipos encontrados:", [(e.get("id"), e.get("name")) for e in eqs])
    if not eqs:
        continue
    tid = eqs[0]["id"]
    ms = api("/football/matches", team_id=tid, status="finished", per_page=10, sort="-utc_date")
    filas = []
    for m in (ms or {}).get("data") or []:
        ps = api("/football/matches/%s/player-stats" % m["id"])
        meta = (ps or {}).get("meta") or {}
        fila = {"fecha": m["utc_date"][:10], "local": m["home_team"]["name"], "visit": m["away_team"]["name"],
                "mid": m["id"], "detalle": meta.get("detailed_stats")}
        for p in (ps or {}).get("data") or []:
            if ap in norm(p.get("player_name")):
                sh = p.get("shooting") or {}
                fila.update({"nombre": p.get("player_name"), "min": p.get("minutes_played"), "titular": p.get("started"),
                             "total": sh.get("total_shots"), "puerta": sh.get("shots_on_target"),
                             "fuera": sh.get("shots_off_target"), "bloq": sh.get("blocked_shots")})
        filas.append(fila)
        print("  %s %s-%s | %s" % (fila["fecha"], fila["local"], fila["visit"],
              ("min %s total %s (puerta %s fuera %s bloq %s)" % (fila.get("min"), fila.get("total"), fila.get("puerta"),
               fila.get("fuera"), fila.get("bloq"))) if "total" in fila else "jugador no aparece / sin datos (%s)" % fila["detalle"]), flush=True)
    print("  ValueStats/Sofascore (nuevo->antiguo):", ref)
    res.append({"jugador": jug, "equipo": eqs[0], "partidos": filas, "ref": ref})
    json.dump(res, open("sonda59.json", "w"), ensure_ascii=False, indent=1)
print("\nPeticiones gastadas:", gasto[0])
