# Research: Estabilización de Adquisición y API

**Mission**: `estabilizacion-adquisicion-api-01M922XQ`
**Date**: 2026-12-05
**Status**: Complete — no unresolved `NEEDS CLARIFICATION`.

El brief del usuario y la especificación resuelven el alcance. No se requieren
preguntas de planificación adicionales: la única decisión abierta (misión vs.
implementación ad-hoc) ya fue resuelta por el usuario a favor de una misión
gobernada.

## R1 — Dónde calcular las métricas

- **Decision**: Función pura `temporal_metrics(timestamps)` en un módulo nuevo
  `src/flask_serial/timing.py`; `CsiWindow.stats` la invoca bajo su lock y
  `AcquisitionWorker.stats` reutiliza los valores de la ventana.
- **Rationale**: Separa la definición numérica (fácil de testear) de la
  concurrencia (lock de la ventana). Evita duplicar fórmulas entre worker y
  ventana, y evita acumuladores históricos que crecerían sin límite.
- **Alternatives considered**:
  - Calcular directamente dentro de `CsiWindow.stats`: menos archivos, pero
    mezcla cálculo y estado y dificulta probar casos límite sin construir una
    ventana completa.
  - Acumular métricas en `AcquisitionWorker` desde el arranque: reportaría una
    tasa histórica, no la de la ventana actual, incumpliendo el criterio de
    aceptación y el brief ("tasa real de la ventana actual").

## R2 — Qué timestamps usar

- **Decision**: `CsiFrame.timestamp` (que proviene de `real_timestamp` o
  `local_timestamp / 1_000_000`), usando solo diferencias dentro de la ventana.
- **Rationale**: El ESP32 puede reportar uptime (p. ej. 447–450 s), no epoch
  Unix. Las diferencias entre frames del mismo dispositivo son válidas aunque
  el origen no sea epoch. Usar `time.time()` del host mediría latencia de
  transporte, no cadencia de captura.
- **Alternatives considered**:
  - Timestamp de recepción en el host (`_last_frame_time`): útil para frescura
    de la vista, pero incluye latencia serial y no refleja la cadencia del
    dispositivo.
  - Reordenar timestamps antes de calcular: ocultaría huecos reales y
    contradiría el objetivo de diagnosticar la adquisición.

## R3 — Desviación estándar poblacional vs. muestral

- **Decision**: Poblacional (`statistics.pstdev`, `ddof=0`).
- **Rationale**: La ventana es el conjunto completo de observaciones que se
  reporta, no una muestra de una población mayor. Además, con `n = 2` la
  desviación muestral divide por cero; la poblacional está bien definida.
- **Alternatives considered**: Muestral (`stdev`), rechazada por el caso `n = 2`
  y porque describe una inferencia que no se está haciendo.

## R4 — Umbral de hueco

- **Decision**: `dt > 40.0` ms, estricto.
- **Rationale**: Es el umbral literal del brief y de `exp1.txt` (gaps de
  40–75 ms). Un intervalo de exactamente 40.0 ms pertenece a la cadencia densa.
- **Alternatives considered**: `>= 40.0`; rechazada por desviarse del brief y
  por contar como hueco un intervalo que el análisis de referencia no cuenta.

## R5 — Casos degenerados

- **Decision**: `n < 2` o `span <= 0` ⇒ `rate_hz_effective = 0.0`,
  `dt_mean_ms = 0.0`, `dt_std_ms = 0.0`, `gap_count = 0`. Sin excepciones.
- **Rationale**: `/api/status` debe responder incluso al arranque, antes del
  primer frame, y ante timestamps duplicados. Un `None`/`null` complicaría a
  los consumidores sin aportar información; `0.0` es coherente con
  `rejection_rate` cuando no hay muestras.
- **Alternatives considered**: Devolver `None`; rechazada por inconsistencia con
  el resto de `stats` y por obligar a manejar nulos en la vista y en el
  dashboard.

## R6 — Validación sin hardware

- **Decision**: Fixtures sintéticos (uniformes, bimodales, límite 40 ms,
  duplicados, no monótonos) más una prueba opcional contra `ejemplo4.txt`
  (raíz del repo, 100 frames JSON) que se omite si el archivo no existe.
- **Rationale**: El usuario no tiene dispositivos conectados. `ejemplo4.txt`
  es una captura real disponible y `exp1.txt` documenta el patrón bimodal
  esperado (~58 Hz efectivos con ráfagas de ~180 Hz). No se necesita abrir
  ningún puerto serie.
- **Alternatives considered**: Depender de un ESP32 conectado; rechazada por
  bloqueante y no reproducible en CI.
- **Observación de datos**: `ejemplo4.txt` presenta intervalos uniformes de
  ~90 ms (≈11.1 Hz, `gap_count = 99`), no el patrón bimodal de `exp1.txt`.
  Por eso la suite incluye además un fixture bimodal sintético; la captura real
  sirve como caso de regresión, no como única referencia.

## R7 — Sin nuevas dependencias

- **Decision**: Solo biblioteca estándar (`math`, `statistics`) y NumPy ya
  presente.
- **Rationale**: El cálculo es trivial y no justifica un paquete adicional;
  además el charter exige mínima complejidad y no hay gate de supply-chain que
  justifique evaluar un paquete nuevo.

## Adversarial evidence

No se añaden, actualizan ni eliminan dependencias; no aplica el pase
adversarial de supply-chain. Los hallazgos de diseño (ventana vs. acumulado,
uptime vs. epoch, `ddof`) quedan resueltos arriba con su alternativa rechazada.
