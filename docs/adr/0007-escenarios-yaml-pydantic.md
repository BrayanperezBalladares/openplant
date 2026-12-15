# ADR 0007: Escenarios en YAML validados con pydantic

- Estado: aceptada
- Fecha: 2026-12-15
- Proyecto: 01-openplant-sim

## Contexto

Un escenario describe la línea: celdas, tiempos de ciclo, probabilidades de paro y scrap, señales
y fallas programadas. Lo edita una persona, así que tiene que ser legible y admitir comentarios. Un
error de configuración tiene que dar un mensaje claro que nombre el campo, no un traceback (CA11 del
spec 01).

## Decisión

- Formato **YAML**, leído con `yaml.safe_load` de **PyYAML**.
- Validación con **pydantic v2**: un modelo por sección (escenario, celda, distribución, falla), con
  uniones discriminadas por `dist` y por `type`, y reglas como probabilidades en [0, 1], tiempos
  mayores que 0, `speed` ≥ 0 y nombres ISA-95 como slugs kebab-case `^[a-z0-9]+(-[a-z0-9]+)*$`.
- Valores por defecto: `speed: 1` (tiempo real) y `duration_s: null` (continuo hasta detenerlo).
- Los valores `seed`, `speed` y `duration_s` se pueden pisar con las variables de entorno
  `SIM_SEED`, `SIM_SPEED` y `SIM_DURATION_S`. El escenario se elige con `SIM_SCENARIO`.
- El YAML lleva `schema_version` para poder evolucionar el formato.
- Los errores de validación se muestran como "campo: regla incumplida" y el proceso sale con código
  distinto de 0.

## Alternativas consideradas

**TOML.** Viene en la librería estándar (`tomllib`), pero las listas de objetos anidados (celdas con
señales y distribuciones) se leen peor que en YAML. Descartado.

**JSON.** No admite comentarios, y los escenarios necesitan explicar sus números. Descartado.

**dataclasses con validación a mano.** Evita una dependencia, pero hay que escribir a mano lo que
pydantic da: mensajes de error por campo y uniones discriminadas. Descartado.

**Código Python como configuración.** Es flexible, pero no es seguro ni amigable para quien no
programa. Descartado.

## Consecuencias

- Se agregan dos dependencias, PyYAML y pydantic, ambas muy usadas y estables.
- `yaml.safe_load` evita ejecutar código desde el YAML.
- pydantic puede exportar un JSON Schema del escenario. Eso permite que los editores autocompleten
  el YAML, sin trabajo extra.
