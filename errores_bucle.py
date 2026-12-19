"""Bucle de errores de cuota: en vez de depender del cron de GitHub (que se salta ejecuciones), un solo trabajo
se queda corriendo unas horas y cada CADA_MIN minutos lee las cuotas de jugadores y avisa de errores.
Cada pasada completa del radar lo relanza (cancelando el anterior), asi que siempre hay uno vivo.
De paso lanza las lecturas de Betway y Sportium/Marca (sin proxy) cada dos vueltas."""
import os
import subprocess
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

MAD = ZoneInfo("Europe/Madrid")
HORAS = float(os.environ.get("HORAS", "3.5"))
CADA = int(os.environ.get("CADA_MIN", "40")) * 60
DESDE, HASTA = 8 * 60, 22 * 60 + 30     # solo de 8:00 a 22:30 (Madrid)
ENV_RAPIDO = {"RAPIDO": "1", "ERRORES_ARCH": "errores_rapido.json", "LIMITE": "1500", "TIEMPO": "1500",
              "MAX_REFRESCOS_STATS": "0", "MAX_REFRESCOS_JUG": "0"}
ENV_AVISO = {"SOLO_ERR": "1", "ERR_ARCHIVO": "errores_rapido.json"}


def run(cmd, env=None, timeout=1800):
    try:
        return subprocess.run(cmd, shell=isinstance(cmd, str), env={**os.environ, **(env or {})}, timeout=timeout).returncode
    except Exception as e:
        print("fallo:", cmd, repr(e)[:100])
        return 1


def podar():
    import json
    f = "errores_rapido.json"
    if not os.path.exists(f):
        return
    try:
        d = json.load(open(f))
        corte = (datetime.now(MAD) - timedelta(days=3)).isoformat(timespec="minutes")
        d["sel"] = {k: v for k, v in (d.get("sel") or {}).items() if str(v.get("inicio", "")) >= corte}
        json.dump(d, open(f, "w"), ensure_ascii=False)
        print("registro rapido:", len(d["sel"]))
    except Exception as e:
        print("podar fallo:", repr(e)[:100])


def publicar():
    if not os.path.exists("errores_rapido.json"):
        return
    run("rm -rf /tmp/pub && mkdir /tmp/pub && cp errores_rapido.json /tmp/pub/")
    cmd = ('cd /tmp/pub && git init -q -b errores && git config user.name radar-bot && '
           'git config user.email bot@users.noreply.github.com && git add errores_rapido.json && git commit -q -m "errores rapido" && '
           'git remote add origin "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" && '
           'for i in 1 2 3; do git push -q -f origin errores && exit 0; sleep 10; done; exit 0')
    run(cmd)


def guardar_estado():
    run('git config user.name radar-bot; git config user.email bot@users.noreply.github.com; git add alertas_estado.json; '
        'git commit -q -m avisos || exit 0; for i in 1 2 3; do git pull -q --rebase -X theirs && git push -q && exit 0; '
        'git rebase --abort; sleep 5; done; exit 0')


vuelta = 0
fin = time.time() + HORAS * 3600
while time.time() < fin:
    t0 = time.time()
    ahora = datetime.now(MAD)
    m = ahora.hour * 60 + ahora.minute
    if not (DESDE <= m < HASTA):
        print("fuera de horario (%s): termina el bucle" % ahora.strftime("%H:%M"))
        break
    print("=== vuelta %d (%s) ===" % (vuelta, ahora.strftime("%H:%M")), flush=True)
    run("git pull -q --rebase -X theirs || (git rebase --abort; true)")
    if vuelta % 2 == 0:
        run("gh workflow run betway.yml; gh workflow run sportium.yml")
    run("python props.py", env=ENV_RAPIDO)
    podar()
    run("python alertas.py", env=ENV_AVISO)
    publicar()
    guardar_estado()
    vuelta += 1
    espera = CADA - (time.time() - t0)
    if time.time() + max(espera, 0) >= fin:
        break           # no queda tiempo para otra vuelta completa: se acaba (el radar lanza otro bucle)
    if espera > 0:
        time.sleep(espera)
