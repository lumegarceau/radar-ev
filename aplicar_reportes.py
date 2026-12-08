# Aplica los reportes de cuota que marca el administrador en la app (Firestore config/errores, campo "rep").
# Un reporte valido (hecho en los 10 minutos siguientes a la publicacion) elimina esa cuota de esa casa en
# esa seleccion: del radar (radar-data.json) y de las surebets (surebets.json).
import json, re, sys, unicodedata, urllib.request

URL = "https://firestore.googleapis.com/v1/projects/radar-ev/databases/(default)/documents/config/errores"


def nk(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def norm(s):
    t = unicodedata.normalize("NFD", str(s).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9|+_-]+", "_", t)


def cargar():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
    rep = ((((d.get("fields") or {}).get("rep") or {}).get("mapValue") or {}).get("fields")) or {}
    out = set()
    for k, v in rep.items():
        f = (v.get("mapValue") or {}).get("fields") or {}
        if (f.get("ok") or {}).get("booleanValue") is True:
            out.add(k)
    return out


def main(rep=None):
    if rep is None:
        try:
            rep = cargar()
        except Exception as e:
            print("reportes: no se han podido leer:", repr(e)[:100])
            return
    print("reportes validos:", len(rep))
    if not rep:
        return
    # radar
    try:
        d = json.load(open("radar-data.json", encoding="utf-8"))
        quitadas = borradas = 0
        for dia in d.get("days", []):
            nuevo = []
            for c in dia.get("candidatos", []):
                q0 = c.get("cuotas") or []
                q1 = [q for q in q0 if "rd|%s|%s|%s" % (c.get("fixture"), norm(c.get("suceso", "")), nk(q.get("b"))) not in rep]
                if len(q1) != len(q0):
                    quitadas += len(q0) - len(q1)
                    c["cuotas"] = q1
                    if not q1:
                        borradas += 1
                        continue
                nuevo.append(c)
            dia["candidatos"] = nuevo
        if quitadas:
            json.dump(d, open("radar-data.json", "w", encoding="utf-8"), ensure_ascii=False)
        print("radar: cuotas quitadas", quitadas, "| selecciones sin cuotas retiradas", borradas)
    except Exception as e:
        print("reportes (radar) fallo:", repr(e)[:100])
    # surebets
    try:
        s = json.load(open("surebets.json", encoding="utf-8"))
        quitadas = 0
        for r in s.get("sure", []):
            for lado in ("o", "u"):
                q0 = r.get(lado) or []
                q1 = [q for q in q0 if "sb|%s|%s|%s" % (norm(r["k"]), lado, nk(q[0])) not in rep]
                quitadas += len(q0) - len(q1)
                r[lado] = q1
        if quitadas:
            s["sure"] = [r for r in s["sure"] if r["o"] and r["u"]]
            s["n"] = len(s["sure"])
            json.dump(s, open("surebets.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("surebets: cuotas quitadas", quitadas)
    except Exception as e:
        print("reportes (surebets) fallo:", repr(e)[:100])


if __name__ == "__main__":
    main()
