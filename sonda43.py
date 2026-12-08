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
EXS = ("betfair-ex", "matchbook", "orbitx", "sharpxch")
hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
fx = []
for torneo in (7, 679, 8, 17, 23, 35, 34):
    j = api("fixtures", sportId=10, tournamentId=torneo, **{"from": str(hoy), "to": str(hoy + timedelta(days=1))})
    for f in lista(j):
        if isinstance(f, dict) and f.get("fixtureId") not in [x.get("fixtureId") for x in fx]:
            fx.append(f)
print("partidos:", len(fx))
ahora = datetime.now(timezone.utc)
def edad(t):
    try:
        return int((ahora - datetime.fromisoformat(t.replace("Z", "+00:00"))).total_seconds())
    except Exception:
        return None
vistos = 0
for f in fx[:25]:
    od = api("odds", fixtureId=f.get("fixtureId")) or {}
    bo = od.get("bookmakerOdds") or {}
    pres = [e for e in EXS if e in bo]
    print("%s - %s | casas %d | exchanges: %s" % (f.get("participant1Name"), f.get("participant2Name"), len(bo), pres))
    for e in pres:
        mk = (bo[e] or {}).get("markets") or {}
        n = 0
        for mid, m in mk.items():
            nom = cat.get(str(mid), "")
            if nom not in ("Full Time Result", "1X2") and not nom.startswith("Over Under Full Time"):
                continue
            for oid, o in ((m or {}).get("outcomes") or {}).items():
                for pk, p in ((o or {}).get("players") or {}).items():
                    x = (p or {}).get("exchangeMeta") or {}
                    if not x.get("lay") or n >= 4:
                        continue
                    n += 1
                    print("    %s | %s | a favor %s | en contra %s | hace %s s" % (
                        e, nom, [(b["price"], round(b["limit"])) for b in x.get("back", [])[:2]],
                        [(b["price"], round(b["limit"])) for b in x.get("lay", [])[:2]], edad(p.get("changedAt", ""))))
        if n:
            vistos += 1
    if vistos >= 6:
        break
print("fin")
