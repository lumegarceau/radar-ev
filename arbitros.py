import json
import os
import unicodedata
from datetime import datetime
from rcommon import api, gasto
import rmodelo
import math
from rcommon import _logit

TEMPS = (2026, 2025, 2024, 2023)
RECIENTES = 20
NUEVAS_MAX = 300
MIN_ARB = 5          # minimo de partidos del arbitro para ajustar la probabilidad
MEDIA_LIGA_N = 40    # partidos recientes de la liga para la media de referencia
BETA = 3.0           # sensibilidad de la probabilidad a la media esperada
F_MIN, F_MAX = 0.85, 1.15
UNID = {"fouls": "faltas", "cards": "tarjetas", "drawn": "faltas"}
OK = ("FT", "AET", "PEN")


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = "".join(c for c in s if c.isalnum() or c == " ")
    return " ".join(s.split())


def nombre(ref):
    return str(ref or "").split(",")[0].strip()


def num(v):
    return str(round(v, 1)).replace(".", ",")


def lin(v):
    return str(v).replace(".", ",")


def fnum(v):
    return float(v) if v is not None else None


def valores(fid, fecha, nuevas):
    f = "cache/s" + str(fid) + ".json"
    if not os.path.exists(f):
        if nuevas[0] >= NUEVAS_MAX:
            return None
        nuevas[0] += 1
    return rmodelo.stats(fid, fecha[:10] < rmodelo.CORTE)


def corto(ref):
    t = norm(nombre(ref)).split()
    if not t:
        return ""
    return t[0][:1] + " " + t[-1]


def partidos_arbitro(lista, ref, antes_de, nuevas, info=None):
    clave = norm(nombre(ref))
    ck = corto(ref)
    jugados = [x for x in lista if x["fixture"]["status"]["short"] in OK
               and x["fixture"].get("referee")]
    mios = []
    for x in jugados:
        r2 = x["fixture"].get("referee")
        if norm(nombre(r2)) == clave or (ck and corto(r2) == ck):
            mios.append(x)
    if info is not None:
        info["jugados_con_arbitro"] = len(jugados)
        info["suyos"] = len(mios)
    mios.sort(key=lambda x: x["fixture"]["date"], reverse=True)
    out = []
    for x in mios:
        if len(out) >= RECIENTES:
            break
        d = valores(x["fixture"]["id"], x["fixture"]["date"], nuevas)
        if not d:
            continue
        h = d.get(str(x["teams"]["home"]["id"]))
        a = d.get(str(x["teams"]["away"]["id"]))
        if not h or not a:
            continue
        out.append({"h": h, "a": a})
    return out


def cuenta(vals, linea, sentido):
    if sentido == "under":
        return sum(1 for v in vals if v < linea)
    return sum(1 for v in vals if v > linea)


def lineas_de(c, ps, nom, liga):
    st = c["mercado"]
    k = "cards" if st == "cards" else "fouls"
    u = UNID[st]
    sent = c.get("sentido") or "over"
    tot = [p["h"][k] + p["a"][k] for p in ps if k in p["h"] and k in p["a"]]
    if not tot:
        return None
    n = len(tot)
    pre = nom + " en " + liga + " (" + str(n) + " partidos)"
    out = []
    if c["tipo"] == "total":
        out.append("Media del partido con " + pre + ": " + num(sum(tot) / n)
                   + " " + u + ".")
        h = cuenta(tot, c["linea"], sent)
        out.append(str(h) + "/" + str(n) + " con "
                   + ("menos" if sent == "under" else "más") + " de "
                   + lin(c["linea"]) + " " + u + ".")
    elif c["tipo"] == "equipo":
        lado = "h" if c.get("condTxt") == "local" else "a"
        v = [p[lado][k] for p in ps if k in p[lado]]
        if not v:
            return None
        n2 = len(v)
        quien = "locales" if lado == "h" else "visitantes"
        uno = "local" if lado == "h" else "visitante"
        out.append("Con " + pre + ", los " + quien + " promedian "
                   + num(sum(v) / n2) + " " + u + " y el partido "
                   + num(sum(tot) / n) + " en total.")
        h = cuenta(v, c["linea"], sent)
        out.append(str(h) + "/" + str(n2) + " con "
                   + ("menos" if sent == "under" else "más") + " de "
                   + lin(c["linea"]) + " para el equipo " + uno + ".")
    else:
        out.append("Media del partido con " + pre + ": " + num(sum(tot) / n)
                   + " faltas.")
        kc = [p["h"]["cards"] + p["a"]["cards"] for p in ps
              if "cards" in p["h"] and "cards" in p["a"]]
        if kc:
            out.append("Tarjetas: " + num(sum(kc) / len(kc)) + " por partido.")
    if n < 5:
        out.append("Muestra pequeña: toma el dato solo como referencia.")
    return out



def media_liga(lst, nuevas):
    """Media por partido (suma de ambos equipos) de faltas y tarjetas en la liga."""
    fin = [x for x in lst if x["fixture"]["status"]["short"] in OK]
    fin.sort(key=lambda x: x["fixture"]["date"], reverse=True)
    acc = {"fouls": [], "cards": []}
    n = 0
    for x in fin:
        if n >= MEDIA_LIGA_N:
            break
        d = valores(x["fixture"]["id"], x["fixture"]["date"], nuevas)
        if not d:
            continue
        h = d.get(str(x["teams"]["home"]["id"]))
        a = d.get(str(x["teams"]["away"]["id"]))
        if not h or not a:
            continue
        n += 1
        for k in acc:
            if k in h and k in a:
                acc[k].append(h[k] + a[k])
    return {k: (sum(v) / len(v) if len(v) >= 15 else None) for k, v in acc.items()}


def ajustar_prob(c, ps, lm):
    """Devuelve (factor, prob_nueva) o None. Ajusta en logit segun lo que pita el arbitro."""
    k = "cards" if c["mercado"] == "cards" else "fouls"
    tot = [p["h"][k] + p["a"][k] for p in ps if k in p["h"] and k in p["a"]]
    if len(tot) < MIN_ARB or not lm.get(k):
        return None
    n = len(tot)
    f = 1 + (sum(tot) / n / lm[k] - 1) * (n / (n + 10.0))
    f = min(max(f, F_MIN), F_MAX)
    sg = -1 if (c.get("sentido") or "over") == "under" else 1
    z = _logit(c["prob"]) + sg * BETA * math.log(f)
    return round(f, 3), round(1 / (1 + math.exp(-z)), 4)


def main():
    fn = "radar-data.json"
    data = json.load(open(fn))
    cs = data["days"][-1]["candidatos"]
    for c in cs:
        c.pop("arb", None)
        if "prob_sin_arb" in c:
            c["prob"] = c.pop("prob_sin_arb")
        c.pop("arb_pend", None)
    obj = [c for c in cs if c.get("mercado") in UNID]
    ligas = sorted(set(c["lid"] for c in obj if c.get("lid") is not None))
    listas = {}
    for lid in ligas:
        todos = []
        vistos = set()
        for t in TEMPS:
            for x in api("/fixtures", league=lid, season=t) or []:
                if x["fixture"]["id"] not in vistos:
                    vistos.add(x["fixture"]["id"])
                    todos.append(x)
        listas[lid] = todos
        print("arbitros: liga", lid, "->", len(todos),
              "partidos en", len(TEMPS), "temporadas")
    nuevas = [0]
    ref_de = {}
    for lid, lst in listas.items():
        for x in lst:
            ref_de[x["fixture"]["id"]] = x["fixture"].get("referee")
    cache = {}
    lmedias = {}
    ajust = 0
    sin_datos = []
    con = 0
    sin_ref = 0
    for c in obj:
        ref = ref_de.get(c["fixture"])
        if not ref:
            sin_ref += 1
            c["arb_pend"] = True   # la probabilidad puede cambiar cuando se designe arbitro
            continue
        key = (c["lid"], norm(nombre(ref)))
        if key not in cache:
            inf = {}
            cache[key] = partidos_arbitro(listas[c["lid"]], ref, None,
                                          nuevas, inf)
            if not cache[key]:
                sin_datos.append((c.get("liga"), nombre(ref),
                                  inf.get("jugados_con_arbitro"),
                                  inf.get("suyos")))
        ps = cache[key]
        if not ps:
            continue
        ln = lineas_de(c, ps, nombre(ref), c.get("liga") or "la competición")
        if ln:
            c["arb"] = {"nom": nombre(ref), "n": len(ps), "l": ln}
            con += 1
            if c["lid"] not in lmedias:
                lmedias[c["lid"]] = media_liga(listas[c["lid"]], nuevas)
            r_aj = ajustar_prob(c, ps, lmedias[c["lid"]])
            if r_aj:
                c["prob_sin_arb"] = c["prob"]
                c["prob"] = r_aj[1]
                c["arb"]["f"] = r_aj[0]
                ajust += 1
    json.dump(data, open(fn, "w"), ensure_ascii=False)
    print("arbitros: candidatos de faltas/tarjetas:", len(obj),
          "| con datos de arbitro:", con, "| sin arbitro asignado:", sin_ref, "| prob ajustada:", ajust)
    por = {}
    for c in obj:
        k = c.get("liga")
        v = por.setdefault(k, [0, 0])
        v[0] += 1
        if c.get("arb"):
            v[1] += 1
    print("arbitros: por liga (candidatos, con datos):", por)
    print("arbitros: arbitros sin datos (liga, nombre, partidos jugados "
          "con arbitro en la liga, partidos suyos):", sin_datos[:15])
    print("arbitros: arbitros distintos:", len(cache),
          "| estadisticas nuevas pedidas:", nuevas[0],
          "| peticiones API:", gasto[0])


MAS_ST = {"mas_fouls": ("fouls", "faltas"), "mas_cards": ("cards", "tarjetas")}


def anotar_mas():
    """Informativo: para 'mas faltas/tarjetas que el rival' (Rachas y H2H) anade lo que hace el arbitro
    designado: en cuantos de sus partidos el local superó al visitante y al reves, y su media."""
    nuevas = [0]
    listas = {}
    cache = {}
    for fn in ("rachas.json", "h2h.json"):
        try:
            data = json.load(open(fn))
        except Exception:
            continue
        its = [x for x in data.get("items", []) if x.get("mercado") in MAS_ST]
        for x in its:
            x.pop("arb", None)
        con = 0
        for x in its:
            lid = x.get("lid")
            if lid is None:
                continue
            if lid not in listas:
                todos, vistos = [], set()
                for t in TEMPS:
                    for y in api("/fixtures", league=lid, season=t) or []:
                        if y["fixture"]["id"] not in vistos:
                            vistos.add(y["fixture"]["id"])
                            todos.append(y)
                listas[lid] = todos
            ref = None
            for y in listas[lid]:
                if y["fixture"]["id"] == x["fixture"]:
                    ref = y["fixture"].get("referee")
                    break
            if not ref:
                continue
            key = (lid, norm(nombre(ref)))
            if key not in cache:
                cache[key] = partidos_arbitro(listas[lid], ref, None, nuevas)
            ps = cache[key]
            k, u = MAS_ST[x["mercado"]]
            v = [(p["h"][k], p["a"][k]) for p in ps if k in p["h"] and k in p["a"]]
            if len(v) < MIN_ARB:
                continue
            n = len(v)
            hh = sum(1 for a, b in v if a > b)
            aa = sum(1 for a, b in v if b > a)
            med = sum(a + b for a, b in v) / n
            x["arb"] = {"nom": nombre(ref), "n": n, "l": [
                "En " + str(n) + " partidos suyos en " + (x.get("liga") or "la liga") + ": el local tuvo más "
                + u + " en " + str(hh) + ", el visitante en " + str(aa) + " y empataron " + str(n - hh - aa) + ".",
                "Media del partido: " + num(med) + " " + u + "."]}
            con += 1
        json.dump(data, open(fn, "w"), ensure_ascii=False)
        print("arbitros (mas):", fn, "items", len(its), "con arbitro", con)


try:
    main()
except Exception as e:
    print("arbitros: fallo", repr(e)[:200])
try:
    anotar_mas()
except Exception as e:
    print("arbitros (mas): fallo", repr(e)[:200])
# fin
