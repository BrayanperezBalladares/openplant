# ADR 0006: Topics MQTT con jerarquía ISA-95 y payloads JSON versionados

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim (contrato que consumen los proyectos 02 a 10)

## Contexto

Los mensajes del simulador son el contrato de datos de todo el monorepo. Tienen que ser legibles
para alguien que nunca vio una planta, filtrables por nivel (toda el área, una línea, un tipo de
mensaje) y estables, porque varios proyectos los van a consumir.

## Decisión

1. **Topics:** `openplant/{site}/{area}/{line}/{cell}/{message_type}`, siguiendo los niveles de
   ISA-95 al estilo Unified Namespace (UNS). La empresa es fija (`openplant`); sitio, área, línea y
   celda se configuran en el YAML como slugs en minúscula y kebab-case. Ejemplo:
   `openplant/demo-site/bottling/line1/filler/state`. Los topics de la línea que no son celdas usan
   prefijo `_` (`_status`, `_event`, `_cmd/fault`).
2. **Tipos de mensaje separados:** `state`, `counts`, `telemetry` y `event`, cada uno con su
   política de retain (spec 01, sección 4.1). Todos se publican con QoS 1.
3. **Payload JSON** con campos comunes `schema_version`, `ts`, `wall_ts` y `seq`:
   - `ts` es el tiempo del evento según el reloj de simulación (`start_time` + segundos simulados),
     en UTC, RFC 3339 con milisegundos.
   - `seq` es uno solo por celda, compartido por todos sus tipos de mensaje, monótono creciente
     desde 0 y sin huecos. Los mensajes de línea llevan su propio `seq`.
4. **JSON Schema** (draft 2020-12) por tipo de mensaje, versionado en el repo y usado en las pruebas.
5. Todo cambio incompatible sube `schema_version` y requiere un ADR nuevo.

## Alternativas consideradas

**Sparkplug B.** Es el estándar de la industria para MQTT, con estados de nacimiento y muerte y
métricas tipadas. Pero usa Protobuf (no se lee a simple vista), impone su propio esquema de topics
(`spBv1.0/...`) y suma una librería. Para el usuario objetivo, JSON legible vale más. Se puede agregar
como salida opcional después.

**Un solo topic por celda con todo junto.** Es más simple, pero obliga a cada consumidor a procesar
telemetría frecuente para enterarse de un cambio de estado, y no permite retener solo el estado.
Descartado.

**Un topic por señal (`…/filler/fill_pressure_bar`).** Muy común en UNS, pero multiplica topics y
pierde la atomicidad de un muestreo. Descartado para el MVP.

**Marcas de tiempo en epoch (número).** Son más compactas, pero ISO 8601 UTC se lee sin convertir.
Descartado.

## Consecuencias

- Los consumidores pueden suscribirse con comodines: `openplant/+/+/+/+/state` trae todos los
  estados.
- `seq` permite detectar pérdidas (métrica M2) y `schema_version` permite evolucionar el contrato.
- Como `seq` es compartido por todos los tipos, la telemetría también va con QoS 1: si fuera QoS 0,
  una telemetría perdida abriría un hueco indistinguible de una pérdida real. El costo es más
  tráfico de PUBACK.
- JSON es más pesado que Protobuf. A `speed: 0` en la embotelladora puede notarse; se mide en T8.
- El proyecto 04 (contratos de datos) puede tomar estos JSON Schema como primer caso real.
