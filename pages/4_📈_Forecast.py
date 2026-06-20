from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from core.forecast import DemandForecaster
from data import store

st.set_page_config(page_title="Forecast — ReservasIA", page_icon="📈", layout="wide")

st.title("📈 Forecast de Demanda")
st.caption("LightGBM entrenado sobre 18 meses de historial con estacionalidad mensual y semanal.")


def _get_forecaster() -> DemandForecaster:
    if "forecaster" not in st.session_state:
        st.session_state.forecaster = DemandForecaster()
    return st.session_state.forecaster


def entrenar_modelo():
    fc = _get_forecaster()
    reservas_df = store.get_reservas_df()
    eventos = store.get_eventos()
    eventos_df = pd.DataFrame([
        {
            "fecha_inicio": pd.Timestamp(e.fecha_inicio),
            "fecha_fin": pd.Timestamp(e.fecha_fin),
            "nombre": e.nombre,
            "factor_impacto": e.factor_impacto,
        }
        for e in eventos
    ])
    with st.spinner("Entrenando modelo LightGBM…"):
        metricas = fc.entrenar(reservas_df, eventos_df if not eventos_df.empty else None)
    return metricas


# ---------- Entrenamiento ----------
fc = _get_forecaster()

col_btn, col_met = st.columns([1, 3])
with col_btn:
    if st.button("🔄 Entrenar / Reentrenar modelo", type="primary"):
        metricas = entrenar_modelo()
        st.session_state["metricas_fc"] = metricas
        st.success("Modelo entrenado.")

if not fc.entrenado:
    st.info("El modelo no está entrenado. Pulsa **Entrenar modelo** para comenzar.")
    if st.button("Entrenar ahora", key="train_auto"):
        metricas = entrenar_modelo()
        st.session_state["metricas_fc"] = metricas
        st.rerun()
    st.stop()

metricas = st.session_state.get("metricas_fc", fc.metricas)
with col_met:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("MAE", f"{metricas.get('MAE', '—')}", help="Error absoluto medio (ocupación 0–1)")
    m2.metric("WMAPE", f"{metricas.get('WMAPE', '—')}%", help="Weighted Mean Absolute Percentage Error")
    m3.metric("Train samples", metricas.get("n_train", "—"))
    m4.metric("Test samples", metricas.get("n_test", "—"))

st.divider()

# ---------- Predicción ----------
st.subheader("Ocupación proyectada — próximos 90 días")

dias_pred = st.slider("Horizonte de predicción (días)", 30, 180, 90, step=15)

eventos = store.get_eventos()
eventos_df_pred = pd.DataFrame([
    {
        "fecha_inicio": pd.Timestamp(e.fecha_inicio),
        "fecha_fin": pd.Timestamp(e.fecha_fin),
        "nombre": e.nombre,
        "factor_impacto": e.factor_impacto,
    }
    for e in eventos
]) if eventos else None

try:
    pred_df = fc.predecir(date.today(), dias=dias_pred, eventos_df=eventos_df_pred)
except Exception as e:
    st.error(f"Error al predecir: {e}")
    st.stop()

pred_df["mes"] = pred_df["fecha"].dt.strftime("%b %Y")
pred_df["ocu_pct"] = pred_df["ocupacion_proyectada"] * 100
pred_df["inf_pct"] = pred_df["intervalo_inf"] * 100
pred_df["sup_pct"] = pred_df["intervalo_sup"] * 100

# Banda de intervalo
banda = (
    alt.Chart(pred_df)
    .mark_area(opacity=0.18, color="#2c7bb6")
    .encode(
        x=alt.X("fecha:T", title="Fecha"),
        y=alt.Y("inf_pct:Q", title="Ocupación proyectada (%)"),
        y2=alt.Y2("sup_pct:Q"),
    )
)

linea = (
    alt.Chart(pred_df)
    .mark_line(color="#2c7bb6", strokeWidth=2)
    .encode(
        x=alt.X("fecha:T", title="Fecha"),
        y=alt.Y("ocu_pct:Q", scale=alt.Scale(domain=[0, 100])),
        tooltip=[
            alt.Tooltip("fecha:T", title="Fecha", format="%d %b %Y"),
            alt.Tooltip("ocu_pct:Q", title="Ocupación proyectada (%)", format=".1f"),
            alt.Tooltip("reservas_estimadas:Q", title="Reservas estimadas", format=".1f"),
        ],
    )
)

# Línea de 80% referencia
ref = (
    alt.Chart(pd.DataFrame({"y": [80]}))
    .mark_rule(color="#e6a817", strokeDash=[6, 3], opacity=0.7)
    .encode(y="y:Q")
)

chart = (banda + linea + ref).properties(height=380, title="Forecast de ocupación (banda = ±7 pp)")
st.altair_chart(chart, use_container_width=True)
st.caption("Línea amarilla punteada: umbral 80% (zona de pricing agresivo).")

# ---------- Resumen por mes ----------
st.subheader("Resumen mensual")
mes_resumen = (
    pred_df.groupby("mes")["ocu_pct"]
    .agg(["mean", "max", "min"])
    .reset_index()
    .rename(columns={"mes": "Mes", "mean": "Media (%)", "max": "Máx (%)", "min": "Mín (%)"})
)
mes_resumen["Media (%)"] = mes_resumen["Media (%)"].round(1)
mes_resumen["Máx (%)"] = mes_resumen["Máx (%)"].round(1)
mes_resumen["Mín (%)"] = mes_resumen["Mín (%)"].round(1)
st.dataframe(mes_resumen, use_container_width=True, hide_index=True)

# ---------- Eventos próximos ----------
eventos_fut = [e for e in eventos if e.fecha_fin >= date.today()]
if eventos_fut:
    st.subheader("Eventos contemplados en el forecast")
    df_ev = pd.DataFrame([
        {
            "Nombre": e.nombre,
            "Inicio": e.fecha_inicio,
            "Fin": e.fecha_fin,
            "Factor impacto": f"×{e.factor_impacto}",
        }
        for e in eventos_fut
    ])
    st.dataframe(df_ev, use_container_width=True, hide_index=True)
