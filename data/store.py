import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any

from data.models import SCHEMA_SQL, Cliente, Evento, Habitacion, Reserva

DB_PATH = Path(__file__).parent / "reservas.db"


@contextmanager
def _conn():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db():
    with _conn() as con:
        con.executescript(SCHEMA_SQL)


def db_exists() -> bool:
    return DB_PATH.exists()


# ---------------------------------------------------------------------------
# Habitaciones
# ---------------------------------------------------------------------------

def _row_to_habitacion(row) -> Habitacion:
    return Habitacion(
        id=row["id"],
        tipo=row["tipo"],
        capacidad=row["capacidad"],
        tarifa_base=row["tarifa_base"],
        piso=row["piso"],
        amenidades=json.loads(row["amenidades"]),
    )


def get_habitaciones() -> list[Habitacion]:
    with _conn() as con:
        rows = con.execute("SELECT * FROM habitaciones ORDER BY id").fetchall()
    return [_row_to_habitacion(r) for r in rows]


def get_habitacion(hab_id: int) -> Habitacion | None:
    with _conn() as con:
        row = con.execute("SELECT * FROM habitaciones WHERE id=?", (hab_id,)).fetchone()
    return _row_to_habitacion(row) if row else None


def insert_habitacion(h: Habitacion):
    with _conn() as con:
        con.execute(
            "INSERT INTO habitaciones VALUES (?,?,?,?,?,?)",
            (h.id, h.tipo, h.capacidad, h.tarifa_base, h.piso, json.dumps(h.amenidades)),
        )


# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------

def _row_to_cliente(row) -> Cliente:
    return Cliente(
        id=row["id"],
        nombre=row["nombre"],
        email=row["email"],
        pais=row["pais"],
        segmento=row["segmento"],
        fecha_registro=date.fromisoformat(row["fecha_registro"]),
    )


def get_clientes() -> list[Cliente]:
    with _conn() as con:
        rows = con.execute("SELECT * FROM clientes ORDER BY id").fetchall()
    return [_row_to_cliente(r) for r in rows]


def get_cliente(cliente_id: int) -> Cliente | None:
    with _conn() as con:
        row = con.execute("SELECT * FROM clientes WHERE id=?", (cliente_id,)).fetchone()
    return _row_to_cliente(row) if row else None


def insert_cliente(c: Cliente):
    with _conn() as con:
        con.execute(
            "INSERT INTO clientes VALUES (?,?,?,?,?,?)",
            (c.id, c.nombre, c.email, c.pais, c.segmento, c.fecha_registro.isoformat()),
        )


def buscar_clientes(query: str) -> list[Cliente]:
    q = f"%{query}%"
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM clientes WHERE nombre LIKE ? OR email LIKE ? ORDER BY nombre",
            (q, q),
        ).fetchall()
    return [_row_to_cliente(r) for r in rows]


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------

def _row_to_reserva(row) -> Reserva:
    return Reserva(
        id=row["id"],
        cliente_id=row["cliente_id"],
        habitacion_id=row["habitacion_id"],
        fecha_checkin=date.fromisoformat(row["fecha_checkin"]),
        fecha_checkout=date.fromisoformat(row["fecha_checkout"]),
        fecha_creacion=date.fromisoformat(row["fecha_creacion"]),
        num_huespedes=row["num_huespedes"],
        canal=row["canal"],
        tarifa_aplicada=row["tarifa_aplicada"],
        estado=row["estado"],
        lead_time_dias=row["lead_time_dias"],
    )


def get_reservas(estado: str | None = None) -> list[Reserva]:
    with _conn() as con:
        if estado:
            rows = con.execute(
                "SELECT * FROM reservas WHERE estado=? ORDER BY fecha_checkin DESC",
                (estado,),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM reservas ORDER BY fecha_checkin DESC"
            ).fetchall()
    return [_row_to_reserva(r) for r in rows]


def get_reserva(reserva_id: int) -> Reserva | None:
    with _conn() as con:
        row = con.execute("SELECT * FROM reservas WHERE id=?", (reserva_id,)).fetchone()
    return _row_to_reserva(row) if row else None


def get_reservas_cliente(cliente_id: int) -> list[Reserva]:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM reservas WHERE cliente_id=? ORDER BY fecha_checkin DESC",
            (cliente_id,),
        ).fetchall()
    return [_row_to_reserva(r) for r in rows]


def get_reservas_habitacion(hab_id: int) -> list[Reserva]:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM reservas WHERE habitacion_id=? ORDER BY fecha_checkin DESC",
            (hab_id,),
        ).fetchall()
    return [_row_to_reserva(r) for r in rows]


def insert_reserva(r: Reserva) -> int:
    with _conn() as con:
        cur = con.execute(
            """INSERT INTO reservas
               (cliente_id, habitacion_id, fecha_checkin, fecha_checkout,
                fecha_creacion, num_huespedes, canal, tarifa_aplicada,
                estado, lead_time_dias)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                r.cliente_id, r.habitacion_id,
                r.fecha_checkin.isoformat(), r.fecha_checkout.isoformat(),
                r.fecha_creacion.isoformat(), r.num_huespedes,
                r.canal, r.tarifa_aplicada, r.estado, r.lead_time_dias,
            ),
        )
    return cur.lastrowid


def update_reserva_estado(reserva_id: int, estado: str):
    with _conn() as con:
        con.execute(
            "UPDATE reservas SET estado=? WHERE id=?", (estado, reserva_id)
        )


def update_reserva(reserva_id: int, fields: dict[str, Any]):
    sets = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [reserva_id]
    with _conn() as con:
        con.execute(f"UPDATE reservas SET {sets} WHERE id=?", vals)


def hay_solapamiento(hab_id: int, checkin: date, checkout: date, excluir_id: int | None = None) -> bool:
    """True si existe reserva confirmada que solape el rango dado."""
    excluir_clause = "AND id != ?" if excluir_id else ""
    params: list = [hab_id, checkout.isoformat(), checkin.isoformat()]
    if excluir_id:
        params.append(excluir_id)
    with _conn() as con:
        row = con.execute(
            f"""SELECT 1 FROM reservas
                WHERE habitacion_id=?
                  AND estado='confirmada'
                  AND fecha_checkin < ?
                  AND fecha_checkout > ?
                  {excluir_clause}
                LIMIT 1""",
            params,
        ).fetchone()
    return row is not None


def get_reservas_df():
    """Devuelve todas las reservas como DataFrame con columnas en formato fecha."""
    import pandas as pd

    with _conn() as con:
        rows = con.execute("SELECT * FROM reservas").fetchall()
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame([dict(r) for r in rows])
    for col in ["fecha_checkin", "fecha_checkout", "fecha_creacion"]:
        df[col] = pd.to_datetime(df[col])
    return df


# ---------------------------------------------------------------------------
# Eventos
# ---------------------------------------------------------------------------

def _row_to_evento(row) -> Evento:
    return Evento(
        id=row["id"],
        fecha_inicio=date.fromisoformat(row["fecha_inicio"]),
        fecha_fin=date.fromisoformat(row["fecha_fin"]),
        nombre=row["nombre"],
        factor_impacto=row["factor_impacto"],
    )


def get_eventos() -> list[Evento]:
    with _conn() as con:
        rows = con.execute("SELECT * FROM eventos ORDER BY fecha_inicio").fetchall()
    return [_row_to_evento(r) for r in rows]


def get_eventos_para_fecha(fecha: date) -> list[Evento]:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM eventos WHERE fecha_inicio <= ? AND fecha_fin >= ?",
            (fecha.isoformat(), fecha.isoformat()),
        ).fetchall()
    return [_row_to_evento(r) for r in rows]


def insert_evento(e: Evento):
    with _conn() as con:
        con.execute(
            "INSERT INTO eventos VALUES (?,?,?,?,?)",
            (e.id, e.fecha_inicio.isoformat(), e.fecha_fin.isoformat(), e.nombre, e.factor_impacto),
        )


# ---------------------------------------------------------------------------
# Stats helpers
# ---------------------------------------------------------------------------

def get_kpis(hoy: date) -> dict:
    """KPIs básicos para el dashboard."""
    with _conn() as con:
        total_habs = con.execute("SELECT COUNT(*) FROM habitaciones").fetchone()[0]

        # ocupación actual: reservas confirmadas activas hoy
        ocupadas = con.execute(
            """SELECT COUNT(DISTINCT habitacion_id) FROM reservas
               WHERE estado='confirmada'
                 AND fecha_checkin <= ? AND fecha_checkout > ?""",
            (hoy.isoformat(), hoy.isoformat()),
        ).fetchone()[0]

        # ingresos mes actual (confirmadas + checkout)
        mes_inicio = hoy.replace(day=1).isoformat()
        ingresos_mes = con.execute(
            """SELECT COALESCE(SUM(tarifa_aplicada * (
                   JULIANDAY(MIN(fecha_checkout, ?)) - JULIANDAY(MAX(fecha_checkin, ?))
               )), 0)
               FROM reservas
               WHERE estado IN ('confirmada','checkout')
                 AND fecha_checkout > ?
                 AND fecha_checkin < ?""",
            (hoy.isoformat(), mes_inicio, mes_inicio, hoy.isoformat()),
        ).fetchone()[0]

        # ADR mes
        adr = con.execute(
            """SELECT COALESCE(AVG(tarifa_aplicada), 0)
               FROM reservas
               WHERE estado IN ('confirmada','checkout')
                 AND fecha_checkin >= ?""",
            (mes_inicio,),
        ).fetchone()[0]

        # tasa cancelación (últimos 30 días)
        hace30 = (datetime.fromisoformat(hoy.isoformat()).date().__class__).fromisoformat(
            hoy.isoformat()
        )
        total30 = con.execute(
            "SELECT COUNT(*) FROM reservas WHERE fecha_creacion >= ?",
            (hoy.isoformat()[:8] + "01",),
        ).fetchone()[0]
        cancel30 = con.execute(
            "SELECT COUNT(*) FROM reservas WHERE estado='cancelada' AND fecha_creacion >= ?",
            (hoy.isoformat()[:8] + "01",),
        ).fetchone()[0]

    tasa_cancel = (cancel30 / total30 * 100) if total30 > 0 else 0
    return {
        "total_habitaciones": total_habs,
        "habitaciones_ocupadas": ocupadas,
        "ocupacion_pct": round(ocupadas / total_habs * 100, 1) if total_habs else 0,
        "ingresos_mes": round(ingresos_mes, 0),
        "adr": round(adr, 0),
        "tasa_cancelacion": round(tasa_cancel, 1),
    }
