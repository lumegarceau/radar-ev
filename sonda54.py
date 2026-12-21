"""Sonda 54: Olybet con proxy. Abre un partido (Chelsea-Aston Villa), quita las cookies, pulsa las pestañas de mercados y
vuelca los nombres de mercados (fueras de juego, remates, tarjetas, faltas, corners) con sus cuotas. Solo Olybet."""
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
CLAVE = re.compile(r"fuera de juego|fueras de juego|offside|remate|tiros|tarjeta|falta|c[oó]rner", re.I)
PESADO = ("image", "media", "font")
bytes_ = [0]
datos = []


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

        def resp(r):
            try:
                ct = (r.headers.get("content-type") or "").lower()
                if ("json" in ct or "xml" in ct) and not re.search(r"cookie|zendesk|zdassets|google|sportcast", r.url, re.I):
                    datos.append((r.url, r.text()))
            except Exception:
                pass

        pg.on("requestfinished", fin)
        pg.on("response", resp)
        r = pg.goto(PARTIDO, timeout=60000, wait_until="domcontentloaded")
        print("estado:", r.status if r else None, "| final:", pg.url)
        pg.wait_for_timeout(8000)
        for t in ("Denegar", "Permitir todas"):
            try:
                l = pg.get_by_text(t, exact=True).first
                if l.count():
                    l.click(timeout=3000)
                    print("cookies:", t)
                    break
            except Exception:
                pass
        pg.wait_for_timeout(6000)
        print("MB hasta aqui: %.2f" % (bytes_[0] / 1048576.0))
        try:
            tx = pg.inner_text("body")
        except Exception:
            tx = ""
        tx = re.sub(r"[ \t]+", " ", tx)
        print("\n--- TEXTO DE LA PAGINA (despues de las cookies), primeras 120 lineas ---")
        lin = [l.strip() for l in tx.splitlines() if l.strip()]
        i0 = next((i for i, l in enumerate(lin) if "ACCESO RÁPIDO" in l.upper()), 0)
        for l in lin[i0:i0 + 120]:
            print("  |", l[:110])
        # pestañas / botones clicables
        try:
            clic = pg.eval_on_selector_all("a,button,[role=tab],[role=button],li", "els=>els.map(e=>(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,40)).filter(x=>x&&x.length<40)")
            vistos = []
            for c in clic:
                if c not in vistos:
                    vistos.append(c)
            print("\ntextos clicables (%d):" % len(vistos), vistos[:80])
        except Exception as e:
            print("sin clicables", repr(e)[:80])
        # pulsa pestañas probables
        for t in ("Todos", "Todas", "Estadísticas", "Jugadores", "Fuera de juego", "Fueras de juego", "Remates", "Tiros", "Tarjetas", "Faltas", "Córners", "Especiales", "Más mercados", "Estadísticas del partido"):
            try:
                l = pg.get_by_text(t, exact=True).first
                if l.count():
                    l.click(timeout=2500)
                    pg.wait_for_timeout(2500)
                    print("pulsado:", t)
            except Exception:
                pass
        print("MB total partido: %.2f" % (bytes_[0] / 1048576.0))
        tx = re.sub(r"[ \t]+", " ", pg.inner_text("body"))
        lin = [l.strip() for l in tx.splitlines() if l.strip()]
        print("\n--- LINEAS CON FUERA DE JUEGO / REMATES / TARJETAS / FALTAS / CORNERS (con 3 lineas de contexto) ---")
        n = 0
        for i, l in enumerate(lin):
            if CLAVE.search(l) and len(l) < 90 and n < 40:
                n += 1
                print("  >", l)
                for x in lin[i + 1:i + 6]:
                    print("      ", x[:80])
        print("\ncuantas lineas de texto en total:", len(lin))
        print("\nJSON/XML de datos (sin cookies):", len(datos))
        for u, c in sorted(datos, key=lambda x: -len(x[1]))[:10]:
            print("  ", len(c), u[:160])
            k = re.search(r"[Ff]uera de juego|[Oo]ffside", c)
            if k:
                print("     MUESTRA:", c[max(0, k.start() - 200):k.start() + 500].replace("\n", " "))
        br.close()
    print("\nGASTO TOTAL: %.2f MB" % (bytes_[0] / 1048576.0))


if not P.hostname:
    print("Falta PROXY_URL")
    raise SystemExit(1)
main()
