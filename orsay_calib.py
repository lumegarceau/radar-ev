# Tabla de calibracion de Orsay: prob. real de que un equipo haga k o mas fueras de juego segun
# lambda = (media propia ult.10) * (media que concede el rival ult.10) / media global.
# Se genera con los partidos guardados en cache/s*.json. Uso: python orsay_calib.py [--test]
import glob, json, math, sys, collections
KS = (1, 2, 3, 4, 5, 6)
PASO = 0.25


def partidos():
    M = []
    for f in glob.glob("cache/s[0-9]*.json"):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        ks = [k for k in d if k != "_o" and isinstance(d[k], dict) and d[k].get("offsides") is not None]
        if len(ks) != 2:
            continue
        fx = int(f.split("/s")[-1][:-5])
        M.append((fx, ks[0], ks[1], d[ks[0]]["offsides"]))
        M.append((fx, ks[1], ks[0], d[ks[1]]["offsides"]))
    M.sort()
    return M


def casos(M):
    own = collections.defaultdict(list)
    conc = collections.defaultdict(list)
    tot = sum(m[3] for m in M) / len(M)
    out = []
    for fx, t, o, off in M:
        a, c = own[t][-10:], conc[o][-10:]
        if len(a) >= 10 and len(c) >= 10:
            out.append((fx, sum(a) / 10, sum(c) / 10, off))
        own[t].append(off)
        conc[o].append(off)
    return out, tot


def tabla(rows, av):
    B = collections.defaultdict(lambda: [0] + [0] * len(KS))
    for fx, a, c, o in rows:
        lam = a * c / av
        b = B[min(round(lam / PASO), 12)]
        b[0] += 1
        for i, k in enumerate(KS):
            b[i + 1] += o >= k
    cent, p = [], []
    for j in sorted(B):
        if B[j][0] >= 40:
            cent.append(round(j * PASO, 3))
            p.append([B[j][i + 1] / B[j][0] for i in range(len(KS))])
    # monotona creciente en lambda para cada k (suaviza ruido)
    for i in range(len(KS)):
        for j in range(1, len(p)):
            if p[j][i] < p[j - 1][i]:
                m = (p[j][i] + p[j - 1][i]) / 2
                p[j][i] = p[j - 1][i] = m
    return {"av": av, "paso": PASO, "ks": list(KS), "lam": cent, "p": [[round(v, 4) for v in r] for r in p],
            "n": [B[round(c / PASO)][0] for c in cent]}


def prob(T, lam, k):
    i = T["ks"].index(k) if k in T["ks"] else len(T["ks"]) - 1
    L, P = T["lam"], T["p"]
    if lam <= L[0]:
        return P[0][i]
    if lam >= L[-1]:
        return P[-1][i]
    for j in range(1, len(L)):
        if lam <= L[j]:
            w = (lam - L[j - 1]) / (L[j] - L[j - 1])
            return P[j - 1][i] * (1 - w) + P[j][i] * w


if __name__ == "__main__":
    M = partidos()
    rows, av = casos(M)
    print(len(M) // 2, "partidos,", len(rows), "casos, media", round(av, 3))
    if "--test" in sys.argv:
        cut = int(len(rows) * 0.7)
        T = tabla(rows[:cut], av)
        te = rows[cut:]
        for k in (1, 2, 3):
            bs = bp = 0
            for fx, a, c, o in te:
                lam = a * c / av
                y = 1.0 if o >= k else 0.0
                pm = prob(T, lam, k)
                pp = 1 - sum(math.exp(-lam) * lam ** j / math.factorial(j) for j in range(k))
                bs += (pm - y) ** 2
                bp += (pp - y) ** 2
            print("k>=%d  Brier tabla %.4f  Poisson %.4f  (n=%d)" % (k, bs / len(te), bp / len(te), len(te)))
    else:
        T = tabla(rows, av)
        json.dump(T, open("orsay_calib.json", "w"), separators=(",", ":"))
        print("guardado orsay_calib.json", len(T["lam"]), "tramos")
