# Orsay (pruebas): fueras de juego de EQUIPO en las ligas de MEDIA_LIGA (las mismas que ORS_LIGAS en radar.py).
# Lee orsay_cuotas.json (lo escribe radar.py), estima la probabilidad y guarda orsay.json + orsay_registro.json (para medir el ROI).
# Formula nueva (01/01/2027): ult. 20 partidos, el rival pesa mas que el equipo, media de cada liga y campo.
# El balance cuenta solo lo leido con esta formula ("v": 2 en el registro).
import json, math, os, time
from datetime import datetime
from zoneinfo import ZoneInfo
import rmodelo

MAD = ZoneInfo("Europe/Madrid")
CASAS = [c.strip() for c in os.environ.get("ORSAY_CASAS", "").split(",") if c.strip()]
MIN_PART = 8
MAX_RESOLVER = int(os.environ.get("ORSAY_RESOLVER", "40"))
GUARDAR_DIAS = 90

# Coeficientes ajustados con 6.860 casos reales del historico (hasta el 31/12/2026)
F_BASE, F_EQUIPO, F_RIVAL, F_LIGA, F_CASA = -0.0363, 0.4406, 0.974, -0.4018, 0.0765
F_DISP = 0.0591                                            # dispersion de la binomial negativa
MEDIA_LIGA = {39: 1.823, 140: 2.062, 135: 2.022, 61: 1.775, 2: 1.997, 3: 1.575, 40: 2.202, 78: 1.73, 141: 2.025,
              79: 2.029, 144: 1.932, 203: 1.979, 307: 2.14, 253: 1.765, 71: 1.498, 179: 1.522, 119: 1.533,
              197: 1.761, 188: 1.83}                       # fueras de juego por equipo y partido
F_PREVIOS = 8                                              # partidos "de media" que suavizan las rachas
VERSION = 2


def esperados(suma_eq, n_eq, suma_riv, n_riv, lid, local):
    """Fueras de juego esperados con la formula nueva."""
    av = MEDIA_LIGA[lid]
    a = (suma_eq + F_PREVIOS * av) / (n_eq + F_PREVIOS)
    c = (suma_riv + F_PREVIOS * av) / (n_riv + F_PREVIOS)
    return math.exp(F_BASE + F_EQUIPO * math.log(a) + F_RIVAL * math.log(c) + F_LIGA * math.log(av) + F_CASA * bool(local))


def prob_mas(mu, n):
    """Probabilidad de n o mas fueras de juego (binomial negativa), sin tope."""
    r = 1 / F_DISP
    p = r / (r + mu)
    return 1 - sum(math.exp(math.lgamma(j + r) - math.lgamma(r) - math.lgamma(j + 1)) * p ** r * (1 - p) ** j for j in range(n))


def cargar(f, vacio):
    try:
        return json.load(open(f))
    except Exception:
        return vacio


def prom(h, campo, ult):
    v = [x[campo]["offsides"] for x in h[-ult:] if "offsides" in x[campo]]
    return (sum(v) / len(v), len(v)) if v else (None, 0)


def veces(h, campo, n, side, local):
    """Veces que se cumplio la linea: [ult. 20, ult. 10 en ese campo (casa o fuera)], como "aciertos/partidos".
    campo: "pro" = los que hace el equipo; "contra" = los que le hacen. Solo partidos con el dato."""
    v = [(x["local"], x[campo]["offsides"]) for x in h if "offsides" in x[campo]]
    ok = lambda u: (u >= n) == (side == "over")
    tot, sede = [u for _, u in v][-20:], [u for l, u in v if l == local][-10:]
    return ["%d/%d" % (sum(map(ok, w)), len(w)) for w in (tot, sede)]


def main(hist=None):
    hist = hist or rmodelo.historial
    cu = cargar("orsay_cuotas.json", None)
    if not cu:
        print("orsay: sin orsay_cuotas.json")
        return
    ahora = time.time()
    memo = {}

    def H(t):
        if t not in memo:
            try:
                memo[t] = hist(t)
            except Exception as e:
                print("orsay: historial fallo", t, repr(e)[:60])
                memo[t] = []
        return memo[t]

    items = []
    for fx, m in sorted(cu["f"].items(), key=lambda kv: kv[1]["ts"]):
        if m["ts"] < ahora or m["lid"] not in MEDIA_LIGA:
            continue
        for tid, rival, lado in ((m["hid"], m["aid"], "local"), (m["aid"], m["hid"], "visitante")):
            own, n1 = prom(H(tid), "pro", 20)
            conc, n2 = prom(H(rival), "contra", 20)
            if own is None or conc is None or n1 < MIN_PART or n2 < MIN_PART:
                continue
            lam = esperados(own * n1, n1, conc * n2, n2, m["lid"], lado == "local")
            nom = m["local"] if lado == "local" else m["visitante"]
            for k, q in m["c"].items():
                t, n, side = k.split("|")
                if int(t) != tid or not (1 <= int(n) <= 6):
                    continue
                n = int(n)
                po = prob_mas(lam, n)
                p = po if side == "over" else 1 - po
                cs = {c: v for c, v in q.items() if not CASAS or c in CASAS}
                if not cs:
                    continue
                casa = max(cs, key=cs.get)
                cuota = cs[casa]
                items.append({
                    "fixture": int(fx), "lid": m["lid"], "liga": m["liga"], "hora": m["hora"], "ts": m["ts"],
                    "local": m["local"], "visitante": m["visitante"], "hid": m["hid"], "aid": m["aid"],
                    "tid": tid, "equipo": nom, "lado": lado, "n": n, "sentido": side,
                    "vp": veces(H(tid), "pro", n, side, lado == "local"),
                    "vr": veces(H(rival), "contra", n, side, lado != "local"),
                    "ult": 20, "propio": round(own, 2), "concede": round(conc, 2), "lam": round(lam, 2),
                    "prob": round(p, 4), "justa": round(1 / p, 2) if p > 0 else None,
                    "cuota": cuota, "casa": casa, "ev": round(p * cuota - 1, 4),
                    "cuotas": {c: v for c, v in sorted(q.items(), key=lambda kv: -kv[1])}})
    reg = cargar("orsay_registro.json", {})
    # registro: ultima lectura de cada seleccion antes del partido
    for it in items:
        k = "%d|%d|%d|%s" % (it["fixture"], it["tid"], it["n"], it["sentido"])
        r = reg.get(k)
        if r is None:
            r = reg[k] = {"ts": it["ts"], "e": it["equipo"], "p": it["local"] + " - " + it["visitante"],
                          "liga": it["liga"], "tid": it["tid"], "n": it["n"], "s": it["sentido"], "ev0": it["ev"]}
        if r.get("v") != VERSION:      # primera lectura con la formula nueva
            r["v"], r["ev0"] = VERSION, it["ev"]
        r.update({"prob": it["prob"], "cuota": it["cuota"], "casa": it["casa"], "ev": it["ev"], "lam": it["lam"], "vis": int(ahora)})
    # resolver partidos terminados
    vistos = {}      # cada partido se consulta una sola vez por pasada (maximo MAX_RESOLVER partidos)
    for k, r in reg.items():
        if "res" in r or ahora < r["ts"] + 3 * 3600:
            continue
        fx = int(k.split("|")[0])
        if fx not in vistos:
            if len(vistos) >= MAX_RESOLVER:
                continue
            try:
                vistos[fx] = rmodelo.stats(fx, False)
            except Exception:
                vistos[fx] = None
        st = vistos[fx]
        v = (st or {}).get(str(r["tid"]), {}).get("offsides")
        if v is None:
            if ahora > r["ts"] + 3 * 86400:
                r["res"] = "nula"
            continue
        r["val"] = v
        r["res"] = "ok" if ((v >= r["n"]) == (r["s"] == "over")) else "ko"
    reg = {k: r for k, r in reg.items() if r["ts"] > ahora - GUARDAR_DIAS * 86400}
    json.dump(reg, open("orsay_registro.json", "w"), ensure_ascii=False, separators=(",", ":"))
    # balance de lo resuelto con la formula nueva
    hechas = [r for r in reg.values() if r.get("res") in ("ok", "ko") and r.get("v") == VERSION]
    bal = {}
    for nombre, minimo in (("todas", None), ("ev>=0", 0), ("ev>=10", 0.10), ("ev>=20", 0.20)):
        rs = [r for r in hechas if minimo is None or r["ev"] >= minimo]
        gan = sum(r["cuota"] - 1 if r["res"] == "ok" else -1 for r in rs)
        bal[nombre] = {"n": len(rs), "aciertos": sum(r["res"] == "ok" for r in rs),
                       "roi": round(gan / len(rs), 4) if rs else None}
    items.sort(key=lambda i: (i["ts"], -i["ev"]))
    json.dump({"updated_at": datetime.now(MAD).strftime("%d/%m %H:%M"), "casas": CASAS, "v": VERSION, "balance": bal, "items": items},
              open("orsay.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("orsay: %d selecciones, %d con EV>=10%%; registro %d (resueltas con la formula nueva %d)" % (
        len(items), sum(i["ev"] >= 0.10 for i in items), len(reg), bal["todas"]["n"]))


if __name__ == "__main__":
    main()
