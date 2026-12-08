# Sonda: ¿hay cuotas del exchange de Betfair? ¿cuantas casas dan 1X2 y mas/menos goles?
import json, os, time, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timedelta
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


print("== A. Casas que parecen exchange o Betfair")
bk = lista(api("bookmakers"))
print("total casas:", len(bk))
ex = []
for b in bk:
    s = json.dumps(b, ensure_ascii=False).lower()
    if any(k in s for k in ("betfair", "exchange", "betdaq", "smarkets", "matchbook")):
        print("  ", json.dumps(b, ensure_ascii=False)[:220])
        ex.append(b)

cat = {}
for v in lista(api("markets")):
    if isinstance(v, dict):
        cat[str(v.get("marketId"))] = v
def nm(mid):
    return str((cat.get(str(mid)) or {}).get("marketName", ""))
print("mercados 1X2 / goles / resultado exacto del catalogo:")
for mid, v in cat.items():
    n = str(v.get("marketName", "")).lower()
    if n in ("full time result", "match result", "1x2") or "correct score" in n and "half" not in n or n.startswith("over under") and "full time" in n and "team" not in n:
        print("  ", mid, v.get("marketName"))

hoy = datetime.now(ZoneInfo("Europe/Madrid")).date()
fx = []
for torneo in (8, 17, 23, 35, 34, 7, 679):
    j = api("fixtures", sportId=10, tournamentId=torneo, **{"from": str(hoy), "to": str(hoy + timedelta(days=5))})
    fx = [f for f in lista(j) if isinstance(f, dict)]
    if fx:
        break
print("\n== B. Partidos:", len(fx))
for f in fx[:2]:
    fid = f.get("fixtureId")
    print("\n== C. Fixture", fid, f.get("participant1Name"), "-", f.get("participant2Name"))
    od = api("odds", fixtureId=fid) or {}
    bo = od.get("bookmakerOdds") or {}
    print("casas con cuotas:", len(bo), sorted(bo))
    cnt = {"1x2": [], "goles2.5": [], "exacto": []}
    for slug, d in sorted(bo.items()):
        mk = (d or {}).get("markets") or {}
        for mid in mk:
            n = nm(mid).lower()
            if n in ("full time result", "match result", "1x2"):
                cnt["1x2"].append(slug)
            if "correct score" in n and "half" not in n:
                cnt["exacto"].append(slug)
            if n.startswith("over under") and "team" not in n and "half" not in n:
                cnt["goles2.5"].append(slug)
    for k, v in cnt.items():
        print("  %-9s %2d casas: %s" % (k, len(set(v)), sorted(set(v))))
    for slug in sorted(bo):
        if any(k in slug.lower() for k in ("betfair", "exchange", "betdaq", "smarkets", "matchbook")):
            mk = (bo[slug] or {}).get("markets") or {}
            print("  >>", slug, "mercados:", len(mk))
            for mid in list(mk)[:3]:
                print("     ", mid, nm(mid), json.dumps(mk[mid], ensure_ascii=False)[:700])
print("\nfin")
