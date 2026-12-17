"""Sonda 48: Betano.es. Abre la web con proxy espanol, anota las llamadas JSON que hace
y busca en ellas los mercados que nos interesan (tiros, a puerta, faltas, corners, tarjetas, fueras de juego)."""
import json
import os
import re
import sys
import time
import urllib.parse

from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
CLAVES = re.compile(r"tiros|remates|faltas|c[oó]rners|tarjetas|fueras de juego|offside|shots|fouls|corners|cards", re.I)
T0 = time.time()
RESP = []   # (url, status, tam, texto)


def proxy():
    raw = "".join(os.environ.get("PROXY_URL", "").split())
    if not raw:
        return None
    if "://" not in raw:
        raw = "http://" + raw
    p = urllib.parse.urlparse(raw)
    return {"server": "%s://%s:%s" % (p.scheme, p.hostname, p.port),
            "username": urllib.parse.unquote(p.username or ""),
            "password": urllib.parse.unquote(p.password or "")}


def on_resp(r):
    try:
        u = r.url
        if "betano" not in u and "kaizen" not in u:
            return
        ct = (r.headers or {}).get("content-type", "")
        tipo = r.request.resource_type
        if "json" not in ct and tipo not in ("fetch", "xhr"):
            return
        t = r.text() if r.status < 400 or "json" in ct else "<%s>" % ct[:30]
        RESP.append((u, r.status, len(t), t))
    except Exception:
        pass


def nombres(t):
    """Etiquetas de mercado que aparecen en un JSON y casan con lo que buscamos."""
    out = set()
    for m in re.finditer(r'"(?:name|label|marketName|title)"\s*:\s*"([^"]{3,80})"', t):
        if CLAVES.search(m.group(1)):
            out.add(m.group(1))
    return out


def informe(titulo):
    print("\n=== %s  (%.0fs, %d respuestas JSON)" % (titulo, time.time() - T0, len(RESP)))
    for u, s, n, t in RESP[-25:]:
        print("  %s %6d  %s" % (s, n, u[:150]))


def main():
    px = proxy()
    print("proxy:", "si" if px else "NO (sin PROXY_URL)")
    with sync_playwright() as p:
        b = p.chromium.launch(proxy=px) if px else p.chromium.launch()
        ctx = b.new_context(user_agent=UA, locale="es-ES", timezone_id="Europe/Madrid",
                            viewport={"width": 1366, "height": 900})
        pg = ctx.new_page()
        pg.on("response", on_resp)
        r = pg.goto("https://www.betano.es/", wait_until="domcontentloaded", timeout=60000)
        print("home ->", r.status if r else None, pg.title()[:60])
        pg.wait_for_timeout(6000)
        for txt in ("Aceptar", "Aceptar todo", "Aceptar todas"):
            try:
                pg.get_by_text(txt, exact=False).first.click(timeout=1500)
                break
            except Exception:
                pass
        pg.wait_for_timeout(3000)
        # eventos de la portada (top-events)
        top = None
        for u, s_, n, t in RESP:
            if "top-events-v2" in u:
                print("top-events-v2 ->", s_, n)
                try:
                    top = json.loads(t)
                except Exception:
                    print("   (no es JSON):", t[:120].replace("\n", " "))
        evs = (((top or {}).get("data") or {}).get("topEventsV2") or {}).get("events") or {}
        futbol = [e for e in evs.values() if e.get("sportId") == "FOOT" and e.get("url")]
        print("eventos de futbol en portada:", len(futbol))
        for e in futbol[:8]:
            print("  ", e["id"], e["url"], e.get("totalMarketsAvailable"), time.strftime("%d/%m %H:%M", time.localtime(e["startTime"] / 1000)))
        if not futbol:
            print("sin lista de partidos; se sigue con el menu")
        pg.mouse.wheel(0, 1500)
        pg.wait_for_timeout(2500)
        enl = pg.eval_on_selector_all("a", "els=>els.map(e=>e.getAttribute('href')||'')")
        enl = [x for x in dict.fromkeys(enl) if x]
        print("\nenlaces en la portada:", len(enl))
        for x in enl[:40]:
            print("  ", x[:110])
        n1 = len(RESP)
        # 1) clic en un partido por el nombre de un equipo
        hecho = False
        for e in sorted(futbol, key=lambda e: -(e.get("totalMarketsAvailable") or 0))[:12]:
            nom = e["participants"][0]["name"]
            try:
                pg.get_by_text(nom, exact=True).first.click(timeout=3000)
                print("\nclic en el texto:", nom)
                hecho = True
                break
            except Exception:
                continue
        if not hecho:
            # 2) clic en el menu de futbol
            for txt in ("Fútbol", "Futbol", "Apuestas deportivas"):
                try:
                    pg.get_by_text(txt, exact=True).first.click(timeout=3000)
                    print("\nclic en menu:", txt)
                    hecho = True
                    break
                except Exception:
                    continue
        pg.wait_for_timeout(9000)
        print("url actual:", pg.url[:150], "| titulo:", pg.title()[:60])
        print("respuestas tras el clic:", len(RESP) - n1)
        for u, s_, n, t in RESP[n1:]:
            print("  %s %7d  %s" % (s_, n, u[:190]))
        # 3) si abrimos partido, intentar leer a mano las llamadas que haya hecho
        print("\ntexto visible:", pg.inner_text("body")[:500].replace("\n", " | "))
        b.close()
    print("\n=== mercados vistos en las respuestas del partido")
    for u, s_, n, t in RESP[n1:]:
        nm = nombres(t)
        if nm:
            print(u[:120], sorted(nm)[:60])
    print("\n=== muestra de las respuestas del partido (las 3 mas grandes)")
    for u, s_, n, t in sorted(RESP[n1:], key=lambda x: -x[2])[:3]:
        print("\n---", u[:200], n)
        print(t[:1500])
        m = re.search(r"(Remates a puerta|Remates m[aá]s de/menos de)", t)
        if m:
            print(">>> trozo alrededor de '%s':" % m.group(1))
            print(t[max(0, m.start() - 300):m.start() + 1200])


main()
