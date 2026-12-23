"""Sonda 61: completa la 60 (ligas que no se encontraron o se cortaron por el limite de velocidad) + Antunes de TheStatsAPI por liga frente a API-Football.
Para cada una de nuestras ligas: busca la competicion, cuenta los partidos terminados en la misma ventana de fechas
que los 15 ultimos de API-Football y comprueba si trae datos de jugadores en 3 de ellos."""
import json
import os
import time
import unicodedata
import urllib.parse
import urllib.request

KEY = os.environ.get("THESTATSAPI_KEY", "")
BASE = "https://api.thestatsapi.com/api"
PAUSA = float(os.environ.get("PAUSA", "12"))
gasto = [0]
RANGOS = json.load(open("rangos.json"))

# id API-Football -> (texto de busqueda, pais en ingles)
BUSCA = {
    "141": (["LaLiga 2", "Segunda Division", "LaLiga Hypermotion"], "Spain"),
    "94": (["Liga Portugal", "Primeira Liga"], "Portugal"),
    "203": (["Super Lig", "Süper Lig", "Trendyol Super Lig"], "Turkey"),
    "262": (["Liga MX"], "Mexico"),
    "197": (["Super League", "Stoiximan Super League"], "Greece"),
    "188": (["A-League", "A-League Men"], "Australia"),
    "106": (["Ekstraklasa"], "Poland"),
    "103": (["Eliteserien"], "Norway"),
}


def api(ruta, **p):
    url = BASE + ruta + ("?" + urllib.parse.urlencode(p) if p else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    for intento in range(3):
        time.sleep(PAUSA)
        gasto[0] += 1
        try:
            return json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            cuerpo = e.read()[:200]
            if e.code == 429:
                print("  429; espero %ss | %s" % (20 * (intento + 1), cuerpo), flush=True)
                time.sleep(20 * (intento + 1))
                continue
            print("  HTTP", e.code, ruta, p, cuerpo, flush=True)
            return None
        except Exception as e:
            print("  fallo", ruta, str(e)[:100], flush=True)
            return None
    return None


res = {}
for lid, (busqs, pais) in BUSCA.items():
    if lid not in RANGOS:
        continue
    nombre, paisn, d0, d1, n_af = RANGOS[lid]
    print("\n=== %s (%s) | API-Football: %d partidos del %s al %s" % (nombre, paisn, n_af, d0, d1), flush=True)
    sel = None
    for busq in busqs:
        c = api("/football/competitions", search=busq, per_page=10)
        cand = (c or {}).get("data") or []
        print("  buscando '%s': " % busq, [(x.get("id"), x.get("name"), x.get("country") or x.get("country_name")) for x in cand][:6], flush=True)
        for x in cand:
            if pais.lower() in json.dumps(x, ensure_ascii=False).lower():
                sel = x
                break
        if sel:
            break
    if not sel:
        res[lid] = {"liga": nombre, "error": "competicion no encontrada"}
        print("  NO ENCONTRADA", flush=True)
        continue
    cid = sel["id"]
    g = api("/football/competitions/%s" % cid) or {}
    gd = g.get("data") or g
    sid = gd.get("current_season_id")
    ms = api("/football/matches", competition_id=cid, status="finished", date_from=d0, date_to=d1, per_page=100)
    lista = (ms or {}).get("data") or []
    print("  TheStatsAPI: %s (%s) temporada %s | partidos terminados en la ventana: %d (API-Football 15) | flags: %s" % (
        sel.get("name"), cid, sid, len(lista), {k: v for k, v in gd.items() if "avail" in k or "cover" in k}), flush=True)
    jug = []
    for m in lista[:3]:
        ps = api("/football/matches/%s/player-stats" % m["id"])
        meta = (ps or {}).get("meta") or {}
        datos = (ps or {}).get("data") or []
        con_min = sum(1 for p in datos if (p.get("minutes_played") or 0) > 0)
        con_tiros = sum(1 for p in datos if (p.get("shooting") or {}).get("total_shots") is not None)
        jug.append({"mid": m["id"], "detalle": meta.get("detailed_stats"), "jug_con_min": con_min, "jug_con_tiros": con_tiros})
        print("   partido %s: detalle=%s jugadores con minutos=%d con tiros=%d" % (m["id"], meta.get("detailed_stats"), con_min, con_tiros), flush=True)
    res[lid] = {"liga": nombre, "comp": sel, "season": sid, "n_tsa": len(lista), "n_af": n_af, "jug": jug}
    json.dump(res, open("sonda61.json", "w"), ensure_ascii=False, indent=1)

# --- Leandro Antunes (Al Riyadh, Saudi Pro League comp_45025): ¿esta el equipo y sus remates?
print("\n=== Antunes / Al Riyadh en Saudi Pro League (comp_45025)", flush=True)
ms = api("/football/matches", competition_id="comp_45025", status="finished", date_from="2026-11-25", date_to="2026-12-22", per_page=100)
lista = (ms or {}).get("data") or []
equipos = sorted({m["home_team"]["name"] + "|" + m["home_team"]["id"] for m in lista} | {m["away_team"]["name"] + "|" + m["away_team"]["id"] for m in lista})
print("  equipos con partidos:", equipos, flush=True)
ant = []
for m in lista:
    if "riyadh" in (m["home_team"]["name"] + m["away_team"]["name"]).lower():
        ps = api("/football/matches/%s/player-stats" % m["id"])
        fila = {"fecha": m["utc_date"][:10], "local": m["home_team"]["name"], "visit": m["away_team"]["name"]}
        for p in (ps or {}).get("data") or []:
            if "antunes" in unicodedata.normalize("NFKD", p.get("player_name") or "").encode("ascii", "ignore").decode().lower():
                sh = p.get("shooting") or {}
                fila.update({"min": p.get("minutes_played"), "total": sh.get("total_shots"), "puerta": sh.get("shots_on_target"),
                             "fuera": sh.get("shots_off_target"), "bloq": sh.get("blocked_shots")})
        ant.append(fila)
        print("  ", fila, flush=True)
res["antunes"] = ant
json.dump(res, open("sonda61.json", "w"), ensure_ascii=False, indent=1)
print("\nPeticiones gastadas:", gasto[0])
