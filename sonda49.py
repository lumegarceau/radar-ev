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
        if "json" not in ct:
            return
        t = r.text()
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
                top = json.loads(t)
        evs = (((top or {}).get("data") or {}).get("topEventsV2") or {}).get("events") or {}
        futbol = [e for e in evs.values() if e.get("sportId") == "FOOT" and e.get("url")]
        print("eventos de futbol en portada:", len(futbol))
        for e in futbol[:8]:
            print("  ", e["id"], e["url"], e.get("totalMarketsAvailable"), time.strftime("%d/%m %H:%M", time.localtime(e["startTime"] / 1000)))
        if not futbol:
            return
        ev = sorted(futbol, key=lambda e: -(e.get("totalMarketsAvailable") or 0))[0]
        print("\nprobando partido:", ev["url"], ev.get("totalMarketsAvailable"), "mercados")
        n0 = len(RESP)
        # 1) navegacion como SPA: click en el enlace del partido
        try:
            pg.locator("a[href*='%s']" % ev["id"]).first.click(timeout=8000)
            print("click en enlace OK")
        except Exception as e:
            print("sin enlace clicable:", repr(e)[:100])
            try:
                r2 = pg.goto("https://www.betano.es" + ev["url"], wait_until="domcontentloaded", timeout=60000)
                print("goto directo ->", r2.status if r2 else None, pg.title()[:60])
            except Exception as e2:
                print("goto fallo", repr(e2)[:100])
        pg.wait_for_timeout(9000)
        print("respuestas nuevas:", len(RESP) - n0)
        for u, s_, n, t in RESP[n0:]:
            print("  %s %7d  %s" % (s_, n, u[:170]))
        # 2) por si hay que llamar a la API a mano: pruebas desde la propia pagina
        pruebas = ["/danae-webapi/api/event/%s" % ev["id"], "/api/event/%s" % ev["id"],
                   "/danae-webapi/api/events/%s" % ev["id"], "/api/events/%s" % ev["id"],
                   "/danae-webapi/api/prematch/event/%s" % ev["id"], "/api/prematch/events/%s" % ev["id"]]
        print("\nllamadas directas:")
        for u in pruebas:
            try:
                res = pg.evaluate("async u=>{const r=await fetch(u,{headers:{'accept':'application/json'}});const t=await r.text();return [r.status,t.length,t.slice(0,150)]}", u)
                print("  ", res[0], res[1], u, "|", res[2].replace("\n", " ")[:120])
            except Exception as e:
                print("  fallo", u, repr(e)[:80])
        b.close()
    print("\n=== mercados vistos en las respuestas del partido")
    for u, s_, n, t in RESP[n0:]:
        nm = nombres(t)
        if nm:
            print(u[:120], sorted(nm)[:60])
    print("\n=== muestra de las respuestas del partido (las 3 mas grandes)")
    for u, s_, n, t in sorted(RESP[n0:], key=lambda x: -x[2])[:3]:
        print("\n---", u[:200], n)
        print(t[:1500])
        m = re.search(r"(Remates a puerta|Remates m[aá]s de/menos de)", t)
        if m:
            print(">>> trozo alrededor de '%s':" % m.group(1))
            print(t[max(0, m.start() - 300):m.start() + 1200])


main()
