"""
PricingEngine — pricing dinámico explicable.
Sin imports de Streamlit ni UI.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

DEFAULT_CONFIG = {
    # Ocupación → factor
    "ocupacion": {
        "alta":   {"umbral": 0.80, "factor": 1.30, "motivo": "Alta demanda esperada"},
        "media":  {"umbral": 0.60, "factor": 1.10, "motivo": "Demanda moderada"},
        "normal": {"umbral": 0.40, "factor": 1.00, "motivo": "Demanda normal"},
        "baja":   {"umbral": 0.00, "factor": 0.85, "motivo": "Demanda baja — se aplica descuento"},
    },
    # Día de semana
    "finde": {
        "dias": [4, 5, 6],  # vie=4, sáb=5, dom=6 (python weekday)
        "factor": 1.20,
    },
    # Estacionalidad por mes
    "temporada": {
        "alta":   {"meses": [12, 1, 6, 7],  "factor": 1.15, "label": "Temporada alta"},
        "baja":   {"meses": [2, 8, 11],     "factor": 0.90, "label": "Temporada baja"},
        "media":  {"meses": [],              "factor": 1.00, "label": "Temporada media"},
    },
    # Lead time
    "lead_time": {
        "last_minute": {"dias_max": 3,  "factor": 1.05, "motivo": "Reserva de último minuto"},
        "early_bird":  {"dias_min": 45, "factor": 0.95, "motivo": "Early bird — anticipo > 45 días"},
    },
    # Clamp global
    "clamp_min": 0.70,
    "clamp_max": 2.00,
}

_MESES_NOMBRE = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
    7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre",
}
_DIAS_NOMBRE = {0: "lunes", 1: "martes", 2: "miércoles", 3: "jueves",
                4: "viernes", 5: "sábado", 6: "domingo"}


class PricingEngine:
    def __init__(self, config: Optional[dict] = None):
        self._cfg = {**DEFAULT_CONFIG, **(config or {})}

    def sugerir_tarifa(
        self,
        habitacion: dict,
        fecha: date,
        ocupacion_proyectada: float,
        eventos: Optional[list[dict]] = None,
        lead_time_dias: Optional[int] = None,
    ) -> dict:
        """
        Devuelve dict con:
          tarifa_base, tarifa_sugerida, factores (lista), factor_total
        """
        tarifa_base = habitacion["tarifa_base"]
        factores = []
        factor_acum = 1.0

        # 1. Factor ocupación
        f_ocu = self._factor_ocupacion(ocupacion_proyectada)
        factores.append(f_ocu)
        factor_acum *= f_ocu["factor"]

        # 2. Factor fin de semana
        f_finde = self._factor_finde(fecha)
        if f_finde:
            factores.append(f_finde)
            factor_acum *= f_finde["factor"]

        # 3. Factor estacionalidad
        f_temp = self._factor_temporada(fecha)
        if f_temp:
            factores.append(f_temp)
            factor_acum *= f_temp["factor"]

        # 4. Factor lead time
        if lead_time_dias is not None:
            f_lead = self._factor_lead_time(lead_time_dias)
            if f_lead:
                factores.append(f_lead)
                factor_acum *= f_lead["factor"]

        # 5. Factor eventos
        if eventos:
            for ev in eventos:
                fi = ev.get("fecha_inicio")
                ff = ev.get("fecha_fin")
                if isinstance(fi, str):
                    from datetime import date as _date
                    fi = _date.fromisoformat(fi)
                    ff = _date.fromisoformat(ff)
                if fi <= fecha <= ff:
                    f_ev = {
                        "nombre": f"Evento: {ev['nombre']}",
                        "factor": ev["factor_impacto"],
                        "motivo": f"Evento local con alta demanda (factor ×{ev['factor_impacto']})",
                    }
                    factores.append(f_ev)
                    factor_acum *= ev["factor_impacto"]

        # Clamp
        clamp_min = self._cfg["clamp_min"]
        clamp_max = self._cfg["clamp_max"]
        factor_acum = max(clamp_min, min(clamp_max, factor_acum))

        tarifa_sugerida = round(tarifa_base * factor_acum, 0)

        return {
            "tarifa_base": tarifa_base,
            "tarifa_sugerida": tarifa_sugerida,
            "factores": factores,
            "factor_total": round(factor_acum, 4),
        }

    # ------------------------------------------------------------------
    # Factores internos
    # ------------------------------------------------------------------

    def _factor_ocupacion(self, ocu: float) -> dict:
        cfg = self._cfg["ocupacion"]
        if ocu >= cfg["alta"]["umbral"]:
            nivel = "alta"
            pct = f"{round(ocu*100)}%"
            return {
                "nombre": f"Ocupación proyectada ({pct})",
                "factor": cfg["alta"]["factor"],
                "motivo": cfg["alta"]["motivo"],
            }
        if ocu >= cfg["media"]["umbral"]:
            pct = f"{round(ocu*100)}%"
            return {
                "nombre": f"Ocupación proyectada ({pct})",
                "factor": cfg["media"]["factor"],
                "motivo": cfg["media"]["motivo"],
            }
        if ocu >= cfg["normal"]["umbral"]:
            pct = f"{round(ocu*100)}%"
            return {
                "nombre": f"Ocupación proyectada ({pct})",
                "factor": cfg["normal"]["factor"],
                "motivo": cfg["normal"]["motivo"],
            }
        pct = f"{round(ocu*100)}%"
        return {
            "nombre": f"Ocupación proyectada ({pct})",
            "factor": cfg["baja"]["factor"],
            "motivo": cfg["baja"]["motivo"],
        }

    def _factor_finde(self, fecha: date) -> Optional[dict]:
        dow = fecha.weekday()
        cfg = self._cfg["finde"]
        if dow in cfg["dias"]:
            return {
                "nombre": f"Fin de semana ({_DIAS_NOMBRE[dow].capitalize()})",
                "factor": cfg["factor"],
                "motivo": "Mayor demanda histórica viernes–sábado–domingo",
            }
        return None

    def _factor_temporada(self, fecha: date) -> Optional[dict]:
        mes = fecha.month
        cfg = self._cfg["temporada"]
        if mes in cfg["alta"]["meses"]:
            return {
                "nombre": f"{cfg['alta']['label']} ({_MESES_NOMBRE[mes].capitalize()})",
                "factor": cfg["alta"]["factor"],
                "motivo": "Estacionalidad — mes de alta demanda",
            }
        if mes in cfg["baja"]["meses"]:
            return {
                "nombre": f"{cfg['baja']['label']} ({_MESES_NOMBRE[mes].capitalize()})",
                "factor": cfg["baja"]["factor"],
                "motivo": "Estacionalidad — mes de baja demanda",
            }
        return None

    def _factor_lead_time(self, lead_time_dias: int) -> Optional[dict]:
        cfg = self._cfg["lead_time"]
        if lead_time_dias <= cfg["last_minute"]["dias_max"]:
            return {
                "nombre": f"Lead time corto ({lead_time_dias} {'día' if lead_time_dias==1 else 'días'})",
                "factor": cfg["last_minute"]["factor"],
                "motivo": cfg["last_minute"]["motivo"],
            }
        if lead_time_dias >= cfg["early_bird"]["dias_min"]:
            return {
                "nombre": f"Early bird ({lead_time_dias} días de anticipación)",
                "factor": cfg["early_bird"]["factor"],
                "motivo": cfg["early_bird"]["motivo"],
            }
        return None

    # ------------------------------------------------------------------
    # Utilidades extra
    # ------------------------------------------------------------------

    def rango_tarifas(
        self,
        habitacion: dict,
        fecha_inicio: date,
        fecha_fin: date,
        forecast_df,
        eventos: Optional[list[dict]] = None,
    ) -> list[dict]:
        """Devuelve la tarifa sugerida para cada día en el rango."""
        import pandas as pd

        resultados = []
        for d in pd.date_range(fecha_inicio, fecha_fin - pd.Timedelta(days=1), freq="D"):
            fecha = d.date()
            ocu = 0.5  # fallback si no hay forecast
            if forecast_df is not None and not forecast_df.empty:
                row = forecast_df[forecast_df["fecha"].dt.date == fecha]
                if not row.empty:
                    ocu = float(row.iloc[0]["ocupacion_proyectada"])
            r = self.sugerir_tarifa(habitacion, fecha, ocu, eventos)
            r["fecha"] = fecha
            resultados.append(r)
        return resultados
