# Spec 01: OpenPlant Sim, simulador de planta (MQTT + OPC UA)

- Estado: **aprobado** (2026-12-15)
- Proyecto: `projects/01-openplant-sim`
- ADRs relacionados: 0002 a 0007

OpenPlant Sim simula una línea de producción configurable desde YAML: ciclos, paros, scrap y fallas
inyectables. Publica la telemetría en vivo por MQTT, con topics ISA-95, y por OPC UA. Es la fuente
de datos de todo el monorepo: el proyecto 02 la ingiere y del 03 en adelante se calcula OEE sobre
ella. Por eso los datos tienen que ser realistas, reproducibles con una semilla y verificables.

---

## 1. Problema y usuario

**Problema.** Para practicar IIoT, OEE o mantenimiento predictivo hace falta una planta que emita
datos. Las plantas reales no están disponibles y sus datos son confidenciales. Los simuladores que
hay son demos de una sola señal (un "temperature sensor" con ruido) o productos cerrados. Ninguno da
estados de máquina, contadores y fallas con una verdad de referencia contra la cual validar.

**Usuario concreto.** Ana es ingeniera de datos y nunca trabajó en manufactura. Quiere armar un
pipeline MQTT → base de datos → dashboard de OEE en su laptop. Tiene Docker y nada más. Necesita:

1. levantar una planta con un comando;
2. entender qué publica cada topic sin leer código;
3. saber cuál es el OEE "correcto" para comprobar que su pipeline calcula bien;
4. provocar una falla a propósito y ver que su alerta salta.

**Usuario secundario.** Los proyectos 02 a 10 de este monorepo, que consumen estos datos.

## 2. Alcance del MVP

### Dentro

| Área | Incluye |
|---|---|
| Topología | Línea **lineal**: celdas en serie con buffers finitos entre ellas. |
| Estados | `RUNNING`, `IDLE`, `DOWN`, `BLOCKED`, `STARVED`, con código de razón del paro. |
| Comportamiento | Tiempo de ciclo aleatorio, scrap por pieza (Bernoulli), averías (MTBF/MTTR), microparos. |
| Señales | Señales analógicas por celda (temperatura, presión, carga de husillo...) con ruido. |
| Fallas | Programadas en el YAML y en tiempo de ejecución por un topic de comando MQTT. |
| Tiempo | Reloj simulado con `speed`: `1` = tiempo real, `60` = 1 h en 1 min, `0` = máxima velocidad. |
| Reproducibilidad | Misma semilla, escenario y `start_time` fijo → mismo flujo de mensajes (salvo `wall_ts`). |
| Salidas | MQTT (Mosquitto) y servidor OPC UA de solo lectura. |
| Escenarios | Embotelladora, línea de ensamble y celda CNC, incluidos en el repo. |
| Verdad de referencia | Al terminar, el simulador escribe el OEE real por celda en un archivo JSON. |
| Arranque | `docker compose up` levanta Mosquitto y el simulador con la embotelladora, en continuo a `speed: 1` hasta detenerlo. |
| Resiliencia | Reconexión automática a MQTT con backoff exponencial (1 s a 30 s), sin perder el estado de la simulación. |

### Fuera (y por qué)

| Fuera | Razón |
|---|---|
| Topologías en paralelo o con ramas | Duplican la complejidad del motor. Se agregan cuando un proyecto las pida. |
| Sparkplug B / Protobuf | JSON es legible para el usuario objetivo. Ver ADR 0006. |
| Escritura y métodos OPC UA (inyectar fallas por OPC UA) | Un solo camino de comandos en el MVP (MQTT). |
| Seguridad OPC UA (certificados, usuarios) y TLS en MQTT | Es una demo local. Va a la lista de riesgos. |
| Turnos, órdenes de producción y cambios de producto | Útiles para OEE avanzado. Se piden en el spec 03. |
| UI propia | Para mirar los datos alcanza con MQTT Explorer o UaExpert. |
| Persistencia de mensajes | Es tarea del proyecto 02. |

## 3. Arquitectura

```mermaid
flowchart LR
    subgraph sim["openplant-sim (contenedor)"]
        cfg["Escenario YAML<br/>(pydantic)"] --> eng
        eng["Motor SimPy<br/>celdas, buffers, fallas"] -->|eventos| bus["Bus interno<br/>(asyncio.Queue acotada)"]
        clk["Reloj<br/>speed"] -->|avanza| eng
        bus --> mqttpub["Publicador MQTT<br/>(aiomqtt)"]
        bus --> opcua["Servidor OPC UA<br/>(asyncua)"]
        bus --> gt["Verdad de referencia<br/>ground_truth.json"]
        cmd["Comandos de falla"] --> eng
    end
    mqttpub -->|"openplant/#"| broker[("Mosquitto 2<br/>:1883")]
    broker -->|"openplant/.../_cmd/fault"| cmd
    opcua -->|"opc.tcp :4840"| uaclient["Clientes OPC UA<br/>(UaExpert)"]
    broker --> consumers["Proyecto 02,<br/>MQTT Explorer,<br/>verificador OEE"]
```

**Cómo fluye un evento.** El reloj avanza el motor SimPy un paso. Una celda termina una pieza y
emite `counts`, o cambia de estado y emite `state`. El evento va al bus. De ahí lo consumen tres
destinos independientes: MQTT publica, OPC UA actualiza el nodo y el acumulador actualiza la verdad
de referencia. Los comandos de falla que llegan por MQTT se aplican en el siguiente paso del motor.

**Si el broker se cae.** El publicador MQTT reintenta la conexión con backoff exponencial: espera
1 s, 2 s, 4 s, 8 s, 16 s y luego 30 s entre intentos, hasta que el broker vuelve. Mientras tanto, los
mensajes se acumulan en la cola del bus. La cola es acotada (por defecto 100 000 mensajes): si se
llena, el motor espera a que se vacíe en lugar de descartar mensajes. Así no se pierde ni el estado
de la simulación ni ningún `seq`; a lo sumo el tiempo simulado se atrasa respecto al real. Al
reconectar, el publicador vacía la cola en orden y vuelve a publicar `_status: online`.

**Reglas de diseño.**

- El motor es puro: no hace I/O ni conoce MQTT ni OPC UA. Se prueba sin red.
- Cada celda tiene su propio `random.Random`, derivado de la semilla y del id de la celda.
- Las fallas inyectadas no consumen números del generador aleatorio de la celda. Así inyectar una
  falla no cambia lo que pasa después en otras celdas (ver ADR 0005).
- El motor nunca descarta un mensaje: si un consumidor va lento, el motor espera (contrapresión).
  Eso es lo que permite correr a `speed: 0` sin perder datos.

## 4. Interfaces

### 4.1 Jerarquía ISA-95 y topics MQTT

Formato:

```text
openplant/{site}/{area}/{line}/{cell}/{message_type}
```

| Nivel ISA-95 | Ejemplo | Origen |
|---|---|---|
| empresa | `openplant` | Fijo |
| sitio | `demo-site` | `site` del YAML |
| área | `bottling` | `area` |
| línea | `line1` | `line` |
| celda | `filler` | `cells[].id` |

Reglas de nombres: slugs en minúscula y kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`). El pydantic los
valida al cargar el YAML.

| Topic | Tipo | QoS | Retain | Cuándo se publica |
|---|---|---|---|---|
| `…/{line}/{cell}/state` | estado | 1 | sí | En cada cambio de estado. |
| `…/{line}/{cell}/counts` | contadores | 1 | sí | Al terminar cada pieza (buena o scrap). |
| `…/{line}/{cell}/telemetry` | señales | 1 | no | Cada `telemetry_interval_s` simulados. |
| `…/{line}/{cell}/event` | evento | 1 | no | Al iniciar o terminar una falla y en cada microparo. |
| `…/{line}/_status` | estado del simulador | 1 | sí | Al arrancar, al reconectar y como Last Will (`offline`). |
| `…/{line}/_event` | evento de línea | 1 | no | Al rechazar un comando (`COMMAND_REJECTED`). |
| `…/{line}/_cmd/fault` | comando (entrada) | 1 | no | Lo publica el usuario para inyectar una falla. |

Todo mensaje que publica el simulador va con QoS 1, incluida la telemetría. Como `seq` es uno solo
por celda, perder un mensaje de telemetría abriría un hueco que no se distingue de una pérdida real.

El prefijo `_` marca los topics de la línea que no son celdas, para que `+/state` no los capture.

Ejemplo completo: `openplant/demo-site/bottling/line1/filler/state`.

### 4.2 Campos comunes a todos los mensajes

| Campo | Tipo | Descripción |
|---|---|---|
| `schema_version` | int | Versión del esquema. MVP: `1`. |
| `ts` | string RFC 3339, UTC, con milisegundos | Tiempo del evento derivado del reloj de simulación: `start_time` del escenario + segundos simulados. Si `start_time` es `null`, se toma la hora real UTC al arrancar el simulador. Ej.: `2026-01-05T06:12:31.500Z`. Es la marca que se usa para calcular. |
| `wall_ts` | string RFC 3339, UTC, con milisegundos | Tiempo real de publicación. Solo informativo; no entra en el determinismo. |
| `seq` | int | Secuencia por celda, monótona creciente desde 0, **compartida por todos los tipos de mensaje** de la celda (`state`, `counts`, `telemetry`, `event`). Sube de a 1 sin huecos, así un hueco indica un mensaje perdido. Los mensajes de línea (`_status`, `_event`) llevan su propio `seq` de línea con la misma regla. |
| `cell_id` | string | Id de la celda (falta en los mensajes de línea). |

`seq` no se reinicia al reconectar con el broker; solo vuelve a 0 cuando arranca el simulador. Los
comandos (`_cmd/fault`) los escribe el usuario y no llevan `seq`.

Los esquemas formales (JSON Schema draft 2020-12) se escriben en
`projects/01-openplant-sim/schemas/*.schema.json` como parte de la tarea T6, y las pruebas validan
cada mensaje contra ellos.

### 4.3 Mensajes

**`state`**

```json
{
  "schema_version": 1, "ts": "2026-01-05T06:12:31.500Z", "wall_ts": "2026-12-15T10:00:01.112Z",
  "seq": 8421, "cell_id": "capper",
  "state": "DOWN", "previous_state": "RUNNING",
  "reason_code": "breakdown", "fault_id": "f-0003"
}
```

| Campo | Valores |
|---|---|
| `state`, `previous_state` | `RUNNING`, `IDLE`, `DOWN`, `BLOCKED`, `STARVED` |
| `reason_code` | `null` si `RUNNING`. Si no: `breakdown`, `microstop`, `jam`, `blocked`, `starved`, `no_demand`. `blocked` y `starved` tienen código propio para poder excluirlos del OEE más adelante. |
| `fault_id` | Id de la falla que causó el estado, o `null` |

**`counts`** (contadores acumulados desde el arranque; nunca bajan)

```json
{
  "schema_version": 1, "ts": "2026-01-05T06:12:30.900Z", "wall_ts": "…",
  "seq": 1583, "cell_id": "filler",
  "total_count": 1520, "good_count": 1504, "scrap_count": 16,
  "last_part_good": true, "ideal_cycle_time_s": 0.5
}
```

**`telemetry`**

```json
{
  "schema_version": 1, "ts": "2026-01-05T06:12:35.000Z", "wall_ts": "…",
  "seq": 1584, "cell_id": "filler",
  "signals": {
    "fill_pressure_bar": {"value": 2.512, "unit": "bar", "quality": "GOOD"},
    "product_temp_c": {"value": 4.1, "unit": "degC", "quality": "GOOD"}
  }
}
```

`quality`: `GOOD`, `UNCERTAIN` o `BAD`. Las fallas de sensor no cambian `quality`, porque un
sensor desviado o congelado no sabe que lo está. La excepción es `sensor_dropout`, que la pone en
`BAD`.

**`event`**

```json
{
  "schema_version": 1, "ts": "…", "wall_ts": "…", "seq": 1585, "cell_id": "filler",
  "event_type": "FAULT_STARTED",
  "fault_id": "f-0002", "fault_type": "sensor_drift", "source": "scenario",
  "params": {"signal": "fill_pressure_bar", "rate_per_s": 0.001}, "duration_s": 1200
}
```

| Campo | Valores |
|---|---|
| `event_type` | `FAULT_STARTED`, `FAULT_CLEARED`, `MICROSTOP` |
| `source` | `scenario` (programada en el YAML) o `command` (llegó por `_cmd/fault`) |

**`_status`** (retenido; el Last Will publica el mismo payload con `status: "offline"`). `start_time`
es el valor efectivo, ya resuelto si en el YAML era `null`, para poder repetir la corrida.

```json
{
  "schema_version": 1, "ts": "…", "wall_ts": "…", "seq": 0,
  "status": "online", "scenario": "bottling", "seed": 42,
  "speed": 1, "start_time": "2026-12-15T10:00:00.000Z", "sim_version": "0.1.0"
}
```

**`_cmd/fault`** (entrada)

```json
{
  "command_id": "cli-7f3a", "cell_id": "labeler", "fault_type": "breakdown",
  "duration_s": 300, "params": {}
}
```

Si el comando es inválido, el simulador lo descarta, lo registra en el log y publica en
`…/{line}/_event` un mensaje con `event_type: "COMMAND_REJECTED"`, el `command_id` (si se pudo
leer) y el motivo. Nunca se cae por un comando mal formado.

### 4.4 Nodos OPC UA

- Endpoint: `opc.tcp://0.0.0.0:4840/openplant/`, política `None`, acceso anónimo, solo lectura.
- Namespace URI: `urn:openplant:sim`.
- La jerarquía de objetos refleja la de ISA-95:

```text
Objects
└── OpenPlant                       (Object)
    └── demo-site                   (Object, sitio)
        └── bottling                (Object, área)
            └── line1               (Object, línea)
                ├── Status          (String: online/offline)
                └── filler          (Object, celda)
                    ├── State             String   "RUNNING"
                    ├── ReasonCode        String   "" si no hay paro
                    ├── TotalCount        Int64
                    ├── GoodCount         Int64
                    ├── ScrapCount        Int64
                    ├── IdealCycleTimeS   Double
                    ├── LastUpdate        DateTime (tiempo simulado)
                    └── Signals           (Object)
                        └── fill_pressure_bar  Double  (EURange/unidad en la descripción)
```

NodeIds de tipo string y estables: `ns=<idx>;s=openplant.demo-site.bottling.line1.filler.TotalCount`.
Así un cliente puede apuntar a un NodeId fijo sin navegar el árbol.

## 5. Configuración del escenario (YAML)

Los escenarios viven en `projects/01-openplant-sim/scenarios/`. Se elige con la variable de
entorno `SIM_SCENARIO` (por defecto `bottling`). Todo valor del YAML se puede pisar con variables de
entorno `SIM_SEED`, `SIM_SPEED` y `SIM_DURATION_S`.

### 5.1 Formato

```yaml
schema_version: 1
scenario: bottling            # nombre corto, se publica en _status
seed: 42
start_time: null              # origen del tiempo simulado; null = hora real UTC al arrancar.
                              # Fijo (ej. "2026-01-05T06:00:00Z") para corridas deterministas.
speed: 1                      # 1 = tiempo real; 60 = 60x; 0 = máxima velocidad
duration_s: null              # segundos simulados; null = continuo hasta detenerlo
telemetry_interval_s: 5

# jerarquía ISA-95: openplant/{site}/{area}/{line}/{cell}; slugs en kebab-case
site: demo-site
area: bottling
line: line1

source:                       # alimentación de la primera celda
  interarrival_s: 0.45        # null = materia prima infinita

cells:                        # en orden de flujo; la salida de una es la entrada de la siguiente
  - id: filler
    ideal_cycle_time_s: 0.5
    cycle_time: {dist: lognormal, mean_s: 0.53, std_s: 0.04}
    scrap_probability: 0.01
    breakdowns:
      mtbf_s: 5400            # tiempo medio entre fallas (exponencial)
      mttr: {dist: lognormal, mean_s: 420, std_s: 180}
    microstops:
      probability_per_cycle: 0.002
      duration_s: {dist: uniform, min_s: 5, max_s: 40}
    buffer_out_capacity: 60   # piezas entre esta celda y la siguiente
    signals:
      - {name: fill_pressure_bar, unit: bar, nominal: 2.5, noise_std: 0.03}
      - {name: product_temp_c, unit: degC, nominal: 4.0, noise_std: 0.2}

faults:                       # fallas programadas (tiempo simulado desde start_time)
  - {at_s: 3600, cell: capper, type: breakdown, duration_s: 900}
  - {at_s: 7200, cell: filler, type: sensor_drift, duration_s: 1800,
     params: {signal: fill_pressure_bar, rate_per_s: 0.0005}}
```

### 5.2 Distribuciones admitidas

| `dist` | Parámetros | Uso típico |
|---|---|---|
| `fixed` | `value_s` | Pruebas y máquinas automáticas muy estables. |
| `normal` | `mean_s`, `std_s` | Truncada: se descartan valores ≤ 0. |
| `lognormal` | `mean_s`, `std_s` | Tiempo de ciclo y de reparación (sin negativos, cola a la derecha). |
| `uniform` | `min_s`, `max_s` | Microparos. |
| `exponential` | `mean_s` | Tiempo entre fallas (`mtbf_s` es un atajo de esta). |

### 5.3 Fallas inyectables

| `type` | Efecto | `params` |
|---|---|---|
| `breakdown` | La celda pasa a `DOWN` (`breakdown`) durante `duration_s`. La pieza en curso se retoma después. | — |
| `jam` | La celda pasa a `DOWN` (`jam`) y la pieza en curso se descarta como scrap. | — |
| `slowdown` | El tiempo de ciclo se multiplica por `factor` (pérdida de rendimiento sin paro). | `factor` |
| `scrap_surge` | La probabilidad de scrap sube a `probability`. | `probability` |
| `sensor_drift` | Se suma a la señal un desvío que crece linealmente. | `signal`, `rate_per_s` |
| `stuck_sensor` | La señal se congela en su último valor. | `signal` |
| `spike` | Valores atípicos aleatorios en la señal. | `signal`, `magnitude`, `probability` |
| `sensor_dropout` | La señal se publica con `value: null` y `quality: BAD`. | `signal` |

Las cuatro primeras afectan el OEE. Las cuatro de sensor solo afectan la telemetría: sirven para
probar detección de anomalías (proyectos 05 y 10) sin ensuciar el OEE.

### 5.4 Los tres escenarios previstos

Los tres usan `site: demo-site` y `line: line1`; el área es `bottling`, `assembly` o `machining`.

| Escenario | Archivo | Celdas en orden | Rasgo distintivo |
|---|---|---|---|
| Embotelladora | `bottling.yaml` | `depalletizer` → `filler` → `capper` → `labeler` → `case-packer` | Alta velocidad (ciclo ≈ 0.5 s), microparos frecuentes, cuello de botella en `labeler`. Señales: presión de llenado, temperatura del producto, torque de tapado. |
| Línea de ensamble | `assembly.yaml` | `kitting` → `press-fit` → `screwing` → `manual-station` → `eol-test` | Ciclo ≈ 45 s, estación manual con mucha variabilidad (`std` alto), el scrap se detecta casi todo en `eol-test`. Señales: fuerza de prensado, torque de atornillado, corriente de prueba. |
| Celda CNC | `cnc.yaml` | `saw` → `cnc-mill` → `deburr` → `cmm-inspection` | Ciclo largo (≈ 6 min en `cnc-mill`), pocas averías pero largas (MTTR de horas). Señales: carga de husillo, vibración, temperatura de refrigerante. La falla programada `sensor_drift` en vibración imita el desgaste de herramienta. |

Los tres escenarios están calibrados para que el OEE de la línea quede en un rango creíble
(embotelladora 60–75 %, ensamble 65–80 %, CNC 50–70 %). El rango exacto se mide y se escribe en el
README (tarea T10).

## 6. Métrica de éxito

**Métrica principal: el OEE recalculado desde MQTT coincide con la verdad de referencia.**

| Métrica | Umbral | Cómo se mide |
|---|---|---|
| **M1. Exactitud del OEE** | Diferencia ≤ 0.5 puntos porcentuales en A, P, Q y OEE, por celda, en los 3 escenarios. | `make verify`: corre cada escenario un turno de 8 h simuladas a `speed: 0` con semilla fija. Un verificador independiente (`tools/oee_check.py`) se suscribe a `openplant/#`, calcula OEE solo con `state` y `counts`, y lo compara con `ground_truth.json`. Sale con código ≠ 0 si algún valor se pasa del umbral. |
| **M2. Cero pérdidas** | 0 huecos en `seq` de ninguna celda durante la corrida de M1. | Lo reporta el mismo verificador. |
| **M3. Determinismo** | Dos corridas con la misma semilla y el mismo `start_time` fijo producen el mismo hash del flujo de mensajes (sin `wall_ts`). | Prueba automatizada en `make test`, con el motor sin red. |
| **M5. Velocidad máxima** | Un turno de 8 h de la embotelladora (el escenario con más mensajes) a `speed: 0` termina en menos de 60 s, contando hasta el último mensaje publicado en el broker. | `make verify` cronometra cada corrida y falla si pasa de 60 s. |
| **M4. Tiempo hasta el primer dato** | ≤ 3 min desde `git clone` hasta ver mensajes en `openplant/#`, con las imágenes base ya descargadas. | Medición manual cronometrada en una máquina limpia, anotada en el README. |

Fórmulas que usa el verificador (y la verdad de referencia), por celda:

- Tiempo planificado = duración simulada (el MVP no tiene paros planificados).
- **A** = tiempo en `RUNNING` / tiempo planificado.
- **P** = (`ideal_cycle_time_s` × `total_count`) / tiempo en `RUNNING`.
- **Q** = `good_count` / `total_count`.
- **OEE** = A × P × Q.

`BLOCKED` y `STARVED` cuentan como pérdida de disponibilidad en el OEE de la máquina. Así lo hace la
mayoría de los MES, y queda documentado en el README. Como llevan `reason_code` propio (`blocked`,
`starved`), un consumidor puede excluirlos después si su planta los trata distinto.

## 7. Criterios de aceptación

| # | Dado | Cuando | Entonces |
|---|---|---|---|
| CA1 | un clon limpio del repo con Docker | ejecuto `docker compose up` en `projects/01-openplant-sim` | Mosquitto queda sano y en menos de 30 s aparecen mensajes en `openplant/demo-site/bottling/line1/#`, a `speed: 1`, y el simulador sigue corriendo hasta que lo detengo. |
| CA2 | el simulador corriendo | me suscribo a `openplant/#` | cada mensaje valida contra su JSON Schema, su topic cumple `openplant/{site}/{area}/{line}/{cell}/{type}` con slugs kebab-case, y su `ts` es RFC 3339 UTC con milisegundos. |
| CA3 | el escenario `bottling` con `seed: 42` y `start_time: "2026-01-05T06:00:00Z"` | lo corro dos veces con el motor sin red | los dos flujos de mensajes (sin `wall_ts`) tienen el mismo hash. |
| CA4 | una falla `breakdown` programada en `capper` en `at_s: 3600` con `duration_s: 900` | el reloj simulado llega a 3600 s | `capper/state` publica `DOWN` con `reason_code: breakdown`, y vuelve a `RUNNING` a los 4500 s. Durante el paro, `labeler` pasa a `STARVED` (`reason_code: starved`) cuando se vacía su buffer de entrada y `filler` pasa a `BLOCKED` (`reason_code: blocked`) cuando se llena su buffer de salida. |
| CA5 | el simulador corriendo | publico en `…/line1/_cmd/fault` un comando `breakdown` válido para `labeler` | en el siguiente paso del motor `labeler/event` publica `FAULT_STARTED` con `source: command` y `labeler/state` pasa a `DOWN`. |
| CA6 | el simulador corriendo | publico un comando con `cell_id` inexistente o JSON inválido | el simulador sigue corriendo y publica en `…/line1/_event` un `COMMAND_REJECTED` con el motivo. |
| CA7 | el simulador corriendo | detengo el contenedor del simulador abruptamente (`docker kill`) | `…/line1/_status` queda retenido con `status: offline` (Last Will). |
| CA8 | el simulador corriendo a `speed: 1` | detengo Mosquitto (`docker compose stop mosquitto`), espero 20 s y lo vuelvo a arrancar | el simulador no se reinicia; reintenta la conexión con esperas de 1, 2, 4, 8, 16 y hasta 30 s (visibles en el log); al volver el broker reconecta y publica `_status: online`; los contadores de cada celda siguen desde donde estaban (no vuelven a 0); y el `seq` de cada celda no tiene huecos ni repeticiones antes, durante y después de la caída. Se prueba con una prueba de integración que detiene y arranca un Mosquitto real. |
| CA9 | el simulador corriendo | me conecto con un cliente OPC UA a `opc.tcp://localhost:4840/openplant/` | veo el árbol `OpenPlant/demo-site/bottling/line1/<celda>`, y `TotalCount` coincide con el último `counts` de MQTT. |
| CA10 | cualquiera de los 3 escenarios | ejecuto `make verify` | corre un turno de 8 h a `speed: 0`, se cumplen M1, M2 y M5, y el comando sale con código 0. |
| CA11 | un YAML con un error (celda sin `id`, probabilidad > 1, nombre con mayúsculas) | arranco el simulador | termina con código ≠ 0 y un mensaje que nombra el campo y la regla incumplida, sin traceback. |
| CA12 | `speed: 60` | corro 60 s reales | el tiempo simulado avanzó 3600 s ± 2 %. |
| CA13 | el escenario `bottling` con `speed: 0` y `duration_s: 28800` (turno de 8 h) | lo corro con Mosquitto | termina en menos de 60 s reales, con el último mensaje ya publicado en el broker y sin huecos de `seq`. |
| CA14 | cualquier celda | recorro todos sus mensajes en orden de llegada | el primero tiene `seq: 0` y cada uno siguiente tiene exactamente `seq` + 1, sin importar el tipo de mensaje. |
| CA15 | un escenario sin `start_time` (o con `start_time: null`) y `speed: 1` | arranco el simulador | el `ts` del primer mensaje está a menos de 2 s de la hora real UTC del arranque, los siguientes avanzan con el reloj real, y `_status` publica el `start_time` efectivo. Con un `start_time` fijo en el YAML, el primer `ts` es exactamente ese valor. `make verify` y las pruebas siempre usan un `start_time` fijo en el YAML que cargan, para ser deterministas. |

## 8. Plan de tareas

Cada tarea es una rama y un PR de máximo ~400 líneas, con sus pruebas.

| # | Tarea | Depende de | Modelo sugerido | Entregable |
|---|---|---|---|---|
| T1 | Esqueleto del proyecto: `pyproject.toml` (uv), `Makefile` (`up`, `test`, `lint`, `verify`), Dockerfile, `docker-compose.yml` con Mosquitto y su healthcheck, `.env.example`, licencia. | — | haiku (`scaffolder`) | `make lint` y `make test` pasan en vacío; Mosquitto sano en compose. |
| T2 | Modelo del escenario: pydantic + carga YAML + override por env + validación de nombres ISA-95 + `start_time` opcional (`null` por defecto). Los 3 YAML de escenario. | T1 | sonnet | CA11. Los 3 escenarios cargan. |
| T3 | Motor de simulación: celdas, buffers, estados, tiempos de ciclo, scrap, averías, microparos, RNG por celda, eventos al bus. | T2 | **opus** | CA3 y la parte del motor de CA4. Es el núcleo y lo más sutil (interrupciones y determinismo). |
| T4 | Fallas: programadas desde el YAML y por API interna (`inject(fault)`); efectos sobre señales. | T3 | sonnet | Cada `type` de 5.3 con su prueba. |
| T5 | Reloj y runner: avanzar SimPy desde asyncio con `speed` (incluido `0` = máxima velocidad), resolver `start_time: null` a la hora real UTC, marcas `ts` RFC 3339, `seq` por celda, cola acotada con contrapresión, apagado limpio. | T3 | sonnet | CA12, CA14, CA15 y la parte del motor de CA13. |
| T6 | Publicador MQTT: topics, payloads, JSON Schemas, Last Will, reconexión con backoff exponencial (1 s a 30 s) y prueba de integración que detiene y arranca Mosquitto, suscripción a `_cmd/fault`. | T4, T5 | sonnet | CA2, CA5, CA6, CA7, CA8. |
| T7 | Servidor OPC UA: árbol desde el escenario, actualización desde el bus. | T5 | sonnet | CA9. |
| T8 | Verdad de referencia y verificador: `ground_truth.json` + `tools/oee_check.py` + `make verify` (turno de 8 h a `speed: 0`, cronometrado). | T6 | sonnet | CA10 y CA13 (M1, M2, M5). |
| T9 | Prueba de punta a punta en CI: compose con Mosquitto real, una corrida corta de cada escenario y la prueba de reconexión de T6. Calibración de los 3 escenarios dentro de sus rangos de OEE. | T6, T7, T8 | sonnet | CA1, CA4 completo, CA8 en CI. |
| T10 | README (problema, demo, inicio rápido, arquitectura, limitaciones), métricas medidas, entrada en `docs/devlog.md`. | T9 | haiku (`doc-writer`) | DoD de AGENTS.md completo; M4 medida. |

Ruta crítica: T1 → T2 → T3 → T5 → T6 → T8 → T9 → T10. T4 y T7 pueden ir en paralelo (en worktrees
separados) una vez que existe T3 o T5.

La verificación final de cada PR la hace un modelo que no lo escribió (revisión cruzada de AGENTS.md).

## 9. Riesgos y preguntas abiertas

### Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| asyncua es Python puro; con muchas variables actualizándose a `speed: 0` puede frenar el loop. | El reloj se atrasa y fallan CA12 o CA13. | Usar `write_attribute_value`, actualizar OPC UA a una tasa máxima en tiempo real (por ejemplo 2 Hz) y no en cada evento. Medirlo en T7. |
| aiomqtt v3 está en alfa; v2 depende de paho y en Windows exige `SelectorEventLoop`. | Ruptura al migrar; problemas al correr fuera de Docker en Windows. | Fijar `aiomqtt>=2,<3`. Configurar la política del loop en Windows en el punto de entrada. Revisar v3 cuando sea estable (ADR 0002). |
| El determinismo se rompe si algo del orden de asyncio entra al motor. | Falla M3; no se pueden reproducir bugs. | El motor no conoce asyncio ni la red. Los comandos externos entran como fallas con su `ts` simulado y se registran en el log, así una corrida con comandos se puede repetir. |
| Los proyectos siguientes dependen del formato de los mensajes. | Un cambio rompe 02–10. | `schema_version` en cada mensaje y JSON Schemas versionados. Todo cambio incompatible requiere un ADR. |
| Un turno de 8 h de la embotelladora son unos 300 000 mensajes (≈ 54 000 piezas × 5 celdas más telemetría). A QoS 1, terminar en menos de 60 s exige unos 5 000 mensajes por segundo. | Falla M5 / CA13. | Publicar con varios mensajes en vuelo (sin esperar el PUBACK de cada uno antes del siguiente). Medirlo en T6 y T8. Si no alcanza, se trae el dato y se decide con Brayan (por ejemplo, bajar la frecuencia de telemetría en `make verify`). |
| Una caída larga del broker llena la cola del bus. | El motor se pausa y el tiempo simulado se atrasa respecto al real. | Es intencional: se prefiere atrasar a perder datos. La capacidad de la cola es configurable y el atraso queda en el log. |
| Sin seguridad en MQTT ni OPC UA. | Alguien lo expone en una red real. | El compose solo publica puertos en `127.0.0.1`. El README lo advierte en "Limitaciones". |

### Decisiones sobre las preguntas abiertas (Brayan, 2026-12-15)

| Pregunta | Decisión |
|---|---|
| Nombres ISA-95 | `openplant/{site}/{area}/{line}/{cell}/{tipo}`, slugs en minúscula y kebab-case, configurables en el YAML. Ejemplo: `openplant/demo-site/bottling/line1/filler/state`. |
| Tiempo en `ts` | Tiempo del evento derivado del reloj de simulación (`start_time` del escenario + segundos simulados), UTC, RFC 3339 con milisegundos. Más `seq`. `start_time` por defecto es `null` = hora real UTC al arrancar, para que a `speed: 1` los datos aparezcan en el presente (Grafana del proyecto 02); `make verify` y las pruebas usan un `start_time` fijo (CA15). |
| `BLOCKED`/`STARVED` en el OEE | Cuentan como pérdida de disponibilidad en el OEE de la máquina, con `reason_code` propio (`blocked`/`starved`) para poder excluirlos después. |
| Duración por defecto | Continuo a `speed: 1` hasta detenerlo; `make verify` usa un turno de 8 h a `speed: 0`. |
