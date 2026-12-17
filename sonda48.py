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
        for url in ("https://www.betano.es/", "https://www.betano.es/sport/futbol/"):
            try:
                r = pg.goto(url, wait_until="domcontentloaded", timeout=60000)
                print("GET", url, "->", r.status if r else None, "| titulo:", pg.title()[:80])
            except Exception as e:
                print("fallo", url, repr(e)[:150])
                continue
            pg.wait_for_timeout(6000)
            for txt in ("Aceptar", "Aceptar todo", "Aceptar todas", "ACEPTAR"):
                try:
                    pg.get_by_text(txt, exact=False).first.click(timeout=1500)
                    break
                except Exception:
                    pass
            pg.wait_for_timeout(4000)
            informe("tras " + url)
        cuerpo = pg.inner_text("body")[:600].replace("\n", " | ")
        print("\ntexto visible:", cuerpo)
        # enlaces a partidos
        enl = pg.eval_on_selector_all("a[href*='/cuotas/'], a[href*='/partido/'], a[href*='/evento/']",
                                      "els=>els.map(e=>e.href)")
        enl = list(dict.fromkeys(enl))
        print("\nenlaces a partido:", len(enl))
        for e in enl[:5]:
            print("  ", e[:140])
        if enl:
            try:
                pg.goto(enl[0], wait_until="domcontentloaded", timeout=60000)
                pg.wait_for_timeout(8000)
                informe("pagina de partido " + enl[0][-60:])
            except Exception as e:
                print("fallo partido", repr(e)[:150])
        b.close()
    print("\n=== mercados de interes vistos")
    vistos = {}
    for u, s, n, t in RESP:
        for nm in nombres(t):
            vistos.setdefault(nm, u[:100])
    for nm, u in sorted(vistos.items())[:80]:
        print("  %-50s %s" % (nm, u))
    print("\n=== muestra de las 3 respuestas mas grandes")
    for u, s, n, t in sorted(RESP, key=lambda x: -x[2])[:3]:
        print("\n---", u[:200], n)
        print(t[:1200])


main()
