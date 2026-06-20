"""
Recommender v1 — basado en reglas por segmento.
Declarado explícitamente como v1: no hay datos suficientes para colaborativo.
Sin imports de Streamlit ni UI.
"""

from __future__ import annotations

from typing import Optional

CROSS_SELL_CATALOG: dict[str, list[dict]] = {
    "business": [
        {"servicio": "Late checkout (hasta 15:00)", "precio": 80_000, "icono": "🕒"},
        {"servicio": "Parking cubierto", "precio": 35_000, "icono": "🚗"},
        {"servicio": "Desayuno express (6–7 AM)", "precio": 45_000, "icono": "☕"},
        {"servicio": "Sala de reuniones (hora)", "precio": 120_000, "icono": "💼"},
        {"servicio": "Transporte aeropuerto", "precio": 95_000, "icono": "✈️"},
    ],
    "leisure": [
        {"servicio": "Spa + masaje 60 min", "precio": 180_000, "icono": "💆"},
        {"servicio": "Tour ciudad (guía bilingüe)", "precio": 150_000, "icono": "🗺️"},
        {"servicio": "Cena romántica en terraza", "precio": 220_000, "icono": "🍷"},
        {"servicio": "Late checkout (hasta 15:00)", "precio": 80_000, "icono": "🕒"},
        {"servicio": "Bicicleta de montaña (día)", "precio": 60_000, "icono": "🚵"},
    ],
    "familia": [
        {"servicio": "Cuna y kit bebé", "precio": 30_000, "icono": "👶"},
        {"servicio": "Desayuno familiar buffet", "precio": 95_000, "icono": "🍳"},
        {"servicio": "Tour familiar parque natural", "precio": 200_000, "icono": "🌿"},
        {"servicio": "Servicio de niñera (noche)", "precio": 140_000, "icono": "🎈"},
        {"servicio": "Menú infantil en restaurante", "precio": 40_000, "icono": "🧒"},
    ],
}

_AMENIDAD_SCORE: dict[str, dict[str, float]] = {
    "business": {
        "escritorio": 3.0, "silenciosa": 2.5, "wifi": 2.0,
        "vista calle": 0.5, "balcón": 0.5,
    },
    "leisure": {
        "balcón": 3.0, "vista montaña": 3.0, "vista panorámica": 3.0,
        "jacuzzi": 2.5, "terraza": 2.5, "spa": 2.0, "vista jardín": 1.5,
    },
    "familia": {
        "sofá cama": 3.0, "sala": 2.5, "terraza": 2.0, "balcón": 1.5,
    },
}


class Recommender:
    """v1 — recomendador basado en reglas. Para v2 se requieren más datos históricos."""

    def recomendar_habitacion(
        self,
        cliente: dict,
        disponibles: list[dict],
        num_huespedes: int = 1,
    ) -> list[dict]:
        """
        Retorna lista de habitaciones ordenadas por score descendente.
        Cada elemento incluye un campo 'score' y 'razones' (list[str]).
        """
        segmento = cliente.get("segmento", "leisure")
        scored = []
        for hab in disponibles:
            score, razones = self._score_habitacion(hab, segmento, num_huespedes)
            item = {**hab, "score": score, "razones": razones}
            scored.append(item)

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored

    def cross_sell(self, cliente: dict, reserva: dict) -> list[dict]:
        """Retorna hasta 3 servicios adicionales sugeridos para el segmento."""
        segmento = cliente.get("segmento", "leisure")
        servicios = CROSS_SELL_CATALOG.get(segmento, CROSS_SELL_CATALOG["leisure"])
        return servicios[:3]

    # ------------------------------------------------------------------
    # Scoring interno
    # ------------------------------------------------------------------

    def _score_habitacion(
        self, hab: dict, segmento: str, num_huespedes: int
    ) -> tuple[float, list[str]]:
        score = 0.0
        razones: list[str] = []

        capacidad = hab.get("capacidad", 1)
        if capacidad < num_huespedes:
            return -999.0, ["Capacidad insuficiente"]
        if capacidad == num_huespedes:
            score += 2.0
            razones.append("Capacidad exacta para el grupo")
        elif capacidad == num_huespedes + 1:
            score += 1.0

        tipo = hab.get("tipo", "doble")
        piso = hab.get("piso", 1)
        amenidades = hab.get("amenidades", [])

        if segmento == "business":
            if tipo in ("individual", "doble"):
                score += 2.0
                razones.append("Tipo ideal para viajero de negocios")
            if piso >= 5:
                score += 1.5
                razones.append(f"Piso {piso} — ambiente tranquilo y profesional")

        elif segmento == "familia":
            if tipo == "suite":
                score += 3.0
                razones.append("Suite — espacio ideal para familia")
            elif tipo == "doble" and capacidad >= 3:
                score += 2.0
                razones.append("Doble amplia para familia")
            if "sofá cama" in amenidades:
                score += 1.5
                razones.append("Sofá cama — cama extra para niños")

        elif segmento == "leisure":
            if tipo == "suite":
                score += 2.0
                razones.append("Suite — experiencia premium")
            if piso >= 6:
                score += 1.0
                razones.append(f"Piso {piso} — vistas privilegiadas")

        # Amenidades
        pesos = _AMENIDAD_SCORE.get(segmento, {})
        for am in amenidades:
            if am in pesos:
                score += pesos[am]
                razones.append(f"Amenidad: {am}")

        return score, razones[:4]  # máximo 4 razones en la UI
