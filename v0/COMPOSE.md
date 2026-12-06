---
name: malbolge-ouroboros-v0-20261206
description: "Quine recurrente nativa en Malbolge clásico, controles Python y runner, invariantes y evidencia."
metadata:
  node_type: memory
  type: project
  project: malbolge
  author: chatgpt
  modified: 2026-12-06T06:09:14.998Z
---

<!-- isymcp:compose slug=malbolge-ouroboros-v0-20261206 project=malbolge rev=1 sha256=8cf055a91a2af1ad8bb3c9b7f5a77707ca286df4501ab7cd8dc52a7e36e9e760 -->

# COMPOSE — Malbolge Ouroboros v0 / destinatario: Argon
Fecha: 2026-12-06. Estado: hipótesis congelada, no resultados.
## Objetivo
Investigar una quine que no solo emita su fuente, sino que reproduzca su ejecución en un ciclo acotado, primero en Python y después en Malbolge clásico. No confundir quine textual, relay entre lenguajes, runner externo y recurrencia nativa. El objetivo fuerte es el último, no un Python que reejecute Malbolge desde fuera. Danny menciona Kaleidoscope en ISyCo Git y una quine local ~6 KB menor que la de Lutter (interpretar la cifra según archivos reales; no afirmarla como medida verificada).
## E0 — Inventario y baseline
Localiza Kaleidoscope, la quine existente, VM(s) y especificación local de Malbolge clásico. Lee AGENTS.md y contratos; registra ruta, commit, estado del worktree, fuente exacta, tamaño en bytes, hash SHA-256, versión/flags de intérprete, terminación y output byte a byte. Contrasta la referencia Lutter si disponible, sin inventar nombres ni cifras. Preserva baseline y worktrees concurrentes; no modificar repos existentes sin necesidad. Si no hay baseline reproducible, reporta bloqueo antes de escalar.
## E1 — Control Python
A: quine clásica que termina, output idéntico a fuente sin leer su propio archivo. B: reproducción ejecutiva dentro de un único proceso mediante fuente generada y ejecución de esa fuente, con contador de generaciones explícito y límite fijo de 3–10; sin subprocess, red, escritura autorreplicante ni persistencia. C: runner externo que reejecuta A, control positivo separado. Mide hashes de fuente/output, identidad de proceso, generación, estado relevante, y documenta qué parte del estado varía (contador/observador) frente a qué se conserva. Si el contador es externo, declararlo. Evitar recursión ilimitada y crecimiento de stack.
## E2 — Malbolge clásico, modelo operacional
Define estado completo S=(memoria, A,C,D, entrada pendiente, output observable, estado de halt y demás propiedades semánticamente relevantes); verifica el orden de ejecución, cifrado y avance de registros con implementación/especificación. Distingue S0 inicial cargado, recurrencia de estado de control/memoria, y equivalencia de una época observable. Un output no se convierte en código ejecutable automáticamente: investigar mecanismos internos de escritura/transformación, saltos y restauración; no añadir opcode eval/reset ni modificar la semántica clásica. Un ciclo de VM no es por sí mismo quine: exigir emisión de fuente original por época.
## Hipótesis y gates
H1: existe un prototipo Python que genera y vuelve a ejecutar su propia fuente en un único proceso, por N épocas acotadas; prueba igualdad exacta de bytes y traza. H2: la quine Malbolge existente es reproducible por VM de referencia y otra implementación independiente si disponible. H3: existe candidato Malbolge clásico que, sin reinicios/reinyección externos, emite la fuente Q en épocas sucesivas y alcanza una frontera recurrente. H3a (fuerte): igualdad exacta de estado interno relevante en dos fronteras, excluyendo solo la traza/contador del observador y el output acumulado como canal externo append-only; comparar memoria completa y registros, no solo hash, registrar hash como recibo. Si hay entrada, debe ser idéntica o vacía y explícita. H3b (débil): recurrencia observable de output y control por N épocas sin igualdad completa demostrada. H3a implica periodicidad futura bajo transición determinista y misma entrada, pero no afirmar ejecución infinita observada. Diferenciar no hallado de imposibilidad demostrada.
## E3 — Experimento acotado
Construye primero control de runner externo (N=3) etiquetado ORCHESTRATED, no nativo. Traza quine existente y estudia si puede redirigir su terminación hacia reinicio interno/estado recurrente; localiza candidatos de menor costo antes de buscar. Ejecuta candidatos en VM instrumentada con límite de pasos, tiempo, memoria y output (presupuesto inicial 1e6 pasos por candidato, 60 s por prueba, 16 MiB output, ajustar solo con justificación y recibo; baseline mayor permitido por medición explícita y límites). No ejecutar código generado fuera del intérprete ni permitir spawn, red o writes fuera de artifacts. Probar en segundo intérprete sin cambios semánticos. Tests negativos: output alterado, reinicio externo, loop sin output, falso positivo de hash/estado incompleto, agotamiento de presupuesto. Cada gate registra PASS/FAIL/INCONCLUSIVE.
## Artefactos
COMPOSE.md, inventory.json, baseline/ hashes y evidencia cruda, prototipos Python A/B/C, candidatos Malbolge, traces JSONL con épocas y límites, tests, manifest SHA256SUMS, RESULTS.md y VERDICT.md. Elige directorio de experimento aislado tras inventario; no inventar rutas. Resume tamaño/steps/tiempo/época y overhead de scaffolding por separado. Clasifica DEMONSTRATED / INFERRED / NOT_DEMONSTRATED / REFUTED (solo hipótesis acotada realmente falsada). No reclamar novedad mundial sin revisión bibliográfica. Sin push, merge, cambios de gates, ni agentes adicionales sin autorización. Stop: incompatibilidad semántica, baseline no reproducible, presupuesto agotado o evidencia insuficiente. Rollback: retirar solo archivos creados por este experimento, preservando baseline y cambios ajenos.
## Entrega
Argon: reporta primero el inventario y la definición operacional; después resultados de cada carril. Prioriza H3 nativa y deja lo orquestado como control, no como sustituto. No vender la metáfora filosófica como propiedad formal.

**Evidence:** observed · **Author:** chatgpt · **Source:** compose.save:chatgpt:rev1
