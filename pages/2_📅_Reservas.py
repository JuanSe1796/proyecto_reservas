from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core.pricing import PricingEngine
from data import store

st.set_page_config(page_title="Reservas — ReservasIA", page_icon="📅", layout="wide")

st.title("📅 Gestión de Reservas")

pricing = PricingEngine()

# ---------- Filtros y tabla ----------
st.subheader("Reservas existentes")

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    filtro_estado = st.selectbox(
        "Estado", ["Todos", "confirmada", "cancelada", "checkout"]
    )
with col_f2:
    filtro_texto = st.text_input("Buscar cliente (nombre / email)", "")
with col_f3:
    filtro_canal = st.selectbox("Canal", ["Todos", "directo", "booking", "airbnb"])

df = store.get_reservas_df()
clientes = store.get_clientes()
habitaciones = store.get_habitaciones()

clientes_df = pd.DataFrame([{"cliente_id": c.id, "nombre": c.nombre, "email": c.email} for c in clientes])
habs_df = pd.DataFrame([
    {"habitacion_id": h.id, "hab_label": f"Hab {h.id} — {h.tipo.capitalize()} (piso {h.piso})"}
    for h in habitaciones
])

if not df.empty:
    df_show = df.merge(clientes_df, on="cliente_id", how="left")
    df_show = df_show.merge(habs_df, on="habitacion_id", how="left")

    if filtro_estado != "Todos":
        df_show = df_show[df_show["estado"] == filtro_estado]
    if filtro_canal != "Todos":
        df_show = df_show[df_show["canal"] == filtro_canal]
    if filtro_texto:
        mask = (
            df_show["nombre"].str.contains(filtro_texto, case=False, na=False)
            | df_show["email"].str.contains(filtro_texto, case=False, na=False)
        )
        df_show = df_show[mask]

    df_show = df_show.sort_values("fecha_checkin", ascending=False)

    st.dataframe(
        df_show[[
            "id", "nombre", "hab_label", "fecha_checkin", "fecha_checkout",
            "num_huespedes", "canal", "tarifa_aplicada", "estado",
        ]].rename(columns={
            "id": "ID", "nombre": "Cliente", "hab_label": "Habitación",
            "fecha_checkin": "Check-in", "fecha_checkout": "Check-out",
            "num_huespedes": "Huéspedes", "canal": "Canal",
            "tarifa_aplicada": "Tarifa/noche (COP)", "estado": "Estado",
        }),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("Sin reservas registradas.")

st.divider()

# ---------- Acciones sobre reserva ----------
with st.expander("✏️ Cancelar / modificar estado de reserva"):
    reserva_id_mod = st.number_input("ID de reserva", min_value=1, step=1, value=1)
    nuevo_estado = st.selectbox("Nuevo estado", ["confirmada", "cancelada", "checkout"])
    if st.button("Actualizar estado", type="secondary"):
        r = store.get_reserva(int(reserva_id_mod))
        if r:
            store.update_reserva_estado(r.id, nuevo_estado)
            st.success(f"Reserva #{r.id} actualizada a '{nuevo_estado}'.")
            st.rerun()
        else:
            st.error("Reserva no encontrada.")

st.divider()

# ---------- Nueva reserva ----------
st.subheader("➕ Nueva reserva")

with st.form("form_nueva_reserva"):
    col1, col2 = st.columns(2)

    with col1:
        cliente_opts = {f"{c.nombre} (#{c.id})": c.id for c in clientes}
        cliente_sel = st.selectbox("Cliente", list(cliente_opts.keys()))
        cliente_id = cliente_opts[cliente_sel]

        checkin = st.date_input("Check-in", value=date.today() + timedelta(days=3), min_value=date.today())
        checkout = st.date_input("Check-out", value=date.today() + timedelta(days=5), min_value=date.today() + timedelta(days=1))
        num_hues = st.number_input("Número de huéspedes", min_value=1, max_value=4, value=1)

    with col2:
        habs_opts = {
            f"Hab {h.id} — {h.tipo.capitalize()}, piso {h.piso}, {h.capacidad} pers. — ${h.tarifa_base:,.0f}/noche": h.id
            for h in habitaciones
        }
        hab_sel_label = st.selectbox("Habitación", list(habs_opts.keys()))
        hab_id = habs_opts[hab_sel_label]
        hab_obj = next(h for h in habitaciones if h.id == hab_id)

        canal = st.selectbox("Canal", ["directo", "booking", "airbnb"])
        lead = (checkin - date.today()).days

        # Sugerencia de precio automática
        eventos = [
            {
                "fecha_inicio": e.fecha_inicio,
                "fecha_fin": e.fecha_fin,
                "nombre": e.nombre,
                "factor_impacto": e.factor_impacto,
            }
            for e in store.get_eventos_para_fecha(checkin)
        ]
        precio_sugerido_dict = pricing.sugerir_tarifa(
            habitacion={"tarifa_base": hab_obj.tarifa_base, "tipo": hab_obj.tipo},
            fecha=checkin,
            ocupacion_proyectada=0.6,  # fallback sin forecast en el form
            eventos=eventos,
            lead_time_dias=lead,
        )
        precio_sugerido = precio_sugerido_dict["tarifa_sugerida"]

        st.info(f"💡 Tarifa sugerida por IA: **${precio_sugerido:,.0f} COP/noche**")
        tarifa = st.number_input(
            "Tarifa aplicada (COP/noche)",
            min_value=50_000,
            max_value=2_000_000,
            value=int(precio_sugerido),
            step=5_000,
        )

    submitted = st.form_submit_button("Crear reserva", type="primary")

if submitted:
    if checkout <= checkin:
        st.error("La fecha de check-out debe ser posterior al check-in.")
    elif num_hues > hab_obj.capacidad:
        st.error(f"La habitación {hab_id} tiene capacidad máxima de {hab_obj.capacidad} personas.")
    elif store.hay_solapamiento(hab_id, checkin, checkout):
        st.error(f"La habitación {hab_id} ya tiene una reserva confirmada en ese período.")
    else:
        from data.models import Reserva
        nueva = Reserva(
            id=0,
            cliente_id=cliente_id,
            habitacion_id=hab_id,
            fecha_checkin=checkin,
            fecha_checkout=checkout,
            fecha_creacion=date.today(),
            num_huespedes=num_hues,
            canal=canal,
            tarifa_aplicada=float(tarifa),
            estado="confirmada",
            lead_time_dias=lead,
        )
        new_id = store.insert_reserva(nueva)
        st.success(f"✅ Reserva #{new_id} creada exitosamente. Tarifa: ${tarifa:,.0f} COP/noche.")
        st.rerun()
