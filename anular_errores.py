"""Marca como NULA (no cuenta en las estadisticas) errores de cuota mal leidos. No borra nada:
guarda el estado anterior en 'estado_antes' y el motivo. Edita ANULAR y lanza el workflow 'Anular errores'."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

ANULAR = {
    "1550243|jug|goals|345808|1": "cuota leida de otro jugador (Bwin 16,00)",
    "1550243|jug|goals|345808|2": "cuota leida de otro jugador (Bwin 126,00)",
}

d = json.load(open("errores.json", encoding="utf-8"))
ahora = datetime.now(ZoneInfo("Europe/Madrid")).isoformat(timespec="minutes")
n = 0
for k, motivo in ANULAR.items():
    r = d["sel"].get(k)
    if not r:
        print("no encontrado:", k)
        continue
    if r.get("estado") == "nula" and r.get("anulada"):
        print("ya anulado:", k)
        continue
    r["estado_antes"] = r.get("estado")
    r["estado"] = "nula"
    r["motivo"] = motivo
    r["anulada"] = ahora
    n += 1
    print("anulado:", k, r["suceso"], "(antes:", r["estado_antes"] + ")")
json.dump(d, open("errores.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(n, "anulados")
