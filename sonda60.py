"""Sonda 60: cobertura de TheStatsAPI por liga frente a API-Football.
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
PAUSA = float(os.environ.get("PAUSA", "7"))
gasto = [0]
RANGOS = json.load(open("rangos.json"))

# id API-Football -> (texto de busqueda, pais en ingles)
BUSCA = {
    "2": ("Champions League", "Europe"), "3": ("Europa League", "Europe"), "140": ("LaLiga", "Spain"),
    "141": ("Segunda", "Spain"), "39": ("Premier League", "England"), "40": ("Championship", "England"),
    "135": ("Serie A", "Italy"), "61": ("Ligue 1", "France"), "78": ("Bundesliga", "Germany"),
    "88": ("Eredivisie", "Netherlands"), "94": ("Primeira Liga", "Portugal"), "253": ("MLS", "United States"),
    "5": ("Nations League", "Europe"), "144": ("Pro League", "Belgium"), "79": ("2. Bundesliga", "Germany"),
    "203": ("Super Lig", "Turkey"), "119": ("Superliga", "Denmark"), "128": ("Liga Profesional", "Argentina"),
    "307": ("Pro League", "Saudi"), "179": ("Premiership", "Scotland"), "207": ("Super League", "Switzerland"),
    "218": ("Bundesliga", "Austria"), "262": ("Liga MX", "Mexico"), "197": ("Super League", "Greece"),
    "188": ("A-League", "Australia"), "106": ("Ekstraklasa", "Poland"), "103": ("Eliteserien", "Norway"),
}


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
                print("  429; espero %ss" % (30 * (intento + 1)), flush=True)
                time.sleep(30 * (intento + 1))
                continue
            print("  HTTP", e.code, ruta, p, cuerpo, flush=True)
            return None
        except Exception as e:
            print("  fallo", ruta, str(e)[:100], flush=True)
            return None
    return None


res = {}
for lid, (busq, pais) in BUSCA.items():
    if lid not in RANGOS:
        continue
    nombre, paisn, d0, d1, n_af = RANGOS[lid]
    print("\n=== %s (%s) | API-Football: %d partidos del %s al %s" % (nombre, paisn, n_af, d0, d1), flush=True)
    c = api("/football/competitions", search=busq, per_page=8)
    cand = (c or {}).get("data") or []
    print("  candidatas:", [(x.get("id"), x.get("name"), x.get("country") or x.get("country_name")) for x in cand][:6])
    sel = None
    for x in cand:
        if pais.lower() in json.dumps(x, ensure_ascii=False).lower():
            sel = x
            break
    if not sel and cand:
        sel = cand[0]
        print("  (sin coincidencia de pais; uso la primera)")
    if not sel:
        res[lid] = {"liga": nombre, "error": "competicion no encontrada"}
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
    json.dump(res, open("sonda60.json", "w"), ensure_ascii=False, indent=1)
print("\nPeticiones gastadas:", gasto[0])
