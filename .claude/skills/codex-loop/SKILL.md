---
name: codex-loop
description: Delega una tarea de implementación a Codex CLI y la itera hasta que pasan pruebas y criterios de aceptación. Úsalo para tareas de implementación con criterios de aceptación claros.
argument-hint: "[tarea del spec, ej. 01-T3]"
disable-model-invocation: false
---

Eres el orquestador. Codex implementa; tú verificas. Nunca confíes en el reporte de Codex sin comprobarlo.

Preparación
1. Lee la tarea $ARGUMENTS en docs/specs/. La rama de integración del proyecto se llama como el spec sin extensión (ej. 01-T3 → docs/specs/01-openplant-sim.md → feat/01-openplant-sim); si no existe, créala desde main. Crea la rama feat/$ARGUMENTS desde la rama de integración, en un git worktree en ../openplant-wt/$ARGUMENTS.
2. En el worktree corre uv sync (o uv sync --all-groups si hay grupos de desarrollo) para que .venv quede listo con todas las dependencias antes de llamar a Codex. Si la tarea agrega una dependencia nueva, agrégala tú con uv add antes de delegar.
3. Escribe .agent-runs/$ARGUMENTS/brief.md con: objetivo, criterios de aceptación (Dado/Cuando/Entonces), archivos que puede tocar, archivos prohibidos, comandos de verificación exactos y la regla "test primero, alcance quirúrgico, consulta la documentación real de cada librería". En la sección de verificación copia literalmente: "Verifica únicamente con uv run --offline make test y uv run --offline make lint (o los comandos exactos del Makefile con uv run --offline). Está prohibido verificar con python -m pytest o cualquier otro comando. Si no puedes correr el comando exacto, dilo en tu reporte en vez de usar otro."

Ronda 1 — implementar
codex exec -m gpt-5.6-terra --sandbox workspace-write --add-dir "<UV_CACHE>" -C ../openplant-wt/$ARGUMENTS -o .agent-runs/$ARGUMENTS/round-1.md "Lee AGENTS.md y $(ruta absoluta del brief). Implementa la tarea siguiendo el brief: primero pruebas que fallan, luego el código mínimo. No toques archivos fuera de los permitidos. Verifica únicamente con uv run --offline make test y uv run --offline make lint (o los comandos exactos del Makefile con uv run --offline). Está prohibido verificar con python -m pytest o cualquier otro comando. Si no puedes correr el comando exacto, dilo en tu reporte en vez de usar otro. Al final reporta archivos cambiados y cómo verificarlo."

Verificación (tú, no Codex)
4. En el worktree corre uv run --offline make lint y uv run --offline make test: los mismos comandos exactos del brief. Revisa git diff contra el brief: alcance, criterios cubiertos, pruebas que de verdad prueban algo, nada de secretos. Si el reporte de Codex dice que verificó con otro comando, trátalo como hallazgo.
5. Escribe .agent-runs/$ARGUMENTS/verdict-N.md con: criterio → cumple/no cumple → evidencia.

Rondas de corrección (máximo 3 en total)
6. Si algo falla: codex exec resume --last -c 'sandbox_workspace_write.writable_roots=["<UV_CACHE>"]' "Corrige solo esto: <errores exactos de pruebas y hallazgos del veredicto>. No cambies nada más. Verifica únicamente con uv run --offline make test y uv run --offline make lint." Repite la verificación.
   <UV_CACHE> es la salida de uv cache dir con barras / (ej. C:/Users/<usuario>/AppData/Local/uv/cache): Codex necesita escribir ahí para correr uv. resume no acepta --add-dir, por eso usa el -c equivalente.
   Si corres varias tareas en paralelo, no uses --last: usa el ID de sesión de cada tarea.
7. Si a la tercera ronda sigue fallando, detente y reporta el bloqueo con el último veredicto. No sigas intentando.

Cierre
8. Si todo cumple: commit convencional en feat/$ARGUMENTS. Luego, en el mismo worktree, cambia a la rama de integración y fusiona con git merge --no-ff feat/$ARGUMENTS, con un mensaje que nombre la tarea, los criterios cubiertos y "Implementado por Codex (gpt-5.6-terra), verificado por Claude". Nunca fusiones a main, nunca hagas push y no abras PR por tarea.
9. Después de fusionar, vuelve a correr uv run --offline make lint y uv run --offline make test sobre la rama de integración: la fusión combina esta tarea con las anteriores. Si falla, deshaz la fusión (git reset --hard ORIG_HEAD), deja la tarea bloqueada y reporta el fallo; no lo corrijas sobre la rama de integración.
10. Si todo sigue verde, borra el worktree (git worktree remove) y conserva la rama feat/$ARGUMENTS como registro. Si corres varias tareas en paralelo, fusiónalas de a una y vuelve a verificar después de cada fusión.
11. Resume en una tabla: ronda, resultado de pruebas, hallazgos y acción. Agrega esas filas a .agent-runs/<rama de integración>/resultados.md, para que al terminar el proyecto quede una sola tabla con todas las tareas.
12. Cuando todas las tareas del spec estén fusionadas, avisa a Brayan con la tabla consolidada. El PR único de la rama de integración hacia main lo decide él.

Escalado de modelo: si la tarea es de diseño, concurrencia o seguridad, usa gpt-5.6-sol en vez de gpt-5.6-terra. Si es mecánica, usa gpt-5.6-luna.
