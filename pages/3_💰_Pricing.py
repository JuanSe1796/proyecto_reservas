from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

from core.forecast import DemandForecaster
from core.pricing import PricingEngine
from data import store

st.set_page_config(page_title="Pricing — ReservasIA", page_icon="💰", layout="wide")

st.title("💰 Pricing Dinámico")
st.caption("Motor de precios explicable — muestra exactamente por qué se sugiere cada tarifa.")

pricing = PricingEngine()
habitaciones = store.get_habitaciones()
eventos = store.get_eventos()

# ---------- Selector ----------
col1, col2, col3 = st.columns(3)
with col1:
    habs_opts = {
        f"Hab {h.id} — {h.tipo.capitalize()}, piso {h.piso} (base ${h.tarifa_base:,.0f})": h
        for h in habitaciones
    }
    hab_label = st.selectbox("Habitación", list(habs_opts.keys()))
    hab = habs_opts[hab_label]

with col2:
    fecha_sel = st.date_input(
        "Fecha de análisis",
        value=date.today() + timedelta(days=7),
        min_value=date.today(),
    )

with col3:
    lead_time = st.number_input(
        "Lead time (días anticipación)",
        min_value=0,
        max_value=120,
        value=7,
        help="Días desde hoy hasta el check-in",
    )

# Ocupación proyectada — usar forecast si está disponible, sino slider
if "forecaster" in st.session_state and st.session_state.forecaster.entrenado:
    fc = st.session_state.forecaster
    try:
        pred_df = fc.predecir(fecha_sel, dias=1)
        ocu_proj = float(pred_df.iloc[0]["ocupacion_proyectada"])
    except Exception:
        ocu_proj = 0.6
    st.info(f"📈 Ocupación proyectada por el modelo: **{ocu_proj*100:.0f}%**")
else:
    ocu_proj = st.slider(
        "Ocupación proyectada (%)",
        0, 100, 65,
        help="Carga el forecast en la página Forecast para automatizar este valor.",
    ) / 100.0

# Eventos activos en la fecha
eventos_fecha = [
    {"fecha_inicio": e.fecha_inicio, "fecha_fin": e.fecha_fin,
     "nombre": e.nombre, "factor_impacto": e.factor_impacto}
    for e in eventos
    if e.fecha_inicio <= fecha_sel <= e.fecha_fin
]

hab_dict = {"tarifa_base": hab.tarifa_base, "tipo": hab.tipo}
resultado = pricing.sugerir_tarifa(
    habitacion=hab_dict,
    fecha=fecha_sel,
    ocupacion_proyectada=ocu_proj,
    eventos=eventos_fecha,
    lead_time_dias=lead_time,
)

st.divider()

# ---------- Money shot: descomposición ----------
st.subheader("Descomposición de factores de precio")

col_res1, col_res2, col_res3 = st.columns(3)
col_res1.metric("Tarifa base", f"${resultado['tarifa_base']:,.0f}")
col_res2.metric(
    "Factor total aplicado",
    f"×{resultado['factor_total']:.3f}",
    delta=f"{(resultado['factor_total']-1)*100:+.1f}% vs base",
)
col_res3.metric(
    "Tarifa sugerida",
    f"${resultado['tarifa_sugerida']:,.0f}",
    delta=f"${resultado['tarifa_sugerida']-resultado['tarifa_base']:+,.0f}",
)

st.markdown("#### ¿Por qué este precio?")

factores = resultado["factores"]
if factores:
    # Tabla explicativa
    df_fact = pd.DataFrame(factores)
    df_fact["Factor"] = df_fact["factor"].apply(lambda f: f"×{f:.2f}")
    df_fact["Impacto"] = df_fact["factor"].apply(
        lambda f: "🔺 Sube" if f > 1 else ("🔻 Baja" if f < 1 else "— Neutro")
    )
    st.dataframe(
        df_fact[["nombre", "Factor", "Impacto", "motivo"]].rename(columns={
            "nombre": "Factor de ajuste",
            "motivo": "Razón",
        }),
        use_container_width=True,
        hide_index=True,
    )

    # Gráfico waterfall
    waterfall_data = []
    acum = resultado["tarifa_base"]
    waterfall_data.append({
        "etapa": "Tarifa base",
        "inicio": 0,
        "fin": acum,
        "tipo": "base",
    })
    for f in factores:
        delta = acum * f["factor"] - acum
        waterfall_data.append({
            "etapa": f["nombre"],
            "inicio": acum if delta >= 0 else acum + delta,
            "fin": acum + delta if delta >= 0 else acum,
            "tipo": "sube" if delta >= 0 else "baja",
        })
        acum += delta
    waterfall_data.append({"etapa": "Tarifa sugerida", "inicio": 0, "fin": acum, "tipo": "total"})

    df_wf = pd.DataFrame(waterfall_data)
    color_scale = alt.Scale(
        domain=["base", "sube", "baja", "total"],
        range=["#636363", "#1a9641", "#d7191c", "#2c7bb6"],
    )
    chart_wf = (
        alt.Chart(df_wf)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("etapa:O", sort=None, title="", axis=alt.Axis(labelAngle=-30)),
            y=alt.Y("inicio:Q", title="COP"),
            y2=alt.Y2("fin:Q"),
            color=alt.Color("tipo:N", scale=color_scale, legend=None),
            tooltip=[
                alt.Tooltip("etapa:O", title="Factor"),
                alt.Tooltip("fin:Q", title="Valor (COP)", format=",.0f"),
            ],
        )
        .properties(height=320, title="Waterfall de precio")
    )
    st.altair_chart(chart_wf, use_container_width=True)

else:
    st.info("Sin factores de ajuste para esta combinación.")

st.divider()

# ---------- Rango de precios para próximos días ----------
st.subheader("Previsión de precios — próximos 14 días")

if "forecaster" in st.session_state and st.session_state.forecaster.entrenado:
    fc = st.session_state.forecaster
    try:
        pred_df14 = fc.predecir(date.today(), dias=14)
    except Exception:
        pred_df14 = None
else:
    pred_df14 = None

eventos_list = [
    {"fecha_inicio": e.fecha_inicio, "fecha_fin": e.fecha_fin,
     "nombre": e.nombre, "factor_impacto": e.factor_impacto}
    for e in eventos
]
rango = pricing.rango_tarifas(
    habitacion=hab_dict,
    fecha_inicio=date.today(),
    fecha_fin=date.today() + timedelta(days=14),
    forecast_df=pred_df14,
    eventos=eventos_list,
)
df_rango = pd.DataFrame(rango)
df_rango["fecha"] = pd.to_datetime(df_rango["fecha"])
df_rango["dia"] = df_rango["fecha"].dt.strftime("%a %d/%m")

chart_rango = (
    alt.Chart(df_rango)
    .mark_line(point=True, color="#2c7bb6", strokeWidth=2)
    .encode(
        x=alt.X("dia:O", sort=None, title="Fecha"),
        y=alt.Y("tarifa_sugerida:Q", title="Tarifa sugerida (COP)", scale=alt.Scale(zero=False)),
        tooltip=[
            alt.Tooltip("dia:O", title="Fecha"),
            alt.Tooltip("tarifa_sugerida:Q", title="Tarifa (COP)", format=",.0f"),
            alt.Tooltip("factor_total:Q", title="Factor total", format=".3f"),
        ],
    )
    .properties(height=260)
)
st.altair_chart(chart_rango, use_container_width=True)

st.dataframe(
    df_rango[["dia", "tarifa_base", "tarifa_sugerida", "factor_total"]].rename(columns={
        "dia": "Fecha",
        "tarifa_base": "Base (COP)",
        "tarifa_sugerida": "Sugerida (COP)",
        "factor_total": "Factor",
    }),
    use_container_width=True,
    hide_index=True,
)
