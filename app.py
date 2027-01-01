import json, urllib.request, streamlit as st
st.set_page_config(page_title="Mi Analizador", layout="centered")
st.title("Mi Analizador de Partidos")
LIGAS = {"Premier League": "PL", "Championship": "ELC", "La Liga": "PD", "Serie A": "SA", "Bundesliga": "BL1", "Ligue 1": "FL1", "Champions League": "CL"}
def api(ruta, tok):
    req = urllib.request.Request("https://api." + "football-data.org/v4/" + ruta, headers={"X-Auth-Token": tok})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))
@st.cache_data(ttl=1800)
def cargar_liga(cod, tok):
    tb = api(f"competitions/{cod}/standings", tok)
    ps = api(f"competitions/{cod}/matches?status=FINISHED", tok).get("matches", [])
    eq = {}
    for g in tb.get("standings", []):
        if g.get("type") == "TOTAL":
            for f in g.get("table", []):
                pj = max(f.get("playedGames", 1), 1)
                eq[f["team"]["name"]] = {"id": f["team"]["id"], "pts_p": round(f.get("points", 0) / pj, 2)}
    return eq, ps
def racha_derrota(tid, ps):
    jug = []
    for m in ps:
        h, a = m["homeTeam"]["id"], m["awayTeam"]["id"]
        if tid not in (h, a):
            continue
        ft = m.get("score", {}).get("fullTime", {})
        gh, ga = ft.get("home"), ft.get("away")
        if gh is None or ga is None:
            continue
        gf, gc = (gh, ga) if tid == h else (ga, gh)
        jug.append((m.get("utcDate", ""), 3 if gf > gc else (1 if gf == gc else 0), max(gc - gf, 0)))
    jug.sort(key=lambda x: x[0])
    u6 = jug[-6:]
    return round(sum(x[1] for x in u6) / max(len(u6), 1), 2), max((x[2] for x in jug), default=0)
def nums(txt, dec=False):
    res = []
    for x in txt.split(","):
        s = x.strip()
        if s:
            try:
                res.append(float(s) if dec else int(s))
            except ValueError:
                pass
    return res
def p80(u6, t):
    return round(0.8 * u6 + 0.2 * t, 2)
def eval_tiros(etiq, te, u6e, tr, u6r, h2h, cu, co, cs, ls, lu):
    if (te + u6e) <= 0 or (tr + u6r) <= 0:
        st.info(f"SIN DATOS - {etiq} (ingresa promedios de temporada y ultimos 6 de ambos equipos)")
        return
    base = round(p80(u6e, te) + p80(u6r, tr), 2)
    hs = nums(h2h, True)
    proy = round(0.75 * base + 0.25 * (sum(hs) / len(hs)), 2) if hs else base
    if proy <= cu:
        st.success(f"PASA - {etiq} UNDER (proyeccion 80/20: {proy}, apto para Menos de {lu})")
    elif proy >= co:
        st.success(f"PASA - {etiq} OVER (proyeccion 80/20: {proy}, tendencia alta)")
    else:
        st.warning(f"NEUTRO - {etiq} en zona media (proyeccion 80/20: {proy})")
    if proy <= cs and (not hs or all(x < ls for x in hs)):
        st.success(f"PASA - {etiq} Menos de {ls} (opcion segura combinable, proyeccion {proy})")
    else:
        st.error(f"DESCARTADO - {etiq} Menos de {ls} (proyeccion {proy} o H2H igual o mayor a {ls})")
for k, v in [("nivel_eq", 0.0), ("nivel_ri", 0.0), ("forma_eq", 0.0), ("forma_ri", 0.0), ("max_derrota", 0), ("nombre", "")]:
    st.session_state.setdefault(k, v)
tok = st.secrets.get("FOOTBALL_DATA_TOKEN", "").strip()
st.subheader("Carga automatica (API gratuita)")
if not tok:
    st.warning("Agrega FOOTBALL_DATA_TOKEN en Configuracion - Secrets de Streamlit.")
else:
    lg = st.selectbox("Liga", list(LIGAS.keys()))
    try:
        eqs, fin = cargar_liga(LIGAS[lg], tok)
        ns = sorted(eqs.keys())
        c1, c2 = st.columns(2)
        se = c1.selectbox("Tu equipo", ns, index=0)
        sr = c2.selectbox("Rival", ns, index=min(1, len(ns) - 1))
        if st.button("Cargar estadisticas del partido", use_container_width=True):
            re, md = racha_derrota(eqs[se]["id"], fin)
            rr, _ = racha_derrota(eqs[sr]["id"], fin)
            st.session_state["eq_a_nom"] = se
            st.session_state["eq_b_nom"] = sr
            st.session_state["max_derrota_a"] = re
            st.session_state["max_derrota_b"] = rr
            st.session_state.update(nombre=f"{se} vs {sr}", nivel_eq=eqs[se]["pts_p"], nivel_ri=eqs[sr]["pts_p"], forma_eq=re, forma_ri=rr, max_derrota=md)
            st.success(f"Datos cargados para {se} vs {sr}")
    except Exception as e:
        st.error(f"No se pudo consultar la API: {e}")
nombre = st.text_input("Partido", key="nombre", placeholder="Ej: Leeds United vs Everton")
st.subheader("1. Bajas (filtro principal)")
b1, b2 = st.columns(2)
bt = b1.number_input("Bajas totales", 0, value=0, step=1)
bc = b2.number_input("Bajas clave", 0, value=0, step=1)
st.subheader("2. Nivel temporada y racha ult. 6 (80% ult. 6 / 20% temp.)")
n1, n2 = st.columns(2)
ne = n1.number_input("Pts/p temporada equipo", 0.0, 3.0, step=0.05, key="nivel_eq")
nr = n2.number_input("Pts/p temporada rival", 0.0, 3.0, step=0.05, key="nivel_ri")
f1, f2 = st.columns(2)
fe = f1.number_input("Pts/p ultimos 6 equipo", 0.0, 3.0, step=0.05, key="forma_eq")
fr = f2.number_input("Pts/p ultimos 6 rival", 0.0, 3.0, step=0.05, key="forma_ri")
st.subheader("3. Goles y Handicap")
g1, g2 = st.columns(2)
co25 = g1.number_input("Cuota Over 2.5", 1.01, value=1.80, step=0.01)
cx35 = g2.number_input("Cuota Empate o Menos de 3.5", 1.01, value=1.35, step=0.01)

pe_prev = p80(fe, ne)
pr_prev = p80(fr, nr)
eq_a = st.session_state.get("eq_a_nom", "Tu equipo")
eq_b = st.session_state.get("eq_b_nom", "Rival")
der_a = int(st.session_state.get("max_derrota_a", st.session_state.get("max_derrota", 0)))
der_b = int(st.session_state.get("max_derrota_b", 0))

h_dest = st.radio(
    "Equipo del Handicap 1x2",
    [eq_a, eq_b],
    horizontal=True,
    key=f"h_dest_{eq_a}_{eq_b}",
)
dif_h = round((pe_prev - pr_prev) if h_dest == eq_a else (pr_prev - pe_prev), 2)
der_auto = der_a if h_dest == eq_a else der_b

if dif_h >= 0.70:
    lin_auto = -2
elif dif_h >= 0.25:
    lin_auto = -1
elif dif_h >= -0.35:
    lin_auto = 1
elif dif_h >= -0.85:
    lin_auto = 2
else:
    lin_auto = 3

if lin_auto > 0 and der_auto >= lin_auto:
    lin_auto = min(3, der_auto + 1)

opciones_h = [-3, -2, -1, 1, 2, 3]
idx_h = opciones_h.index(lin_auto)
st.caption(
    f"Sugerencia 1x2 automatica: {h_dest} {lin_auto:+d} "
    f"(indice 80/20 dif: {dif_h:+.2f} | peor derrota: {der_auto})"
)
h1, h2 = st.columns(2)
lhc = h1.selectbox(
    f"Handicap 1x2 ({h_dest})",
    opciones_h,
    index=idx_h,
    format_func=lambda v: f"{v:+d}",
    key=f"lhc_{eq_a}_{eq_b}_{h_dest}",
)
chc = h2.number_input(
    f"Cuota {h_dest} {lhc:+d}",
    min_value=0.0,
    value=0.0,
    step=0.01,
    key=f"chc_{eq_a}_{eq_b}_{h_dest}_{lhc}",
)

md = st.number_input(
    f"Maxima derrota en temporada de {h_dest} (goles)",
    0,
    value=der_auto,
    step=1,
    key=f"md_{eq_a}_{eq_b}_{h_dest}",
)
rg = st.checkbox("El rival suele ganar por goleada", False)

st.subheader("4. Tarjetas")
ht_s = st.text_input("Tarjetas totales H2H (coma)", "", placeholder="Ej: 4, 5, 4")
ae_s = st.text_input("Amarillas recientes equipo (coma)", "", placeholder="Ej: 2, 1, 3")
ar_s = st.text_input("Amarillas recientes rival (coma)", "", placeholder="Ej: 1, 2, 2")
ctj = st.number_input("Cuota Tarjetas mas de 3", 1.01, value=1.20, step=0.01)
eok = st.checkbox("Entrenamiento intenso revisado OK", False)
st.subheader("5. Tiros al arco (80% ult. 6 / 20% temporada)")
s1, s2 = st.columns(2)
ste = s1.number_input("Tiros al arco temp. equipo", 0.0, value=0.0, step=0.1)
s6e = s2.number_input("Tiros al arco ult. 6 equipo", 0.0, value=0.0, step=0.1)
s3, s4 = st.columns(2)
str_ = s3.number_input("Tiros al arco temp. rival", 0.0, value=0.0, step=0.1)
s6r = s4.number_input("Tiros al arco ult. 6 rival", 0.0, value=0.0, step=0.1)
hsot = st.text_input("Tiros al arco H2H (coma)", "", placeholder="Ej: 7, 8, 6")
st.subheader("6. Remates totales (80% ult. 6 / 20% temporada)")
r1, r2 = st.columns(2)
rte = r1.number_input("Remates totales temp. equipo", 0.0, value=0.0, step=0.1)
r6e = r2.number_input("Remates totales ult. 6 equipo", 0.0, value=0.0, step=0.1)
r3, r4 = st.columns(2)
rtr = r3.number_input("Remates totales temp. rival", 0.0, value=0.0, step=0.1)
r6r = r4.number_input("Remates totales ult. 6 rival", 0.0, value=0.0, step=0.1)
hrt = st.text_input("Remates totales H2H (coma)", "", placeholder="Ej: 21, 24, 19")
if st.button("Analizar partido", type="primary", use_container_width=True):
    st.markdown(f"### Resultado: {nombre.strip() or 'Partido sin nombre'}")
    ok = ne > 0 or nr > 0
    pe, pr = p80(fe, ne), p80(fr, nr)
    st.caption(f"Indice 80/20 (ult. 6 / temp.): {pe} vs {pr} | Bajas: {bt} ({bc} clave) | Max. derrota: {md} gol(es)")
    ea = ok and abs(pe - pr) <= 0.35
    eb = (nr - ne >= 0.50 and fe >= 1.80 and fr <= 1.30) if ne < nr else (ne - nr >= 0.50 and fr >= 1.80 and fe <= 1.30)
    if ea:
        st.success("PASA - Ambos anotan o Empate (motivo: nivel 80/20 muy parejo)")
    elif eb:
        st.success("PASA - Ambos anotan o Empate (motivo: menor en buena racha vs. grande irregular)")
    else:
        st.error("DESCARTADO - Ambos anotan o Empate (no cumple nivel parejo ni brecha con racha)")
    if cx35 >= 1.35 and co25 <= 1.85:
        st.success(f"PASA - Empate o Menos de 3.5 (cuota {cx35:.2f} con Over 2.5 bajo en {co25:.2f})")
    else:
        st.error("DESCARTADO - Empate o Menos de 3.5 (requiere cuota minima 1.35 y Over 2.5 hasta 1.85)")
    if not ok:
        st.error(f"DESCARTADO - {h_dest} {lhc:+d} (faltan datos: pulsa Cargar estadisticas del partido)")
    elif bt > 4 or bc > 2:
        st.error(f"DESCARTADO - {h_dest} {lhc:+d} (BLOQUEADO por bajas: {bt} totales, {bc} clave)")
    elif lhc > 0 and dif_h >= 0.25:
        st.warning(f"SIN VALOR TIPICO - {h_dest} sale arriba ({dif_h:+.2f}); revisa {h_dest} -1 o el +1 del otro equipo")
    elif lhc > 0 and (md >= lhc or rg):
        st.warning(f"RIESGO ALTO - En 1x2, {h_dest} {lhc:+d} pierde si cae por {lhc} o mas (peor derrota: {md})")
        elif chc <= 1.0:
        st.warning(f"FALTA CUOTA - Escribe la cuota real de {h_dest} {lhc:+d} desde tu casa")
    elif lhc < 0 and dif_h < abs(lhc) * 0.35:
        st.warning(f"EXIGENCIA ALTA - {h_dest} {lhc:+d} pide ganar por {abs(lhc) + 1}+ goles (dif 80/20: {dif_h:+.2f})")

    elif chc < 1.45:
        st.warning(f"CUOTA BAJA - {chc:.2f} deja poco margen para {h_dest} {lhc:+d}")
    else:
        st.success(f"PASA HANDICAP 1x2 - {h_dest} {lhc:+d} a cuota {chc:.2f}")

    ht, ae, ar = nums(ht_s), nums(ae_s), nums(ar_s)
    if bool(ht and ae and ar) and all(x > 3 for x in ht) and all(x >= 1 for x in ae + ar) and 1.19 <= ctj <= 1.25 and eok:
        st.success(f"PASA - Tarjetas mas de 3 (acierto minimo de equilibrio: {round(100 / ctj, 1)}%)")
    else:
        st.error("DESCARTADO - Tarjetas mas de 3 (revisa H2H mas de 3, minimo 1 amarilla c/u, cuota 1.19-1.25 y entreno OK)")
    eval_tiros("Tiros al arco", ste, s6e, str_, s6r, hsot, 8.0, 9.2, 9.0, 10.5, 8.5)
    eval_tiros("Remates totales", rte, r6e, rtr, r6r, hrt, 23.0, 27.0, 25.5, 29.5, 24.5)
mod = __import__("goles_altos")
g = globals()
mod.mostrar(bt, bc, ne, nr, fe, fr, g.get("eqs"), g.get("fin"), g.get("se"), g.get("sr"))


