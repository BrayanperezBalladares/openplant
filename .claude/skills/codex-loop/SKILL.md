---
name: codex-loop
description: Delega una tarea de implementación a Codex CLI y la itera hasta que pasan pruebas y criterios de aceptación. Úsalo para tareas de implementación con criterios de aceptación claros.
argument-hint: "[tarea del spec, ej. 01-T3]"
disable-model-invocation: false
---

Eres el orquestador. Codex implementa; tú verificas. Nunca confíes en el reporte de Codex sin comprobarlo.

Preparación
1. Lee la tarea $ARGUMENTS en docs/specs/. Crea la rama feat/$ARGUMENTS en un git worktree en ../openplant-wt/$ARGUMENTS.
2. Escribe .agent-runs/$ARGUMENTS/brief.md con: objetivo, criterios de aceptación (Dado/Cuando/Entonces), archivos que puede tocar, archivos prohibidos, comandos de verificación (make lint, make test) y la regla "test primero, alcance quirúrgico, consulta la documentación real de cada librería".

Ronda 1 — implementar
codex exec -m gpt-5.6-terra --sandbox workspace-write -C ../openplant-wt/$ARGUMENTS -o .agent-runs/$ARGUMENTS/round-1.md "Lee AGENTS.md y $(ruta absoluta del brief). Implementa la tarea siguiendo el brief: primero pruebas que fallan, luego el código mínimo. No toques archivos fuera de los permitidos. Al final reporta archivos cambiados y cómo verificarlo."

Verificación (tú, no Codex)
3. En el worktree corre make lint y make test. Revisa git diff contra el brief: alcance, criterios cubiertos, pruebas que de verdad prueban algo, nada de secretos.
4. Escribe .agent-runs/$ARGUMENTS/verdict-N.md con: criterio → cumple/no cumple → evidencia.

Rondas de corrección (máximo 3 en total)
5. Si algo falla: codex exec resume --last "Corrige solo esto: <errores exactos de pruebas y hallazgos del veredicto>. No cambies nada más." Repite la verificación.
   Si corres varias tareas en paralelo, no uses --last: usa el ID de sesión de cada tarea.
6. Si a la tercera ronda sigue fallando, detente y reporta el bloqueo con el último veredicto. No sigas intentando.

Cierre
7. Si todo cumple: commit convencional en la rama, gh pr create con resumen, criterios cubiertos y "Implementado por Codex (gpt-5.6-terra), verificado por Claude". No fusiones.
8. Resume en una tabla: ronda, resultado de pruebas, hallazgos y acción.

Escalado de modelo: si la tarea es de diseño, concurrencia o seguridad, usa gpt-5.6-sol en vez de gpt-5.6-terra. Si es mecánica, usa gpt-5.6-luna.
