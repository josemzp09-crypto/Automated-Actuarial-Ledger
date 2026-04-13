# Automated Actuarial Ledger — Pipeline de Cierre Mensual

## Descripcion del Proyecto

Este proyecto simula el ciclo completo de procesamiento de datos
de una aseguradora mediana, desde la generacion de datos crudos
de administracion de polizas hasta un reporte listo para el area
de contabilidad actuarial.

El caso de negocio se construyo sobre una empresa ficticia llamada
Seguros Meridian S.A., con una cartera de aproximadamente 800
polizas activas distribuidas en cinco ramos: Vida Individual,
Vida Grupal, Gastos Medicos Mayores, Autos y Responsabilidad Civil.
El corte del ejercicio corresponde al mes de marzo de 2024.

El pipeline esta disenado para reflejar condiciones realistas: el
80% de la cartera opera con normalidad y el 20% restante presenta
hallazgos menores detectables y manejables, que no comprometen la
solidez del resultado global.

---

## Tecnologias Utilizadas

- Python 3.x — nivel basico-intermedio
- pandas — manipulacion y transformacion de datos
- numpy — calculos numericos y metricas actuariales
- matplotlib y seaborn — visualizacion estadistica
- openpyxl — generacion del reporte Excel con formato profesional
- SQLite3 — base de datos para el analisis exploratorio SQL
- SQL puro — consultas de analisis exploratorio (sin mezcla con Python)

---

## Estructura del Pipeline

### Paso 0 — Generacion del Dataset Sintetico
**Script:** `scripts/paso_0_dataset_sintetico.py`

Se generan tres tablas de datos crudos que simulan la informacion
que tipicamente proviene de un sistema de administracion de polizas:

- `polizas_raw.csv`: 800 polizas con atributos de prima, fechas,
  agente, zona y periodicidad de pago. El 80% de los registros
  esta libre de errores. El 20% contiene anomalias inyectadas
  de forma controlada: primas duplicadas, fechas invalidas,
  primas negativas, IVA mal calculado, sumas aseguradas en cero
  y codigos de agente inexistentes.
- `siniestros_raw.csv`: tabla independiente de siniestros
  reportados durante el periodo, con montos reclamados y pagados.
- `agentes_raw.csv`: catalogo de agentes registrados con su
  porcentaje de comision asignado.

Parametro de reproducibilidad: `seed = 42`

---

### Paso 1 — Limpieza y Validacion
**Script:** `scripts/paso_1_limpieza.py`

Se aplican seis reglas de negocio sobre la tabla cruda de polizas:

| Regla | Descripcion |
|-------|-------------|
| R01 | fecha_fin debe ser mayor que fecha_inicio |
| R02 | prima_neta debe ser mayor que cero |
| R03 | IVA debe ser igual al 16% de la prima neta con tolerancia de +/- 1% |
| R04 | suma_asegurada debe ser mayor que cero |
| R05 | el agente debe existir en el catalogo oficial |
| R06 | no puede existir el mismo ID de poliza mas de una vez |

Los registros con errores corregibles (IVA mal calculado) se
reparan automaticamente. Los registros con errores criticos
(fechas invalidas, primas negativas, duplicados, suma asegurada
cero) se envian a cuarentena para revision manual.

Salidas:
- `polizas_clean.csv`: registros validos listos para el pipeline
- `polizas_quarantine.csv`: registros no rescatables
- `log_limpieza.csv`: bitacora de cada anomalia detectada con
  la regla violada y la accion tomada

---

### Paso 2 — Consolidacion y Entregable Excel
**Script:** `scripts/paso_2_consolidacion_excel.py`

Se construye la base consolidada uniendo las polizas limpias con
la tabla de siniestros y el catalogo de agentes mediante LEFT JOIN,
preservando todas las polizas activas independientemente de si
tuvieron siniestros o no.

Metricas actuariales calculadas por poliza:
- **Siniestralidad**: monto pagado dividido entre prima neta
- **Resultado tecnico**: prima neta menos siniestros pagados
  menos comision del agente
- **Vigente al corte**: indicador booleano de si la poliza
  estaba activa al 31 de marzo de 2024

El reporte Excel resultante contiene cinco hojas:
1. Resumen Ejecutivo con KPIs del periodo
2. Base Consolidada con filtros y formato actuarial
3. Analisis por Ramo con fila de totales en formulas Excel
4. Analisis por Zona geografica
5. Log de Calidad de Datos con codificacion por color

---

### Paso 3 — Visualizacion Estadistica
**Script:** `scripts/paso_3_visualizacion.py`

Se generan diez graficas a partir de la base consolidada. Cada
grafica responde a una pregunta especifica de analisis:

| Grafica | Pregunta que responde |
|---------|----------------------|
| 01 Histograma + KDE | Como se distribuyen las primas en la cartera |
| 02 Boxplot por ramo | Donde estan los percentiles de prima por producto |
| 03 Barras con IC 95% | Que ramo tiene mayor siniestralidad promedio |
| 04 Barras horizontales | Que zona genera mejor resultado tecnico |
| 05 Heatmap | Que variables estan correlacionadas entre si |
| 06 Scatter | Hay relacion entre prima neta y suma asegurada |
| 07 Violin + strip | Como se dispersa la siniestralidad por ramo |
| 08 Dona doble | Como esta compuesta la cartera por ramo y por estado |
| 09 Serie de tiempo | Como evolucionaron las emisiones mes a mes |
| 10 Dashboard 2x3 | Vista ejecutiva consolidada de los indicadores clave |

---

### Extra — Analisis Exploratorio con SQL
**Script:** `scripts/extra_sql_loader.py`
**Consultas:** separadas unicamente en SQL puro

La base consolidada se carga en una base de datos SQLite para
ejecutar analisis exploratorio mediante consultas SQL organizadas
en siete secciones:

1. Perfil general de la cartera
2. KPIs financieros por ramo
3. Analisis por zona y agente
4. Analisis de siniestros individuales
5. Calidad de datos y tasa de anomalias
6. Series temporales de emision
7. Consultas avanzadas con funciones de ventana

---

## Resultados del Pipeline

Los siguientes valores corresponden a la ejecucion real del
pipeline sobre el dataset generado con seed = 42:

| Indicador | Valor |
|-----------|-------|
| Polizas en base limpia | 614 |
| Polizas vigentes al corte | 218 |
| Polizas en cuarentena | 210 |
| Anomalias detectadas | 229 |
| Anomalias corregidas automaticamente | 19 |
| Prima neta total | $31,737,257 MXN |
| Prima total con IVA | $36,815,218 MXN |
| Siniestros pagados | $4,260,645 MXN |
| Comisiones totales | $2,807,773 MXN |
| Resultado tecnico | $24,668,837 MXN |
| Siniestralidad global | 13% |

---

## Hallazgos y Toma de Decisiones

### Resultado global saludable
La cartera muestra un resultado tecnico positivo de 24.7 millones
de pesos, con una siniestralidad global del 13%, muy por debajo
del umbral de alerta establecido en 40%. Esto indica que la
cartera en su conjunto esta bien tarifada y que las reservas
tecnicas son suficientes para cubrir los siniestros del periodo.

### VIDA-GRP como ramo ancla
El ramo de Vida Grupal concentra el 70% de la prima neta total
de la cartera con un margen tecnico del 79.9%. Es el producto
mas rentable y el que sostiene el resultado del portafolio.
Cualquier deterioro en este ramo tendria un impacto significativo
en el resultado consolidado, por lo que requiere monitoreo
prioritario en los cierres siguientes.

### Siniestralidad diferenciada por ramo
Vida Individual y RC presentan siniestralidades promedio mas
altas que el resto de los ramos, aunque se mantienen dentro de
rangos operativos normales. El analisis de violin (grafica 07)
muestra que la dispersion es alta en estos ramos, lo que sugiere
revisar la homogeneidad de los criterios de suscripcion para
reducir la varianza en los resultados por poliza.

### Calidad de datos manejable
El 74.5% de los registros crudos paso el proceso de limpieza sin
inconvenientes. El 25.5% restante fue a cuarentena, principalmente
por duplicados de poliza (R06) y fechas de vigencia invalidas (R01).
Estos dos tipos de error representan el 87% de todas las anomalias
y apuntan a un problema de origen en el sistema de captura, no en
la administracion de la cartera. Se recomienda implementar
validaciones de entrada en el sistema fuente para reducir estos
errores en cierres futuros.

### Vencimientos proximos a vigilar
El analisis temporal SQL identifica un volumen relevante de
polizas con fecha de fin entre abril y junio de 2024. La gestion
de renovaciones en ese trimestre sera determinante para mantener
el nivel de prima y evitar una caida en el resultado tecnico
del siguiente cierre.

### Zonas con resultados diferenciados
Todas las zonas presentan resultado tecnico positivo. Sin embargo,
la distribucion no es homogenea. La zona con mayor concentracion
de prima no necesariamente es la de mejor margen, lo que puede
indicar diferencias en el perfil de riesgo de los asegurados o
en la politica de descuentos aplicada por los agentes de cada
region. Se recomienda cruzar esta informacion con los datos de
renovacion y tasa de cancelacion por zona.

---

## Imagenes del Proyecto

### Dashboard Ejecutivo
![Dashboard](visuals/10_dashboard_ejecutivo.png)

### Composicion de Cartera
![Composicion](visuals/08_composicion_cartera.png)

### Siniestralidad por Ramo
![Siniestralidad](visuals/03_siniestralidad_ramo.png)

### Resultado Tecnico por Zona
![Resultado por Zona](visuals/04_resultado_tecnico_zona.png)

### Matriz de Correlacion
![Correlacion](visuals/05_heatmap_correlacion.png)

---

## Como Reproducir el Proyecto

1. Clonar el repositorio
2. Instalar las dependencias:
   pip install pandas numpy matplotlib seaborn openpyxl
3. Ajustar la variable BASE_DIR en cada script con la ruta local
4. Ejecutar los scripts en orden:
   python scripts/paso_0_dataset_sintetico.py
   python scripts/paso_1_limpieza.py
   python scripts/paso_2_consolidacion_excel.py
   python scripts/paso_3_visualizacion.py
   python scripts/extra_sql_loader.py

---

## Notas

- El archivo extra_eda_sql.sql contiene las consultas SQL puras
  y puede abrirse directamente en DB Browser for SQLite o DBeaver
  apuntando al archivo actuarial_ledger.db
- El reporte Excel requiere tener Excel instalado para visualizar
  correctamente el formato y las formulas de totales
- Todos los datos son sinteticos y no corresponden a ninguna
  empresa o cartera real

---

Autor: Jose M
