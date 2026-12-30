"""Resuelve los errores de cuota de errores.json cuando el partido ha acabado.
No toca historial.json. Si algo falla, no rompe nada.
Al final corrige con el dato completo (TheStatsAPI) los errores de cuota y las rachas de remates de jugador que se
resolvieron sin contar los bloqueados. Lo que habia antes se conserva en valorAF y estadoAF."""
import csv
import gzip
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from rcommon import api, gasto
import rmodelo
import rjug
from resultados_comun import alineacion

MAD = ZoneInfo("Europe/Madrid")
ARCH = "errores.json"
NULAS = ("PST", "CANC", "ABD", "AWD", "WO")
FIN = ("FT", "AET", "PEN")


def stats_1a(fid):
    """Corners y tarjetas de la 1a parte por equipo. Lo que la API no da no se rellena."""
    out = {}
    for t in api("/fixtures/statistics", fixture=fid, half="true") or []:
        v = {s["type"]: s.get("value") for s in t.get("statistics_1h") or []}
        d = {}
        if v.get("Corner Kicks") is not None:
            d["corners1"] = v["Corner Kicks"]
        if v.get("Yellow Cards") is not None:
            d["cards1"] = v["Yellow Cards"] + (v.get("Red Cards") or 0)      # mismo criterio que rmodelo.stats
        out[str(t["team"]["id"])] = d
    return out


def valor_equipo(r, key, fx, st, th, ta):
    m = r["mercado"]
    if r["tipo"] == "total":
        if m == "goals1":
            ht = (fx.get("score") or {}).get("halftime") or {}
            a, b = ht.get("home"), ht.get("away")
            return None if a is None or b is None else a + b
        if m == "goals":
            a, b = fx["goals"]["home"], fx["goals"]["away"]
            return None if a is None or b is None else a + b
        va = (st.get(str(th)) or {}).get(m)
        vb = (st.get(str(ta)) or {}).get(m)
        return None if va is None or vb is None else va + vb
    lado = key.split("|")[3]
    if m == "goals":
        return fx["goals"][lado]
    if m == "goals1":
        return ((fx.get("score") or {}).get("halftime") or {}).get(lado)
    return (st.get(str(th if lado == "home" else ta)) or {}).get(m)


def main(ARCH=ARCH):
    try:
        d = json.load(open(ARCH, encoding="utf-8"))
    except Exception:
        print("resolver errores: todavia no hay", ARCH)
        return
    sel = d.get("sel") or {}
    ahora = datetime.now(MAD)
    pend = {}
    for k, r in sel.items():
        if r.get("estado") != "pendiente":
            continue
        ini = datetime.fromisoformat(r["inicio"])
        if ahora > ini + timedelta(hours=72):
            r["estado"] = "revisar"
            r["motivo"] = "sin datos tras 3 dias"
            continue
        if ahora < ini + timedelta(hours=3):
            continue
        pend.setdefault(r["fixture"], []).append(k)
    print("errores de cuota: partidos por resolver:", len(pend))
    for fid, ks in pend.items():
        fx = api("/fixtures", id=fid)
        if not fx:
            continue
        fx = fx[0]
        est = fx["fixture"]["status"]["short"]
        th = fx["teams"]["home"]["id"]
        ta = fx["teams"]["away"]["id"]
        if est in NULAS:
            for k in ks:
                sel[k]["estado"] = "nula"
                sel[k]["motivo"] = "partido " + est
            continue
        if est not in FIN:
            continue
        hay_e = any(sel[k]["tipo"] != "jugador" for k in ks)
        hay_j = any(sel[k]["tipo"] == "jugador" for k in ks)
        st = rmodelo.stats(fid, True) if hay_e else {}
        if any(sel[k]["mercado"] in ("corners1", "cards1") for k in ks):
            for t_, d_ in stats_1a(fid).items():
                st[t_] = {**(st.get(t_) or {}), **d_}
        pj = rjug.jugadores_fixture(fid, True) if hay_j else {}
        al = alineacion(fid) if hay_j else None
        for k in ks:
            r = sel[k]
            lin = r["linea"]
            if r["tipo"] == "jugador":
                pid = int(k.split("|")[3])
                es_h = r.get("equipo") == fx["teams"]["home"]["name"]
                tid = th if es_h else ta
                lista = pj.get(str(tid)) or []
                if not lista:
                    continue
                if pid < 0:
                    v = sum(p.get(r["mercado"]) or 0 for p in lista)
                    r["valor"] = v
                    r["estado"] = "ganada" if v >= lin else "perdida"
                    r["resuelta"] = ahora.isoformat(timespec="minutes")
                    continue
                p0 = [y for y in lista if y["id"] == pid]
                if not p0:
                    r["estado"] = "nula"
                    r["motivo"] = "no convocado"
                    continue
                if al is not None:
                    xi = al["xi"].get(str(tid)) or []
                    if pid not in xi:
                        r["estado"] = "nula"
                        r["motivo"] = "suplente"
                        continue
                else:
                    sub = p0[0].get("sub")
                    if sub is None:
                        continue
                    if sub:
                        r["estado"] = "nula"
                        r["motivo"] = "suplente"
                        continue
                v = p0[0].get(r["mercado"])
                if r["mercado"] == "shots":
                    v = rjug.remates_seguros(p0[0], lin)
                if v is None:
                    continue
                gana = v >= lin
            else:
                v = valor_equipo(r, k, fx, st, th, ta)
                if v is None:
                    continue
                gana = (v < lin) if r.get("sentido") == "under" else (v > lin)
            r["valor"] = v
            r.pop("motivo", None)
            r["estado"] = "ganada" if gana else "perdida"
            r["resuelta"] = ahora.isoformat(timespec="minutes")
    json.dump(d, open(ARCH, "w", encoding="utf-8"), ensure_ascii=False)
    c = {}
    for r in sel.values():
        c[r["estado"]] = c.get(r["estado"], 0) + 1
    print("errores de cuota: estados", c, "| peticiones API-Football:", gasto[0])


def remates_reales(fid, pid):
    """Remates completos de ese jugador en ese partido, o None si no se conocen con seguridad."""
    x = rjug.rb_partido(fid)
    if not x or pid in (x.get("f") or ()):
        return None
    return x["j"].get(str(pid))


def corregir_uno(r, linea, real, bien, mal):
    """Corrige valor y estado. Devuelve (cambia el valor, cambia el resultado).
    Solo hacia arriba: contar los bloqueados nunca resta. Si el dato nuevo es menor, los dos proveedores no coinciden y
    no se toca."""
    if real is None or r.get("estado") not in (bien, mal) or r.get("manual") or r.get("valor") is None or real <= r["valor"]:
        return False, False
    r.setdefault("valorAF", r["valor"])
    r["valor"] = real
    nuevo = bien if real >= linea else mal
    if nuevo == r["estado"]:
        return True, False
    r.setdefault("estadoAF", r["estado"])
    r["estado"] = nuevo
    return True, True


def leer(fn):
    with (gzip.open(fn, "rt", encoding="utf-8") if fn.endswith(".gz") else open(fn, encoding="utf-8")) as f:
        return json.load(f)


def escribir(fn, d):
    tmp = fn + ".tmp"
    with (gzip.open(tmp, "wt", encoding="utf-8", compresslevel=9) if fn.endswith(".gz")
          else open(tmp, "w", encoding="utf-8")) as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, fn)


def diag(fn, tocados, cambian):
    print("DIAG remates corregidos en %s: remates %d | pasan a acertados %d" % (fn, tocados, cambian))


def corregir_errores(fn):
    d = leer(fn)
    sel = d["sel"] if "sel" in d else d      # errores_hist.json.gz no lleva "sel"
    tocados, cambian = {}, 0
    for k, r in sel.items():
        if r.get("tipo") != "jugador" or r.get("mercado") != "shots":
            continue
        pid = int(k.split("|")[3])
        t, c = corregir_uno(r, r["linea"], remates_reales(r["fixture"], pid) if pid > 0 else None, "ganada", "perdida")
        if t:
            tocados[k] = r
        if c:
            cambian += 1
    if tocados:
        escribir(fn, d)
    diag(fn, len(tocados), cambian)
    return tocados


def corregir_csv(fn, tocados):
    """El mismo cambio en la copia para Excel: solo las columnas estado y valor_real de esas filas."""
    if not tocados or not os.path.exists(fn):
        return
    with open(fn, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f, delimiter=";"))
    ie, iv, n = filas[0].index("estado"), filas[0].index("valor_real"), 0
    for x in filas[1:]:
        if x and x[0] in tocados:
            x[ie], x[iv] = tocados[x[0]]["estado"], tocados[x[0]]["valor"]
            n += 1
    with open(fn + ".tmp", "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows(filas)
    os.replace(fn + ".tmp", fn)
    print("DIAG remates corregidos en %s: filas %d" % (fn, n))


def corregir_rachas(fn):
    d = leer(fn)
    lista = [(r["k"] if "k" in r else None, r) for r in d["items"]] if "items" in d else list(d.items())
    tocados, cambian = 0, 0
    for k, r in lista:
        if r.get("tipo") != "jugador" or r.get("mercado") != "shots" or not r.get("res"):
            continue
        pid = r.get("pid") or (int(k.split("|")[2]) if k else None)
        if not pid:
            continue
        t, c = corregir_uno(r["res"], r["n"], remates_reales(r["fixture"], pid), "acierto", "fallo")
        tocados += t
        if c:
            cambian += 1
    if tocados:
        escribir(fn, d)
    diag(fn, tocados, cambian)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("resolver errores: fallo controlado:", repr(e)[:200])
    try:
        main("statshub.json")       # diferencias de cuota de StatsHub: mismo formato y mismas reglas
    except Exception as e:
        print("resolver StatsHub: fallo controlado:", repr(e)[:200])
    for fn in ("errores.json", "statshub.json", "errores_hist.json.gz"):
        try:
            t = corregir_errores(fn)
            if fn.endswith(".gz"):
                corregir_csv("errores_archivo.csv", t)
        except Exception as e:
            print("corregir remates: fallo controlado en", fn, repr(e)[:200])
    for fn in ("rachas_archivo.json", "rachas_resultados.json", "rachas_ayer.json", "rachas_hoy.json"):
        try:
            corregir_rachas(fn)
        except Exception as e:
            print("corregir remates: fallo controlado en", fn, repr(e)[:200])
