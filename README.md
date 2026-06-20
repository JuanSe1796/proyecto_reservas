# ReservasIA — MVP Sistema de Gestión de Reservas Inteligente

> Prototipo funcional para demostración de capacidades de IA aplicadas a hotelería.
> Datos 100% sintéticos. Sin autenticación ni persistencia multiusuario.

---

## Cómo correr

```bash
pip install -r requirements.txt
python -m data.generate_synthetic   # genera reservas.db (18 meses de historial)
streamlit run app.py
```

La primera vez que abres la app, si `reservas.db` no existe, el generador corre automáticamente.

**Python 3.11+ requerido.**

---

## Estructura

```
reservas-ia-mvp/
├── app.py                     # Entry point Streamlit
├── pages/
│   ├── 1_📊_Dashboard.py      # KPIs + gráficos Altair
│   ├── 2_📅_Reservas.py       # CRUD + sugerencia de tarifa al crear
│   ├── 3_💰_Pricing.py        # Descomposición explicable de factores
│   ├── 4_📈_Forecast.py       # LightGBM + gráfico con banda de intervalo
│   └── 5_👤_Clientes.py       # Fichas + recomendador por segmento
├── core/                      # Capa IA — sin imports de UI, extraíble a FastAPI
│   ├── pricing.py             # PricingEngine (reglas explicables)
│   ├── forecast.py            # DemandForecaster (LightGBM)
│   └── recommender.py         # Recommender v1 (reglas por segmento)
├── data/
│   ├── models.py              # Dataclasses + esquema SQL
│   ├── store.py               # CRUD sobre SQLite
│   └── generate_synthetic.py  # Generador reproducible (seed=42)
└── requirements.txt
```

---

## Qué está implementado

| Módulo | Estado | Detalle |
|--------|--------|---------|
| Generador sintético | ✅ Completo | 18 meses, señal estacional, eventos, ~200 clientes, 8 habs |
| Dashboard | ✅ Completo | KPIs + 3 gráficos Altair (ocupación/mes, mix canal, tipo hab) |
| Gestión de reservas | ✅ Completo | Tabla filtrable, crear/cancelar, validación de solapamiento |
| Pricing dinámico | ✅ Completo | Motor explicable con waterfall y tabla de factores |
| Forecast LightGBM | ✅ Completo | Ocupación a 90 días, banda de intervalo, WMAPE honesto |
| Recomendador v1 | ✅ Completo | Reglas por segmento (business/leisure/familia) + cross-sell |
| Sugerencia de tarifa en reserva | ✅ Completo | Precio sugerido al seleccionar hab + fecha |

---

## Qué faltaría para producción

### Arquitectura
- **Backend FastAPI** — los módulos en `core/` están diseñados para extraerse tal cual como microservicio REST. Sin cambios de lógica.
- **Frontend React** — reemplazar Streamlit por una SPA con componentes reutilizables, calendario drag-and-drop, y gráficos interactivos.
- **PostgreSQL en Cloud Run** — SQLite no escala. Migrar a Postgres con conexión pooling (pg_bouncer o asyncpg).
- **Redis** — caché de predicciones del forecaster y resultados de pricing para latencia sub-100ms.

### Seguridad y acceso
- **Autenticación** — JWT + OAuth2 (Google Workspace para hoteles corporativos).
- **Roles** — Recepcionista, Revenue Manager, Administrador con permisos distintos.
- **Auditoría** — log de cambios en reservas con usuario + timestamp.

### IA (siguientes versiones)
- **Recomendador v2** — filtrado colaborativo (matrix factorization) cuando haya suficiente historial de interacciones por usuario.
- **Forecaster mejorado** — ensemble LightGBM + Prophet, horizonte a 12 meses, variables exógenas reales (eventos del calendario local, clima, ferias).
- **Pricing con RL** — agente de Reinforcement Learning que optimice RevPAR considerando elasticidad precio-demanda real.
- **Detección de anomalías** — alertas automáticas si la tasa de cancelación o el ADR se desvían del forecast.

### Integraciones
- **Channel Manager** — API con Booking.com y Airbnb para sincronizar disponibilidad y tarifas en tiempo real.
- **PMS existente** — conector para importar historial desde Opera, Cloudbeds u otros PMS establecidos.
- **Pasarela de pago** — integración con Wompi / Stripe para cobro en reservas directas.

### Operaciones
- **CI/CD** — GitHub Actions con tests automáticos, deploy a Cloud Run en merge a main.
- **Observabilidad** — métricas de negocio en Grafana (RevPAR, WMAPE del forecast), alertas en PagerDuty.
- **Concurrencia real** — locks optimistas en reservas para evitar overbooking bajo carga.
