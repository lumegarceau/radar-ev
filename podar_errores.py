"""Poda errores.json para que no llegue al limite de GitHub (100 MB por archivo).
Solo toca registros YA RESUELTOS (ganada/perdida/nula) cuyo partido empezo hace mas de DIAS dias:
  - quita la lista completa de cuotas por casa de primera / max / ultima / cierre (se conserva c, ref, gap, casas, t),
  - reduce la serie de lecturas a la primera lectura que cumple el criterio de error (para que la
    clasificacion 'creible' no cambie) y la ultima.
No toca pendientes ni partidos recientes. Es idempotente: pasarlo dos veces no cambia nada."""
import json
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
json.dump(d, open(ARCH, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("poda errores: registros recortados", n, "de", len(sel))
