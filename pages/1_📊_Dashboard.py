from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from data import store

st.set_page_config(page_title="Dashboard — ReservasIA", page_icon="📊", layout="wide")

st.title("📊 Dashboard")
st.caption(f"Vista general del hotel · {date.today().strftime('%d %b %Y')}")

hoy = date.today()

# ---------- KPIs ----------
kpis = store.get_kpis(hoy)

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Ocupación actual",
    f"{kpis['ocupacion_pct']}%",
    f"{kpis['habitaciones_ocupadas']}/{kpis['total_habitaciones']} habitaciones",
)
col2.metric(
    "Ingresos del mes",
    f"${kpis['ingresos_mes']:,.0f}",
    help="COP — reservas activas y con checkout este mes",
)
col3.metric(
    "ADR (tarifa media)",
    f"${kpis['adr']:,.0f}",
    help="Average Daily Rate — promedio de tarifa aplicada este mes",
)
col4.metric(
    "Tasa de cancelación",
    f"{kpis['tasa_cancelacion']}%",
    help="Reservas canceladas / total reservas del mes",
    delta=None,
)

st.divider()

# ---------- Datos para gráficos ----------
df = store.get_reservas_df()
if df.empty:
    st.warning("Sin datos de reservas disponibles.")
    st.stop()

df_act = df[df["estado"].isin(["confirmada", "checkout"])].copy()
df_act["mes"] = df_act["fecha_checkin"].dt.to_period("M").dt.to_timestamp()
df_act["anio_mes"] = df_act["fecha_checkin"].dt.strftime("%Y-%m")

# ---------- Gráfico 1: Ocupación por mes ----------
# Calculamos noches-habitación por mes
df_act["noches"] = (df_act["fecha_checkout"] - df_act["fecha_checkin"]).dt.days
df_act["noches"] = df_act["noches"].clip(0)

ocu_mes = (
    df_act.groupby("anio_mes")["noches"].sum().reset_index()
)
ocu_mes.columns = ["mes", "noches_total"]
# dias por mes × total habitaciones
ocu_mes["dias_mes"] = ocu_mes["mes"].apply(lambda m: pd.Period(m, freq="M").days_in_month)
ocu_mes["ocupacion_pct"] = (ocu_mes["noches_total"] / (ocu_mes["dias_mes"] * store.get_kpis(hoy)["total_habitaciones"]) * 100).clip(0, 100)

chart_ocu = (
    alt.Chart(ocu_mes)
    .mark_bar(color="#2c7bb6", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
    .encode(
        x=alt.X("mes:O", title="Mes", sort=None, axis=alt.Axis(labelAngle=-45)),
        y=alt.Y("ocupacion_pct:Q", title="Ocupación (%)", scale=alt.Scale(domain=[0, 100])),
        tooltip=[
            alt.Tooltip("mes:O", title="Mes"),
            alt.Tooltip("ocupacion_pct:Q", title="Ocupación %", format=".1f"),
            alt.Tooltip("noches_total:Q", title="Noches vendidas"),
        ],
    )
    .properties(height=300, title="Ocupación mensual (%)")
)

# ---------- Gráfico 2: Ingresos por canal ----------
df_act["ingresos_noche"] = df_act["tarifa_aplicada"] * df_act["noches"]
ing_canal = df_act.groupby("canal")["ingresos_noche"].sum().reset_index()
ing_canal.columns = ["canal", "ingresos"]
ing_canal["ingresos_M"] = ing_canal["ingresos"] / 1_000_000

chart_canal = (
    alt.Chart(ing_canal)
    .mark_arc(innerRadius=55)
    .encode(
        theta=alt.Theta("ingresos:Q"),
        color=alt.Color(
            "canal:N",
            scale=alt.Scale(
                domain=["directo", "booking", "airbnb"],
                range=["#2c7bb6", "#1a9641", "#d7191c"],
            ),
            legend=alt.Legend(title="Canal"),
        ),
        tooltip=[
            alt.Tooltip("canal:N", title="Canal"),
            alt.Tooltip("ingresos:Q", title="Ingresos (COP)", format=",.0f"),
        ],
    )
    .properties(height=300, title="Mix de ingresos por canal")
)

# ---------- Gráfico 3: Mix de habitaciones ----------
hab_mix = df_act.groupby("habitacion_id").size().reset_index(name="n_reservas")
habs = pd.DataFrame([
    {"habitacion_id": h.id, "tipo": h.tipo} for h in store.get_habitaciones()
])
hab_mix = hab_mix.merge(habs, on="habitacion_id")
tipo_mix = hab_mix.groupby("tipo")["n_reservas"].sum().reset_index()

chart_mix = (
    alt.Chart(tipo_mix)
    .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
    .encode(
        x=alt.X("tipo:N", title="Tipo de habitación"),
        y=alt.Y("n_reservas:Q", title="Reservas"),
        color=alt.Color("tipo:N", scale=alt.Scale(scheme="tableau10"), legend=None),
        tooltip=["tipo:N", "n_reservas:Q"],
    )
    .properties(height=300, title="Reservas por tipo de habitación")
)

col_g1, col_g2 = st.columns([3, 2])
with col_g1:
    st.altair_chart(chart_ocu, use_container_width=True)
with col_g2:
    st.altair_chart(chart_canal, use_container_width=True)

st.altair_chart(chart_mix, use_container_width=True)

# ---------- Tabla reservas recientes ----------
st.subheader("Reservas recientes")
df_recientes = df.sort_values("fecha_checkin", ascending=False).head(10).copy()
clientes_df = pd.DataFrame([
    {"cliente_id": c.id, "nombre": c.nombre} for c in store.get_clientes()
])
habs_df = pd.DataFrame([
    {"habitacion_id": h.id, "hab_label": f"Hab {h.id} ({h.tipo})"} for h in store.get_habitaciones()
])
df_recientes = df_recientes.merge(clientes_df, on="cliente_id", how="left")
df_recientes = df_recientes.merge(habs_df, on="habitacion_id", how="left")

st.dataframe(
    df_recientes[[
        "id", "nombre", "hab_label", "fecha_checkin", "fecha_checkout",
        "canal", "tarifa_aplicada", "estado",
    ]].rename(columns={
        "id": "ID", "nombre": "Cliente", "hab_label": "Habitación",
        "fecha_checkin": "Check-in", "fecha_checkout": "Check-out",
        "canal": "Canal", "tarifa_aplicada": "Tarifa/noche (COP)", "estado": "Estado",
    }),
    use_container_width=True,
    hide_index=True,
)
