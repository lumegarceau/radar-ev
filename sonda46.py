# Sonda: ¿hay cuotas del exchange de Betfair? ¿cuantas casas dan 1X2 y mas/menos goles?
import json, os, time, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

KEY = os.environ.get("ODDSPAPI_KEY", "")
BASE = "https://api.oddspapi.io/v4"


def api(path, **p):
    p["apiKey"] = KEY
    url = BASE + "/" + path + "?" + urllib.parse.urlencode(p)
    for i in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120)
            return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3); continue
            print("HTTP", e.code, path, e.read().decode("utf-8", "ignore")[:200]); return None
        except Exception as e:
            print("fallo", path, str(e)[:80]); return None


def lista(j):
    if isinstance(j, dict):
        j = j.get("data", j)
    if isinstance(j, dict):
        return list(j.values())
    return j or []



cat = {}
for v in lista(api("markets")):
    if isinstance(v, dict):
        cat[str(v.get("marketId"))] = str(v.get("marketName", ""))
ES = ("codere", "sportium", "bwin", "luckia", "retabet", "kirolbet", "marathon", "pokerstars", "betway", "william", "bet365", "888", "betsson",
      "versus", "yaasscasino", "betfair.es", "juegging", "winamax", "paf", "casumo", "leovegas", "interwetten", "betinia", "eldorado", "goldenpark", "tombola", "sportingbet", "apuestas", "marca")
COM = 0.02
hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
fx = []
for torneo in (7, 679):
    j = api("fixtures", sportId=10, tournamentId=torneo, **{"from": str(hoy), "to": str(hoy + timedelta(days=1))})
    fx += [f for f in lista(j) if isinstance(f, dict)]
barca = [f for f in fx if "barcelona" in (str(f.get("participant1Name")) + str(f.get("participant2Name"))).lower()]
f = (barca or fx)[0]
od = api("odds", fixtureId=f.get("fixtureId")) or {}
bo = od.get("bookmakerOdds") or {}
print("hora (Madrid):", datetime.now(ZoneInfo("Europe/Madrid")).strftime("%H:%M:%S"), "|", f.get("participant1Name"), "-", f.get("participant2Name"))
print("casas totales:", len(bo))
print("slugs que acaban en .es o parecen espanolas:", sorted(s for s in bo if s.endswith(".es") or any(k in s.lower() for k in ES))[:80])

def x12(d):
    for mid, m in ((d or {}).get("markets") or {}).items():
        if cat.get(str(mid)) in ("Full Time Result", "1X2"):
            r = {}
            for oid, o in (m.get("outcomes") or {}).items():
                for pk, p in (o.get("players") or {}).items():
                    r[oid] = p
            return r
    return {}
ref = x12(bo.get("betfair-ex"))
lay = {k: ((v.get("exchangeMeta") or {}).get("availableToLay") or [{}])[0] for k, v in ref.items()}
print("lay betfair-ex:", {k: (v.get("price"), round(v.get("size", 0))) for k, v in lay.items()})
print("\ncasa | 1 / X / 2 a favor | rating por selección (back / (lay+comision), %)")
for slug in sorted(bo):
    if not (slug.endswith(".es") or any(k in slug.lower() for k in ES)):
        continue
    r = x12(bo[slug])
    if not r:
        continue
    fila = []
    for k in ("101", "102", "103"):
        p = r.get(k)
        if not p or not lay.get(k, {}).get("price"):
            fila.append("-")
            continue
        b = p["price"]
        l = lay[k]["price"]
        rating = b * (1 - COM) / (l - COM) * 100
        fila.append("%s (%.1f%%)" % (b, rating))
    print(slug, "|", " | ".join(fila), "| act", (list(r.values())[0] or {}).get("changedAt", "")[11:19])
print("fin")
