# 02 — Construcción (Claude Code, orquestador en opus)

Úsalo después de aprobar el spec. Puedes pedir todas las tareas o un rango.

```text
Spec aprobado: docs/specs/NN-<nombre>.md. Implementa las tareas <1 a 4 | todas> del plan.

Modo de trabajo:
- Eres el orquestador: no escribas tú el código mecánico. Para cada tarea decide quién la hace según el plan del spec:
  - Mecánica (estructura, pyproject, Makefile, docker-compose, fixtures, datos de ejemplo) → subagente scaffolder.
  - Pruebas a partir de los criterios de aceptación → subagente test-writer, ANTES de implementar.
  - Implementación → worker de gentle-ai (sonnet).
  - Decisiones de diseño, concurrencia, seguridad o rendimiento → las resuelves tú.
- Tareas independientes van en paralelo, cada una en su git worktree y su rama (feat/NN-<tarea>). Nunca dos agentes en el mismo archivo.
- Antes de usar la API de cualquier librería, verifica con Context7.

Por cada tarea:
1. Rama nueva.
2. Pruebas que fallan → código → make lint y make test en verde.
3. Commit con mensaje convencional (feat:, fix:, test:, docs:).
4. Abre un PR con gh pr create: qué cambia, cómo probarlo, criterios de aceptación cubiertos. No lo fusiones.

Al final dame una tabla: tarea, rama, PR, quién la hizo (subagente/modelo), estado de pruebas y riesgos.
Si una tarea falla dos veces seguidas, detente y explícame el bloqueo en lugar de seguir intentando.
```
