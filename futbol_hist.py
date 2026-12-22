"""Baja de football-data.co.uk varias temporadas (resultados, estadisticas por equipo y cuotas de cierre 1X2 y de goles)
y las guarda comprimidas en futbol_hist.json.gz. Es solo para analisis: no lo usa ninguna otra parte del radar.
Lanzar con el workflow 'Datos futbol historicos'."""
import csv
import gzip
import io
import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
TEMPS = ["2122", "2223", "2324", "2425", "2526", "2627"]
LIGAS = {"E0": "Premier League", "E1": "Championship", "SP1": "LaLiga", "SP2": "Segunda División",
         "I1": "Serie A", "D1": "Bundesliga", "N1": "Eredivisie", "F1": "Ligue 1",
         "P1": "Primeira Liga", "T1": "Süper Lig"}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}
STATS = ["FTHG", "FTAG", "HS", "AS", "HST", "AST", "HC", "AC", "HF", "AF", "HY", "AY", "HR", "AR"]


def bajar(temp, cod):
    u = "https://www.football-data.co.uk/mmz4281/%s/%s.csv" % (temp, cod)
    try:
        raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
    except Exception as e:
        print("  no se pudo bajar", temp, cod, repr(e)[:60])
        return []
    txt = raw.decode("utf-8-sig", errors="replace")
    return [r for r in csv.DictReader(io.StringIO(txt)) if r.get("HomeTeam")]


def fecha(s):
    for f in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime((s or "").strip(), f).date().isoformat()
        except Exception:
            pass
    return None


def num(r, k):
    try:
        v = float(r.get(k) or "")
        return v if v > 1 else None
    except Exception:
        return None


def ent(r, k):
    try:
        return int(float(r.get(k)))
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
    return round((1 / a) / (1 / a + 1 / b), 4) if a and b else None


def primero(opciones):
    for f in opciones:
        v = f()
        if v:
            return v
    return None


out = []
res = {}
for t in TEMPS:
    for cod, liga in LIGAS.items():
        filas = bajar(t, cod)
        res[t + " " + cod] = len(filas)
        for r in filas:
            d = fecha(r.get("Date"))
            if not d:
                continue
            m = {"t": t, "l": cod, "d": d, "h": r["HomeTeam"], "a": r["AwayTeam"]}
            for k in STATS:
                v = ent(r, k)
                if v is not None:
                    m[k] = v
            m["c"] = primero([lambda: trio(r, "PSC"), lambda: trio(r, "AvgC"), lambda: trio(r, "B365C")])
            m["g"] = primero([lambda: par(r, "PC>2.5", "PC<2.5"), lambda: par(r, "AvgC>2.5", "AvgC<2.5"),
                              lambda: par(r, "B365C>2.5", "B365C<2.5")])
            out.append(m)
with gzip.open("futbol_hist.json.gz", "wt", encoding="utf-8") as f:
    json.dump({"v": 1, "actualizado": datetime.now(MAD).isoformat(timespec="minutes"), "partidos": out},
              f, ensure_ascii=False, separators=(",", ":"))
print("partidos guardados:", len(out))
con_st = sum(1 for m in out if "HS" in m)
con_c = sum(1 for m in out if m.get("c"))
print("con remates:", con_st, "| con cuotas de cierre 1X2:", con_c)
for k, n in res.items():
    print(" ", k, n)
