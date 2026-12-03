"""Avisa por Telegram (a ti y al canal) de cada error de cuota NUEVO de remates
(no remates a puerta) cuyo EV sea >= 10 %. Lee errores.json (el de la pestaña Errores)."""
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_CHAT", "")
CANAL = os.environ.get("TELEGRAM_CANAL", "")
EV_MIN = float(os.environ.get("EV_MIN_REMATES", "0.10"))
ARCHIVO = "avisos_remates.json"


def enviar(chat, texto):
    if not TOKEN or not chat:
        return False
    url = "https://api.telegram.org/bot%s/sendMessage" % TOKEN
    datos = urllib.parse.urlencode({"chat_id": chat, "text": texto}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(url, data=datos), timeout=30)
        return True
    except Exception as e:
        print("telegram falla (%s): %s" % (chat, str(e)[:100]))
        return False


def f2(x):
    return ("%.2f" % x).replace(".", ",")


def mensaje(r):
    a, u = r["auto"], r["ultima"]
    try:
        dt = datetime.fromisoformat(r["inicio"])
        hora = dt.strftime("%d/%m %H:%M")
    except Exception:
        hora = r.get("inicio", "")
    casas = " y ".join(u.get("casas") or [])
    top = ", ".join("%s %s" % (o["b"], f2(o["c"])) for o in (u.get("cuotas") or [])[:5])
    return ("⚡ ERROR DE CUOTA · REMATES\n"
            "%s\n"
            "%s v %s · %s\n"
            "%s\n\n"
            "%s a %s (el resto de casas, hasta %s · +%d %%)\n"
            "EV +%d %% · probabilidad estimada %d %%\n"
            "Cuotas: %s\n\n"
            "Solo es información, no un consejo de apuestas. Las casas pueden limitar, anular o corregir la cuota. +18, juega con responsabilidad.\n"
            "t.me/superaumentos") % (
        r["suceso"], r.get("local"), r.get("visitante"), hora, r.get("liga", ""),
        casas, f2(u["c"]), f2(u["ref"]), round(u["gap"] * 100),
        round(a["ev"] * 100), round(a["p"] * 100), top)


def main():
    try:
        sel = json.load(open("errores.json", encoding="utf-8")).get("sel", {})
    except Exception as e:
        print("sin errores.json:", e)
        return
    try:
        hechos = json.load(open(ARCHIVO, encoding="utf-8"))
    except Exception:
        hechos = {}
    ahora = time.time()
    nuevos = 0
    for k, r in sel.items():
        a = r.get("auto") or {}
        if r.get("mercado") != "shots" or not a.get("ok") or a.get("ev") is None or a["ev"] < EV_MIN:
            continue
        if not r.get("activo") or r.get("estado") not in (None, "pendiente"):
            continue
        try:
            if datetime.fromisoformat(r["inicio"]).timestamp() <= ahora:
                continue
        except Exception:
            continue
        if k in hechos:
            continue
        texto = mensaje(r)
        print(texto.replace("\n", " | ")[:200])
        ok1 = enviar(CHAT, texto)
        ok2 = enviar(CANAL, texto) if CANAL else False
        if ok1 or ok2 or not TOKEN:
            hechos[k] = ahora
            nuevos += 1
    hechos = {k: v for k, v in hechos.items() if ahora - v < 10 * 86400}
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(hechos, f)
    print("avisos de remates nuevos:", nuevos)


if __name__ == "__main__":
    main()
