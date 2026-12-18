"""'Mas que el rival': logica comun (corners/faltas/tarjetas/fueras de juego)."""
MAS_BASE = 0.45     # proporcion tipica de partidos con MAS que el rival (sin contar empates)
MAS_MIN_COND, MAS_MIN_TOT, MAS_UMBRAL = 8, 12, 0.75


def racha_mas(hs, st, es_local):
    """(h, pro, contra, cond_txt, p) o None. h: lista 0/1 (1 = el equipo tuvo MAS que su rival).
    Vale si como local/visitante (ultimos 12) o en total (ultimos 20) llega al umbral."""
    rows = [x for x in hs if st in x["pro"] and st in x["contra"]]

    def pack(r):
        return ([1 if x["pro"][st] > x["contra"][st] else 0 for x in r],
                [x["pro"][st] for x in r], [x["contra"][st] for x in r])
    hc, pc_, cc = pack([x for x in rows if x["local"] == es_local][-12:])
    ht, pt, ct = pack(rows[-20:])

    def bayes(h):
        return (sum(h) + MAS_BASE * 6) / (len(h) + 6)
    ok_c = len(hc) >= MAS_MIN_COND and sum(hc) / len(hc) >= MAS_UMBRAL
    ok_t = len(ht) >= MAS_MIN_TOT and sum(ht) / len(ht) >= MAS_UMBRAL
    if ok_c:
        h, pv, cv, txt = hc, pc_, cc, ("local" if es_local else "visitante")
    elif ok_t:
        h, pv, cv, txt = ht, pt, ct, None
    else:
        return None
    return h, pv, cv, txt, (bayes(hc) + bayes(ht)) / 2


def corners_1x2_lado(api, fid, lado, memo={}):
    """Cuotas de 'Corners 1x2' (gana local 'home' / visitante 'away' en corners): {casa: cuota}."""
    import rvalue as rv
    if fid not in memo:
        try:
            memo[fid] = api("/odds", fixture=fid) or []
        except Exception:
            memo[fid] = []
    out = {}
    for o in memo[fid]:
        for bk in o.get("bookmakers", []):
            casa = rv.canon(bk.get("name", ""))
            if not casa:      # solo casas que operan en Espana (Marathonbet, Pinnacle... fuera)
                continue
            for b in bk.get("bets", []):
                if b.get("name") != "Corners 1x2":
                    continue
                for v in b.get("values", []):
                    if str(v.get("value", "")).lower() != lado:
                        continue
                    try:
                        c = float(v["odd"])
                    except Exception:
                        continue
                    if c > out.get(casa, 0):
                        out[casa] = c
    return out
