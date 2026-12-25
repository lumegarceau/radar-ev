"""Sonda 65: ¿que mercados de PRIMERA PARTE trae valueodds, en que casas y en cuantos partidos?
Hoy el radar solo lee de valueodds los mercados de partido completo; esto mira lo que se esta descartando.
Solo lee valueodds (la misma web que ya usa el radar). No gasta API-Football ni proxy. Escribe sonda65.json."""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import rvalue as rv

MAD = ZoneInfo("Europe/Madrid")
DIAS = 3
MAX_PARTIDOS = 160
COMPLETO = "full_time"


def main():
    hoy = datetime.now(MAD).date()
    partidos = {}
    for d in range(DIAS + 1):
        for o in rv.listar(str(hoy + timedelta(days=d))):
            partidos[rv.idde(o)] = o
    ids = [i for i in partidos if i]
    print("Partidos en valueodds (%d dias): %d" % (DIAS + 1, len(ids)), flush=True)
    if len(ids) > MAX_PARTIDOS:        # muestra repartida por toda la lista, no solo los primeros
        ids = [ids[i * len(ids) // MAX_PARTIDOS] for i in range(MAX_PARTIDOS)]
        print("Miro una muestra repartida de", len(ids))
    per, det, leidos = {}, {}, 0
    for i in ids:
        j = rv.vget("/api/v1/fixtures/%s/odds?format=compact" % i)
        if not j:
            continue
        leidos += 1
        nombres = {k: v.get("name", k) for k, v in (j.get("bookmakers") or {}).items()}
        for m in j.get("markets") or []:
            p = str(m.get("period"))
            per.setdefault(p, set()).add(i)
            if p == COMPLETO:
                continue
            clave = "%s | %s | %s" % (p, m.get("type"), (m.get("participant") or {}).get("kind"))
            e = det.setdefault(clave, {"partidos": set(), "casas": {}, "otras": set(), "lineas": {}, "sel": set()})
            for s in m.get("selections") or []:
                qs = s.get("quotes") or []
                if not qs:
                    continue
                e["partidos"].add(i)
                e["sel"].add(str(s.get("code")))
                e["lineas"].setdefault(str(m.get("line")), set()).add(i)
                for q in qs:
                    nom = nombres.get(q[0], q[0])
                    can = rv.canon(str(nom))
                    if can:
                        e["casas"].setdefault(can, set()).add(i)
                    else:
                        e["otras"].add(str(nom))
    print("Partidos leidos:", leidos)
    print("\n================ RESUMEN ================")
    print("Periodos que existen:", {p: len(s) for p, s in per.items()})
    sal = {}
    for k, e in sorted(det.items(), key=lambda kv: -len(kv[1]["partidos"])):
        if not e["partidos"]:
            continue
        casas = {c: len(s) for c, s in sorted(e["casas"].items(), key=lambda t: -len(t[1]))}
        lin = {l: len(s) for l, s in sorted(e["lineas"].items(), key=lambda t: -len(t[1]))[:8]}
        sal[k] = {"partidos": len(e["partidos"]), "casas": casas, "otras": sorted(e["otras"]), "lineas": lin,
                  "sel": sorted(e["sel"])[:12]}
        print("%s: %d partidos, %d casas nuestras\n     %s\n     lineas %s" % (k, len(e["partidos"]), len(casas), casas, lin))
    if not sal:
        print("valueodds no trae ningun mercado fuera del partido completo")
    json.dump({"leido": datetime.now(MAD).isoformat(timespec="minutes"), "partidos": leidos,
               "periodos": {p: len(s) for p, s in per.items()}, "mercados": sal},
              open("sonda65.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
