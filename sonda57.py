"""Sonda 57: cobertura de datos de JUGADORES de API-Football por liga (informe de gravedad).
Por liga: temporada actual, ultimos N partidos terminados; para cada uno pide jugadores y estadisticas de equipo."""
import json
import os

import rcommon as rc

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

N = int(os.environ.get("N_PART", "15"))
res = {}


def nrm(x):
    return sum(x) / len(x) if x else 0


for lid, (pais, nom) in LIGAS.items():
    info = rc.api("/leagues", id=lid, current="true") or []
    temp = None
    if info:
        for s in info[0].get("seasons", []):
            if s.get("current"):
                temp = s["year"]
    if temp is None:
        print("SIN temporada actual", lid, nom)
        res[str(lid)] = {"liga": nom, "pais": pais, "error": "sin temporada"}
        continue
    fx = rc.api("/fixtures", league=lid, season=temp, last=N) or []
    fx = [x for x in fx if x["fixture"]["status"]["short"] in ("FT", "AET", "PEN")]
    filas = []
    for x in fx:
        fid = x["fixture"]["id"]
        pl = rc.api("/fixtures/players", fixture=fid)
        st = rc.api("/fixtures/statistics", fixture=fid)
        fila = {"fid": fid, "fecha": x["fixture"]["date"][:10], "pl_ok": pl is not None}
        eq = {}
        for e in pl or []:
            ps = e.get("players") or []
            reg = [p for p in ps if ((p.get("statistics") or [{}])[0].get("games") or {}).get("minutes")]
            tit = [p for p in reg if ((p["statistics"][0]["games"]).get("substitute") is False)]
            mins = sum(p["statistics"][0]["games"]["minutes"] for p in reg)
            sh = sum(((p["statistics"][0].get("shots") or {}).get("total") or 0) for p in reg)
            shots_n = sum(1 for p in reg if (p["statistics"][0].get("shots") or {}).get("total") is not None)
            eq[e["team"]["id"]] = {"jug": len(ps), "con_min": len(reg), "tit": len(tit), "mins": mins,
                                    "sh": sh, "sh_dato": shots_n}
        tsh = {}
        for e in st or []:
            for s in e.get("statistics") or []:
                if s["type"] == "Total Shots":
                    tsh[e["team"]["id"]] = s["value"] or 0
        fila["eq"] = {str(k): dict(v, tsh=tsh.get(k)) for k, v in eq.items()}
        fila["n_eq"] = len(eq)
        fila["stats_ok"] = bool(st)
        filas.append(fila)
    res[str(lid)] = {"liga": nom, "pais": pais, "temp": temp, "n": len(filas), "p": filas}
    ok = sum(1 for f in filas if f["n_eq"] == 2 and all(v["con_min"] >= 11 for v in f["eq"].values()))
    print("%-28s temp %s  partidos %2d  con jugadores completos %2d" % (nom, temp, len(filas), ok), flush=True)
    json.dump(res, open("sonda57.json", "w"), ensure_ascii=False)
print("Peticiones gastadas:", rc.gasto[0])
