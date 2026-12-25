"""Sonda 64: ¿en cuantos partidos proximos hay cuota de CORNERS DE PRIMERA PARTE en API-Football, en que casas y lineas?
Cuenta partidos distintos (no lecturas acumuladas). Tambien apunta que otros mercados de 1a parte aparecen.
Solo lee; escribe sonda64.json. No usa proxy ni toca los picks."""
import json
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import rcommon as rc
import rvalue as rv

LIGAS = {
    2: ("Europa", "Champions League"),
    3: ("Europa", "Europa League"),
    140: ("España", "LaLiga"),
    141: ("España", "Segunda División"),
    39: ("Inglaterra", "Premier League"),
    40: ("Inglaterra", "Championship"),
    135: ("Italia", "Serie A"),
    547: ("Italia", "Supercopa de Italia"),
    61: ("Francia", "Ligue 1"),
    78: ("Alemania", "Bundesliga"),
    88: ("Países Bajos", "Eredivisie"),
    94: ("Portugal", "Primeira Liga"),
    253: ("Estados Unidos", "MLS"),
    5: ("Europa", "Nations League"),
    71: ("Brasil", "Brasileirão"),
    144: ("Bélgica", "Jupiler Pro League"),
    79: ("Alemania", "2. Bundesliga"),
    203: ("Turquía", "Süper Lig"),
    119: ("Dinamarca", "Superliga"),
    128: ("Argentina", "Liga Argentina"),
    13: ("Sudamérica", "Copa Libertadores"),
    307: ("Arabia Saudí", "Saudi Pro League"),
    179: ("Escocia", "Scottish Premiership"),
    207: ("Suiza", "Super League Suiza"),
    218: ("Austria", "Bundesliga Austria"),
    262: ("México", "Liga MX"),
    197: ("Grecia", "Super League Grecia"),
    188: ("Australia", "A-League"),
    106: ("Polonia", "Ekstraklasa"),
    103: ("Noruega", "Eliteserien"),
}

MAD = ZoneInfo("Europe/Madrid")
DIAS = 7
MAX_PARTIDOS = 220
P1 = re.compile(r"(?:1st|first)[ -]*half|half[ -]*(?:1st|first)", re.I)


def linea(v):
    """'Over 4.5' -> ('over', 4.5); otra cosa -> None."""
    m = re.match(r"^(over|under)\s+(\d+(?:\.\d+)?)$", str(v or "").strip(), re.I)
    return (m.group(1).lower(), float(m.group(2))) if m else None


def main():
    ahora = datetime.now(MAD)
    partidos, dias_mal = [], []
    for d in range(DIAS + 1):
        dia = (ahora + timedelta(days=d)).strftime("%Y-%m-%d")
        r = rc.api("/fixtures", date=dia, timezone="Europe/Madrid")
        if r is None:
            dias_mal.append(dia)
            continue
        partidos += [x for x in r if x["league"]["id"] in LIGAS and x["fixture"]["status"]["short"] == "NS"]
    partidos.sort(key=lambda x: x["fixture"]["date"])
    print("Partidos proximos (%d dias) en nuestras ligas: %d" % (DIAS, len(partidos)), flush=True)
    if dias_mal:
        print("OJO, dias sin leer por fallo:", dias_mal)
    if len(partidos) > MAX_PARTIDOS:
        print("OJO: solo miro los %d primeros" % MAX_PARTIDOS)
        partidos = partidos[:MAX_PARTIDOS]
    filas, fallos, otros = [], 0, {}
    for x in partidos:
        fid = x["fixture"]["id"]
        r = rc.api("/odds", fixture=fid)
        if r is None:
            fallos += 1
            continue
        ini = datetime.fromisoformat(x["fixture"]["date"])
        f = {"fid": fid, "liga": LIGAS[x["league"]["id"]][1], "inicio": x["fixture"]["date"],
             "horas": round((ini - ahora).total_seconds() / 3600, 1),
             "partido": x["teams"]["home"]["name"] + " - " + x["teams"]["away"]["name"],
             "con_cuotas": False, "casas": {}}
        for o in r:
            for bk in o.get("bookmakers") or []:
                f["con_cuotas"] = True
                for b in bk.get("bets") or []:
                    nm = str(b.get("name"))
                    if not P1.search(nm):
                        continue
                    otros.setdefault(nm, {}).setdefault(bk["name"], set()).add(fid)
                    if "corner" in nm.lower():
                        f["casas"].setdefault(bk["name"], {})[nm] = [[v.get("value"), v.get("odd")] for v in b.get("values") or []]
        filas.append(f)

    con = [f for f in filas if f["casas"]]
    print("\n================ RESUMEN ================")
    print("Partidos mirados: %d (fallos de consulta: %d)" % (len(filas), fallos))
    print("Con alguna cuota de cualquier mercado: %d" % sum(f["con_cuotas"] for f in filas))
    print("CON CUOTA DE CORNERS DE 1a PARTE: %d" % len(con))
    print("\nPor horas hasta el partido:")
    for a, b in ((0, 24), (24, 48), (48, 72), (72, 999)):
        s = [f for f in filas if a <= f["horas"] < b]
        print("   %3d-%s h: %d de %d" % (a, b if b < 999 else "...", sum(bool(f["casas"]) for f in s), len(s)))
    print("\nPor liga (con cuota / mirados):")
    for l in sorted({f["liga"] for f in filas}):
        s = [f for f in filas if f["liga"] == l]
        print("   %-28s %d / %d" % (l, sum(bool(f["casas"]) for f in s), len(s)))
    print("\nPor casa y mercado de corners de 1a parte (partidos distintos):")
    casas = sorted({(c, m) for f in con for c, ms in f["casas"].items() for m in ms})
    for c, m in casas:
        n, medias, lineas = 0, 0, {}
        for f in con:
            vs = f["casas"].get(c, {}).get(m)
            if vs is None:
                continue
            n += 1
            ls = [t for t in (linea(v[0]) for v in vs) if t]
            medias += any(l % 1 == 0.5 for _, l in ls)
            for l in {l for _, l in ls}:
                lineas[l] = lineas.get(l, 0) + 1
        print("   %s%s | %s: %d partidos, %d con linea .5 | lineas %s" % (
            c, "" if rv.canon(c) else " (no es de las nuestras)", m, n, medias,
            ", ".join("%g (%d)" % (l, lineas[l]) for l in sorted(lineas)) or "sin mas/menos"))
    print("\nEjemplos:")
    for f in con[:3]:
        print("   ", f["partido"], json.dumps(f["casas"], ensure_ascii=False)[:500])
    print("\nTodos los mercados con '1st/first half' vistos (partidos por casa):")
    for nm in sorted(otros):
        print("   %s: %s" % (nm, ", ".join("%s %d" % (c, len(s)) for c, s in sorted(otros[nm].items()))))
    print("\nPeticiones gastadas:", rc.gasto[0])
    json.dump({"leido": ahora.isoformat(timespec="minutes"), "dias_mal": dias_mal, "fallos": fallos, "partidos": filas,
               "mercados_1a": {n: {c: len(s) for c, s in d.items()} for n, d in otros.items()}},
              open("sonda64.json", "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
