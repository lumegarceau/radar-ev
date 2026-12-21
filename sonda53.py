"""Sonda 53 (con las URL reales): ¿se leen Luckia y Olybet? Primero SIN proxy (desde GitHub); solo si no carga, con proxy español.
Para cada casa: abre el listado de futbol, busca un partido de LaLiga/Premier, lo abre y lista los mercados
(fueras de juego, remates, tarjetas, faltas, corners). Muestra los MB gastados."""
import os
import re
import json
import urllib.parse
from playwright.sync_api import sync_playwright

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
RAW = "".join(os.environ.get("PROXY_URL", "").split())
if RAW and "://" not in RAW:
    RAW = "http://" + RAW
P = urllib.parse.urlparse(RAW) if RAW else None
PROXY = {"server": "%s://%s:%s" % (P.scheme, P.hostname, P.port), "username": urllib.parse.unquote(P.username or ""),
         "password": urllib.parse.unquote(P.password or "")} if P and P.hostname else None
PESADO = ("image", "media", "font")
TOTAL = {"directo": 0.0, "proxy": 0.0}
RX_MK = re.compile(r'"(?:label|name|marketName|title|groupLabel|marketTemplateName|description)"\s*:\s*"([^"]*(?:[Ff]uera|[Oo]ffside|[Rr]emate|[Tt]iro|[Tt]arjeta|[Ff]alta|[Cc][oó]rner|[Cc]orner)[^"]*)"')
RX_PARTIDO = re.compile(r'"([A-ZÁÉÍÓÚa-záéíóúñ][^"]{2,34}\s(?:-|vs\.?|v)\s[A-ZÁÉÍÓÚa-záéíóúñ][^"]{2,34})"')
SITIOS = [
    ("Olybet", ["https://apuestas.olybet.es/es/deporte/13-futbol"]),
    ("Luckia", ["https://www.luckia.es/apuestas/"]),
]
DIRECTO_SOLO_SI = {"Olybet"}   # Luckia ya sabemos que bloquea sin proxy: va directa al proxy
RUIDO = re.compile(r"cookie|zendesk|zdassets|google|doubleclick|facebook|cloudflare|visualwebsiteoptimizer|fonts\.|hotjar|onetrust|cookiebot|ipinfo|clarity|sentry", re.I)
LIGAS = re.compile(r"premier|laliga|la liga|primera divisi|ligue 1|serie a|bundesliga|champions", re.I)


def nueva(br):
    ctx = br.new_context(user_agent=UA, locale="es-ES", timezone_id="Europe/Madrid", viewport={"width": 1366, "height": 2200})
    pg = ctx.new_page()
    pg.route("**/*", lambda r: r.abort() if r.request.resource_type in PESADO else r.continue_())
    pg._json = []
    pg._bytes = [0]
    pg._urls = []

    def fin(rq):
        try:
            sz = rq.sizes()
            pg._bytes[0] += (sz.get("responseBodySize") or 0) + (sz.get("responseHeadersSize") or 0)
        except Exception:
            pass

    def resp(r):
        try:
            pg._urls.append((r.status, r.url[:140]))
            if "json" in (r.headers.get("content-type") or "").lower():
                pg._json.append((r.url, r.text()))
        except Exception:
            pass

    pg._ws = []
    pg.on("requestfinished", fin)
    pg.on("response", resp)
    pg.on("websocket", lambda w: pg._ws.append(w.url[:150]))
    return ctx, pg


def ir(pg, url, espera=12000):
    try:
        r = pg.goto(url, timeout=60000, wait_until="domcontentloaded")
        print("  GET", url, "-> estado", r.status if r else None, "| final:", pg.url[:120])
    except Exception as e:
        print("  no carga:", url, repr(e)[:110])
        return None
    pg.wait_for_timeout(espera)
    return r.status if r else None


def cookies(pg):
    for t in ("Aceptar todas las cookies", "Aceptar todas", "Aceptar todo", "Aceptar", "Entendido", "ACEPTAR"):
        try:
            l = pg.get_by_text(t, exact=False).first
            if l.count():
                l.click(timeout=3000)
                pg.wait_for_timeout(2500)
                print("  cookies:", t)
                return
        except Exception:
            pass


def texto(pg, n=500):
    try:
        return " ".join(pg.inner_text("body").split())[:n]
    except Exception:
        return "?"


def sonda_sitio(br, nombre, urls, modo):
    print("\n===== %s (%s)" % (nombre, modo), flush=True)
    ctx, pg = nueva(br)
    ok = False
    for u in urls:
        st = ir(pg, u)
        if st and st < 400:
            ok = True
            break
    mb = lambda: pg._bytes[0] / 1048576.0
    if not ok:
        print("  NO CARGA. peticiones:", pg._urls[:6])
        TOTAL[modo] += mb()
        ctx.close()
        return False
    cookies(pg)
    pg.wait_for_timeout(6000)
    print("  titulo:", pg.title()[:100])
    print("  texto:", texto(pg))
    print("  [listado] %.2f MB | JSON: %d" % (mb(), len(pg._json)))
    dom = {}
    for st, u in pg._urls:
        h = urllib.parse.urlparse(u).netloc
        dom[h] = dom.get(h, 0) + 1
    print("  dominios (proveedor del sportsbook?):", sorted(dom.items(), key=lambda kv: -kv[1])[:8])
    for u, c in sorted(pg._json, key=lambda x: -len(x[1]))[:5]:
        print("  JSON grande:", u[:150], "| tam:", len(c))
    # enlaces a partidos (en la pagina y en sus marcos)
    enl = []
    print("  marcos:", [f.url[:100] for f in pg.frames][:6])
    for fr in pg.frames:
        try:
            for a in fr.eval_on_selector_all("a[href]", "els=>els.map(e=>[e.href,(e.innerText||'').trim().slice(0,80)])"):
                h, t = a
                if re.search(r"/(evento|event|partido|match|e-)|[-_]vs[-_]|/\d{5,}|\d{6,}", h, re.I) and h not in [x[0] for x in enl]:
                    enl.append((h, t))
        except Exception:
            pass
    print("  enlaces que parecen partidos:", len(enl))
    for h, t in enl[:10]:
        print("    ", h[:130], "|", t.replace("\n", " ")[:60])
    print("  websockets:", pg._ws[:5])
    dat = [(st, u) for st, u in pg._urls if not RUIDO.search(u) and not re.search(r"\.(js|css|svg|png|woff2?)(\?|$)", u)]
    print("  peticiones de datos (sin ruido):", len(dat))
    for st, u in dat[:25]:
        print("     ", st, u)
    if not enl:
        try:
            tx = pg.eval_on_selector_all("a,button,[role=button]", "els=>els.map(e=>(e.innerText||'').trim().replace(/\\s+/g,' ').slice(0,50)).filter(x=>x)")
            print("  textos clicables (primeros 40):", tx[:40])
        except Exception:
            pass
    nom = []
    for u, c in pg._json:
        for x in RX_PARTIDO.findall(c):
            if x not in nom:
                nom.append(x)
    print("  nombres de partido en los JSON:", len(nom), nom[:10])
    if not enl:
        TOTAL[modo] += mb()
        ctx.close()
        return True
    pref = [x for x in enl if re.search(r"premier|laliga|la-liga|primera|ligue|serie-a|chelsea|madrid|barcelona|atletico|liverpool", x[0] + x[1], re.I)]
    h = (pref or enl)[0][0]
    pg._json.clear()
    pg._urls.clear()
    b0 = pg._bytes[0]
    print("\n PARTIDO:", h)
    if ir(pg, h, 15000):
        for t in ("Estadísticas", "Jugadores", "Remates", "Tarjetas", "Fueras de juego", "Especiales", "Más mercados", "Todos"):
            try:
                l = pg.get_by_text(t, exact=True).first
                if l.count():
                    l.click(timeout=2500)
                    pg.wait_for_timeout(3500)
                    print("  pulsado:", t)
            except Exception:
                pass
        print("  [partido] %.2f MB | JSON: %d" % ((pg._bytes[0] - b0) / 1048576.0, len(pg._json)))
        cnt = {}
        for u, c in pg._json:
            for x in RX_MK.findall(c):
                cnt[x] = cnt.get(x, 0) + 1
        print("  mercados con fuera de juego/remates/tarjetas/faltas/corners (%d distintos):" % len(cnt))
        for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:40]:
            print("     -", k[:100], "x", v)
        for u, c in pg._json:
            k = re.search(r"[Ff]uera de juego|[Oo]ffside", c)
            if k:
                print("  MUESTRA fuera de juego en", u[:100], ":", c[max(0, k.start() - 300):k.start() + 700].replace("\n", " "))
                break
        print("  texto del partido:", texto(pg, 700))
    TOTAL[modo] += mb()
    ctx.close()
    return True


with sync_playwright() as pw:
    pendientes = []
    br = pw.chromium.launch()
    for nombre, urls in SITIOS:
        if nombre not in DIRECTO_SOLO_SI:
            pendientes.append((nombre, urls))
            continue
        try:
            if not sonda_sitio(br, nombre, urls, "directo"):
                pendientes.append((nombre, urls))
        except Exception as e:
            print("falla", nombre, repr(e)[:200])
            pendientes.append((nombre, urls))
    br.close()
    if pendientes and PROXY:
        print("\n>>> Sin acceso directo a:", [p[0] for p in pendientes], "-> pruebo con proxy español")
        br = pw.chromium.launch(proxy=PROXY)
        for nombre, urls in pendientes:
            try:
                sonda_sitio(br, nombre, urls, "proxy")
            except Exception as e:
                print("falla (proxy)", nombre, repr(e)[:200])
        br.close()
    elif pendientes:
        print("\n>>> Hay casas sin acceso directo pero no hay PROXY_URL")
print("\nGASTO: directo %.2f MB | proxy %.2f MB" % (TOTAL["directo"], TOTAL["proxy"]))
