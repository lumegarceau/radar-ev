"""Poda errores.json para que no llegue al limite de GitHub (100 MB por archivo).
Solo toca registros YA RESUELTOS (ganada/perdida/nula) cuyo partido empezo hace mas de DIAS dias:
  - quita la lista completa de cuotas por casa de primera / max / ultima / cierre (se conserva c, ref, gap, casas, t),
  - reduce la serie de lecturas a la primera lectura que cumple el criterio de error (para que la
    clasificacion 'creible' no cambie) y la ultima.
No toca pendientes ni partidos recientes. Es idempotente: pasarlo dos veces no cambia nada."""
import csv
import gzip
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ARCH = sys.argv[1] if len(sys.argv) > 1 else "errores.json"
DIAS = 3
RESUELTOS = ("ganada", "perdida", "nula")


def ok(x):
    try:
        if x["c"] > 5 and x["ref"] >= 2.5:
            return False
        return x["gap"] >= 0.30 if x["c"] <= 3 else x["gap"] >= 0.70
    except Exception:
        return False


d = json.load(open(ARCH, encoding="utf-8"))
sel = d.get("sel", {})
corte = (datetime.now(ZoneInfo("Europe/Madrid")) - timedelta(days=DIAS)).isoformat(timespec="minutes")
# ---------------- archivo (Excel/CSV): copia de todo lo de mas de CONSERVAR_DIAS dias
CONSERVAR_DIAS = 7
ARCHIVO = "errores_archivo.csv"
COLS = ["clave", "estado", "inicio", "pais", "liga", "local", "visitante", "tipo", "equipo", "mercado", "linea",
        "sentido", "suceso", "casa_primera", "cuota_primera", "ref_primera", "gap_primera", "t_primera",
        "casa_max", "cuota_max", "ref_max", "gap_max", "t_max", "cuota_ultima", "ref_ultima", "cuota_cierre",
        "valor_real", "auto_publicado", "auto_ev", "auto_prob", "vistas", "resuelta"]


def fila(k, r):
    p, m, u, c, a = (r.get("primera") or {}), (r.get("max") or {}), (r.get("ultima") or {}), (r.get("cierre") or {}), (r.get("auto") or {})
    cs = lambda x: ", ".join(x.get("casas") or [])
    return [k, r.get("estado"), r.get("inicio"), r.get("pais"), r.get("liga"), r.get("local"), r.get("visitante"),
            r.get("tipo"), r.get("equipo"), r.get("mercado"), r.get("linea"), r.get("sentido"), r.get("suceso"),
            cs(p), p.get("c"), p.get("ref"), p.get("gap"), p.get("t"), cs(m), m.get("c"), m.get("ref"), m.get("gap"),
            m.get("t"), u.get("c"), u.get("ref"), c.get("c"), r.get("valor"),
            ("si" if a.get("ok") else "no") if a else "", a.get("ev"), a.get("p"), r.get("vistas"), r.get("resuelta")]


def archivar():
    c7 = (datetime.now(ZoneInfo("Europe/Madrid")) - timedelta(days=CONSERVAR_DIAS)).isoformat(timespec="minutes")
    viejos = [k for k, r in sel.items() if str(r.get("inicio") or "9999") < c7]
    if not viejos:
        return 0
    existe = os.path.exists(ARCHIVO)
    ya = set()
    if existe:
        with open(ARCHIVO, encoding="utf-8-sig", newline="") as f:
            rd = csv.reader(f, delimiter=";")
            next(rd, None)
            ya = {row[0] for row in rd if row}
    with open(ARCHIVO, "a", encoding="utf-8-sig" if not existe else "utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if not existe:
            w.writerow(COLS)
        for k in sorted(viejos, key=lambda k: str(sel[k].get("inicio"))):
            if k not in ya:
                w.writerow(["" if v is None else v for v in fila(k, sel[k])])
    return len(viejos)


HIST = "errores_hist.json.gz"


def pasar_a_historico():
    """Los resueltos de mas de CONSERVAR_DIAS dias salen de errores.json (que solo queda con lo reciente) y pasan,
    reducidos a los campos que usan las estadisticas, a errores_hist.json.gz. La app junta los dos archivos,
    asi que las estadisticas siguen contando TODO el historico."""
    c7 = (datetime.now(ZoneInfo("Europe/Madrid")) - timedelta(days=CONSERVAR_DIAS)).isoformat(timespec="minutes")
    h = {}
    if os.path.exists(HIST):
        try:
            with gzip.open(HIST, "rt", encoding="utf-8") as f:
                h = json.load(f)
        except Exception as e:
            print("poda errores: no pude leer", HIST, repr(e)[:80], "-> no se mueve nada")
            return 0
    mover = [k for k, r in sel.items()
             if str(r.get("inicio") or "9999") < c7 and r.get("estado") in RESUELTOS]
    for k in mover:
        r = sel.pop(k)
        for kk in ("primera", "max", "ultima", "cierre"):
            x = r.get(kk)
            if isinstance(x, dict):
                r[kk] = {a: x[a] for a in ("casas", "c", "ref", "gap", "t") if a in x}
        for kk in ("aus", "activo"):
            r.pop(kk, None)
        h[k] = r
    if mover:
        tmp = HIST + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=9) as f:
            json.dump(h, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, HIST)
    print("poda errores: historico", HIST, "->", len(h), "registros,", "%.1f MB" % (os.path.getsize(HIST) / 1e6) if os.path.exists(HIST) else "")
    return len(mover)


archivados = archivar()
movidos = pasar_a_historico()
print('poda errores: movidos al historico:', movidos)
print('poda errores: archivados en', ARCHIVO, ':', archivados)
n = 0
for r in sel.values():
    if r.get("estado") not in RESUELTOS or str(r.get("inicio") or "9999") >= corte:
        continue
    cambio = False
    for k in ("primera", "max", "ultima", "cierre"):
        x = r.get(k)
        if isinstance(x, dict) and "cuotas" in x:
            del x["cuotas"]
            cambio = True
    s = r.get("serie")
    if isinstance(s, list) and len(s) > 2:
        primera_ok = next((e for e in s if ok(e)), None)
        nuevo = [primera_ok] if primera_ok is not None else []
        if not nuevo or s[-1] is not nuevo[0]:
            nuevo.append(s[-1])
        r["serie"] = nuevo
        cambio = True
    n += cambio


def texto():
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


# Niveles de poda extra, solo si el archivo sigue siendo demasiado grande (limite de GitHub: 100 MB).
LIMITE_MB = 90
out = texto()
mb = len(out.encode("utf-8")) / 1e6
print("poda errores: tras el recorte normal pesa %.1f MB" % mb)


def antiguos(estados, dias):
    c = (datetime.now(ZoneInfo("Europe/Madrid")) - timedelta(days=dias)).isoformat(timespec="minutes")
    return [k for k, r in sel.items() if r.get("estado") in estados and str(r.get("inicio") or "9999") < c]


if mb > LIMITE_MB:
    # nivel 2: quitar el historial de referencia de los resueltos de mas de 14 dias
    for k in antiguos(RESUELTOS, 14):
        sel[k].pop("hist", None)
    out = texto()
    mb = len(out.encode("utf-8")) / 1e6
    print("poda nivel 2 (sin historial en resueltos de +14 dias): %.1f MB" % mb)
if mb > LIMITE_MB:
    # nivel 3: borrar los nulos de mas de 14 dias (apuestas anuladas, no cuentan en las estadisticas de acierto)
    for k in antiguos(("nula",), 14):
        del sel[k]
    out = texto()
    mb = len(out.encode("utf-8")) / 1e6
    print("poda nivel 3 (nulos de +14 dias borrados): %.1f MB" % mb)
if mb > LIMITE_MB:
    # nivel 4: borrar los resueltos mas antiguos (de 10 en 10 dias hacia delante) hasta bajar del limite
    for dias in (120, 90, 60, 45, 30):
        for k in antiguos(RESUELTOS, dias):
            del sel[k]
        out = texto()
        mb = len(out.encode("utf-8")) / 1e6
        print("poda nivel 4 (resueltos de +%d dias borrados): %.1f MB" % (dias, mb))
        if mb <= LIMITE_MB:
            break
open(ARCH, "w", encoding="utf-8").write(out)
print("poda errores: registros recortados", n, "| quedan", len(sel), "| %.1f MB" % mb)
