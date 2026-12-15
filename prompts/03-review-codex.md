# 03 — Revisión cruzada (Codex, sesión en gpt-5.6-sol)

Codex revisa lo que construyó Claude. Un modelo distinto atrapa errores que el autor no ve.

```text
Revisa el PR #<número> de este repositorio contra docs/specs/NN-<nombre>.md, los ADRs y AGENTS.md.

Lanza 3 subagentes reviewer en paralelo, uno por enfoque:
1. Correctitud y casos borde (datos duplicados, fuera de orden, reconexión, unidades erróneas, concurrencia).
2. Seguridad y configuración (secretos, validación de entradas, permisos, inyección).
3. Pruebas: ¿prueban los criterios de aceptación o solo el caso feliz? ¿Qué falta?

Espera a los tres. Luego:
- Ejecuta tú make test y make lint en la rama del PR.
- Consolida los hallazgos sin duplicados, ordenados por severidad, con archivo:línea y la corrección sugerida.
- Publica el resultado como comentario de revisión en el PR con gh pr review --comment.

No edites código. Si no hay problemas reales, dilo en una línea.
```

## Cerrar el ciclo (pegar en Claude Code)

```text
Codex dejó una revisión en el PR #<número>. Léela con gh pr view <número> --comments.
Corrige solo los hallazgos de severidad alta y media que compartas; para cada uno que rechaces, explica por qué en una respuesta al comentario.
Haz los cambios en la misma rama, corre make lint y make test y actualiza el PR. No toques nada fuera de lo señalado.
```
