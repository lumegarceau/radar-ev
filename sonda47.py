"""Sonda 47: antiguedad de las cuotas de valueodds por casa (para decidir si un lector rapido de surebets sirve).
Para cada partido de hoy y manana (los 10 con mas mercados) mide, por casa, hace cuantos minutos se actualizo cada cuota."""
import time
import statistics
import rvalue as rv

ahora = time.time()
filas = []
for f in range(2):
    from datetime import date, timedelta
    d = str(date.today() + timedelta(days=f))
    L = rv.listar(d)
    print(d, "partidos:", len(L))
    filas += L
filas = [o for o in filas if o.get("home_team") and o.get("away_team")]
print("total partidos:", len(filas))
edades = {}   # casa -> lista de minutos
n = 0
for o in filas[:40]:
    j = rv.vget("/api/v1/fixtures/%s/odds?format=compact" % rv.idde(o))
    if not j:
        continue
    nombres = {k: v.get("name", k) for k, v in (j.get("bookmakers") or {}).items()}
    usados = 0
    for m in j.get("markets") or []:
        if m.get("period") != "full_time":
            continue
        if not (str(m.get("type", "")).startswith("team_") or str(m.get("type", "")).startswith("total_")):
            continue
        for s in m.get("selections") or []:
            if s.get("code") not in ("over", "under"):
                continue
            for q in s.get("quotes") or []:
                can = rv.canon(nombres.get(q[0], q[0]))
                if not can:
                    continue
                edades.setdefault(can, []).append((ahora - q[2]) / 60.0)
                usados += 1
    if usados:
        n += 1
print("partidos con cuotas leidas:", n)
print()
print("%-20s %6s %8s %8s %8s %8s %8s" % ("casa", "n", "<=5min", "<=15min", "<=60min", "mediana", "max(min)"))
for casa, v in sorted(edades.items(), key=lambda t: -len(t[1])):
    v.sort()
    f = lambda m: "%d%%" % round(100.0 * sum(1 for x in v if x <= m) / len(v))
    print("%-20s %6d %8s %8s %8s %8.0f %8.0f" % (casa, len(v), f(5), f(15), f(60), statistics.median(v), v[-1]))
