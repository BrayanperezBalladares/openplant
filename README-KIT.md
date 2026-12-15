# Kit de agentes para OpenPlant

Copia todo este contenido en la raíz de tu repo `openplant` (incluye carpetas ocultas `.claude/` y `.codex/`).

## Qué hay
| Archivo | Para qué |
|---|---|
| AGENTS.md | Reglas comunes que leen Claude Code y Codex |
| CLAUDE.md | Importa AGENTS.md y agrega reglas de Claude (modelos, delegación, worktrees) |
| .claude/agents/ | Subagentes baratos: scaffolder (haiku), doc-writer (haiku), test-writer (sonnet) |
| .claude/skills/build-in-public | Comando /build-in-public: devlog + post a partir del repo |
| .claude/settings.json | Bloquea leer .env y comandos destructivos; formatea con ruff al editar |
| .codex/config.toml | Sol como sesión principal, Terra por defecto en subagentes |
| .codex/agents/ | reviewer (Sol), implementer (Terra), worker_cheap (Luna) |
| prompts/ | Los 6 prompts listos para pegar, en orden |

## El ciclo por proyecto
1. `prompts/01-spec-claude.md` en Claude → tú apruebas el spec.
2. `prompts/02-build-claude.md` en Claude → PRs pequeños.
3. `prompts/03-review-codex.md` en Codex → revisión cruzada → Claude corrige.
4. `prompts/04-parallel-codex.md` en Codex cuando haya trabajo masivo y mecánico.
5. `prompts/05-release-claude.md` en Claude → verificación, métrica, release y post.

Tú haces dos cosas que ningún agente hace: aprobar el spec y fusionar los PRs.

## Antes de usarlo
- Corre `prompts/00-setup.md` una vez.
- gentle-ai gestiona bloques propios en la configuración de los agentes; después de copiar el kit,
  corre `gentle-ai sync --dry-run` y `gentle-ai doctor` para confirmar que no hay choques.
- Los nombres de modelo de Codex cambian seguido: confírmalos con `/model`.
- El hook de formato necesita `jq` y `uv` instalados (ruff se ejecuta con `uvx`, no hace falta instalarlo).
