"""Mantiene errores.json por debajo del limite de GitHub (100 MB por archivo) SIN BORRAR NADA.
- errores.json conserva los ganados/perdidos de los ultimos CONSERVAR_DIAS dias y los nulos de los ultimos
  CONSERVAR_NULAS dias (los nulos por falta de datos aun se pueden resolver a mano). Registros completos.
- Se mueven por tandas (mas o menos una vez al dia) para no reescribir el historico en cada pasada:
  cada reescritura engorda el repositorio.
- Los registros resueltos mas antiguos pasan, COMPLETOS, a errores_hist.json.gz (comprimido: pesa ~8 veces menos).
  La app junta los dos archivos (app43.js), asi que las estadisticas cuentan todo el historico.
- Ademas se anade una fila por cada registro movido a errores_archivo.csv (se abre con Excel) para calibrar.
Es idempotente. Nunca elimina registros."""
import csv
import gzip
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ARCH = sys.argv[1] if len(sys.argv) > 1 else "errores.json"
HIST = "errores_hist.json.gz"
ARCHIVO = "errores_archivo.csv"
CONSERVAR_DIAS = 3
CONSERVAR_NULAS = 7
TANDA_DIAS = 1        # se espera a que haya algo con este retraso de mas y entonces se mueve todo lo que toca
RESUELTOS = ("ganada", "perdida", "nula")
AVISO_MB = 85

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


def a_csv(claves, sel):
    existe = os.path.exists(ARCHIVO)
    ya = set()
    if existe:
        with open(ARCHIVO, encoding="utf-8-sig", newline="") as f:
            rd = csv.reader(f, delimiter=";")
            next(rd, None)
            ya = {row[0] for row in rd if row}
    with open(ARCHIVO, "a", encoding="utf-8" if existe else "utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        if not existe:
            w.writerow(COLS)
        for k in sorted(claves, key=lambda k: str(sel[k].get("inicio"))):
            if k not in ya:
                w.writerow(["" if v is None else v for v in fila(k, sel[k])])


d = json.load(open(ARCH, encoding="utf-8"))
sel = d.get("sel", {})
AHORA = datetime.now(ZoneInfo("Europe/Madrid"))


def a_mover(extra):
    c = (AHORA - timedelta(days=CONSERVAR_DIAS + extra)).isoformat(timespec="minutes")
    cn = (AHORA - timedelta(days=CONSERVAR_NULAS + extra)).isoformat(timespec="minutes")
    return [k for k, r in sel.items() if r.get("estado") in RESUELTOS
            and str(r.get("inicio") or "9999") < (cn if r.get("estado") == "nula" else c)]


mover = a_mover(0) if a_mover(TANDA_DIAS) else []
if mover:
    h = {}
    if os.path.exists(HIST):
        try:
            with gzip.open(HIST, "rt", encoding="utf-8") as f:
                h = json.load(f)
        except Exception as e:
            print("poda errores: NO se pudo leer", HIST, repr(e)[:80], "-> no se mueve nada")
            sys.exit(0)
    a_csv(mover, sel)
    for k in mover:
        h[k] = sel[k]
    tmp = HIST + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(h, f, ensure_ascii=False, separators=(",", ":"))
    # comprobacion antes de quitar nada de errores.json: el historico se lee entero y tiene todo lo movido
    with gzip.open(tmp, "rt", encoding="utf-8") as f:
        chk = json.load(f)
    if not all(k in chk for k in mover):
        print("poda errores: la comprobacion del historico fallo -> no se mueve nada")
        os.remove(tmp)
        sys.exit(0)
    os.replace(tmp, HIST)
    for k in mover:
        del sel[k]
    json.dump(d, open(ARCH, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("poda errores: movidos al historico", len(mover), "| historico", len(h), "registros,",
          "%.1f MB" % (os.path.getsize(HIST) / 1e6), "| errores.json", "%.1f MB" % (os.path.getsize(ARCH) / 1e6))
else:
    print("poda errores: nada que mover | errores.json %.1f MB" % (os.path.getsize(ARCH) / 1e6))
for f in (ARCH, HIST, ARCHIVO):
    if os.path.exists(f) and os.path.getsize(f) / 1e6 > AVISO_MB:
        print("AVISO: %s pesa %.0f MB (limite de GitHub: 100 MB)" % (f, os.path.getsize(f) / 1e6))
