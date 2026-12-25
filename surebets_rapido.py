"""Lector rapido de surebets: vuelve a pedir a valueodds las cuotas de los partidos que ya tienen candidatas
en surebets.json (la ultima pasada completa) y recalcula con cuotas de pocos minutos.
- Las casas que valueodds cubre se sustituyen por su cuota actual (con su antiguedad en minutos);
  si ya no la tiene, la cuota se descarta.
- Las demas casas (Winamax, Betway, Sportium...) se conservan de la pasada completa, sin edad.
Escribe surebets_rapido.json (lo publica el flujo en la rama 'datos')."""
import json
import re
import sys
import time
import unicodedata
from datetime import datetime

import rvalue as rv

ENTRADA = "surebets.json"
SALIDA = "surebets_rapido.json"
MAXEDAD = 20 * 60        # segundos: una cuota de valueodds mas vieja que esto se ignora
MAX_PARTIDOS = 160


def nk(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def norm(s):
    t = unicodedata.normalize("NFD", str(s).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9|+_-]+", "_", t)


def reportes():
    try:
        import aplicar_reportes as ar
        return ar.cargar()
    except Exception as e:
        print("reportes: no se han podido leer:", repr(e)[:100])
        return set()


def frescas(j, ahora, vistas):
    """{(kind, stat, lado, ln, sentido): {casa: (cuota, edad_s)}} de un partido de valueodds."""
    nombres = {k: v.get("name", k) for k, v in (j.get("bookmakers") or {}).items()}
    out = {}
    for m in j.get("markets") or []:
        t = m.get("type")
        p1 = m.get("period") == "first_half"
        if (m.get("period") != "full_time" and not p1) or m.get("settlement_label"):
            continue
        try:
            ln = float(m["line"])
        except Exception:
            continue
        if abs(ln % 1 - 0.5) > 0.001:
            continue
        kind = (m.get("participant") or {}).get("kind")
        ST, TO = (rv.STAT_1A, rv.TOT_1A) if p1 else (rv.STAT, rv.TOT)
        if t in ST and kind == "team":
            clave = ("eq", ST[t], (m.get("participant") or {}).get("team_side"))
        elif t in TO and kind == "none":
            clave = ("tot", TO[t], "total")
        else:
            continue
        if clave[1] in ("cards", "cards1") and not rv.tarjetas_ok(m):
            continue
        for s in m.get("selections") or []:
            code = s.get("code")
            if code not in ("over", "under"):
                continue
            for q in s.get("quotes") or []:
                can = rv.canon(nombres.get(q[0], q[0]))
                if not can:
                    continue
                vistas.add(can)
                try:
                    c = float(q[1])
                except Exception:
                    continue
                edad = ahora - q[2]
                if edad > MAXEDAD:
                    continue
                d = out.setdefault(clave + (ln, code), {})
                if c > d.get(can, (0, 0))[0]:
                    d[can] = (c, max(0, edad))
    return out


def mejor_margen(o, u):
    m = None
    for a in o:
        for b in u:
            if nk(a[0]) == nk(b[0]):
                continue
            s = 1 / a[1] + 1 / b[1]
            if m is None or s < m:
                m = s
    return None if m is None else (1 / m - 1) * 100


def main():
    try:
        ent = json.load(open(ENTRADA, encoding="utf-8"))
    except Exception as e:
        print("sin surebets.json:", e)
        return 0
    ahora = time.time()
    filas = []
    for r in ent.get("sure") or []:
        try:
            ini = datetime.fromisoformat(r["inicio"]).timestamp()
        except Exception:
            ini = None
        if ini is not None and ini <= ahora:
            continue
        filas.append(r)
    vids = []
    for r in filas:
        v = r.get("vid")
        if v and v not in vids:
            vids.append(v)
    print("filas:", len(filas), "| partidos de valueodds:", len(vids))
    F = {}
    vistas = set()
    for v in vids[:MAX_PARTIDOS]:
        j = rv.vget("/api/v1/fixtures/%s/odds?format=compact" % v)
        if j:
            F[v] = frescas(j, ahora, vistas)
    print("partidos leidos:", len(F), "| casas de valueodds:", sorted(vistas))
    rep = reportes()
    salida = []
    for r in filas:
        v = r.get("vid")
        if v is not None and v in F:
            f = F[v]
            nueva = dict(r)
            for lado, code in (("o", "over"), ("u", "under")):
                fr = f.get((r["tipo"], r["mercado"], r["lado"], float(r["linea"]), code), {})
                lista = [[c, q, int(round(e / 60.0))] for c, (q, e) in fr.items()]
                lista += [[c, q] for c, q in (r.get(lado) or []) if c not in vistas]
                lista = [x for x in lista if "sb|%s|%s|%s" % (norm(r["k"]), lado, nk(x[0])) not in rep]
                lista.sort(key=lambda x: -x[1])
                nueva[lado] = lista[:8]
            r = nueva
        elif v is not None:
            continue   # valueodds no ha respondido: no se muestra una fila sin comprobar
        if not r.get("o") or not r.get("u"):
            continue
        mg = mejor_margen(r["o"], r["u"])
        if mg is None or mg < -2:
            continue
        salida.append(r)
    json.dump({"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
               "ts_pasada": ent.get("ts"), "n": len(salida), "sure": salida},
              open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    pos = sum(1 for r in salida if (mejor_margen(r["o"], r["u"]) or -9) >= 1)
    print("guardadas:", len(salida), "| con margen >= 1 %:", pos)
    return 0


sys.exit(main())
