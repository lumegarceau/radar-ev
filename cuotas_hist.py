"""Baja de football-data.co.uk las cuotas 1X2 y de goles (apertura y cierre) de los partidos de nuestros picks
y las guarda en cuotas_hist.json (por fixture), con un informe de lo que no ha podido emparejar.
No toca ningun otro archivo. Lanzar con el workflow 'Cuotas historicas'."""
import csv
import io
import json
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import rvalue as rv

MAD = ZoneInfo("Europe/Madrid")
TEMPS = ["2627"]
LIGAS = {  # nombre de liga en nuestro historial -> archivo de football-data
    "Premier League": "E0", "Championship": "E1", "LaLiga": "SP1", "Segunda División": "SP2",
    "Serie A": "I1", "Bundesliga": "D1", "Eredivisie": "N1", "Ligue 1": "F1",
    "Primeira Liga": "P1", "Süper Lig": "T1",
}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}


def bajar(temp, cod):
    u = "https://www.football-data.co.uk/mmz4281/%s/%s.csv" % (temp, cod)
    try:
        raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
    except Exception as e:
        print("  no se pudo bajar", u, repr(e)[:80])
        return []
    txt = raw.decode("utf-8-sig", errors="replace")
    return [r for r in csv.DictReader(io.StringIO(txt)) if r.get("HomeTeam")]


def fecha(s):
    for f in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s.strip(), f).date()
        except Exception:
            pass
    return None


def num(r, k):
    try:
        v = float(r.get(k) or "")
        return v if v > 1 else None
    except Exception:
        return None


def trio(r, pref):
    a, b, c = (num(r, pref + x) for x in ("H", "D", "A"))
    if a and b and c:
        s = 1 / a + 1 / b + 1 / c
        return [round(1 / a / s, 4), round(1 / b / s, 4), round(1 / c / s, 4)]
    return None


def par(r, o, u):
    a, b = num(r, o), num(r, u)
    if a and b:
        return round((1 / a) / (1 / a + 1 / b), 4)
    return None


def primero(f, opciones):
    for nom, arg in opciones:
        v = f(*arg)
        if v:
            return v, nom
    return None, None


h = json.load(open("historial.json", encoding="utf-8"))["sel"]
picks = [v for v in h.values() if v.get("regla") == "v1" and v.get("liga") in LIGAS]
fx = {}
for v in picks:
    fx.setdefault(v["fixture"], v)
print("partidos distintos a emparejar:", len(fx))

filas = {}
for liga, cod in LIGAS.items():
    r = []
    for t in TEMPS:
        r += bajar(t, cod)
    filas[liga] = r
    print(liga, cod, len(r), "filas")

out, sin, por_liga = {}, [], {}
for fid, v in fx.items():
    d0 = datetime.fromisoformat(v["inicio"]).astimezone(MAD).date()
    mejor, pm = None, 0
    for r in filas.get(v["liga"], []):
        d = fecha(r.get("Date", ""))
        if not d or abs((d - d0).days) > 1:
            continue
        s1, s2 = rv.sim(v["local"], r["HomeTeam"]), rv.sim(v["visitante"], r["AwayTeam"])
        if min(s1, s2) < 0.6:
            continue
        if (s1 + s2) / 2 > pm:
            mejor, pm = r, (s1 + s2) / 2
    pl = por_liga.setdefault(v["liga"], [0, 0])
    pl[1] += 1
    if not mejor:
        sin.append([v["liga"], v["inicio"][:10], v["local"], v["visitante"]])
        continue
    pl[0] += 1
    r = mejor
    cie, sc = primero(lambda p: trio(r, p), [("PSC", ("PSC",)), ("AvgC", ("AvgC",)), ("B365C", ("B365C",)), ("MaxC", ("MaxC",))])
    ape, sa = primero(lambda p: trio(r, p), [("PS", ("PS",)), ("Avg", ("Avg",)), ("B365", ("B365",))])
    g_c, sg = primero(lambda o, u: par(r, o, u), [("PC", ("PC>2.5", "PC<2.5")), ("AvgC", ("AvgC>2.5", "AvgC<2.5")),
                                                   ("B365C", ("B365C>2.5", "B365C<2.5"))])
    g_a, _ = primero(lambda o, u: par(r, o, u), [("P", ("P>2.5", "P<2.5")), ("Avg", ("Avg>2.5", "Avg<2.5")),
                                                  ("B365", ("B365>2.5", "B365<2.5"))])
    out[str(fid)] = {"liga": v["liga"], "local": v["local"], "visitante": v["visitante"], "fecha": str(d0),
                     "cierre": cie, "apertura": ape, "ov25_cierre": g_c, "ov25_apertura": g_a,
                     "fuente": [sc, sa, sg], "csv": [r["HomeTeam"], r["AwayTeam"], r.get("Date")]}
json.dump({"v": 1, "actualizado": datetime.now(MAD).isoformat(timespec="minutes"), "fixtures": out,
           "informe": {"por_liga": por_liga, "sin_emparejar": sin[:200]}},
          open("cuotas_hist.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("emparejados:", len(out), "de", len(fx))
for k, (a, b) in sorted(por_liga.items()):
    print("  %-18s %d/%d" % (k, a, b))
for x in sin[:15]:
    print("  sin emparejar:", x)
