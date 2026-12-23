"""Sonda 58: ¿los remates que faltan a los jugadores son los BLOQUEADOS? Compara por equipo y partido:
remates del equipo (Total Shots) = a puerta + fuera + bloqueados, frente a la suma de remates de jugadores."""
import json

import rcommon as rc

LIGAS = {40: "Championship", 39: "Premier League", 140: "LaLiga", 135: "Serie A"}
filas = []
for lid, nom in LIGAS.items():
    fx = rc.api("/fixtures", league=lid, season=2026, last=12) or []
    for x in fx:
        if x["fixture"]["status"]["short"] not in ("FT", "AET", "PEN"):
            continue
        fid = x["fixture"]["id"]
        pl = rc.api("/fixtures/players", fixture=fid) or []
        st = rc.api("/fixtures/statistics", fixture=fid) or []
        te = {}
        for e in st:
            te[e["team"]["id"]] = {s["type"]: s["value"] for s in e.get("statistics") or []}
        for e in pl:
            tid = e["team"]["id"]
            ps = [(p["statistics"] or [{}])[0] for p in e["players"]]
            sh = sum(((s.get("shots") or {}).get("total") or 0) for s in ps)
            so = sum(((s.get("shots") or {}).get("on") or 0) for s in ps)
            t = te.get(tid, {})
            filas.append({"liga": nom, "fid": fid, "tot": t.get("Total Shots"), "puerta": t.get("Shots on Goal"),
                          "fuera": t.get("Shots off Goal"), "bloq": t.get("Blocked Shots"),
                          "jug_tot": sh, "jug_puerta": so})
json.dump(filas, open("sonda58.json", "w"))
n = len(filas)
print("equipos-partido:", n)
for k in ("tot", "puerta", "fuera", "bloq", "jug_tot", "jug_puerta"):
    print(k, sum((f[k] or 0) for f in filas))
falta = sum((f["tot"] or 0) - f["jug_tot"] for f in filas)
bloq = sum((f["bloq"] or 0) for f in filas)
fuera = sum((f["fuera"] or 0) for f in filas)
print("FALTAN a los jugadores:", falta, "| bloqueados del equipo:", bloq, "| tiros fuera del equipo:", fuera)
ex = sum(1 for f in filas if (f["tot"] or 0) - f["jug_tot"] == (f["bloq"] or 0))
print("partidos donde lo que falta es EXACTAMENTE los bloqueados:", ex, "de", n)
print("Peticiones gastadas:", rc.gasto[0])
