"""Sonda 55: Olybet con proxy. Abre Chelsea-Aston Villa, quita cookies y, tras pulsar cada pestaña, vuelca los mercados (texto) de esa pestaña."""
import os
import re
import urllib.parse
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
RAW = "".join(os.environ.get("PROXY_URL", "").split())
if RAW and "://" not in RAW:
    RAW = "http://" + RAW
P = urllib.parse.urlparse(RAW)
PROXY = {"server": "%s://%s:%s" % (P.scheme, P.hostname, P.port), "username": urllib.parse.unquote(P.username or ""),
         "password": urllib.parse.unquote(P.password or "")}
PARTIDO = "https://apuestas.olybet.es/es/evento/12540951-chelsea-aston-villa"
PESADO = ("image", "media", "font")
PESTANAS = ("Todo", "Jugadores", "Goles", "Tiros", "Tarjetas", "Córneres")
bytes_ = [0]
vistos_off = []


def mercados(pg):
    tx = re.sub(r"[ \t]+", " ", pg.inner_text("body"))
    lin = [l.strip() for l in tx.splitlines() if l.strip()]
    # zona de mercados: despues de la barra de pestañas (ultima 'Faltas' de la barra) hasta MI SELECCION
    ini = 0
    for i, l in enumerate(lin):
        if l == "Faltas":
            ini = i + 1
            break
    fin = next((i for i, l in enumerate(lin) if l.upper().startswith("MI SELECCI")), len(lin))
    return lin[ini:fin]


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(proxy=PROXY)
        ctx = br.new_context(user_agent=UA, locale="es-ES", timezone_id="Europe/Madrid", viewport={"width": 1366, "height": 3000})
        pg = ctx.new_page()
        pg.route("**/*", lambda r: r.abort() if r.request.resource_type in PESADO else r.continue_())

        def fin(rq):
            try:
                sz = rq.sizes()
                bytes_[0] += (sz.get("responseBodySize") or 0) + (sz.get("responseHeadersSize") or 0)
            except Exception:
                pass

        pg.on("requestfinished", fin)
        r = pg.goto(PARTIDO, timeout=60000, wait_until="domcontentloaded")
        print("estado:", r.status if r else None)
        pg.wait_for_timeout(8000)
        for t in ("Denegar", "Permitir todas"):
            try:
                l = pg.get_by_text(t, exact=True).first
                if l.count():
                    l.click(timeout=3000)
                    break
            except Exception:
                pass
        pg.wait_for_timeout(5000)
        for t in PESTANAS:
            try:
                l = pg.get_by_text(t, exact=True).first
                if not l.count():
                    print("\n=== %s: no existe" % t)
                    continue
                l.click(timeout=3000)
                pg.wait_for_timeout(3000)
                m = mercados(pg)
                print("\n=== PESTANA %s (%d lineas) | MB %.2f ===" % (t, len(m), bytes_[0] / 1048576.0))
                for x in m[:170]:
                    print("  |", x[:70])
                if len(m) > 170:
                    print("  ... (%d lineas mas)" % (len(m) - 170))
                if any(re.search(r"fuera de juego|offside", x, re.I) for x in m):
                    vistos_off.append(t)
            except Exception as e:
                print("\n=== %s: error %r" % (t, e))
        print("\nPESTANAS CON FUERA DE JUEGO:", vistos_off or "ninguna")
        br.close()
    print("GASTO TOTAL: %.2f MB" % (bytes_[0] / 1048576.0))


if not P.hostname:
    print("Falta PROXY_URL")
    raise SystemExit(1)
main()
