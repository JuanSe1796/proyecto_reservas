import streamlit as st

from data import store

st.set_page_config(
    page_title="ReservasIA — Sistema de Gestión Inteligente",
    page_icon="🏨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS mínimo para look profesional
st.markdown("""
<style>
    [data-testid="stSidebarNav"] { padding-top: 1rem; }
    .proto-banner {
        background: #fff3cd;
        border-left: 4px solid #e6a817;
        padding: 0.6rem 1rem;
        border-radius: 4px;
        font-size: 0.85rem;
        color: #856404;
        margin-bottom: 1.5rem;
    }
    .kpi-card {
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 8px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# ---------- Inicialización de datos ----------
if not store.db_exists():
    with st.spinner("Generando base de datos de demostración…"):
        from data.generate_synthetic import generar
        generar()

store.init_db()

# ---------- Landing ----------
st.title("🏨 ReservasIA")
st.subheader("Sistema de Gestión de Reservas con Inteligencia Artificial")

st.markdown("""
<div class="proto-banner">
    ⚠️ <strong>Prototipo de demostración</strong> — Datos sintéticos.
    Sin autenticación ni persistencia multi-usuario.
    Para fines de pitch/evaluación únicamente.
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns([3, 2])

with col1:
    st.markdown("""
### ¿Qué hace este sistema?

**ReservasIA** demuestra cómo aplicar inteligencia artificial al núcleo operativo de un hotel:

- **📊 Dashboard** — KPIs en tiempo real: ocupación, ingresos, ADR, cancelaciones.
- **📅 Reservas** — Gestión completa con sugerencia automática de tarifa al crear cada reserva.
- **💰 Pricing Dinámico** — Motor explicable: muestra *por qué* se sugiere cada precio (ocupación, temporada, día, eventos, lead time).
- **📈 Forecast de Demanda** — LightGBM entrenado sobre 18 meses de historial sintético con estacionalidad real.
- **👤 Clientes** — Fichas con historial y recomendaciones personalizadas por segmento.
""")

with col2:
    st.markdown("### Tecnología")
    st.markdown("""
| Componente | Stack |
|---|---|
| UI | Streamlit + Altair |
| ML / Forecast | LightGBM |
| Pricing | Motor de reglas explicables |
| Recomendador | Reglas v1 por segmento |
| Datos | SQLite (sintéticos) |
| Lenguaje | Python 3.11+ |
""")

st.divider()
st.markdown("""
**Navegación:** usa el menú de la izquierda para explorar cada módulo.
*Tip: empieza por **Dashboard** para ver el estado actual del hotel.*
""")
