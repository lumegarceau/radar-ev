"""Sonda 56: ¿API-Football da estadisticas de la PRIMERA PARTE? Prueba con Athletic-Betis (1570494, ya jugado).
Mira: equipo (fixtures/statistics con half), jugadores (fixtures/players con half) y eventos con minuto."""
import json

import rcommon as rc

FIX = 1570494


def resumen(x, n=3000):
    s = json.dumps(x, ensure_ascii=False)
    return s[:n] + (" ...[+%d]" % (len(s) - n) if len(s) > n else "")


print("=== 1) estadisticas de equipo, partido completo")
a = rc.api("/fixtures/statistics", fixture=FIX)
print(resumen(a, 1500))
for half in ("true", "1", "first", "1H"):
    print("\n=== 2) estadisticas de equipo con half=%s" % half)
    b = rc.api("/fixtures/statistics", fixture=FIX, half=half)
    print("respuesta:", "None" if b is None else resumen(b, 1800))
    if b and b != a:
        print(">>> DISTINTA de la del partido completo")
        break
print("\n=== 3) jugadores, partido completo (1 jugador de muestra)")
p = rc.api("/fixtures/players", fixture=FIX)
if p:
    print(resumen(p[0]["players"][0], 1500))
print("\n=== 4) jugadores con half=true")
q = rc.api("/fixtures/players", fixture=FIX, half="true")
print("respuesta:", "None" if q is None else ("igual que completo" if q == p else resumen(q[0]["players"][0], 1500) if q else "vacia"))
print("\n=== 5) eventos con minuto (tarjetas, goles, cambios)")
ev = rc.api("/fixtures/events", fixture=FIX) or []
for e in ev[:40]:
    print(e["time"]["elapsed"], e["time"].get("extra"), e["team"]["name"], e["type"], e["detail"], (e.get("player") or {}).get("name"))
print("\nPeticiones gastadas:", rc.gasto[0])
