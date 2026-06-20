PROTOTIPO FUNCIONAL: SISTEMA DE GESTIÓN DE RESERVAS CON INTELIGENCIA ARTIFICIAL
________________________________________________________________________________


RESUMEN
________________________________________________________________________________

Antes de presentar mi propuesta en texto, construí el prototipo. Lo que puede ver
en el link de abajo es un sistema de gestión de reservas con inteligencia artificial
funcionando: no slides, no capturas de pantalla, no mockups. El sistema cubre
exactamente lo que usted solicitó: gestión de reservas y disponibilidad, perfiles
de clientes, reportería, precios dinámicos, análisis predictivo de demanda y
recomendaciones personalizadas. El prototipo trabaja con datos simulados de 18
meses de operación de un alojamiento de 8 habitaciones, con estacionalidad real,
eventos y distintos perfiles de huéspedes, para que las funciones de inteligencia
tengan información suficiente para demostrar su valor.


CÓMO PROBARLO
________________________________________________________________________________

Acceda aquí: [PEGAR LINK DE LA DEMO AQUÍ]

La aplicación carga en segundos. En el menú de la izquierda encontrará cinco
secciones. Le recomiendo este recorrido:

1. DASHBOARD (primera pantalla que verá)

   Aquí está el pulso del alojamiento en tiempo real: cuántas habitaciones están
   ocupadas hoy, cuánto se ha facturado en el mes, la tarifa promedio por noche
   (ADR) y la tasa de cancelación. Más abajo encontrará tres gráficos: ocupación
   mes a mes durante el histórico de 18 meses (podrá ver cómo el sistema captura
   los picos de diciembre, enero, junio y julio, y los valles de febrero y agosto),
   la distribución de ingresos por canal de venta (reserva directa, Booking,
   Airbnb) y el mix de tipos de habitación. Justo debajo aparece la tabla de las
   reservas más recientes.

2. RESERVAS (segunda pantalla)

   Verá la lista completa de reservas, filtrable por estado (confirmada, cancelada,
   checkout), por canal y por nombre o correo del cliente. Desplácese al final de
   la página y pruebe crear una reserva nueva: seleccione un cliente, una
   habitación, las fechas y el número de huéspedes. En el momento en que elija la
   habitación y la fecha de entrada, el sistema calculará automáticamente una
   tarifa sugerida basada en inteligencia artificial. Puede aceptarla o ajustarla.
   El sistema valida que la habitación no esté ya ocupada en esas fechas antes de
   confirmar.

3. PRICING (tercera pantalla) — esta es la sección más importante de ver

   Seleccione cualquier habitación y cualquier fecha futura. El sistema le mostrará
   tres cifras: la tarifa base, el factor de ajuste total y la tarifa sugerida
   resultante. Debajo encontrará la tabla de factores: cada uno con su nombre, el
   multiplicador que aporta y la razón en lenguaje claro. Por ejemplo, si elige
   una suite para un sábado de enero con poca anticipación, verá algo como:

   - Ocupación proyectada (85%): sube el precio porque se espera alta demanda
   - Fin de semana (Sábado): ajuste por mayor demanda histórica viernes-domingo
   - Temporada alta (Enero): ajuste estacional
   - Reserva de último minuto (2 días): pequeño incremento por urgencia

   Debajo de esa tabla aparece un gráfico de barras que muestra cómo se construye
   el precio paso a paso (de la tarifa base a la tarifa final), y más abajo una
   línea con la tarifa sugerida para cada uno de los próximos 14 días. Esto
   permite ver, de un vistazo, cómo varía el precio recomendado día a día según
   las condiciones del mercado.

4. FORECAST (cuarta pantalla)

   Pulse el botón "Entrenar / Reentrenar modelo". El sistema entrenará su modelo
   de predicción sobre el historial de 18 meses en pocos segundos y mostrará la
   métrica de precisión (error porcentual sobre datos que el modelo nunca vio
   durante el entrenamiento). Luego verá el gráfico de ocupación proyectada para
   los próximos 90 días, con una banda que indica el rango de incertidumbre. La
   línea amarilla punteada marca el 80% de ocupación, que es el umbral a partir
   del cual el motor de precios aplica su ajuste más agresivo. Debajo del gráfico
   hay un resumen mensual con ocupación media, máxima y mínima proyectada.

5. CLIENTES (quinta pantalla)

   Lista de los 200 clientes del sistema, filtrable por nombre, correo o segmento
   (viajero de negocios, turista, familia). Al seleccionar un cliente, verá su
   ficha: datos de contacto, métricas de valor (total de reservas, ingresos
   generados) e historial completo. En la parte inferior, el sistema muestra qué
   habitaciones le recomendaría para su próxima visita (con las razones explícitas
   de cada recomendación) y qué servicios adicionales podría ofrecerle según su
   perfil.


QUÉ INCLUYE Y PARA QUÉ SIRVE
________________________________________________________________________________

GESTIÓN DE RESERVAS Y DISPONIBILIDAD

El sistema permite crear, consultar y cancelar reservas, con validación automática
de disponibilidad: si una habitación ya está ocupada en las fechas seleccionadas,
el sistema lo bloquea y avisa antes de confirmar. Cada reserva registra el canal
de origen (venta directa, Booking, Airbnb), el número de huéspedes y la tarifa
aplicada. Esto responde directamente a lo que solicitó en gestión de reservas y
control de disponibilidad.

PERFILES DE CLIENTES

Cada cliente tiene un perfil con su segmento (viajero de negocios, turista de
ocio, familia), su país de origen y su historial completo de estadías. El sistema
usa esa información para personalizar las recomendaciones. Esto cubre su requisito
de gestión de clientes con historial.

REPORTERÍA Y DASHBOARD

El dashboard centraliza los indicadores clave: ocupación actual, ingresos del mes,
tarifa promedio diaria y tasa de cancelación. Los tres gráficos de tendencia
permiten identificar de un vistazo los meses de alta y baja demanda, qué canales
generan más ingresos y qué tipos de habitación son más solicitados. Esto atiende
su requisito de reportería e informes de gestión.

PRECIOS DINÁMICOS (el diferencial principal)

Este es el módulo que más impacto tiene en los ingresos. En lugar de fijar una
tarifa fija por temporada, el motor de precios calcula la tarifa óptima para cada
habitación en cada fecha, combinando cinco variables:

- La ocupación proyectada para esa fecha (si el hotel estará lleno, el precio sube)
- El día de la semana (viernes a domingo tienen mayor demanda histórica)
- La temporada del mes (alta en diciembre, enero, junio y julio; baja en febrero,
  agosto y noviembre)
- La anticipación de la reserva (precio ligeramente mayor para reservas de último
  minuto; descuento para quienes reservan con más de 45 días)
- Eventos locales registrados en el sistema (ferias, conciertos, congresos)

Lo más importante: el sistema no es una caja negra. Muestra exactamente por qué
sugiere cada precio, con el detalle de cada factor y su impacto. El administrador
puede aceptar el precio sugerido o ajustarlo, manteniendo siempre el control.

ANÁLISIS PREDICTIVO DE DEMANDA

El sistema entrena un modelo de predicción sobre el historial de reservas y
proyecta la ocupación para los próximos 90 días. Esa proyección alimenta
directamente el motor de precios: cuando el modelo anticipa alta demanda para una
fecha, el precio sube automáticamente. El modelo captura patrones reales como la
estacionalidad mensual, el comportamiento de los fines de semana y el impacto de
eventos locales. La métrica de error se muestra abiertamente para que el cliente
pueda evaluar la precisión del modelo sobre datos reales.

RECOMENDACIONES PERSONALIZADAS

Al consultar un cliente, el sistema sugiere qué habitaciones se ajustan mejor a su
perfil y cuántos huéspedes trae, con una explicación de cada recomendación. También
sugiere servicios adicionales según el segmento: para un viajero de negocios,
propone sala de reuniones, parking y desayuno express; para una familia, cuna,
desayuno buffet y tour familiar; para un turista de ocio, spa, tour con guía y
cena. Esto abre una línea adicional de ingresos por servicios complementarios.


POR QUÉ LA IA AQUÍ IMPORTA
________________________________________________________________________________

Un alojamiento que cobra la misma tarifa todo el año deja dinero sobre la mesa en
temporada alta y pierde competitividad en temporada baja. El motor de precios
resuelve eso: cuando la demanda sube, el precio sube proporcionalmente y de forma
automática; cuando baja, el sistema aplica un descuento controlado para proteger
la ocupación sin sacrificar demasiado el margen.

La predicción de demanda convierte el historial del alojamiento en ventaja
competitiva: permite anticipar cuándo vendrán los picos, prepararse para ellos y
ajustar los precios con semanas de anticipación en lugar de reaccionar tarde.

El efecto combinado de los dos módulos (predicción + pricing automático) se traduce
en mayor RevPAR (ingreso por habitación disponible) sin necesidad de aumentar la
ocupación, solo optimizando el precio en el momento correcto.


QUÉ ESTÁ LISTO Y QUÉ FALTARÍA
________________________________________________________________________________

Listo en este prototipo:

- Dashboard con KPIs y tres gráficos de tendencia histórica
- Gestión de reservas: crear, consultar, filtrar y cancelar
- Validación de disponibilidad (bloqueo de solapamientos)
- Motor de precios dinámico con descomposición explicable de factores
- Calendario de tarifas para los próximos 14 días por habitación
- Modelo de predicción de demanda entrenado sobre 18 meses de historial
- Forecast de ocupación a 90 días con banda de incertidumbre y métricas honestas
- Perfiles de clientes con historial de reservas e ingresos generados
- Recomendador de habitaciones por segmento con razones explícitas
- Sugerencias de servicios adicionales (cross-sell) por perfil de huésped
- Base de datos con 18 meses de historial simulado, 200 clientes y 8 habitaciones

Pendiente para la versión de producción:

- Acceso multiusuario con roles (recepcionista, administrador, revenue manager)
- Integración en tiempo real con Booking.com y Airbnb para sincronizar
  disponibilidad y tarifas automáticamente
- Recomendador avanzado basado en el comportamiento real de los huéspedes
  (requiere acumular historial propio del alojamiento)
- Calendario visual de disponibilidad tipo tablero (drag and drop)
- Módulo de pagos y facturación
- Alertas automáticas por ocupación baja, pico de cancelaciones o desviación
  del forecast
- App móvil o versión responsive optimizada para tablet en recepción
- Base de datos en servidor dedicado con respaldo automático

Nota importante sobre el prototipo: los datos son simulados con patrones reales
de estacionalidad para que las funciones de inteligencia tengan información
significativa. El motor de reservas es funcional pero no está diseñado para
soportar múltiples usuarios simultáneos ni para conectarse a sistemas externos.
El objetivo de esta entrega es demostrar que entiendo el problema de negocio y
que tengo la capacidad técnica para resolverlo.


NOTA FINAL
________________________________________________________________________________

Este prototipo es una demostración funcional, no una versión de producción. El
alcance, las integraciones, el diseño final y los módulos prioritarios se definen
en conjunto con el cliente según sus necesidades reales. Estoy disponible para una
llamada donde pueda mostrarle el sistema en vivo y discutir el alcance de la
versión productiva.
