# Mission Specification: Vista en vivo de vectores I/Q CSI

**Mission Branch**: `feat/vista-dash-en-vivo-flask-serial`  
**Created**: 2026-11-28  
**Status**: Draft  
**Input**: User description: "/spec-kitty.specify vista Dash en vivo sobre la app Flask, dado que el flask serial aun esta sujeto a calibraciones en varios niveles se busca adaptacion al cambio y escalabilidad para fases posteriores del procesamientoby analisis del CSI que abordan los objetivos y actividades descritos"

La vista en vivo observa el vector complejo I/Q parseado más reciente y su evolución en una ventana temporal corta, junto con la magnitud cruda derivada de ese mismo vector. La vista no aplica calibración, filtrado ni métricas de procesamiento: la única derivación permitida es la amplitud cruda |I+jQ|, sin AGC, Hampel ni SSNR. Observa la instantánea tal como se publica, ya sea con compensación AGC activada (`1`) o desactivada (`0`) aguas arriba; la vista solo consume y deriva de esa instantánea, sin transformarla. Su valor está en hacer visible la señal publicada para que el administrador pueda juzgar estabilidad mientras el montaje sigue ajustándose. El texto serial crudo se reconoce como futura fuente auditable, pero no se implementa en esta misión.

## User Scenarios & Testing *(mandatory)*

Flujo principal confirmado durante discovery:

```mermaid
sequenceDiagram
    participant A as Administrador (operador + analista)
    participant V as Vista en vivo
    participant S as Instantánea CSI existente
    A->>V: Abre la vista con el flujo activo
    V->>S: Toma la instantánea más reciente
    S-->>V: Vector I/Q parseado
    V-->>A: Muestra vector y ventana temporal
    alt No hay frames nuevos / cambia puerto o calibración
        V-->>A: Conserva el último vector válido y marca su antigüedad
    end
```

### User Story 1 - Observar el I/Q parseado en vivo (Priority: P1)

Como administrador que ejerce de operador de bancada y analista, quiero abrir una vista mientras el flujo CSI ya está activo para ver el vector I/Q parseado más reciente y su ventana temporal, y confirmar que la señal es estable después de la calibración.

**Why this priority**: Es el resultado central de la misión; sin él no hay retroalimentación visual durante el ajuste del montaje.

**Independent Test**: Con un flujo activo, abrir la vista y verificar que aparece el vector I/Q más reciente junto con su historial inmediato, sin que la vista ofrezca controles para iniciar, detener o reconfigurar la adquisición.

**Acceptance Scenarios**:

1. **Given** un flujo CSI activo que publica vectores I/Q parseados, **When** el administrador abre la vista, **Then** ve el vector más reciente y una ventana temporal de vectores anteriores en menos de 2 segundos desde que el dato está disponible.
2. **Given** la vista abierta durante una calibración en curso, **When** cambia la calibración aguas arriba, **Then** la vista sigue mostrando únicamente el vector I/Q parseado, sin aplicar filtros ni mostrar métricas derivadas.
3. **Given** la vista abierta, **When** el administrador intenta usarla para controlar la adquisición, **Then** la vista no expone ni ejecuta acciones de inicio, parada, cambio de puerto ni reconfiguración.

---

### User Story 2 - Conservar la última medición válida (Priority: P2)

Como administrador, quiero que la vista conserve el último vector I/Q válido cuando dejan de llegar frames o cambia el puerto/calibración, para no perder el contexto de la última medición mientras diagnostico la causa.

**Why this priority**: Evita conclusiones erróneas por pantallas vacías o valores inventados durante interrupciones normales de la bancada.

**Independent Test**: Detener el flujo después de mostrar un vector válido y verificar que el vector permanece visible, que su antigüedad aumenta y que no aparece un valor sustituto.

**Acceptance Scenarios**:

1. **Given** un vector I/Q válido ya mostrado, **When** no llegan frames nuevos, **Then** la vista mantiene ese vector y muestra un indicador explícito de antigüedad o estado desactualizado.
2. **Given** un cambio de puerto o de calibración durante la sesión, **When** aún no llega un vector nuevo del nuevo estado, **Then** la vista conserva el último vector válido y lo marca como desactualizado en lugar de borrarlo.
3. **Given** que nunca ha llegado un vector válido, **When** se abre la vista, **Then** muestra un estado “sin datos aún” y no fabrica un vector.

---

### User Story 3 - Interpretar cada muestra (Priority: P3)

Como administrador, quiero distinguir claramente el índice de subportadora, los componentes I y Q y la magnitud cruda de cada muestra, para interpretar qué parte del vector cambió durante la calibración y leer la matriz como mapa de calor sin perder la fase.

**Why this priority**: Hace que la vista sea útil para análisis sin obligar al usuario a consultar herramientas adicionales.

**Independent Test**: Seleccionar una muestra en la vista y verificar que se identifican su subportadora y sus componentes I/Q.

**Acceptance Scenarios**:

1. **Given** un vector I/Q visible, **When** el administrador inspecciona una muestra, **Then** puede identificar su índice de subportadora y sus componentes I y Q.
2. **Given** una muestra con valores ausentes o dimensión inesperada, **When** la vista la recibe, **Then** conserva el último vector válido y señala la anomalía sin interrumpir la visualización.
3. **Given** un vector I/Q complejo visible, **When** el administrador activa la vista de magnitud, **Then** ve la amplitud cruda derivada de ese mismo vector para cada subportadora y frame, sin que se apliquen AGC, Hampel ni SSNR.

---

### Edge Cases

- **Sin datos iniciales:** la vista se abre antes de que exista un vector válido; muestra “sin datos aún” y no inventa valores.
- **Flujo detenido:** se conserva el último vector válido y se actualiza su antigüedad/estado desactualizado.
- **Cambio de puerto o calibración:** se mantiene el último vector válido hasta que llegue uno nuevo coherente con el nuevo estado.
- **Vector malformado o incompleto:** se mantiene el último vector válido y se señala la anomalía; la vista no se vacía ni deja de actualizar su indicador de estado.
- **Actualizaciones rápidas:** la vista sigue siendo legible y no parpadea ni pierde el último vector válido.
- **Fuente futura de texto serial crudo:** se considera en el diseño de la lógica de la vista como alternativa auditable, pero no se implementa ni se expone en esta misión.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Title | User Story | Priority | Status |
|----|-------|------------|----------|--------|
| FR-001 | Mostrar el vector I/Q parseado más reciente | Como administrador, quiero ver el vector I/Q más reciente para confirmar el estado de la señal. | High | Open |
| FR-002 | Mostrar una ventana temporal de vectores recientes | Como administrador, quiero ver la evolución inmediata del vector para detectar inestabilidad. | High | Open |
| FR-003 | Conservar el último vector válido ante ausencia de datos | Como administrador, quiero conservar la última medición válida para no perder contexto cuando el flujo se detiene. | High | Open |
| FR-004 | Indicar antigüedad o estado desactualizado | Como administrador, quiero saber cuándo lo mostrado ya no es reciente para interpretarlo correctamente. | High | Open |
| FR-005 | Identificar subportadora y componentes I/Q | Como administrador, quiero distinguir cada muestra para interpretar qué cambió. | Medium | Open |
| FR-006 | No alterar ni procesar la señal | Como administrador, quiero ver la señal tal como se parseó para evaluar la calibración sin interferencias de la vista. | High | Open |
| FR-007 | No controlar la adquisición desde la vista | Como administrador, quiero que la vista sea solo observación para no modificar accidentalmente la corrida. | Medium | Open |
| FR-008 | Señalar la ausencia inicial de datos | Como administrador, quiero saber que aún no hay datos válidos en lugar de ver un vector inventado. | Medium | Open |
| FR-009 | Mostrar la amplitud cruda derivada del I/Q | Como administrador, quiero ver también |I+jQ| por subportadora y frame para leer la matriz como mapa de calor sin perder el vector complejo. | High | Open |

### Non-Functional Requirements

| ID | Title | Requirement | Category | Priority | Status |
|----|-------|-------------|----------|----------|--------|
| NFR-001 | Frescura percibida | Con el flujo activo, el vector más reciente se refleja en la vista en ≤ 2 segundos desde que el dato está disponible, en el 100 % de las corridas de prueba. | Performance | High | Open |
| NFR-002 | Legibilidad durante actualizaciones | Con actualizaciones de hasta 10 por segundo, la vista permanece legible, sin parpadeos que impidan identificar el último vector válido. | Usability | Medium | Open |
| NFR-003 | Integridad de los datos mostrados | La vista nunca muestra valores sintéticos: si no existe un vector válido, lo indica explícitamente en el 100 % de los casos de prueba. | Reliability | High | Open |
| NFR-004 | Independencia de la calibración | Un cambio en la calibración aguas arriba no modifica el formato ni el significado de lo mostrado: el 100 % de los casos siguen mostrando el vector y la amplitud cruda derivados de la instantánea publicada, con compensación AGC en `1` o `0`; la vista no aplica AGC, Hampel ni SSNR. | Adaptability | High | Open |
| NFR-005 | No interferencia | La visualización simultánea de un administrador no interrumpe ni retrasa el flujo CSI en más de 1 segundo respecto a una sesión sin vista. | Performance | Medium | Open |

### Constraints

| ID | Title | Constraint | Category | Priority | Status |
|----|-------|------------|----------|----------|--------|
| C-001 | Fuente actual | La vista consume la instantánea de vectores I/Q parseados ya publicada por el servidor existente; no abre ni parsea el puerto directamente en esta misión. | Technical | High | Open |
| C-002 | Procesamiento diferido | Quedan fuera del alcance AGC, Hampel, sustracción de línea base, varianza/media, SSNR, ganancia, exportación y heatmaps offline. | Scope | High | Open |
| C-003 | Extensibilidad auditable | El texto serial crudo tal como sale del puerto se considera futura fuente alternativa; la lógica de la vista debe poder incorporarlo sin cambiar la representación, pero no se implementa ahora. | Technical | Medium | Open |
| C-004 | Sin control operativo | La vista no inicia, detiene ni reconfigura el flujo serie ni el puerto. | Operational | Medium | Open |
| C-005 | Patrón de diseño pendiente | La decisión del patrón de diseño definitivo del sistema queda fuera de esta misión y no debe condicionar el comportamiento aquí especificado. | Scope | Medium | Open |

### Key Entities *(include if feature involves data)*

- **Vector I/Q parseado**: muestra compleja por subportadora y frame tal como se publica en la instantánea de la ventana existente; puede reflejar la configuración de calibración aguas arriba (AGC en `1` o `0`) sin que la vista aplique transformación adicional. Atributos: índice de subportadora, componentes I y Q, marca de tiempo de disponibilidad.
- **Ventana temporal reciente**: secuencia ordenada de vectores I/Q parseados. Atributos: tamaño de ventana, orden temporal, último vector válido.
- **Estado de frescura**: indicador de si lo mostrado es reciente o desactualizado. Atributos: antigüedad, motivo de desactualización (sin frames, cambio de puerto, cambio de calibración).
- **Fuente CSI**: origen de los datos observados. Atributos: tipo (instantánea I/Q actual; texto serial crudo como futura fuente), disponibilidad, coherencia del vector.
- **Amplitud cruda derivada**: magnitud |I+jQ| calculada directamente del vector complejo tal como se publica; la vista no aplica calibración ni filtrado. Atributos: subportadora, frame, valor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con el flujo activo, el administrador ve el vector I/Q más reciente y su ventana temporal en menos de 2 segundos desde que el dato está disponible, en el 100 % de las corridas de prueba.
- **SC-002**: Al detener el flujo, el último vector válido permanece visible y su antigüedad sigue actualizándose; en 0 de 10 corridas de prueba aparece un vector inventado o una pantalla vacía sin indicación.
- **SC-003**: En al menos 9 de 10 sesiones de calibración, el administrador confirma visualmente la estabilidad del vector I/Q sin consultar herramientas adicionales.
- **SC-004**: Tras cambiar la calibración aguas arriba, el 100 % de los casos siguen mostrando el vector publicado y su amplitud cruda derivada, sin que la vista aplique filtros ni transformaciones.
- **SC-005**: La futura incorporación del texto serial crudo no exige cambiar la interpretación de la vista: 0 cambios en la representación durante la revisión de diseño de extensibilidad.

## Domain Language

- **Vector I/Q parseado** *(término canónico)*: muestra compleja por subportadora y frame tal como se publica en la instantánea existente; puede reflejar AGC en `1` o `0` aguas arriba, sin que la vista transforme ese vector. Evitar: “matriz procesada”, “amplitud filtrada”, “métrica derivada”.
- **Amplitud cruda derivada** *(término canónico)*: magnitud |I+jQ| del vector tal como se publica; la vista no aplica AGC/Hampel ni SSNR. No debe confundirse con “amplitud filtrada” ni con “amplitud compensada”.
- **Texto serial crudo** *(término canónico, fase futura)*: línea sin parsear tal como sale del puerto. Se considera en el diseño de la lógica de la vista como fuente auditable, pero no se implementa en esta misión.
- **Vista en vivo** *(término canónico)*: actualización periódica de la instantánea más reciente para observación; no implica control de adquisición ni procesamiento.
- **Estado desactualizado** *(término canónico)*: condición en la que se conserva el último vector válido y se hace explícita su antigüedad.

## Assumptions

- El servidor existente ya publica una instantánea del vector I/Q parseado, con independencia de que la compensación AGC esté en `1` o `0`, y la vista la consume tal como se publica, sin modificarla.
- La vista se ejecuta como un proceso Dash independiente en la misma máquina de bancada y consulta la aplicación Flask existente; no se monta en el ciclo de vida de `create_app()`.
- El administrador accede a la vista desde el mismo entorno de bancada donde ocurre la captura.
- El flujo CSI puede estar activo antes de que la vista se abra; la vista no es responsable de iniciarlo.
- La calibración puede cambiar durante la sesión sin que cambie el contrato de lo observado: la instantánea publicada y su amplitud cruda derivada.

## Dependencies

- Flujo CSI activo que produce vectores I/Q parseados.
- Instantánea CSI disponible en el servidor existente.
- No depende del pipeline de procesamiento, de CSIKit ni de módulos estadísticos en esta misión.

## Scope

**Incluido:** observación en vivo del vector I/Q parseado tal como se publica y de su amplitud cruda derivada, ventana temporal reciente, identificación de subportadoras y componentes I/Q, conservación del último vector válido e indicación de frescura/estado desactualizado.

**Excluido:** AGC, Hampel, sustracción de línea base, varianza/media, SSNR/ganancia, heatmaps o exportación offline, texto serial crudo implementado, control de adquisición/puerto y decisión del patrón de diseño definitivo.
