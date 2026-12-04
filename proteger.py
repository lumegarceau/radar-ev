"""Si la pasada del radar sale incompleta (p. ej. se acabo el cupo de la API), se
conserva la anterior en vez de publicar una con muchos menos sucesos."""
import json, subprocess, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ARCH = ["radar-data.json", "rachas.json", "rachas_ayer.json", "historial.json"]
UMBRAL = 0.70   # se exige conservar al menos el 70 % de los sucesos aun por jugar
MIN_PREVIOS = 60

def cands(d):
    out = []
    for dia in d.get("days", []):
        c = dia.get("candidatos")
        if isinstance(c, list):
            out += c
    return out

def futuros(lista, ahora):
    z = ZoneInfo("Europe/Madrid"); res = set()
    for c in lista:
        try:
            dt = datetime.strptime("%d/%s" % (ahora.year, c["hora"]), "%Y/%d/%m %H:%M").replace(tzinfo=z)
        except Exception:
            continue
        if dt > ahora:
            res.add((c.get("fixture"), c.get("suceso")))
    return res

def incompleta(viejo, nuevo, ahora):
    a = futuros(cands(viejo), ahora)
    if len(a) < MIN_PREVIOS:
        return False, len(a), len(a)
    b = futuros(cands(nuevo), ahora) & a
    return len(b) < UMBRAL * len(a), len(a), len(b)

if __name__ == "__main__":
    try:
        viejo = json.loads(subprocess.run(["git", "show", "HEAD:radar-data.json"], capture_output=True, text=True, check=True).stdout)
        nuevo = json.load(open("radar-data.json"))
    except Exception as e:
        print("No se pudo comparar (%s): se publica normal" % e); sys.exit(0)
    mala, antes, ahora_n = incompleta(viejo, nuevo, datetime.now(ZoneInfo("Europe/Madrid")))
    print("sucesos por jugar: antes %d, ahora %d" % (antes, ahora_n))
    if mala:
        print("PASADA INCOMPLETA: se conserva la anterior")
        subprocess.run(["git", "checkout", "HEAD", "--"] + ARCH)
    else:
        print("Pasada correcta")
