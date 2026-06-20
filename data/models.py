from dataclasses import dataclass, field
from datetime import date


@dataclass
class Habitacion:
    id: int
    tipo: str          # individual | doble | suite
    capacidad: int
    tarifa_base: float
    piso: int
    amenidades: list[str] = field(default_factory=list)


@dataclass
class Cliente:
    id: int
    nombre: str
    email: str
    pais: str
    segmento: str      # business | leisure | familia
    fecha_registro: date


@dataclass
class Reserva:
    id: int
    cliente_id: int
    habitacion_id: int
    fecha_checkin: date
    fecha_checkout: date
    fecha_creacion: date
    num_huespedes: int
    canal: str         # directo | booking | airbnb
    tarifa_aplicada: float
    estado: str        # confirmada | cancelada | checkout
    lead_time_dias: int


@dataclass
class Evento:
    id: int
    fecha_inicio: date
    fecha_fin: date
    nombre: str
    factor_impacto: float


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS habitaciones (
    id          INTEGER PRIMARY KEY,
    tipo        TEXT NOT NULL,
    capacidad   INTEGER NOT NULL,
    tarifa_base REAL NOT NULL,
    piso        INTEGER NOT NULL,
    amenidades  TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS clientes (
    id               INTEGER PRIMARY KEY,
    nombre           TEXT NOT NULL,
    email            TEXT NOT NULL,
    pais             TEXT NOT NULL,
    segmento         TEXT NOT NULL,
    fecha_registro   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reservas (
    id               INTEGER PRIMARY KEY,
    cliente_id       INTEGER NOT NULL,
    habitacion_id    INTEGER NOT NULL,
    fecha_checkin    TEXT NOT NULL,
    fecha_checkout   TEXT NOT NULL,
    fecha_creacion   TEXT NOT NULL,
    num_huespedes    INTEGER NOT NULL,
    canal            TEXT NOT NULL,
    tarifa_aplicada  REAL NOT NULL,
    estado           TEXT NOT NULL,
    lead_time_dias   INTEGER NOT NULL,
    FOREIGN KEY (cliente_id)    REFERENCES clientes(id),
    FOREIGN KEY (habitacion_id) REFERENCES habitaciones(id)
);

CREATE TABLE IF NOT EXISTS eventos (
    id             INTEGER PRIMARY KEY,
    fecha_inicio   TEXT NOT NULL,
    fecha_fin      TEXT NOT NULL,
    nombre         TEXT NOT NULL,
    factor_impacto REAL NOT NULL
);
"""
