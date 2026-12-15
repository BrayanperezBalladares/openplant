# 04 — Trabajo masivo y barato en paralelo (Codex, sesión en gpt-5.6-sol)

Para tareas grandes pero tontas: Sol reparte y revisa, Luna ejecuta. Corre esto en un worktree
separado del que está usando Claude.

```text
Trabajamos en la rama chore/NN-<tema> (créala desde main en un worktree nuevo).

Tareas (independientes entre sí):
1. <ej.: generar 3 escenarios de planta en YAML para el simulador: embotelladora, ensamble y CNC>
2. <ej.: escribir docstrings estilo Google en todas las funciones públicas de projects/NN>
3. <ej.: crear fixtures de pytest con 1.000 mensajes de sensores con fallas inyectadas>
4. <ej.: traducir el resumen del README al español>

Lanza un subagente worker_cheap por tarea, en paralelo, cada uno tocando solo sus archivos.
Espera a todos. Después revisa tú cada resultado: si alguno toma decisiones de diseño, rompe una interfaz o falla make test, descártalo y explícame por qué.
Haz un commit por tarea aceptada y abre un solo PR con la lista de tareas y sus resultados. No lo fusiones.
```
