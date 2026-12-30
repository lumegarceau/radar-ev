# Orsay (pruebas): fueras de juego de EQUIPO en LaLiga, Premier y Ligue 1.
# Lee orsay_cuotas.json (lo escribe radar.py), estima la probabilidad con la tabla de orsay_calib.json
# (propio ult.10 x lo que concede el rival ult.10) y guarda orsay.json + orsay_registro.json (para medir el ROI).
import json, os, time
from datetime import datetime
from zoneinfo import ZoneInfo
import rmodelo
from orsay_calib import prob

MAD = ZoneInfo("Europe/Madrid")
CASAS = [c.strip() for c in os.environ.get("ORSAY_CASAS", "").split(",") if c.strip()]
MIN_PART = 8
MAX_RESOLVER = int(os.environ.get("ORSAY_RESOLVER", "40"))
GUARDAR_DIAS = 90


def cargar(f, vacio):
    try:
        return json.load(open(f))
    except Exception:
        return vacio


def prom(h, campo):
    v = [x[campo]["offsides"] for x in h[-10:] if "offsides" in x[campo]]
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
    T = cargar("orsay_calib.json", None)
    if not cu or not T:
        print("orsay: sin orsay_cuotas.json u orsay_calib.json")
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
        if m["ts"] < ahora:
            continue
        for tid, rival, lado in ((m["hid"], m["aid"], "local"), (m["aid"], m["hid"], "visitante")):
            own, n1 = prom(H(tid), "pro")
            conc, n2 = prom(H(rival), "contra")
            if own is None or conc is None or n1 < MIN_PART or n2 < MIN_PART:
                continue
            lam = own * conc / T["av"]
            nom = m["local"] if lado == "local" else m["visitante"]
            for k, q in m["c"].items():
                t, n, side = k.split("|")
                if int(t) != tid or not (1 <= int(n) <= 6):
                    continue
                n = int(n)
                po = prob(T, lam, n)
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
                    "propio": round(own, 2), "concede": round(conc, 2), "lam": round(lam, 2),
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
        r.update({"prob": it["prob"], "cuota": it["cuota"], "casa": it["casa"], "ev": it["ev"], "lam": it["lam"], "vis": int(ahora)})
    # resolver partidos terminados
    hechos = 0
    for k, r in reg.items():
        if "res" in r or ahora < r["ts"] + 3 * 3600:
            continue
        if hechos >= MAX_RESOLVER:
            break
        fx = int(k.split("|")[0])
        hechos += 1
        try:
            st = rmodelo.stats(fx, False)
        except Exception:
            continue
        v = (st or {}).get(str(r["tid"]), {}).get("offsides")
        if v is None:
            if ahora > r["ts"] + 3 * 86400:
                r["res"] = "nula"
            continue
        r["val"] = v
        r["res"] = "ok" if ((v >= r["n"]) == (r["s"] == "over")) else "ko"
    reg = {k: r for k, r in reg.items() if r["ts"] > ahora - GUARDAR_DIAS * 86400}
    json.dump(reg, open("orsay_registro.json", "w"), ensure_ascii=False, separators=(",", ":"))
    # balance de lo resuelto
    bal = {}
    for nombre, f in (("todas", lambda r: True), ("ev>=0", lambda r: r["ev"] >= 0), ("ev>=10", lambda r: r["ev"] >= 0.10),
                      ("ev>=20", lambda r: r["ev"] >= 0.20)):
        rs = [r for r in reg.values() if r.get("res") in ("ok", "ko") and f(r)]
        gan = sum(r["cuota"] - 1 if r["res"] == "ok" else -1 for r in rs)
        bal[nombre] = {"n": len(rs), "aciertos": sum(r["res"] == "ok" for r in rs),
                       "roi": round(gan / len(rs), 4) if rs else None}
    items.sort(key=lambda i: (i["ts"], -i["ev"]))
    json.dump({"updated_at": datetime.now(MAD).strftime("%d/%m %H:%M"), "casas": CASAS, "balance": bal, "items": items},
              open("orsay.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("orsay: %d selecciones, %d con EV>=10%%; registro %d (resueltas %d)" % (
        len(items), sum(i["ev"] >= 0.10 for i in items), len(reg), bal["todas"]["n"]))


if __name__ == "__main__":
    main()
