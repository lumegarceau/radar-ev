"""MAYOR NUMERO: cuantas veces un equipo ha tenido MAS corners / faltas / tarjetas / fueras de juego que su rival
(total, como local, como visitante), promedios a favor y en contra, y H2H entre los dos. Escribe masrival.json.
Estadistico: sin cuotas todavia (se añadiran cuando se confirme que casas ofrecen el mercado)."""
import ast
import json
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
STATS = ["corners", "fouls", "cards", "offsides"]
DIAS = 3
MIN_N = 5
MAX_H2H = 10


def resumen(rows, stat, es_local):
    """rows: [{'local':bool,'pro':{},'contra':{}}]. Devuelve dict con total / condicion / medias, o None."""
    v = [(r["pro"][stat], r["contra"][stat], r["local"]) for r in rows if stat in r["pro"] and stat in r["contra"]]
    if len(v) < MIN_N:
        return None

    def c(sub):
        n = len(sub)
        return {"n": n, "mas": sum(1 for a, b, _ in sub if a > b), "igual": sum(1 for a, b, _ in sub if a == b),
                "menos": sum(1 for a, b, _ in sub if a < b),
                "pro": round(sum(a for a, _, _ in sub) / n, 2) if n else None,
                "contra": round(sum(b for _, b, _ in sub) / n, 2) if n else None}
    cond = [x for x in v if x[2] == es_local]
    return {"total": c(v), "cond": c(cond), "condTxt": "local" if es_local else "visitante",
            "serie": [[a, b, 1 if l else 0] for a, b, l in v[-10:]]}


def tasa(r, k):
    return (r[k] / r["n"]) if r and r["n"] else None


def estimar(rl, rv):
    """Probabilidades (local mas, empate, visitante mas). Mezcla lo que hace el local como local con lo
    que concede el visitante como visitante, y el total de cada uno. Estimacion sin calibrar."""
    def mezcla(*xs):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else None
    pl = mezcla(tasa(rl["cond"], "mas"), tasa(rl["total"], "mas"), tasa(rv["cond"], "menos"), tasa(rv["total"], "menos"))
    pe = mezcla(tasa(rl["cond"], "igual"), tasa(rl["total"], "igual"), tasa(rv["cond"], "igual"), tasa(rv["total"], "igual"))
    pv = mezcla(tasa(rv["cond"], "mas"), tasa(rv["total"], "mas"), tasa(rl["cond"], "menos"), tasa(rl["total"], "menos"))
    if None in (pl, pe, pv):
        return None
    s = pl + pe + pv
    return [round(pl / s, 3), round(pe / s, 3), round(pv / s, 3)]


def h2h_resumen(juegos, stat):
    """juegos: [(valor_local_actual, valor_visitante_actual, fecha, local_actual_jugaba_en_casa)]"""
    n = len(juegos)
    if n < 4:
        return None
    return {"n": n, "mas": sum(1 for a, b, _, _ in juegos if a > b), "igual": sum(1 for a, b, _, _ in juegos if a == b),
            "menos": sum(1 for a, b, _, _ in juegos if a < b)}


CLAVES = ("corner", "card", "booking", "foul", "offside")


def odds_de(api, fid, memo={}):
    if fid not in memo:
        memo[fid] = api("/odds", fixture=fid) or []
    return memo[fid]


def corners_1x2(api, fid):
    """Mejor cuota por casa de 'Corners 1x2': {'home':{casa:c},'draw':{...},'away':{...}}."""
    import rvalue as rv
    out = {"home": {}, "draw": {}, "away": {}}
    for o in odds_de(api, fid):
        for bk in o.get("bookmakers", []):
            casa = rv.canon(bk.get("name", ""))
            if not casa:      # solo casas que operan en Espana (Marathonbet, Pinnacle... fuera)
                continue
            for b in bk.get("bets", []):
                if b.get("name") != "Corners 1x2":
                    continue
                for v in b.get("values", []):
                    k = str(v.get("value", "")).lower()
                    if k not in out:
                        continue
                    try:
                        c = float(v["odd"])
                    except Exception:
                        continue
                    if c > out[k].get(casa, 0):
                        out[k][casa] = c
    return out if any(out.values()) else None


def descubrir(api, fixtures):
    """Guarda los nombres de mercado de corners/tarjetas/faltas/fueras de juego que ofrece la API y que casas
    los traen (mercados_vistos.json), para saber si existe el mercado 'mayor numero de...' y con que nombre."""
    vistos = {}
    try:
        old = json.load(open("mercados_vistos.json"))
        vistos = old.get("mercados", {})
    except Exception:
        pass
    for fid in dict.fromkeys(fixtures):
        for o in odds_de(api, fid):
            for bk in o.get("bookmakers", []):
                for b in bk.get("bets", []):
                    nm = str(b.get("name"))
                    if not any(k in nm.lower() for k in CLAVES):
                        continue
                    e = vistos.setdefault(nm, {"casas": [], "ejemplo": [x.get("value") for x in b.get("values", [])][:6],
                                              "partidos": 0})
                    if bk["name"] not in e["casas"]:
                        e["casas"].append(bk["name"])
                    e["partidos"] += 1
    json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "mercados": vistos},
              open("mercados_vistos.json", "w"), ensure_ascii=False, indent=1)


def main():
    import rjug
    import rmodelo
    from rcommon import api, agotado, gasto
    src = open("radar.py", encoding="utf-8").read()
    ligas = ast.literal_eval(re.search(r"^LIGAS = (\{.*?^\})", src, re.S | re.M).group(1))
    hoy = date.today()
    rango = {"from": str(hoy), "to": str(hoy + timedelta(days=DIAS))}
    try:
        con_cuota = {int(f) for f in json.load(open("cuotas_e.json"))}
    except Exception:
        con_cuota = set()
    memo = {}

    def hist(t):
        if t not in memo:
            memo[t] = rmodelo.historial(t)
        return memo[t]
    items = []
    for lid, (pais, liga) in ligas.items():
        for x in api("/fixtures", league=lid, season=2026, **rango) or []:
            fid = x["fixture"]["id"]
            if x["fixture"]["status"]["short"] != "NS" or (con_cuota and fid not in con_cuota):
                continue
            if agotado():
                break
            dt = datetime.fromisoformat(x["fixture"]["date"]).astimezone(MAD)
            h, a = x["teams"]["home"], x["teams"]["away"]
            hl, hv = hist(h["id"]), hist(a["id"])
            if not hl or not hv:
                continue
            # H2H
            ok = []
            for y in sorted(api("/fixtures/headtohead", h2h="%d-%d" % (h["id"], a["id"]), last=15) or [],
                            key=lambda y: y["fixture"]["date"], reverse=True):
                if y["fixture"]["status"]["short"] in ("FT", "AET", "PEN") and not rjug.amistoso(y):
                    ok.append(y)
            ok = ok[:MAX_H2H]
            st = {y["fixture"]["id"]: rmodelo.stats(y["fixture"]["id"], y["fixture"]["date"][:10] < rjug.CORTE)
                  for y in ok}
            base = {"fixture": fid, "lid": lid, "pais": pais, "liga": liga, "hora": dt.strftime("%d/%m %H:%M"),
                    "ts": int(dt.timestamp()), "local": h["name"], "visitante": a["name"], "hid": h["id"], "aid": a["id"]}
            for s in STATS:
                rl, rv = resumen(hl, s, True), resumen(hv, s, False)
                if not rl or not rv:
                    continue
                p = estimar(rl, rv)
                if not p:
                    continue
                jj = []
                for y in ok:
                    d = st.get(y["fixture"]["id"]) or {}
                    ph, pa = d.get(str(h["id"]), {}).get(s), d.get(str(a["id"]), {}).get(s)
                    if ph is not None and pa is not None:
                        jj.append((ph, pa, y["fixture"]["date"][:10], y["teams"]["home"]["id"] == h["id"]))
                it = dict(base)
                it.update({"mercado": s, "local_r": rl, "visit_r": rv, "p": p, "h2h": h2h_resumen(jj, s)})
                if s == "corners":
                    try:
                        it["cuotas"] = corners_1x2(api, fid)
                    except Exception as e_c:
                        print("corners 1x2 fallo:", repr(e_c)[:80])
                items.append(it)
    descubrir(api, [i["fixture"] for i in items][:12])
    json.dump({"updated_at": datetime.now(MAD).strftime("%Y-%m-%d %H:%M"), "items": items},
              open("masrival.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("masrival:", len(items), "peticiones API:", gasto[0])


if __name__ == "__main__":
    main()
