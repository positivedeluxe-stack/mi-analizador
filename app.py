import streamlit as st

st.set_page_config(page_title="Mi Analizador", layout="centered")
st.title("Mi Analizador de Partidos")

nombre = st.text_input("Partido", value="Hull City vs Arsenal")

st.subheader("1. Bajas (filtro principal)")
col1, col2 = st.columns(2)
bajas_tot = col1.number_input("Bajas totales", min_value=0, value=2, step=1)
bajas_clave = col2.number_input("Bajas clave", min_value=0, value=0, step=1)

st.subheader("2. Nivel y racha (pts por partido, 0 a 3)")
col3, col4 = st.columns(2)
nivel_eq = col3.number_input("Pts/p equipo", min_value=0.0, max_value=3.0, value=1.25, step=0.05)
nivel_ri = col4.number_input("Pts/p rival", min_value=0.0, max_value=3.0, value=2.20, step=0.05)
col5, col6 = st.columns(2)
forma_eq = col5.number_input("Racha equipo", min_value=0.0, max_value=3.0, value=1.80, step=0.05)
forma_ri = col6.number_input("Racha rival", min_value=0.0, max_value=3.0, value=1.90, step=0.05)

st.subheader("3. Goles y Hándicap")
col7, col8 = st.columns(2)
cuota_o25 = col7.number_input("Cuota Over 2.5", min_value=1.01, value=1.75, step=0.01)
cuota_xu35 = col8.number_input("Cuota Empate o -3.5", min_value=1.01, value=1.45, step=0.01)

col9, col10 = st.columns(2)
linea_hc = col9.selectbox("Hándicap positivo", options=[2, 3], index=0)
cuota_hc = col10.number_input("Cuota Hándicap", min_value=1.01, value=1.62, step=0.01)

max_derrota = st.number_input("Máx. derrota en temporada (goles)", min_value=0, value=1, step=1)
rival_golea = st.checkbox("El rival suele ganar por goleada", value=False)

st.subheader("4. Tarjetas")
h2h_tarj = st.text_input("Tarjetas totales H2H (separadas por coma)", value="4, 5, 4")
am_eq = st.text_input("Amarillas recientes equipo", value="2, 1, 3")
am_ri = st.text_input("Amarillas recientes rival", value="1, 2, 2")
cuota_tarj = st.number_input("Cuota Tarjetas > 3", min_value=1.01, value=1.21, step=0.01)
entreno_ok = st.checkbox("Entrenamiento intenso OK", value=True)

def leer_lista(texto: str) -> list[int]:
    return [int(x.strip()) for x in texto.split(",") if x.strip().isdigit()]

if st.button("Analizar partido", type="primary", use_container_width=True):
    st.markdown(f"### Resultado: {nombre}")

    dif = abs(nivel_eq - nivel_ri)
    esc_a = dif <= 0.35
    if nivel_eq < nivel_ri:
        esc_b = (nivel_ri - nivel_eq) >= 0.50 and forma_eq >= 1.80 and forma_ri <= 1.30
    else:
        esc_b = (nivel_eq - nivel_ri) >= 0.50 and forma_ri >= 1.80 and forma_eq <= 1.30
    if esc_a or esc_b:
        st.success("PASA — Ambos anotan o Empate")
    else:
        st.error("DESCARTADO — Ambos anotan o Empate")

    if cuota_xu35 >= 1.35 and cuota_o25 <= 1.85:
        st.success(f"PASA — Empate o Menos de 3.5 (cuota {cuota_xu35:.2f})")
    else:
        st.error("DESCARTADO — Empate o Menos de 3.5")

    if bajas_tot > 4 or bajas_clave > 2:
        st.error(f"DESCARTADO — Hándicap +{linea_hc} (BLOQUEADO por bajas)")
    else:
        respaldo = max_derrota < linea_hc or forma_eq >= 1.60 or not rival_golea
        if cuota_hc >= 1.55 and respaldo:
            st.success(f"PASA — Hándicap +{linea_hc} (cuota {cuota_hc:.2f})")
        else:
            st.error(f"DESCARTADO — Hándicap +{linea_hc}")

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
        st.success(f"PASA — Tarjetas > 3 (acierto mínimo equilibrio: {equilibrio:.1f}%)")
    else:
        st.error("DESCARTADO — Tarjetas > 3")
