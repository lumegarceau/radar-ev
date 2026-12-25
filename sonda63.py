"""Sonda 63: ¿da API-Football las estadisticas de equipo de la PRIMERA PARTE en todas nuestras ligas?
Por liga mira 2 partidos recientes y 1 de la temporada anterior. No estima nada: si falta un dato, lo dice.
Solo lee; escribe sonda63.json. No usa proxy ni toca los picks."""
import json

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

MK = {"Corner Kicks": "corners", "Total Shots": "remates", "Shots on Goal": "a puerta", "Fouls": "faltas",
      "Offsides": "fueras", "Yellow Cards": "amarillas"}


def valores(lista):
    """{mercado: valor}; None si la API da el campo vacio; el mercado no aparece si la API no lo trae."""
    return {MK[s["type"]]: s.get("value") for s in lista or [] if s.get("type") in MK}


def mirar(x, cual):
    fid = x["fixture"]["id"]
    fila = {"fid": fid, "fecha": x["fixture"]["date"][:10], "cual": cual,
            "partido": x["teams"]["home"]["name"] + " - " + x["teams"]["away"]["name"], "eq": []}
    r = rc.api("/fixtures/statistics", fixture=fid, half="true")
    if r is None:
        fila["error"] = True     # fallo de la consulta: no cuenta como "la API no lo da"
        return fila
    for e in r:
        fila["eq"].append({"equipo": e["team"]["name"], "todo": valores(e.get("statistics")),
                           "p1": valores(e.get("statistics_1h")), "p2": valores(e.get("statistics_2h"))})
    fila["ok"] = {}
    for m in MK.values():
        eq = fila["eq"]
        if len(eq) != 2 or any(e["p1"].get(m) is None for e in eq):
            fila["ok"][m] = "falta"
        elif any(e["p2"].get(m) is None or e["todo"].get(m) is None for e in eq):
            fila["ok"][m] = "sin comprobar"
        elif all(e["p1"][m] + e["p2"][m] == e["todo"][m] for e in eq):
            fila["ok"][m] = "ok"
        else:
            fila["ok"][m] = "no cuadra"
    return fila


def terminados(lid, temp, **p):
    fx = rc.api("/fixtures", league=lid, season=temp, **p)
    if fx is None:
        return None
    fx = [x for x in fx if x["fixture"]["status"]["short"] == "FT"]
    return sorted(fx, key=lambda x: x["fixture"]["date"])


def main():
    temps = {}
    for it in rc.api("/leagues", current="true") or []:
        for s in it.get("seasons") or []:
            if s.get("current"):
                temps[it["league"]["id"]] = s["year"]
    res = {}
    for lid, (pais, nom) in LIGAS.items():
        nombre = nom + " (" + pais + ")"
        t = temps.get(lid)
        if t is None:
            print("%-36s SIN COMPROBAR: no encuentro la temporada actual" % nombre, flush=True)
            res[str(lid)] = {"liga": nombre, "p": [], "error": "sin temporada"}
            continue
        filas = []
        act = terminados(lid, t, last=10)
        for x in (act or [])[-2:]:
            filas.append(mirar(x, "reciente"))
        for ant in (t - 1, t - 2):          # la Nations League no se juega todos los anos
            viejos = terminados(lid, ant)
            if viejos:
                filas.append(mirar(viejos[len(viejos) // 2], "temporada %d" % ant))
                break
        res[str(lid)] = {"liga": nombre, "temp": t, "p": filas}
        print("\n" + nombre, flush=True)
        if not filas:
            print("   SIN COMPROBAR: no hay partidos terminados o fallo la consulta")
        for f in filas:
            if f.get("error"):
                print("   %s %-15s FALLO DE CONSULTA | %s" % (f["fecha"], f["cual"], f["partido"]))
                continue
            c = " / ".join("%s de %s" % (e["p1"].get("corners"), e["todo"].get("corners")) for e in f["eq"])
            print("   %s %-15s corners 1a parte: %s (%s) | %s" % (f["fecha"], f["cual"], f["ok"]["corners"], c or "sin datos", f["partido"]))
        json.dump(res, open("sonda63.json", "w"), ensure_ascii=False)
    json.dump(res, open("sonda63.json", "w"), ensure_ascii=False)

    print("\n================ RESUMEN (manda captura desde aqui) ================")
    todas = [f for r in res.values() for f in r["p"] if not f.get("error")]
    for titulo, sel in (("Recientes", [f for f in todas if f["cual"] == "reciente"]),
                        ("Temporada anterior", [f for f in todas if f["cual"] != "reciente"])):
        print("\n%s: %d partidos mirados" % (titulo, len(sel)))
        for m in MK.values():
            n = {k: sum(f["ok"][m] == k for f in sel) for k in ("ok", "no cuadra", "sin comprobar", "falta")}
            print("   %-10s bien %d | no cuadra %d | sin comprobar %d | falta %d" % (
                m, n["ok"], n["no cuadra"], n["sin comprobar"], n["falta"]))
    grupos = {"CORNERS BIEN en todo lo mirado": [], "CORNERS CON PROBLEMAS": [], "SIN COMPROBAR": []}
    for r in res.values():
        fs = [f for f in r["p"] if not f.get("error")]
        if any(f["ok"]["corners"] != "ok" for f in fs):
            grupos["CORNERS CON PROBLEMAS"].append(r["liga"])
        elif len(fs) == 3:
            grupos["CORNERS BIEN en todo lo mirado"].append(r["liga"])
        else:
            grupos["SIN COMPROBAR"].append("%s [%d de 3 partidos]" % (r["liga"], len(fs)))
    for g, ls in grupos.items():
        print("\n%s: %d ligas\n   %s" % (g, len(ls), "\n   ".join(ls) or "-"))
    print("\nPeticiones gastadas:", rc.gasto[0])


if __name__ == "__main__":
    main()
