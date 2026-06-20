"""
DemandForecaster — LightGBM sobre ocupación diaria.
Sin imports de Streamlit ni UI.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

import numpy as np
import pandas as pd

try:
    import holidays as holidays_lib
    _CO_HOLIDAYS = holidays_lib.Colombia()
except ImportError:
    _CO_HOLIDAYS = set()

TOTAL_HABITACIONES = 8


class DemandForecaster:
    def __init__(self, total_habitaciones: int = TOTAL_HABITACIONES):
        self.total_hab = total_habitaciones
        self._model = None
        self._metricas: dict = {}
        self._trained = False

    # ------------------------------------------------------------------
    # Features
    # ------------------------------------------------------------------

    def _build_features(self, df_diario: pd.DataFrame) -> pd.DataFrame:
        df = df_diario.copy()
        df["dow"] = df["fecha"].dt.dayofweek          # 0=lun
        df["mes"] = df["fecha"].dt.month
        df["semana"] = df["fecha"].dt.isocalendar().week.astype(int)
        df["es_finde"] = (df["dow"] >= 4).astype(int)
        df["es_festivo"] = df["fecha"].apply(
            lambda d: 1 if d.date() in _CO_HOLIDAYS else 0
        )

        # Estacionalidad: temporada alta
        df["temp_alta"] = df["mes"].isin([12, 1, 6, 7]).astype(int)
        df["temp_baja"] = df["mes"].isin([2, 8, 11]).astype(int)

        # Señales cíclicas (sin/cos del mes)
        df["mes_sin"] = np.sin(2 * np.pi * df["mes"] / 12)
        df["mes_cos"] = np.cos(2 * np.pi * df["mes"] / 12)
        df["dow_sin"] = np.sin(2 * np.pi * df["dow"] / 7)
        df["dow_cos"] = np.cos(2 * np.pi * df["dow"] / 7)

        # Lags
        for lag in [1, 7, 14]:
            df[f"lag_{lag}"] = df["ocupacion"].shift(lag)

        # Media móvil
        df["ma7"] = df["ocupacion"].shift(1).rolling(7, min_periods=1).mean()

        return df

    def _eventos_flags(
        self, fechas: pd.Series, eventos_df: Optional[pd.DataFrame]
    ) -> pd.Series:
        flags = pd.Series(0.0, index=fechas.index)
        if eventos_df is None or eventos_df.empty:
            return flags
        for _, ev in eventos_df.iterrows():
            mask = (fechas >= ev["fecha_inicio"]) & (fechas <= ev["fecha_fin"])
            flags[mask] = ev.get("factor_impacto", 1.3)
        return flags

    # ------------------------------------------------------------------
    # Construcción de serie diaria desde reservas
    # ------------------------------------------------------------------

    def _reservas_a_diario(
        self, reservas_df: pd.DataFrame, eventos_df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        if reservas_df.empty:
            return pd.DataFrame()

        hoy_ts = pd.Timestamp.now().normalize()
        rdf = reservas_df[
            reservas_df["estado"].isin(["confirmada", "checkout"])
            & (reservas_df["fecha_checkin"] < hoy_ts)  # solo historial pasado
        ].copy()
        fecha_min = rdf["fecha_checkin"].min()
        fecha_max = hoy_ts  # hasta hoy, no fechas futuras

        fechas = pd.date_range(fecha_min, fecha_max - timedelta(days=1), freq="D")
        ocupacion = np.zeros(len(fechas))

        for _, r in rdf.iterrows():
            inicio = r["fecha_checkin"]
            fin = r["fecha_checkout"]
            mask = (fechas >= inicio) & (fechas < fin)
            ocupacion[mask] += 1

        diario = pd.DataFrame({
            "fecha": fechas,
            "ocupacion": (ocupacion / self.total_hab).clip(0, 1),
        })

        if eventos_df is not None and not eventos_df.empty:
            diario["evento_factor"] = self._eventos_flags(diario["fecha"], eventos_df)
        else:
            diario["evento_factor"] = 0.0

        return diario

    # ------------------------------------------------------------------
    # Entrenamiento
    # ------------------------------------------------------------------

    def entrenar(
        self,
        reservas_df: pd.DataFrame,
        eventos_df: Optional[pd.DataFrame] = None,
    ) -> dict:
        import lightgbm as lgb
        from sklearn.metrics import mean_absolute_error
        from sklearn.model_selection import TimeSeriesSplit

        diario = self._reservas_a_diario(reservas_df, eventos_df)
        if diario.empty or len(diario) < 30:
            self._metricas = {"error": "Datos insuficientes para entrenar"}
            return self._metricas

        diario = self._build_features(diario).dropna()

        feature_cols = [
            "dow", "mes", "semana", "es_finde", "es_festivo",
            "temp_alta", "temp_baja",
            "mes_sin", "mes_cos", "dow_sin", "dow_cos",
            "lag_1", "lag_7", "lag_14", "ma7", "evento_factor",
        ]

        X = diario[feature_cols]
        y = diario["ocupacion"].values

        # Validación temporal: últimos 60 días como test
        split = max(int(len(X) * 0.85), len(X) - 60)
        X_train, X_test = X.iloc[:split], X.iloc[split:]
        y_train, y_test = y[:split], y[split:]

        params = {
            "objective": "regression",
            "n_estimators": 300,
            "learning_rate": 0.05,
            "num_leaves": 31,
            "min_child_samples": 10,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "random_state": 42,
            "verbose": -1,
        }

        model = lgb.LGBMRegressor(**params)
        model.fit(
            X_train, y_train,
            eval_set=[(X_test, y_test)],
            callbacks=[lgb.early_stopping(30, verbose=False), lgb.log_evaluation(0)],
        )

        preds_test = model.predict(X_test).clip(0, 1)
        mae = mean_absolute_error(y_test, preds_test)
        # WMAPE: evita división por cero
        wmape = (
            np.sum(np.abs(y_test - preds_test)) / np.sum(np.abs(y_test))
            if np.sum(np.abs(y_test)) > 0 else float("nan")
        )

        self._model = model
        self._feature_cols = feature_cols
        self._diario_hist = diario
        self._trained = True
        self._metricas = {
            "MAE": round(mae, 4),
            "WMAPE": round(wmape * 100, 2),
            "n_train": len(X_train),
            "n_test": len(X_test),
        }
        return self._metricas

    # ------------------------------------------------------------------
    # Predicción
    # ------------------------------------------------------------------

    def predecir(
        self,
        fecha_inicio: date,
        dias: int = 90,
        eventos_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        if not self._trained or self._model is None:
            raise RuntimeError("El modelo no está entrenado. Llama a entrenar() primero.")

        hist = self._diario_hist.set_index("fecha")["ocupacion"]
        # Tabla de referencia histórica: media por (mes, dow) para semilla de lags
        _hist_df = self._diario_hist.copy()
        _hist_df["mes"] = _hist_df["fecha"].dt.month
        _hist_df["dow"] = _hist_df["fecha"].dt.dayofweek
        _hist_ref = _hist_df.groupby(["mes", "dow"])["ocupacion"].mean()

        fechas_pred = pd.date_range(fecha_inicio, periods=dias, freq="D")
        resultados = []
        lag_buffer: dict[pd.Timestamp, float] = {}

        # Semilla de lags: usar historia real reciente si existe, sino media histórica por (mes, dow)
        for i in range(1, 15):
            d = pd.Timestamp(fecha_inicio) - timedelta(days=i)
            if d in hist.index:
                lag_buffer[d] = float(hist[d])
            else:
                # Referencia por estacionalidad
                key = (d.month, d.dayofweek)
                lag_buffer[d] = float(_hist_ref.get(key, hist.mean()))

        for fecha_ts in fechas_pred:
            fecha_d = fecha_ts.date()
            dow = fecha_ts.dayofweek
            mes = fecha_ts.month
            semana = fecha_ts.isocalendar()[1]
            es_finde = int(dow >= 4)
            es_festivo = int(fecha_d in _CO_HOLIDAYS)
            temp_alta = int(mes in (12, 1, 6, 7))
            temp_baja = int(mes in (2, 8, 11))
            mes_sin = np.sin(2 * np.pi * mes / 12)
            mes_cos = np.cos(2 * np.pi * mes / 12)
            dow_sin = np.sin(2 * np.pi * dow / 7)
            dow_cos = np.cos(2 * np.pi * dow / 7)

            def get_lag(n, _ts=fecha_ts):
                d = _ts - timedelta(days=n)
                if d in lag_buffer:
                    return lag_buffer[d]
                # Fallback: referencia estacional por (mes, dow)
                key = (d.month, d.dayofweek)
                return float(_hist_ref.get(key, hist.mean()))

            lag_1  = get_lag(1)
            lag_7  = get_lag(7)
            lag_14 = get_lag(14)
            # ma7 desde lags
            ma7 = np.mean([get_lag(i) for i in range(1, 8)])

            evento_factor = 0.0
            if eventos_df is not None and not eventos_df.empty:
                for _, ev in eventos_df.iterrows():
                    if ev["fecha_inicio"] <= fecha_ts <= ev["fecha_fin"]:
                        evento_factor = ev.get("factor_impacto", 1.3)
                        break

            fila = pd.DataFrame([{
                "dow": dow, "mes": mes, "semana": semana,
                "es_finde": es_finde, "es_festivo": es_festivo,
                "temp_alta": temp_alta, "temp_baja": temp_baja,
                "mes_sin": mes_sin, "mes_cos": mes_cos,
                "dow_sin": dow_sin, "dow_cos": dow_cos,
                "lag_1": lag_1, "lag_7": lag_7, "lag_14": lag_14,
                "ma7": ma7, "evento_factor": evento_factor,
            }])
            pred = float(self._model.predict(fila)[0])
            pred = max(0.0, min(1.0, pred))

            # Intervalo simple: ±std del error histórico (proxy)
            noise = 0.07
            inf = max(0.0, pred - noise)
            sup = min(1.0, pred + noise)

            resultados.append({
                "fecha": fecha_ts,
                "ocupacion_proyectada": round(pred, 4),
                "reservas_estimadas": round(pred * self.total_hab, 1),
                "intervalo_inf": round(inf, 4),
                "intervalo_sup": round(sup, 4),
            })

            lag_buffer[fecha_ts] = pred

        return pd.DataFrame(resultados)

    @property
    def entrenado(self) -> bool:
        return self._trained

    @property
    def metricas(self) -> dict:
        return self._metricas
