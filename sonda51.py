"""Sonda 51: que casas manda valueodds y con que nombre exacto; en concreto Betano (mercados y numero de cuotas)."""
from datetime import date, timedelta
import collections
import rvalue as rv

filas = []
for f in range(2):
    d = str(date.today() + timedelta(days=f))
    L = rv.listar(d)
    print(d, "partidos:", len(L))
    filas += L
filas = [o for o in filas if o.get("home_team") and o.get("away_team")]
nombres_vistos = collections.Counter()
betano = collections.Counter()
ejemplos = []
n = 0
for o in filas[:60]:
    j = rv.vget("/api/v1/fixtures/%s/odds?format=compact" % rv.idde(o))
    if not j:
        continue
    n += 1
    nom = {k: v.get("name", k) for k, v in (j.get("bookmakers") or {}).items()}
    for v in nom.values():
        nombres_vistos[v] += 1
    for m in j.get("markets") or []:
        for s in m.get("selections") or []:
            for q in s.get("quotes") or []:
                if "betano" in str(nom.get(q[0], q[0])).lower():
                    betano[(m.get("type"), m.get("period"))] += 1
                    if len(ejemplos) < 6:
                        ejemplos.append((o.get("home_team"), o.get("away_team"), m.get("type"), m.get("period"), s.get("code"), q))
print("partidos leidos:", n)
print("\nCasas que aparecen (nombre: partidos):")
for k, v in nombres_vistos.most_common(60):
    print("  %-28s %3d  -> canon: %s" % (k, v, rv.canon(k)))
print("\nBetano por mercado:", betano.most_common(20))
print("ejemplos:", ejemplos)
