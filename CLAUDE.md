@AGENTS.md

# Específico de Claude Code

## Modelos
- Sesión principal (orquestador): `opus` (o Fable si tu plan lo incluye).
- Subagentes de este repo (`.claude/agents/`):
  - `scaffolder` → `haiku`: boilerplate, configs, docker-compose, fixtures, datos de ejemplo.
  - `doc-writer` → `haiku`: README, docstrings, devlog a partir de diffs.
  - `test-writer` → `sonnet`: pruebas a partir del spec y las interfaces.
- Exploración, implementación y verificación las enruta gentle-ai con los modelos que fijaste en
  su pantalla "Configure Models". No crees subagentes que dupliquen esos roles.

## Reglas de delegación
- Antes de delegar, escribe en una línea: tarea, subagente, entrada exacta y criterio de terminado.
- Al subagente pásale solo los archivos que necesita, no el contexto entero.
- Revisa lo que devuelve un subagente antes de aceptarlo. Si falla dos veces, hazlo tú.
- Para tareas de implementación con criterios de aceptación claros, prefiere la skill /codex-loop: Codex implementa con cuota de ChatGPT y tú verificas.

## Paralelismo
- Para tareas independientes usa ramas en git worktrees (`../openplant-wt/<rama>`), una por agente.
- Nunca dos agentes escribiendo el mismo archivo al mismo tiempo.
