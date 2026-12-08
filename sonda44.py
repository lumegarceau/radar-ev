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
hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
fx = []
for torneo in (7, 679):
    j = api("fixtures", sportId=10, tournamentId=torneo, **{"from": str(hoy), "to": str(hoy + timedelta(days=1))})
    fx += [f for f in lista(j) if isinstance(f, dict)]
print("partidos:", len(fx))
for f in fx[:3]:
    od = api("odds", fixtureId=f.get("fixtureId")) or {}
    bo = od.get("bookmakerOdds") or {}
    print("\n==", f.get("participant1Name"), "-", f.get("participant2Name"))
    for e in ("betfair-ex", "matchbook", "betfair.es"):
        mk = (bo.get(e) or {}).get("markets") or {}
        nombres = {}
        for mid in mk:
            nombres[cat.get(str(mid), "?")] = nombres.get(cat.get(str(mid), "?"), 0) + 1
        print("-", e, "| mercados:", len(mk), "|", dict(sorted(nombres.items(), key=lambda x: -x[1])[:8]))
        k = 0
        for mid, m in mk.items():
            if cat.get(str(mid)) in ("Full Time Result", "1X2") and k < 1:
                k += 1
                print("   1X2 crudo:", json.dumps(m, ensure_ascii=False)[:1800])
print("fin")
