# 00 — Configuración única (se hace una vez)

## 1. Modelos en gentle-ai
Corre `gentle-ai`, entra a **Configure Models** y deja esto:

| Rol de gentle-ai | Claude Code | Codex | Por qué |
|---|---|---|---|
| Sesión principal (orquestador) | `opus` (o Fable si tu plan lo tiene) | `gpt-5.6-sol`, esfuerzo high | Planifica, decide y verifica |
| Explorer (leer y buscar) | `haiku` | `gpt-5.6-luna`, low | Mucho volumen, poca inteligencia |
| Worker (implementar) | `sonnet` | `gpt-5.6-terra`, medium | El grueso del código |
| Verify (verificación independiente) | `opus` | `gpt-5.6-sol`, high | No se ahorra en verificar |
| General (lo que no tenga rol) | `sonnet` | `gpt-5.6-terra` | Valor por defecto razonable |

Luego corre `gentle-ai doctor` para confirmar. Si `/model` en Codex muestra una generación más
nueva, usa su equivalente Sol / Terra / Luna.

## 2. Arrancar las sesiones
```bash
# Claude Code: orquestador en el modelo más fuerte
claude --model opus

# Codex: orquestador en Sol
codex -m gpt-5.6-sol
```

## 3. Prompt de arranque del monorepo (pegar en Claude Code)

```text
Vamos a crear el monorepo "openplant". Ya están AGENTS.md, CLAUDE.md, .claude/ y .codex/ en la raíz: léelos primero y respétalos.

Objetivo de esta sesión: dejar el esqueleto del monorepo listo para construir los 10 proyectos. NO implementes ningún proyecto todavía.

Haz esto:
1. Inicializa git y crea la estructura projects/01-... hasta projects/10-... (nombres de AGENTS.md), cada carpeta solo con un README.md de una línea.
2. Crea docs/specs/, docs/adr/, docs/posts/ y docs/devlog.md vacío con encabezado.
3. Escribe docs/adr/0001-monorepo-y-stack-base.md con la decisión de monorepo, Python 3.12 + uv, ruff, pytest, Docker Compose y MIT, con alternativas consideradas.
4. Crea .github/workflows/ci.yml que, por cada carpeta de projects/ que tenga Makefile, corra make lint y make test.
5. Crea LICENSE (MIT, autor Brayan Pérez Balladares), .gitignore de Python y README.md raíz con la tabla de los 10 proyectos y el estado "pendiente".

Delegación: usa el subagente scaffolder (haiku) para los puntos 1, 2, 4 y 5. El ADR del punto 3 lo escribes tú.
Al terminar: muéstrame el árbol de archivos, el ADR y los comandos para verificar. No hagas push.
```

## 4. MCPs recomendados
- **Context7** (gentle-ai lo puede instalar): documentación real de librerías. Obligatorio.
- **GitHub**: usa la CLI `gh` autenticada; no necesitas un MCP extra.
- **Base de datos en solo lectura** (desde el proyecto 3): un MCP de Postgres con un usuario sin
  permisos de escritura, para que el agente consulte el warehouse sin poder dañarlo.
