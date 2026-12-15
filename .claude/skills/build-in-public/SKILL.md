---
name: build-in-public
description: Convierte el trabajo reciente del repo (commits, PRs, ADRs, métricas) en una entrada de devlog y un post corto para LinkedIn. Úsalo al cerrar una tarea, una semana o un proyecto.
argument-hint: "[semana|proyecto NN]"
disable-model-invocation: true
model: haiku
allowed-tools: Read Grep Glob Bash(git log *) Bash(git diff *) Bash(gh pr list *) Write Edit
---

Genera material para construir en público a partir de lo que de verdad pasó en el repo.

1. Lee `git log --since="7 days ago" --oneline` (o los commits del proyecto $ARGUMENTS),
   los PRs cerrados con `gh pr list --state merged --limit 20`, y los ADRs nuevos en `docs/adr/`.
2. Añade al final de `docs/devlog.md` una entrada con fecha y tres partes:
   **Qué construí**, **Qué falló y por qué**, **Qué aprendí**. Máximo 12 líneas.
3. Escribe `docs/posts/AAAA-MM-DD.md` con un post de LinkedIn en español:
   - Gancho de una línea con un resultado concreto o un error interesante.
   - 3 a 5 líneas de contexto técnico simple (qué problema de planta resuelve).
   - Una cifra real del proyecto (latencia, precisión, minutos ahorrados). Si no hay, no inventes.
   - Enlace al repo y una pregunta al final.
   - Sin emojis en exceso ni frases de relleno.
4. Devuelve el texto del post para que Brayan lo revise antes de publicarlo. Nunca publiques nada.
