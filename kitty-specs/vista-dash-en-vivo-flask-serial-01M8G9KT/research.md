# Research: Vista en vivo de vectores I/Q CSI

**Decision**: mantener `/api/latest` intacto, añadir un proveedor de vista en `src/flask_serial/views/` que lee `CsiWindowSnapshot`, exponer `/views/latest` y renderizar con una aplicación Dash independiente en otro puerto. La vista muestra I/Q complejo y amplitud cruda derivada |I+jQ|.

**Rationale**: el usuario pidió explícitamente un directorio diferenciado dentro de `flask_serial`, pidió no modificar `/api/latest` y eligió Dash independiente. El proveedor detrás de una interfaz preserva la extensibilidad exigida por C-003 (futura fuente de texto serial crudo) sin acoplar la vista al pipeline ni al parseo.

## Resolved decisions

| Decision | Choice | Source |
|---|---|---|
| Alcance de datos | I/Q complejo **y** amplitud cruda derivada | Plan Decision Moment `01M8GBNYWA85XYEWT9D26F407R` |
| Acceso a datos | Nuevo `/views/latest`, sin tocar `/api/latest` | Plan Decision Moment `01M8GBTG2RA8K8YQ1Q1WNT67JY` |
| Renderizado | Dash independiente en otro proceso/puerto | Plan Decision Moment `01M8GBXSD3YJKFZKNBTCXRZ1T2` |
| Ubicación de código | `src/flask_serial/views/` | User plan input |
| Last valid data | Conservar último snapshot válido y mostrar antigüedad | Spec FR-003/FR-004 |

## Data flow findings

- `CsiWindowSnapshot` ya contiene `subcarriers` `(n_frames, n_subcarriers)` de tipo `complex64`, `amplitudes`, `timestamps`, `rssi`, `macs`, `agc_gains` y `noise_floors`.
- `CsiFrame.from_csi_data()` aplica compensación AGC solo si `compensate_agc=True`; `create_app()` lo deja en `False` por defecto. La vista observa la instantánea tal como se publica, con AGC en `1` o `0`, y no aplica compensación propia.
- `/api/latest` actualmente serializa amplitudes y metadatos, **pero no `subcarriers`**; por eso se crea un contrato nuevo en lugar de reutilizarlo.
- JSON no representa complejos: el payload debe enviar `iq.real` e `iq.imag` como matrices paralelas. La amplitud se deriva en el proveedor con `np.abs(subcarriers)` y se etiqueta como cruda, no filtrada.
- El estado de frescura se calcula con `timestamp` del frame más reciente; `warming_up`, `no_data` y `stale` son estados explícitos, no errores.

## Dependency review (supply-chain)

Advisory per project doctrine; not a new blocking gate.

| Dependency | Purpose | Registry authenticity | Freshness | Lifecycle-script discipline | Node Active LTS | Disposition |
|---|---|---|---|---|---|---|
| `dash>=2.14` | UI en vivo independiente | PyPI over HTTPS; verificar nombre exacto `dash` y publicador oficial Plotly antes de fijar versión | Elegir release vigente al implementar; mínimo solo para compatibilidad con Flask 2.x/3.x | Wheel Python; sin `preinstall`/`install`/`postinstall` ejecutados por nuestro código | N/A: el paquete Python incluye assets JS; no se ejecuta `npm install` | Aceptada con pin exacto en implementación |
| `plotly>=5.18` | `go.Heatmap` y gráfico I/Q | PyPI over HTTPS; verificar publicador oficial Plotly | Elegir release vigente y compatible con Dash | Wheel Python; sin scripts de ciclo de vida propios | N/A: assets JS empaquetados | Aceptada con pin exacto en implementación |
| `flask-cors>=4.0` | CORS controlado para el proceso Dash local | PyPI over HTTPS; verificar nombre exacto `flask-cors` | Release vigente compatible con Flask instalado | Wheel Python; sin scripts de ciclo de vida | N/A | Aceptada restringiendo orígenes a `http://127.0.0.1:<dash_port>` y `http://localhost:<dash_port>` |

**Controles comunes**: instalar dentro de un venv, no usar `curl | pip`, no ejecutar scripts de setup arbitrarios, revisar `pip index versions <pkg>` y fijar versiones exactas en el entorno de implementación. El repo no tiene lockfile; la fijación exacta se registrará en los metadatos del entorno, no en la spec.

## Adversarial evidence

Se documenta **deferral** del challenge adversarial completo: el cambio de dependencias afecta solo una herramienta local de visualización en un proyecto académico sin despliegue a producción (DIR-001), y el endpoint se expone únicamente en localhost con CORS restringido. No se registran contested findings en esta ronda. Si la vista llega a exponerse fuera de la máquina local o a manejar credenciales, se debe ejecutar el squad antes de ampliar el alcance y documentar cada disposición (`accepted` / `changed` / `deferred_with_rationale`).

## Alternatives considered

1. **Extender `/api/latest`**: rechazado; el usuario pidió no modificarlo y mezclaría dos contratos con consumidores distintos.
2. **Dash montada en Flask**: rechazado; añadiría el proceso Dash al ciclo de vida de `create_app()` y acoplaría el servidor de adquisición al renderizado.
3. **Jinja + JavaScript propio**: rechazado; descarta la librería de heatmaps que el usuario ya estaba evaluando y aumenta el código de visualización a mantener.
4. **Leer `amplitudes` solas**: rechazado como sustituto; se aceptó como vista adicional (FR-009) junto al I/Q complejo, no en lugar de él.

## Open questions

Ninguna. Los tres Decision Moments de plan relevantes están resueltos y `decision verify` se ejecutará antes de cerrar la fase.
