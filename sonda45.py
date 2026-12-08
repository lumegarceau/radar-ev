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
barca = [f for f in fx if "barcelona" in (str(f.get("participant1Name")) + str(f.get("participant2Name"))).lower()]
print("hora de la consulta (Madrid):", datetime.now(ZoneInfo("Europe/Madrid")).strftime("%H:%M:%S"))
for f in barca[:1] or fx[:1]:
    od = api("odds", fixtureId=f.get("fixtureId")) or {}
    bo = od.get("bookmakerOdds") or {}
    print("==", f.get("participant1Name"), "-", f.get("participant2Name"))
    for e in ("betfair-ex",):
        mk = (bo.get(e) or {}).get("markets") or {}
        nom = {}
        for mid in mk:
            n = cat.get(str(mid), "?")
            nom[n] = nom.get(n, 0) + 1
        print("mercados:", len(mk), "| correct score:", [n for n in nom if "Correct Score" in n and "Half" not in n][:3])
        ou = 0
        for mid, m in mk.items():
            n = cat.get(str(mid), "")
            if n not in ("Full Time Result", "1X2") and not (n == "Over Under Full Time"):
                continue
            salida = []
            for oid, o in ((m or {}).get("outcomes") or {}).items():
                for pk, p in ((o or {}).get("players") or {}).items():
                    x = (p or {}).get("exchangeMeta") or {}
                    salida.append((oid, [(b["price"], round(b["size"])) for b in x.get("availableToBack", [])[:2]],
                                   [(b["price"], round(b["size"])) for b in x.get("availableToLay", [])[:2]], x.get("tradedVolume")))
            if n.startswith("Over"):
                ou += 1
                if ou > 6:
                    continue
            print(n, "|", m.get("bookmakerMarketId"), "|", salida[:3])
print("fin")
