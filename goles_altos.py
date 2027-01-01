import streamlit as st


def p80(u6, temp):
  return round(0.80 * u6 + 0.20 * temp, 2)


def resumen_equipo(tid, partidos):
  loc_gf, loc_gc, vis_gf, vis_gc, u6_tot, u6_1t, u6_2t = (
      [],
      [],
      [],
      [],
      [],
      [],
      [],
  )
  for m in sorted(partidos or [], key=lambda x: x.get("utcDate", "")):
    h, a = m["homeTeam"]["id"], m["awayTeam"]["id"]
    if tid not in (h, a):
      continue
    sc = m.get("score", {})
    ft, ht = sc.get("fullTime", {}), sc.get("halfTime", {})
    gh, ga = ft.get("home"), ft.get("away")
    if gh is None or ga is None:
      continue
    if tid == h:
      loc_gf.append(gh)
      loc_gc.append(ga)
    else:
      vis_gf.append(ga)
      vis_gc.append(gh)
    u6_tot.append(gh + ga)
    if ht.get("home") is not None and ht.get("away") is not None:
      g1 = ht["home"] + ht["away"]
      u6_1t.append(g1)
      u6_2t.append(max((gh + ga) - g1, 0))
  avg = lambda arr: round(sum(arr) / len(arr), 2) if arr else 0.0
  return (
      avg(loc_gf),
      avg(loc_gc),
      avg(vis_gf),
      avg(vis_gc),
      avg(u6_tot[-6:]),
      avg(u6_1t[-6:]),
      avg(u6_2t[-6:]),
  )


def peor_derrota(tid, partidos):
  peor = 0
  for m in partidos or []:
    h, a = m["homeTeam"]["id"], m["awayTeam"]["id"]
    if tid not in (h, a):
      continue
    ft = m.get("score", {}).get("fullTime", {})
    gh, ga = ft.get("home"), ft.get("away")
    if gh is None or ga is None:
      continue
    dif = (ga - gh) if tid == h else (gh - ga)
    if dif > peor:
      peor = dif
  return int(peor)


def mostrar(bt, bc, ne, nr, fe, fr, eqs=None, fin=None, se=None, sr=None):
  st.subheader("7. Goles (OVER Mas de 2.5 o UNDER Menos de 2.5)")
  hay_api = bool(eqs and fin and se in eqs and sr in eqs)
  if not hay_api:
    st.warning("Carga primero la liga y equipos arriba para traer promedios reales.")
  if (
      st.button("Buscar equipos goleadores en la liga cargada", use_container_width=True)
      and eqs
      and fin
  ):
    ranking = []
    for nom, info in eqs.items():
      lgf, lgc, vgf, vgc, u6t, g1, g2 = resumen_equipo(info["id"], fin)
      ind = p80(u6t, round((lgf + lgc + vgf + vgc) / 2.0, 2))
      if ind >= 2.80:
        ranking.append((ind, nom, lgf, vgf, g1, g2))
    for ind, nom, lgf, vgf, g1, g2 in sorted(ranking, reverse=True)[:8]:
      donde = "local" if lgf > vgf else ("visita" if vgf > lgf else "parejo")
      st.write(
          f"- {nom}: indice 80/20 {ind} goles | anota mas de {donde} ({lgf} L / {vgf} V) | 1T"
          f" {g1} / 2T {g2}"
      )
  imp = st.selectbox(
      "Importancia del partido",
      ["Normal", "Alta (pelea arriba/descenso)", "Final o vuelta abierta"],
      index=0,
  )
  cond = st.radio("Condicion de tu equipo hoy", ["Local", "Visita"], horizontal=True)
  d_eq = (
      resumen_equipo(eqs[se]["id"], fin)
      if hay_api
      else (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
  )
  d_ri = (
      resumen_equipo(eqs[sr]["id"], fin)
      if hay_api
      else (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
  )
  c1, c2 = st.columns(2)
  gfl = c1.number_input("GF/p local equipo", 0.0, value=d_eq[0], step=0.1)
  gcl = c2.number_input("GC/p local equipo", 0.0, value=d_eq[1], step=0.1)
  c3, c4 = st.columns(2)
  gfv = c3.number_input("GF/p visita equipo", 0.0, value=d_eq[2], step=0.1)
  gcv = c4.number_input("GC/p visita equipo", 0.0, value=d_eq[3], step=0.1)
  c5, c6 = st.columns(2)
  rgfl = c5.number_input("GF/p local rival", 0.0, value=d_ri[0], step=0.1)
  rgcl = c6.number_input("GC/p local rival", 0.0, value=d_ri[1], step=0.1)
  c7, c8 = st.columns(2)
  rgfv = c7.number_input("GF/p visita rival", 0.0, value=d_ri[2], step=0.1)
  rgcv = c8.number_input("GC/p visita rival", 0.0, value=d_ri[3], step=0.1)
  u1, u2 = st.columns(2)
  u6e = u1.number_input("Goles totales/p ult. 6 equipo", 0.0, value=d_eq[4], step=0.1)
  u6r = u2.number_input("Goles totales/p ult. 6 rival", 0.0, value=d_ri[4], step=0.1)
  m1, m2 = st.columns(2)
  g1t = m1.number_input(
      "Goles/p 1T combinado", 0.0, value=round((d_eq[5] + d_ri[5]) / 2.0, 2), step=0.1
  )
  g2t = m2.number_input(
      "Goles/p 2T combinado", 0.0, value=round((d_eq[6] + d_ri[6]) / 2.0, 2), step=0.1
  )
  q1, q2 = st.columns(2)
  co25 = q1.number_input(
      "Cuota Mas de 2.5 goles", 1.01, value=1.65, step=0.01, key="g_o25"
  )
  cu25 = q2.number_input(
      "Cuota Menos de 2.5 goles", 1.01, value=1.75, step=0.01, key="g_u25"
  )
  if st.button("Evaluar OVER o UNDER de goles", use_container_width=True):
    if (ne <= 0 and nr <= 0) or (u6e <= 0 and u6r <= 0):
      st.error("SIN DATOS REALES - Carga la liga arriba antes de evaluar.")
      return
    if bt > 4 or bc > 2:
      st.error(
          f"BLOQUEADO por bajas ({bt} totales, {bc} clave): no se recomienda linea de goles."
      )
      return
    ae, de = (gfl, gcl) if cond == "Local" else (gfv, gcv)
    ar, dr = (rgfv, rgcv) if cond == "Local" else (rgfl, rgcl)
    temp_esp = round((ae + dr + ar + de) / 2.0, 2)
    proy = round(
        p80((u6e + u6r) / 2.0, temp_esp) + (0.20 if imp != "Normal" else 0.0), 2
    )
    ambos = min(ae, de, ar, dr) >= 1.0
    st.caption(
        f"Mitades -> 1T: {g1t} goles | 2T: {g2t} goles | Mitad con mas goles:"
        f" {'2T' if g2t >= g1t else '1T'}"
    )
    if proy >= 2.85 and ambos and co25 >= 1.45:
      st.success(
          f"PASA OVER - Mas de 2.5 goles (proyeccion 80/20: {proy}, ambos anotan y reciben,"
          f" cuota {co25:.2f})"
      )
    elif proy <= 2.25 and cu25 >= 1.45:
      st.success(
          f"PASA UNDER - Menos de 2.5 goles (proyeccion 80/20: {proy}, partido cerrado, cuota"
          f" {cu25:.2f})"
      )
    else:
      st.warning(
          f"NEUTRO - Zona media de goles (proyeccion 80/20: {proy}, sin ventaja clara)"
      )

  st.divider()
  st.subheader("Ajuste automatico de Handicap 1x2 (enteros)")

  eq_nom = se if se else "Tu equipo"
  ri_nom = sr if sr else "Rival"
  ae, de = (gfl, gcl) if cond == "Local" else (gfv, gcv)
  ar, dr = (rgfv, rgcv) if cond == "Local" else (rgfl, rgcl)
  esp_eq = round((ae + dr) / 2.0, 2)
  esp_ri = round((ar + de) / 2.0, 2)
  dif_eq = round(esp_eq - esp_ri, 2)

  partido_key = f"{eq_nom}_{ri_nom}_{cond}"
  dest = st.radio(
      "Equipo al que aplicas el handicap",
      [eq_nom, ri_nom],
      horizontal=True,
      key=f"h1x2_dest_{partido_key}",
  )

  dif_dest = dif_eq if dest == eq_nom else -dif_eq
  max_der_api = (
      peor_derrota(eqs[dest]["id"], fin) if hay_api and dest in eqs else 0
  )

  opciones = [-3, -2, -1, 1, 2, 3]
  if dif_dest >= 1.25:
    lin_auto = -2
  elif dif_dest >= 0.45:
    lin_auto = -1
  elif dif_dest >= -0.60:
    lin_auto = 1
  elif dif_dest >= -1.40:
    lin_auto = 2
  else:
    lin_auto = 3

  if lin_auto > 0 and max_der_api >= lin_auto:
    lin_auto = min(3, max_der_api + 1)

  idx_auto = opciones.index(lin_auto)
  st.info(
      f"Sugerencia 1x2 para **{dest}**: **{dest} {lin_auto:+d}** "
      f"(diferencia esperada para {dest}: {dif_dest:+.2f} goles; peor derrota: {max_der_api})."
  )

  dest_key = f"{partido_key}_{dest}"
  h1, h2 = st.columns(2)
  h_lin = h1.selectbox(
      f"Linea 1x2 para {dest}",
      opciones,
      index=idx_auto,
      format_func=lambda v: f"{v:+d}",
      key=f"h1x2_lin_{dest_key}",
  )
  h_cuota = h2.number_input(
      f"Cuota para {dest} {h_lin:+d}",
      1.01,
      value=1.91,
      step=0.01,
      key=f"h1x2_cuota_{dest_key}",
  )
  max_der = st.number_input(
      f"Maxima derrota en temporada de {dest} (goles)",
      min_value=0,
      value=max_der_api,
      step=1,
      key=f"h1x2_maxder_{dest_key}",
  )
  goleada = st.checkbox(
      "El oponente suele ganar por goleada",
      key=f"h1x2_gol_{dest_key}",
  )

  if st.button("Evaluar Handicap 1x2", use_container_width=True):
    if bt > 4 or bc > 2:
      st.error(f"BLOQUEADO por bajas ({bt} totales, {bc} clave).")
      return
    if h_lin > 0 and dif_dest >= 0.45:
      st.warning(
          f"LINEA SIN VALOR TIPICO - {dest} sale arriba ({dif_dest:+.2f}); "
          f"en 1x2 un +{h_lin} suele pagar muy poco (como 1.06 o 1.24). Revisa {dest} -1 o el +1 del otro equipo."
      )
    elif h_lin > 0 and h_lin <= max_der + (1 if goleada else 0):
      sug = min(3, max_der + (1 if goleada else 0) + 1)
      st.warning(
          f"AJUSTAR LINEA - En 1x2 necesitas ganar el handicap sin empate: "
          f"{dest} +{h_lin} pierde si cae por {h_lin} o mas goles (peor derrota: {max_der}). Revisa +{sug}."
      )
    elif h_lin < 0 and dif_dest < abs(h_lin) + 0.15:
      st.warning(
          f"EXIGENCIA ALTA - En 1x2, {dest} {h_lin:+d} exige ganar por {abs(h_lin) + 1} o mas goles."
      )
    elif h_cuota < 1.45:
      st.warning(
          f"CUOTA BAJA - {h_cuota:.2f} ofrece poco margen para {dest} {h_lin:+d}."
      )
    else:
      st.success(f"PASA HANDICAP 1x2 - {dest} {h_lin:+d} a cuota {h_cuota:.2f}.")
