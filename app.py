import urllib.request
import json
import streamlit as st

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

def consultar_api(ruta: str, token: str) -> dict:
    url = "https://api." + "football-data.org/v4/" + ruta
    req = urllib.request.Request(url, headers={"X-Auth-Token": token})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

@st.cache_data(ttl=1800)
def cargar_liga(codigo: str, token: str) -> tuple[dict, list]:
    tabla = consultar_api(f"competitions/{codigo}/standings", token)
    partidos = consultar_api(f"competitions/{codigo}/matches?status=FINISHED", token)
    equipos = {}
    for grupo in tabla.get("standings", []):
        if grupo.get("type") == "TOTAL":
            for fila in grupo.get("table", []):
                t = fila["team"]
                pj = max(fila.get("playedGames", 1), 1)
                equipos[t["name"]] = {
                    "id": t["id"],
                    "pts_p": round(fila.get("points", 0) / pj, 2),
                }
    return equipos, partidos.get("matches", [])

def calcular_racha_y_max_derrota(team_id: int, partidos: list) -> tuple[float, int]:
    jugados = []
    for m in partidos:
        h = m["homeTeam"]["id"]
        a = m["awayTeam"]["id"]
        if team_id not in (h, a):
            continue
        ft = m.get("score", {}).get("fullTime", {})
        gh, ga = ft.get("home"), ft.get("away")
        if gh is None or ga is None:
            continue
        gf, gc = (gh, ga) if team_id == h else (ga, gh)
        pts = 3 if gf > gc else (1 if gf == gc else 0)
        derrota = max(gc - gf, 0)
        jugados.append((m.get("utcDate", ""), pts, derrota))

    jugados.sort(key=lambda x: x[0])
    ult5 = jugados[-5:]
    racha = round(sum(x[1] for x in ult5) / max(len(ult5), 1), 2)
    max_derrota = max((x[2] for x in jugados), default=0)
    return racha, max_derrota

token = st.secrets.get("FOOTBALL_DATA_TOKEN", "").strip()
for clave, inicial in [
    ("nivel_eq", 0.0),
    ("nivel_ri", 0.0),
    ("forma_eq", 0.0),
    ("forma_ri", 0.0),
    ("max_derrota", 0),
    ("nombre", ""),
]:
    if clave not in st.session_state:
        st.session_state[clave] = inicial

st.subheader("Carga automatica (API gratuita)")
if not token:
    st.warning("Agrega FOOTBALL_DATA_TOKEN en Configuracion -> Secrets.")
else:
    liga_nombre = st.selectbox("Liga", list(LIGAS.keys()))
    try:
        equipos, partidos_fin = cargar_liga(LIGAS[liga_nombre], token)
        nombres = sorted(equipos.keys())
        c_eq, c_ri = st.columns(2)
        sel_eq = c_eq.selectbox("Tu equipo", nombres, index=0)
        sel_ri = c_ri.selectbox("Rival", nombres, index=min(1, len(nombres) - 1))
        if st.button("Cargar estadisticas del partido", use_container_width=True):
            racha_eq, max_d = calcular_racha_y_max_derrota(equipos[sel_eq]["id"], partidos_fin)
            racha_ri, _ = calcular_racha_y_max_derrota(equipos[sel_ri]["id"], partidos_fin)
            st.session_state["nombre"] = f"{sel_eq} vs {sel_ri}"
            st.session_state["nivel_eq"] = equipos[sel_eq]["pts_p"]
            st.session_state["nivel_ri"] = equipos[sel_ri]["pts_p"]
            st.session_state["forma_eq"] = racha_eq
            st.session_state["forma_ri"] = racha_ri
            st.session_state["max_derrota"] = max_d
            st.success(f"Datos cargados para {sel_eq} vs {sel_ri}")
    except Exception as e:
        st.error(f"No se pudo consultar la API: {e}")

nombre = st.text_input("Partido", key="nombre", placeholder="Ej: Leeds United vs Everton")

st.subheader("1. Bajas (filtro principal)")
col1, col2 = st.columns(2)
bajas_tot = col1.number_input("Bajas totales", min_value=0, value=0, step=1)
bajas_clave = col2.number_input("Bajas clave", min_value=0, value=0, step=1)

st.subheader("2. Nivel y racha (pts por partido, 0 a 3)")
col3, col4 = st.columns(2)
nivel_eq = col3.number_input("Pts/p equipo", min_value=0.0, max_value=3.0, step=0.05, key="nivel_eq")
nivel_ri = col4.number_input("Pts/p rival", min_value=0.0, max_value=3.0, step=0.05, key="nivel_ri")
col5, col6 = st.columns(2)
forma_eq = col5.number_input("Racha equipo (ult. 5)", min_value=0.0, max_value=3.0, step=0.05, key="forma_eq")
forma_ri = col6.number_input("Racha rival (ult. 5)", min_value=0.0, max_value=3.0, step=0.05, key="forma_ri")

st.subheader("3. Goles y Handicap")
col7, col8 = st.columns(2)
cuota_o25 = col7.number_input("Cuota Over 2.5", min_value=1.01, value=1.80, step=0.01)
cuota_xu35 = col8.number_input("Cuota Empate o -3.5", min_value=1.01, value=1.35, step=0.01)

col9, col10 = st.columns(2)
linea_hc = col9.selectbox("Handicap positivo", options=[2, 3], index=0)
cuota_hc = col10.number_input("Cuota Handicap", min_value=1.01, value=1.55, step=0.01)

max_derrota = st.number_input("Max. derrota en temporada (goles)", min_value=0, step=1, key="max_derrota")
rival_golea = st.checkbox("El rival suele ganar por goleada", value=False)

st.subheader("4. Tarjetas")
h2h_tarj = st.text_input("Tarjetas totales H2H (separadas por coma)", value="", placeholder="Ej: 4, 5, 4")
am_eq = st.text_input("Amarillas recientes equipo", value="", placeholder="Ej: 2, 1, 3")
am_ri = st.text_input("Amarillas recientes rival", value="", placeholder="Ej: 1, 2, 2")
cuota_tarj = st.number_input("Cuota Tarjetas > 3", min_value=1.01, value=1.20, step=0.01)
entreno_ok = st.checkbox("Entrenamiento intenso OK", value=False)

def leer_lista(texto: str) -> list[int]:
    return [int(x.strip()) for x in texto.split(",") if x.strip().isdigit()]

if st.button("Analizar partido", type="primary", use_container_width=True):
    titulo = nombre.strip() or "Partido sin nombre"
    st.markdown(f"### Resultado: {titulo}")
    st.caption(
        f"Datos usados: Bajas {bajas_tot} ({bajas_clave} clave) | "
        f"Pts/p {nivel_eq} vs {nivel_ri} | Racha {forma_eq} vs {forma_ri} | "
        f"Max. derrota {max_derrota}"
    )

    dif = abs(nivel_eq - nivel_ri)
    esc_a = (nivel_eq > 0 or nivel_ri > 0) and dif <= 0.35
    if nivel_eq < nivel_ri:
        esc_b = (nivel_ri - nivel_eq) >= 0.50 and forma_eq >= 1.80 and forma_ri <= 1.30
    else:
        esc_b = (nivel_eq - nivel_ri) >= 0.50 and forma_ri >= 1.80 and forma_eq <= 1.30
    if esc_a or esc_b:
        st.success("PASA - Ambos anotan o Empate")
    else:
        st.error("DESCARTADO - Ambos anotan o Empate")

    if cuota_xu35 >= 1.35 and cuota_o25 <= 1.85:
        st.success(f"PASA - Empate o Menos de 3.5 (cuota {cuota_xu35:.2f})")
    else:
        st.error("DESCARTADO - Empate o Menos de 3.5")

    if bajas_tot > 4 or bajas_clave > 2:
        st.error(f"DESCARTADO - Handicap +{linea_hc} (BLOQUEADO por bajas)")
    else:
        respaldo = max_derrota < linea_hc or forma_eq >= 1.60 or not rival_golea
        if cuota_hc >= 1.55 and respaldo:
            st.success(f"PASA - Handicap +{linea_hc} (cuota {cuota_hc:.2f})")
        else:
            st.error(f"DESCARTADO - Handicap +{linea_hc}")

    h2h = leer_lista(h2h_tarj)
    ae = leer_lista(am_eq)
    ar = leer_lista(am_ri)
    pasa_tarj = (
        bool(h2h) and all(t > 3 for t in h2h)
        and bool(ae) and all(a >= 1 for a in ae)
        and bool(ar) and all(a >= 1 for a in ar)
        and 1.19 <= cuota_tarj <= 1.25
        and entreno_ok
    )
    if pasa_tarj:
        equilibrio = (1 / cuota_tarj) * 100
        st.success(f"PASA - Tarjetas > 3 (acierto minimo equilibrio: {equilibrio:.1f}%)")
    else:
        st.error("DESCARTADO - Tarjetas > 3")
