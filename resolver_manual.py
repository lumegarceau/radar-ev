"""Resuelve a mano los sucesos de un partido cuya estadistica no devuelve la API.
Edita MANUAL con los datos y lanza el workflow 'Resolver a mano'. Lo no incluido pasa a 'nula'.
Solo toca sucesos ya pendientes o a revisar: nunca cambia uno ya resuelto."""
import json
import re
import sys
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
def _p(fid, equipos=None):
    return {"fixture": fid, "equipos": equipos or {}, "total": {}, "jugadores": {}}


LISTA = [
    _p(1575585, {"Arouca": {"offsides": 0}, "GIL Vicente": {"offsides": 0}}),  # GIL Vicente - Arouca (0 y 0 fueras de juego)
    _p(1563370, {"Wrexham": {"goals": 0, "offsides": 0}, "Blackburn": {"offsides": 0}}),  # Wrexham - Blackburn
    _p(1557542, {"Hull City": {"goals": 0, "offsides": 0}, "Leeds": {"offsides": 0}}),  # Hull City - Leeds
    _p(1563362, {"Sheffield Utd": {"goals": 2}}),  # Derby - Sheffield Utd
    _p(1563363, {"Bolton": {"goals": 2}}),  # Middlesbrough - Bolton
    _p(1563365, {"Norwich": {"goals": 1}}),  # Norwich - Charlton
    _p(1563367, {"Swansea": {"goals": 2}}),  # Swansea - QPR
    _p(1563368, {"Wolves": {"goals": 0}}),  # Watford - Wolves
    _p(1563369, {"Preston": {"goals": 6}}),  # West Brom - Preston
    _p(1557540, {"Manchester City": {"goals": 0}}),  # Everton - Manchester City
    _p(1563366, {"Southampton": {"goals": 0}}),  # Southampton - West Ham
    _p(1575581, {"Benfica": {"goals": 3}}),  # Benfica - Sporting CP
]
MANUAL = LISTA[0]


def nk(s):
    t = unicodedata.normalize("NFD", str(s).lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def valor(r):
    """Valor real del suceso r (historial/errores/rachas) o None si no lo tenemos."""
    m = r.get("mercado")
    tipo = r.get("tipo")
    if tipo == "jugador":
        nombre = nk(r.get("nombre") or r.get("suceso", ""))
        for j, st in MANUAL["jugadores"].items():
            if nombre.startswith(j) or nk(r.get("suceso", "")).startswith(j):
                return st.get(m)
        return None
    if tipo in ("equipo", "eq"):
        eq = r.get("equipo") or r.get("nombre")
        if not eq:
            eq = next((e for e in MANUAL["equipos"] if str(r.get("suceso", "")).startswith(e)), None)
        return (MANUAL["equipos"].get(eq) or {}).get(m)
    if tipo in ("total", "tot"):
        return MANUAL["total"].get(m)
    return None


def main():
    fid = MANUAL["fixture"]
    ahora = datetime.now(MAD).isoformat(timespec="minutes")
    cuenta = {}
    for fn, es_rachas in (("historial.json", False), ("errores.json", False), ("rachas_archivo.json", True)):
        try:
            d = json.load(open(fn, encoding="utf-8"))
        except Exception as e:
            print(fn, "no se puede leer:", repr(e)[:80])
            continue
        cambios = 0
        filas = d.items() if es_rachas else d["sel"].items()
        for k, r in filas:
            if r.get("fixture") != fid:
                continue
            if es_rachas:
                if r.get("res") and r["res"].get("estado") in ("acierto", "fallo", "no jugó", "aplazado"):
                    continue
                v = valor(r)
                if v is None:
                    r["res"] = {"estado": "no jugó", "motivo": "sin datos", "manual": True, "v": 2}
                else:
                    r["res"] = {"estado": "acierto" if v >= r["n"] else "fallo", "valor": v, "manual": True, "v": 2}
                cambios += 1
                cuenta[(fn, r["res"]["estado"])] = cuenta.get((fn, r["res"]["estado"]), 0) + 1
                continue
            v = valor(r)
            # un dato que tu aportas manda tambien sobre una nula automatica (p. ej. 'no jugó' por falta de datos)
            if r.get("estado") not in ("pendiente", "revisar") and not (r.get("estado") == "nula" and v is not None):
                continue
            if v is None:
                r["estado"] = "nula"
                r["motivo"] = "sin datos (resuelto a mano)"
            else:
                lin = r["linea"]
                if r.get("tipo") == "jugador":
                    gana = v >= lin
                else:
                    gana = (v < lin) if r.get("sentido") == "under" else (v > lin)
                r["valor"] = v
                r.pop("motivo", None)
                r["estado"] = "ganada" if gana else "perdida"
            r["resuelta"] = ahora
            r["manual"] = True
            cambios += 1
            cuenta[(fn, r["estado"])] = cuenta.get((fn, r["estado"]), 0) + 1
        if cambios:
            json.dump(d, open(fn, "w", encoding="utf-8"), ensure_ascii=False,
                      separators=(",", ":") if fn != "historial.json" else None)
    for k, n in sorted(cuenta.items()):
        print(k[0], k[1], n)


for MANUAL in LISTA:
    main()
