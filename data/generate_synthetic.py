"""
Genera datos sintéticos con señal estacional deliberada y los inserta en reservas.db.
Ejecutar: python -m data.generate_synthetic
"""

import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

DB_PATH = Path(__file__).parent / "reservas.db"

HOY = date.today()
INICIO_HISTORICO = HOY - timedelta(days=18 * 30)   # ~18 meses atrás
FIN_FUTURO       = HOY + timedelta(days=28)          # 4 semanas adelante

# ---------------------------------------------------------------------------
# Catálogos
# ---------------------------------------------------------------------------

HABITACIONES = [
    (1, "individual", 1, 180_000, 2, ["wifi", "escritorio", "vista calle"]),
    (2, "individual", 1, 180_000, 3, ["wifi", "escritorio", "silenciosa"]),
    (3, "doble",      2, 280_000, 4, ["wifi", "balcón", "vista jardín"]),
    (4, "doble",      2, 280_000, 5, ["wifi", "bañera", "vista calle"]),
    (5, "doble",      2, 280_000, 6, ["wifi", "balcón", "vista montaña"]),
    (6, "doble",      3, 300_000, 7, ["wifi", "balcón", "vista montaña", "sofá cama"]),
    (7, "suite",      4, 480_000, 8, ["wifi", "balcón", "jacuzzi", "sala", "vista panorámica"]),
    (8, "suite",      4, 480_000, 9, ["wifi", "terraza", "jacuzzi", "sala", "vista panorámica"]),
]
TOTAL_HABS = len(HABITACIONES)
HAB_IDS = [h[0] for h in HABITACIONES]

NOMBRES = [
    "Ana García", "Carlos López", "María Rodríguez", "Jorge Martínez", "Laura Pérez",
    "Felipe Gómez", "Valentina Torres", "Sebastián Vargas", "Camila Herrera", "Andrés Jiménez",
    "Isabella Moreno", "Daniel Castillo", "Sofía Romero", "Miguel Ortiz", "Lucía Fernández",
    "David Ruiz", "Natalia Sánchez", "Mateo Díaz", "Paula Reyes", "Julián Cruz",
    "Alejandra Gutiérrez", "Santiago Medina", "Carolina Álvarez", "Nicolás Ríos", "Mariana Aguilar",
    "Ricardo Molina", "Gabriela Morales", "Esteban Navarro", "Valeria Paredes", "Tomás Vásquez",
    "Elena Mendoza", "Rodrigo Ibáñez", "Claudia Ramos", "Mauricio Pinto", "Paola Guerrero",
    "Ernesto Acosta", "Diana Fuentes", "Roberto Salazar", "Marcela Peña", "Luis Cárdenas",
    "Fernanda Suárez", "Arturo Contreras", "Adriana Montoya", "Manuel Cabrera", "Patricia Lozano",
    "Hernán Cortés", "Ximena Solano", "Gustavo Ospina", "Beatriz León", "César Trujillo",
    "James Smith", "Emma Johnson", "Oliver Williams", "Sophia Brown", "Liam Jones",
    "Amelia Davis", "Noah Miller", "Isabella Wilson", "Elijah Moore", "Mia Taylor",
    "Lucas Anderson", "Charlotte Thomas", "Mason Jackson", "Evelyn White", "Ethan Harris",
    "Abigail Martin", "Aiden Garcia", "Harper Thompson", "Sebastian Martinez", "Emily Robinson",
    "Matteo Ferrari", "Giulia Russo", "Marco Esposito", "Chiara Bianchi", "Lorenzo Romano",
    "Hannah Müller", "Leon Schmidt", "Laura Fischer", "Jonas Weber", "Anna Meyer",
    "Pierre Dubois", "Marie Laurent", "Jean Bernard", "Sophie Thomas", "Louis Petit",
    "Chen Wei", "Li Fang", "Zhang Ming", "Wang Jing", "Liu Yang",
    "Mohammed Al-Rashid", "Fatima Al-Hassan", "Ahmed Ibrahim", "Sara Abdullah", "Omar Khalid",
]

PAISES = (
    ["CO"] * 55 + ["US"] * 12 + ["MX"] * 8 + ["ES"] * 6 + ["BR"] * 5
    + ["AR"] * 4 + ["FR"] * 3 + ["DE"] * 3 + ["IT"] * 2 + ["CN"] * 2
)
SEGMENTOS = ["business"] * 30 + ["leisure"] * 45 + ["familia"] * 25
CANALES = ["directo", "booking", "airbnb"]
CANAL_WEIGHTS = [0.30, 0.45, 0.25]

EVENTOS = [
    (1, HOY - timedelta(days=480), HOY - timedelta(days=477), "Feria Internacional", 1.45),
    (2, HOY - timedelta(days=350), HOY - timedelta(days=347), "Festival de Música",  1.35),
    (3, HOY - timedelta(days=200), HOY - timedelta(days=198), "Congreso Empresarial", 1.30),
    (4, HOY - timedelta(days=90),  HOY - timedelta(days=87),  "Feria del Libro",     1.25),
    (5, HOY + timedelta(days=30),  HOY + timedelta(days=33),  "Conferencia Tech",    1.40),
    (6, HOY + timedelta(days=80),  HOY + timedelta(days=83),  "Festival Gastronómico", 1.35),
]

# ---------------------------------------------------------------------------
# Funciones de señal estacional
# ---------------------------------------------------------------------------

def ocupacion_objetivo(d: date) -> float:
    """Ocupación objetivo para un día dado: combina estacionalidad mensual y semanal."""
    mes = d.month
    dow = d.weekday()  # 0=lun … 6=dom

    if mes in (12, 1):
        base = 0.85
    elif mes in (6, 7):
        base = 0.80
    elif mes in (3, 4, 5, 9, 10):
        base = 0.60
    else:  # feb, ago, nov
        base = 0.40

    # Fin de semana +25%
    if dow >= 4:
        base = min(0.95, base * 1.25)

    # Evento activo?
    for _, fi, ff, _, fi_val in EVENTOS:
        if fi <= d <= ff:
            base = min(0.98, base * fi_val)

    return base


def factor_estacional(d: date) -> float:
    mes = d.month
    dow = d.weekday()
    f = 1.0
    if mes in (12, 1, 6, 7):
        f *= 1.15
    elif mes in (2, 8, 11):
        f *= 0.85
    if dow >= 4:
        f *= 1.20
    for _, fi, ff, _, fi_val in EVENTOS:
        if fi <= d <= ff:
            f *= fi_val
    return f


def tarifa_para(tarifa_base: float, d: date) -> float:
    f = tarifa_base * factor_estacional(d) * (1 + np.random.normal(0, 0.04))
    return max(tarifa_base * 0.7, min(tarifa_base * 2.0, f))


def estancia_para(segmento: str) -> int:
    if segmento == "business":
        return max(1, int(np.random.exponential(2.5)))
    if segmento == "familia":
        return max(2, int(np.random.exponential(5)))
    return max(1, int(np.random.exponential(3.5)))


def lead_time_para(segmento: str) -> int:
    if segmento == "business":
        return max(0, int(np.random.exponential(10)))
    return max(0, int(np.random.exponential(22)))


# ---------------------------------------------------------------------------
# Generador principal
# ---------------------------------------------------------------------------

def generar():
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    con.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE habitaciones (
            id INTEGER PRIMARY KEY, tipo TEXT, capacidad INTEGER,
            tarifa_base REAL, piso INTEGER, amenidades TEXT
        );
        CREATE TABLE clientes (
            id INTEGER PRIMARY KEY, nombre TEXT, email TEXT,
            pais TEXT, segmento TEXT, fecha_registro TEXT
        );
        CREATE TABLE reservas (
            id INTEGER PRIMARY KEY, cliente_id INTEGER, habitacion_id INTEGER,
            fecha_checkin TEXT, fecha_checkout TEXT, fecha_creacion TEXT,
            num_huespedes INTEGER, canal TEXT, tarifa_aplicada REAL,
            estado TEXT, lead_time_dias INTEGER
        );
        CREATE TABLE eventos (
            id INTEGER PRIMARY KEY, fecha_inicio TEXT, fecha_fin TEXT,
            nombre TEXT, factor_impacto REAL
        );
    """)

    # --- Habitaciones ---
    for h in HABITACIONES:
        con.execute("INSERT INTO habitaciones VALUES (?,?,?,?,?,?)",
                    (*h[:5], json.dumps(h[5])))

    # --- Clientes (200) ---
    nombres_pool = NOMBRES + [f"Cliente {i}" for i in range(len(NOMBRES)+1, 201)]
    nombres_sel = nombres_pool[:200]
    clientes = []
    for i, nombre in enumerate(nombres_sel, start=1):
        seg = random.choice(SEGMENTOS)
        pais = random.choice(PAISES)
        email = nombre.lower().replace(" ", ".") + f"{i}@mail.com"
        dias_reg = random.randint(0, 540)
        fecha_reg = (HOY - timedelta(days=dias_reg)).isoformat()
        clientes.append((i, nombre, email, pais, seg, fecha_reg))
    con.executemany("INSERT INTO clientes VALUES (?,?,?,?,?,?)", clientes)
    clientes_dict = {c[0]: c for c in clientes}

    # --- Eventos ---
    for ev in EVENTOS:
        con.execute("INSERT INTO eventos VALUES (?,?,?,?,?)",
                    (ev[0], ev[1].isoformat(), ev[2].isoformat(), ev[3], ev[4]))

    # -------------------------------------------------------------------
    # Generar reservas usando calendario de disponibilidad por habitación
    # -------------------------------------------------------------------
    # Para cada habitación mantenemos una lista de intervalos ocupados.
    # Un día es libre si ningún intervalo [checkin, checkout) lo cubre.
    hab_calendar: dict[int, list[tuple[date, date]]] = {h: [] for h in HAB_IDS}

    def room_free(hab_id: int, checkin: date, checkout: date) -> bool:
        for ci, co in hab_calendar[hab_id]:
            if ci < checkout and co > checkin:
                return False
        return True

    def block_room(hab_id: int, checkin: date, checkout: date):
        hab_calendar[hab_id].append((checkin, checkout))

    reserva_id = 1
    reservas_rows = []

    # Lista de todos los días a procesar
    total_days = (FIN_FUTURO - INICIO_HISTORICO).days
    all_days = [INICIO_HISTORICO + timedelta(days=i) for i in range(total_days)]

    # Días futuros (para decidir estado)
    for dia in all_days:
        ocu_target = ocupacion_objetivo(dia)
        n_target = max(0, min(TOTAL_HABS, round(ocu_target * TOTAL_HABS + np.random.normal(0, 0.5))))

        # Habitaciones libres en este día
        habs_libres = [h for h in HAB_IDS if room_free(h, dia, dia + timedelta(days=1))]

        # Cuántas quiero ocupar
        n_nuevas = max(0, n_target - (TOTAL_HABS - len(habs_libres)))
        n_nuevas = min(n_nuevas, len(habs_libres))

        if n_nuevas <= 0:
            continue

        habs_sel = random.sample(habs_libres, n_nuevas)

        for hab_id in habs_sel:
            hab = next(h for h in HABITACIONES if h[0] == hab_id)
            segmento_cliente_id = random.randint(1, 200)
            seg = clientes_dict[segmento_cliente_id][4]

            # Lead time: la reserva fue creada lead días antes del checkin
            lt = lead_time_para(seg)
            lt = min(lt, max(0, (dia - INICIO_HISTORICO).days))
            fecha_creacion = dia - timedelta(days=lt)
            fecha_creacion = max(fecha_creacion, INICIO_HISTORICO)

            noches = estancia_para(seg)
            checkin = dia
            checkout = checkin + timedelta(days=noches)

            # Verificar que el resto de las noches también estén libres
            if not room_free(hab_id, checkin, checkout):
                # Acortar hasta encontrar un intervalo libre
                for n in range(noches - 1, 0, -1):
                    if room_free(hab_id, checkin, checkin + timedelta(days=n)):
                        noches = n
                        checkout = checkin + timedelta(days=n)
                        break
                else:
                    continue

            # Estado
            es_futuro = checkin >= HOY
            if not es_futuro:
                estado = "cancelada" if random.random() < 0.12 else (
                    "checkout" if checkout <= HOY else "confirmada"
                )
            else:
                estado = "confirmada"

            # Bloquear solo si no cancelada
            if estado != "cancelada":
                block_room(hab_id, checkin, checkout)

            tarifa = tarifa_para(hab[3], checkin)
            canal = random.choices(CANALES, weights=CANAL_WEIGHTS)[0]
            num_hues = min(hab[2], max(1, random.randint(1, hab[2])))

            reservas_rows.append((
                reserva_id, segmento_cliente_id, hab_id,
                checkin.isoformat(), checkout.isoformat(), fecha_creacion.isoformat(),
                num_hues, canal, round(tarifa, 0), estado, lt,
            ))
            reserva_id += 1

    con.executemany(
        "INSERT INTO reservas VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        reservas_rows,
    )
    con.commit()
    con.close()

    _imprimir_stats()


def _imprimir_stats():
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM reservas", con)
    con.close()

    df["fecha_checkin"] = pd.to_datetime(df["fecha_checkin"])
    df["fecha_checkout"] = pd.to_datetime(df["fecha_checkout"])

    # Reconstruir serie de ocupación diaria para validar señal
    fecha_min = df["fecha_checkin"].min().date()
    fecha_max = HOY
    fechas = [fecha_min + timedelta(days=i) for i in range((fecha_max - fecha_min).days)]

    activas = df[df["estado"].isin(["confirmada", "checkout"])]
    ocu_por_dia = []
    for d in fechas:
        dt = pd.Timestamp(d)
        n = ((activas["fecha_checkin"] <= dt) & (activas["fecha_checkout"] > dt)).sum()
        ocu_por_dia.append(n / TOTAL_HABS)

    ocu_series = pd.Series(ocu_por_dia, index=pd.to_datetime(fechas))

    print(f"\n{'='*60}")
    print(f"  BASE DE DATOS GENERADA: {DB_PATH}")
    print(f"{'='*60}")
    print(f"  Total reservas:   {len(df):>6}")
    print(f"  Confirmadas:      {(df.estado=='confirmada').sum():>6}")
    print(f"  Checkout:         {(df.estado=='checkout').sum():>6}")
    print(f"  Canceladas:       {(df.estado=='cancelada').sum():>6}")
    print(f"  Tasa cancelación: {(df.estado=='cancelada').mean()*100:>5.1f}%")

    print(f"\n  Ocupación real media por mes (desde serie diaria):")
    for mes in range(1, 13):
        vals = ocu_series[ocu_series.index.month == mes]
        if len(vals) > 0:
            avg = vals.mean()
            bar = '█' * int(avg * 20)
            print(f"    Mes {mes:02d}: {avg*100:5.1f}%  {bar}")

    print(f"\n  Mix canales:")
    for canal, cnt in df.groupby("canal").size().items():
        print(f"    {canal:10s}: {cnt:>4} ({cnt/len(df)*100:.0f}%)")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    generar()
