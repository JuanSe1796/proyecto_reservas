from datetime import date

import pandas as pd
import streamlit as st

from core.recommender import Recommender
from data import store

st.set_page_config(page_title="Clientes — ReservasIA", page_icon="👤", layout="wide")

st.title("👤 Clientes")

rec = Recommender()
clientes = store.get_clientes()
habitaciones = store.get_habitaciones()

# ---------- Búsqueda ----------
col_s1, col_s2 = st.columns([3, 1])
with col_s1:
    query = st.text_input("Buscar cliente (nombre o email)", "")
with col_s2:
    filtro_seg = st.selectbox("Segmento", ["Todos", "business", "leisure", "familia"])

if query:
    clientes_filtrados = store.buscar_clientes(query)
else:
    clientes_filtrados = clientes

if filtro_seg != "Todos":
    clientes_filtrados = [c for c in clientes_filtrados if c.segmento == filtro_seg]

# ---------- Tabla ----------
df_c = pd.DataFrame([
    {
        "ID": c.id,
        "Nombre": c.nombre,
        "Email": c.email,
        "País": c.pais,
        "Segmento": c.segmento.capitalize(),
        "Registro": c.fecha_registro,
    }
    for c in clientes_filtrados
])

st.dataframe(df_c, use_container_width=True, hide_index=True)
st.caption(f"{len(clientes_filtrados)} clientes encontrados.")

st.divider()

# ---------- Ficha de cliente ----------
st.subheader("Ficha de cliente")

cliente_opts = {f"{c.nombre} (#{c.id})": c for c in clientes}
sel_label = st.selectbox("Seleccionar cliente", list(cliente_opts.keys()))
cliente = cliente_opts[sel_label]

col_info, col_stats = st.columns([2, 1])

with col_info:
    st.markdown(f"""
**Nombre:** {cliente.nombre}
**Email:** {cliente.email}
**País:** {cliente.pais}
**Segmento:** {cliente.segmento.capitalize()}
**Fecha de registro:** {cliente.fecha_registro}
""")

reservas_cliente = store.get_reservas_cliente(cliente.id)
with col_stats:
    n_total = len(reservas_cliente)
    n_conf = sum(1 for r in reservas_cliente if r.estado in ("confirmada", "checkout"))
    ingresos_gen = sum(
        r.tarifa_aplicada * (r.fecha_checkout - r.fecha_checkin).days
        for r in reservas_cliente
        if r.estado in ("confirmada", "checkout")
    )
    st.metric("Total reservas", n_total)
    st.metric("Reservas activas/completadas", n_conf)
    st.metric("Ingresos generados (COP)", f"${ingresos_gen:,.0f}")

# ---------- Historial de reservas ----------
if reservas_cliente:
    st.markdown("##### Historial de reservas")
    habs_df = pd.DataFrame([
        {"habitacion_id": h.id, "hab_label": f"Hab {h.id} — {h.tipo.capitalize()}"}
        for h in habitaciones
    ])
    df_hist = pd.DataFrame([
        {
            "ID": r.id,
            "habitacion_id": r.habitacion_id,
            "Check-in": r.fecha_checkin,
            "Check-out": r.fecha_checkout,
            "Noches": (r.fecha_checkout - r.fecha_checkin).days,
            "Canal": r.canal,
            "Tarifa/noche (COP)": r.tarifa_aplicada,
            "Estado": r.estado,
        }
        for r in reservas_cliente
    ])
    df_hist = df_hist.merge(habs_df, on="habitacion_id", how="left")
    df_hist = df_hist.rename(columns={"hab_label": "Habitación"}).drop(columns="habitacion_id")
    st.dataframe(df_hist, use_container_width=True, hide_index=True)
else:
    st.info("Este cliente no tiene reservas registradas.")

st.divider()

# ---------- Recomendaciones ----------
st.subheader("Recomendaciones IA")

col_rec, col_cs = st.columns(2)

with col_rec:
    st.markdown("##### Habitaciones recomendadas")
    num_h = st.number_input("Número de huéspedes (para próxima reserva)", 1, 4, 1)

    cliente_dict = {
        "id": cliente.id,
        "nombre": cliente.nombre,
        "segmento": cliente.segmento,
        "pais": cliente.pais,
    }
    habs_disponibles = [
        {
            "id": h.id,
            "tipo": h.tipo,
            "capacidad": h.capacidad,
            "tarifa_base": h.tarifa_base,
            "piso": h.piso,
            "amenidades": h.amenidades,
        }
        for h in habitaciones
    ]
    recomendadas = rec.recomendar_habitacion(cliente_dict, habs_disponibles, num_huespedes=int(num_h))

    for i, hab in enumerate(recomendadas[:4], 1):
        if hab.get("score", -999) < 0:
            continue
        with st.container():
            st.markdown(
                f"**#{i} · Hab {hab['id']} — {hab['tipo'].capitalize()}, "
                f"piso {hab['piso']}** · ${hab['tarifa_base']:,.0f}/noche"
            )
            st.caption("  ·  ".join(hab.get("razones", [])))
            st.progress(min(1.0, hab["score"] / 12.0), text=f"Score: {hab['score']:.1f}")

with col_cs:
    st.markdown("##### Servicios adicionales sugeridos (cross-sell)")
    st.caption(f"Basado en perfil **{cliente.segmento}**")

    reserva_ref = reservas_cliente[0] if reservas_cliente else {}
    reserva_dict = (
        {"canal": reserva_ref.canal, "tarifa_aplicada": reserva_ref.tarifa_aplicada}
        if reservas_cliente else {}
    )
    servicios = rec.cross_sell(cliente_dict, reserva_dict)

    for srv in servicios:
        st.markdown(
            f"{srv['icono']} **{srv['servicio']}** — ${srv['precio']:,.0f} COP"
        )
