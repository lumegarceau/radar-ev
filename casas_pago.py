"""Lanza las casas que usan el proxy de pago (y Betway y Sportium, gratis, a primera hora) al empezar una pasada del radar y espera a que terminen,
para que esa misma pasada (y la siguiente) use sus cuotas recien leidas.
Cada casa se lanza UNA sola vez por franja: relanzar el radar a mano no gasta mas proxy.
Lo ejecuta radar.yml. Sustituye a los horarios (cron) de betsson.yml, eldorado.yml y betinia.yml."""
import json
import os
import subprocess
import time
from datetime import datetime
from zoneinfo import ZoneInfo

# franjas en hora de Madrid [desde, hasta): la primera pasada del radar de cada franja lanza la casa
MANANA, TARDE, NOCHE = (9, 13), (16, 19), (21, 24)
PRIMERA = (6, 9)      # pasada de las 7: solo casas sin proxy
CASAS = {"betsson": [MANANA, TARDE, NOCHE],
         "eldorado": [MANANA, TARDE],
         "betinia": [MANANA, TARDE, NOCHE],
         # sin proxy: el resto del dia ya las relanza errores_bucle.py; aqui solo se cubre el hueco de la manana
         "betway": [PRIMERA, MANANA],
         "sportium": [PRIMERA]}
SIN_ESPERA = {"sportium"}    # tarda unos 50 min: se lanza y la aprovecha la pasada siguiente
ARCH = "casas_pago.json"     # hora del ultimo lanzamiento de cada casa
ESPERA_MAX = int(os.environ.get("ESPERA_MAX", 15 * 60))   # s; si una casa tarda mas, el radar sigue sin ella
CADA = int(os.environ.get("ESPERA_CADA", 20))


def leer(f):
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return {}


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, timeout=90)


def inicio_franja(casa, ahora):
    """Epoch del comienzo de la franja actual de esa casa, o None si ahora no le toca."""
    for a, b in CASAS[casa]:
        if a <= ahora.hour < b:
            return ahora.replace(hour=a, minute=0, second=0, microsecond=0).timestamp()
    return None


def ts_remoto(casa):
    try:
        return json.loads(sh("git", "show", "origin/main:%s.json" % casa).stdout).get("ts", 0)
    except Exception:
        return 0


def terminada(casa, t0):
    """True si la ejecucion lanzada ya ha acabado (bien o mal)."""
    r = sh("gh", "run", "list", "--workflow", casa + ".yml", "--limit", "5", "--json", "status,createdAt")
    try:
        mias = [x for x in json.loads(r.stdout or "[]")
                if datetime.fromisoformat(x["createdAt"].replace("Z", "+00:00")).timestamp() >= t0 - 30]
        return bool(mias) and all(x["status"] == "completed" for x in mias)
    except Exception:
        return False


def main():
    ahora = datetime.now(ZoneInfo("Europe/Madrid"))
    lanz = leer(ARCH)
    t0 = time.time()
    pend = []
    lanzadas = False
    for casa in CASAS:
        ini = inicio_franja(casa, ahora)
        if ini is None:
            print("casas_pago:", casa, "| fuera de franja, no se lanza")
            continue
        if max(lanz.get(casa, 0), leer(casa + ".json").get("ts", 0)) >= ini:
            print("casas_pago:", casa, "| ya leida en esta franja, no se lanza")
            continue
        r = sh("gh", "workflow", "run", casa + ".yml", "--ref", "main")
        if r.returncode == 0:
            print("casas_pago:", casa, "| lanzada" + (" (no se espera)" if casa in SIN_ESPERA else ""))
            lanz[casa] = t0
            lanzadas = True
            if casa not in SIN_ESPERA:
                pend.append(casa)
        else:
            print("casas_pago:", casa, "| NO se pudo lanzar:", r.stderr.strip()[:150])
    if not lanzadas:
        return
    # se apunta ya: aunque algo falle despues, no se repite el gasto en esta franja
    json.dump(lanz, open(ARCH, "w", encoding="utf-8"))
    if not pend:
        return
    while pend and time.time() - t0 < ESPERA_MAX:
        time.sleep(CADA)
        try:
            fin = [c for c in pend if terminada(c, t0)]
            sh("git", "fetch", "-q", "origin", "main")
            for c in list(pend):
                if ts_remoto(c) >= t0:
                    print("casas_pago:", c, "| cuotas nuevas a los %.0f s" % (time.time() - t0))
                    pend.remove(c)
                elif c in fin:
                    print("casas_pago:", c, "| ha terminado SIN cuotas nuevas (mira su registro)")
                    pend.remove(c)
        except Exception as e:
            print("casas_pago: aviso", repr(e)[:100])
    for c in pend:
        print("casas_pago:", c, "| no ha terminado a tiempo; el radar sigue sin esperar mas")
    r = sh("git", "pull", "-q", "--ff-only", "origin", "main")
    print("casas_pago: datos", "actualizados" if r.returncode == 0 else "NO actualizados: " + r.stderr.strip()[:150],
          "| espera total %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        print("casas_pago: fallo controlado:", repr(ex)[:200])
