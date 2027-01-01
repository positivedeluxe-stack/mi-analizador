import json, urllib.request, streamlit as st

st.set_page_config(page_title="Mi Analizador", layout="centered")
st.title("Mi Analizador de Partidos")

LIGAS = {
    "Premier League": "PL",
    "Championship": "ELC",
    "La Liga": "PD",
    "Serie A": "SA",
    "Bundesliga": "BL1",
    "Ligue 1": "FL1",
    "Champions League": "CL",
}

def consultar_api(ruta, token):
    url = "https://api." + "football-data.org/v4/" + ruta
    req = urllib.request.Request(url, headers={"X-Auth-Token": token})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

@st.cache_data(ttl=1800)
def cargar_liga(codigo, token):
    tabla = consultar_api(f"competitions/{codigo}/standings", token)
    partidos = consultar_api(f"competitions/{codigo}/matches?status=FINISHED", token).get("matches", [])
    equipos = {}
    for grupo in tabla.get("standings", []):
        if grupo.get("type") == "TOTAL":
            for fila in grupo.get("table", []):
                pj = max(fila.get("playedGames", 1), 1)
                equipos[fila["team"]["name"]] = {"id": fila["team"]["id"], "pts_p": round(fila.get("points", 0) / pj, 2)}
    return equipos, partidos

def calcular_racha_y_max_derrota(tid, partidos):
    jugados = []
    for m in partidos:
        h, a = m["homeTeam"]["id"], m["awayTeam"]["id"]
        if tid not in (h, a):
            continue
        ft = m.get("score", {}).get("fullTime", {})
        gh, ga = ft.get("home"), ft.get("away")
        if gh is None or ga is None:
            continue
        gf, gc = (gh, ga) if tid == h else (ga, gh)
        pts = 3 if gf > gc else (1 if gf == gc else 0)
        jugados.append((m.get("utcDate", ""), pts, max(gc - gf, 0)))
    jugados.sort(key=lambda x: x[0])
    ult6 = jugados[-6:]
    return round(sum(x[1] for x in ult6) / max(len(ult6), 1), 2), max((x[2] for x in jugados), default=0)

def leer_lista(texto, decimal=False):
    salida = []
    for item in texto.split(","):
        limpio = item.strip()
        if not limpio:
            continue
        try:
            salida.append(float(limpio) if decimal else int(limpio))
        except ValueError:
            pass
    return salida

def ponderar_80_20(ult6, temporada):
    return round(0.80 * ult6 + 0.20 * temporada, 2)

for clave, inicial in [("nivel_eq", 0.0), ("nivel_ri", 0.0), ("forma_eq", 0.0), ("forma_ri", 0.0), ("max_derrota", 0), ("nombre", "")]:
    st.session_state.setdefault(clave, inicial)

token = st.secrets.get("FOOTBALL_DATA_TOKEN", "").strip()
st.subheader("Carga automatica (API gratuita)")
if not token:
    st.warning("Agrega FOOTBALL_DATA_TOKEN en Configuracion -> Secrets de Streamlit.")
else:
    liga_nombre = st.selectbox("Liga", list(LIGAS.keys()))
    try:
        equipos, partidos_fin = cargar_liga(LIGAS[liga_nombre], token)
        nombres = sorted(equipos.keys())
        c_eq, c_ri = st.columns(2)
        sel_eq = c_eq.selectbox("Tu equipo", nombres, index=0)
        sel_ri = c_ri.selectbox("Rival", nombres, index=min(1, len(nombres) - 1))
        if st.button("Cargar estadisticas del partido", use_container_width=True):
            re, md = calcular_racha_y_max_derrota(equipos[sel_eq]["id"], partidos_fin)
            rr, _ = calcular_racha_y_max_derrota(equipos[sel_ri]["id"], partidos_fin)
            st.session_state.update(nombre=f"{sel_eq} vs {sel_ri}", nivel_eq=equipos[sel_eq]["pts_p"], nivel_ri=equipos[sel_ri]["pts_p"], forma_eq=re, forma_ri=rr, max_derrota=md)
            st.success(f"Datos cargados para {sel_eq} vs {sel_ri}")
    except Exception as e:
        st.error(f"No se pudo consultar la API: {e}")

nombre = st.text_input("Partido", key="nombre", placeholder="Ej: Leeds United vs Everton")
st.subheader("1. Bajas (filtro principal)")
b1, b2 = st.columns(2)
bajas_tot = b1.number_input("Bajas totales", min_value=0, value=0, step=1)
bajas_clave = b2.number_input("Bajas clave", min_value=0, value=0, step=1)
st.subheader("2. Nivel temporada y racha ult. 6 (80% ult. 6 / 20% temp.)")
n1, n2 = st.columns(2)
nivel_eq = n1.number_input("Pts/p temporada equipo", min_value=0.0, max_value=3.0, step=0.05, key="nivel_eq")
nivel_ri = n2.number_input("Pts/p temporada rival", min_value=0.0, max_value=3.0, step=0.05, key="nivel_ri")
f1, f2 = st.columns(2)
forma_eq = f1.number_input("Pts/p ultimos 6 equipo", min_value=0.0, max_value=3.0, step=0.05, key="forma_eq")
forma_ri = f2.number_input("Pts/p ultimos 6 rival", min_value=0.0, max_value=3.0, step=0.05, key="forma_ri")
st.subheader("3. Goles y Handicap")
g1, g2 = st.columns(2)
cuota_o25 = g1.number_input("Cuota Over 2.5", min_value=1.01, value=1.80, step=0.01)
cuota_xu35 = g2.number_input("Cuota Empate o Menos de 3.5", min_value=1.01, value=1.35, step=0.01)
h1, h2 = st.columns(2)
linea_hc = h1.selectbox("Handicap positivo", options=[2, 3], index=0)
cuota_hc = h2.number_input("Cuota Handicap positivo", min_value=1.01, value=1.55, step=0.01)
max_derrota = st.number_input("Maxima derrota en temporada (goles)", min_value=0, step=1, key="max_derrota")
rival_golea = st.checkbox("El rival suele ganar por goleada", value=False)
st.subheader("4. Tarjetas")
h2h_tarj = st.text_input("Tarjetas totales H2H (separadas por coma)", value="", placeholder="Ej: 4, 5, 4")
am_eq = st.text_input("Amarillas recientes equipo (separadas por coma)", value="", placeholder="Ej: 2, 1, 3")
am_ri = st.text_input("Amarillas recientes rival (separadas por coma)", value="", placeholder="Ej: 1, 2, 2")
cuota_tarj = st.number_input("Cuota Tarjetas > 3", min_value=1.01, value=1.20, step=0.01)
entreno_ok = st.checkbox("Entrenamiento intenso revisado OK", value=False)
st.subheader("5. Tiros al arco (80% ult. 6 / 20% temporada)")
s1, s2 = st.columns(2)
sot_te = s1.number_input("Tiros al arco temporada equipo", min_value=0.0, value=0.0, step=0.1)
sot_6e = s2.number_input("Tiros al arco ultimos 6 equipo", min_value=0.0, value=0.0, step=0.1)
s3, s4 = st.columns(2)
sot_tr = s3.number_input("Tiros al arco temporada rival", min_value=0.0, value=0.0, step=0.1)
sot_6r = s4.number_input("Tiros al arco ultimos 6 rival", min_value=0.0, value=0.0, step=0.1)
h2h_sot = st.text_input("Tiros al arco totales H2H (separados por coma)", value="", placeholder="Ej: 7, 8, 6")

if st.button("Analizar partido", type="primary", use_container_width=True):
    st.markdown(f"### Resultado: {nombre.strip() or 'Partido sin nombre'}")
    cargado = nivel_eq > 0 or nivel_ri > 0
    pe, pr = ponderar_80_20(forma_eq, nivel_eq), ponderar_80_20(forma_ri, nivel_ri)
    st.caption(f"Indice 80/20 (ult. 6 / temp.): {pe} vs {pr} | Bajas: {bajas_tot} ({bajas_clave} clave) | Max. derrota: {max_derrota} gol(es)")
    esc_a = cargado and abs(pe - pr) <= 0.35
    esc_b = (nivel_ri - nivel_eq >= 0.50 and forma_eq >= 1.80 and forma_ri <= 1.30) if nivel_eq < nivel_ri else (nivel_eq - nivel_ri >= 0.50 and forma_ri >= 1.80 and forma_eq <= 1.30)
    if esc_a:
        st.success("PASA - Ambos anotan o Empate (motivo: nivel 80/20 muy parejo)")
    elif esc_b:
        st.success("PASA - Ambos anotan o Empate (motivo: menor en buena racha vs. grande irregular)")
    else:
        st.error("DESCARTADO - Ambos anotan o Empate (no cumple nivel parejo ni brecha con racha)")
    if cuota_xu35 >= 1.35 and cuota_o25 <= 1.85:
        st.success(f"PASA - Empate o Menos de 3.5 (cuota {cuota_xu35:.2f} con Over 2.5 bajo en {cuota_o25:.2f})")
    else:
        st.error(f"DESCARTADO - Empate o Menos de 3.5 (requiere cuota >= 1.35 y Over 2.5 <= 1.85)")
    if not cargado:
        st.error(f"DESCARTADO - Handicap +{linea_hc} (faltan datos: pulsa Cargar estadisticas del partido)")
    elif bajas_tot > 4 or bajas_clave > 2:
        st.error(f"DESCARTADO - Handicap +{linea_hc} (BLOQUEADO por bajas: {bajas_tot} totales, {bajas_clave} clave)")
    elif cuota_hc >= 1.55 and (max_derrota < linea_hc or forma_eq >= 1.60 or not rival_golea):
        st.success(f"PASA - Handicap +{linea_hc} (cuota {cuota_hc:.2f}, bajas OK y respaldo estadistico)")
    else:
        st.error(f"DESCARTADO - Handicap +{linea_hc} (cuota < 1.55 o sin respaldo suficiente)")
    ht, ae, ar = leer_lista(h2h_tarj), leer_lista(am_eq), leer_lista(am_ri)
    t_ok = bool(ht and ae and ar) and all(x > 3 for x in ht) and all(x >= 1 for x in ae + ar) and 1.19 <= cuota_tarj <= 1.25 and entreno_ok
    if t_ok:
        st.success(f"PASA - Tarjetas > 3 (acierto minimo de equilibrio: {round(100 / cuota_tarj, 1)}%)")
    else:
        st.error("DESCARTADO - Tarjetas > 3 (revisa H2H > 3, >= 1 amarilla c/u, cuota 1.19-1.25 y entreno OK)")
    if (sot_te + sot_6e) > 0 and (sot_tr + sot_6r) > 0:
        base = round(ponderar_80_20(sot_6e, sot_te) + ponderar_80_20(sot_6r, sot_tr), 2)
        hs = leer_lista(h2h_sot, decimal=True)
        proy = round(0.75 * base + 0.25 * (sum(hs) / len(hs)), 2) if hs else base
        if proy <= 8.0:
            st.success(f"PASA - Tiros al arco UNDER (proyeccion 80/20: {proy}, apto para Menos de 8.5)")
        elif proy >= 9.2:
            st.success(f"PASA - Tiros al arco OVER (proyeccion 80/20: {proy}, tendencia alta)")
        else:
            st.warning(f"NEUTRO - Tiros al arco en zona media (proyeccion 80/20: {proy})")
        if proy <= 9.0 and (not hs or all(x < 10.5 for x in hs)):
            st.success(f"PASA - Tiros al arco Menos de 10.5 (opcion segura combinable, proyeccion {proy})")
        else:
            st.error(f"DESCARTADO - Tiros al arco Menos de 10.5 (proyeccion {proy} o H2H >= 10.5)")
    else:
        st.info("SIN DATOS - Tiros al arco (ingresa promedios de temporada y ultimos 6 de ambos equipos)")
