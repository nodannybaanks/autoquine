# VERDICT — Malbolge Ouroboros v0 (`malbolge-ouroboros-v0-20261206`)

Fecha: 2026-12-06  
Ejecutor: Argon (Antigravity CLI)

## Tabla de Veredicto por Hipótesis

| ID | Hipótesis / Objetivo | Estado Epistémico | Gate | Evidencia clave |
|---|---|---|---|---|
| **H1** | Prototipo Python que genera y reejecuta su propia fuente en un único proceso por N=5 épocas acotadas con igualdad exacta de bytes y stack constante | **DEMONSTRATED** | **PASS** | `python_controls/evidence/e1_python_controls.json` (5/5 épocas byte-exactas, PID único, `stack_depth=[2]`) |
| **H2** | La quine Malbolge existente (`quine_53562_m281.mb`) es reproducible por VM de referencia y segundo motor independiente | **DEMONSTRATED** | **PASS** | `inventory.json`, `baseline/` (`mb_classic_indep` y `BolgeForge/mb_ref` coinciden byte-a-byte; Δ vs Lutter verificada) |
| **E3-1** | Control externo `ORCHESTRATED` N=3 sobre `quine_53562_m281.mb` (no nativo) | **DEMONSTRATED** (solo como control `ORCHESTRATED`) | **PASS** | `e3_results/e3_part1_orch_and_c1.json` (3/3 generaciones idénticas en 2 motores C) |
| **C2 (sub-propiedad VM)** | En Malbolge Classic existen programas nativos con recurrencia exacta de estado completo `S=(M,A,C,D)` y emisión continua sin reinicio externo | **DEMONSTRATED** (NO es quine) | **PASS** (VM) / **FAIL** (quine) | `candidates/c2_emitting_exact_cycle_4brace.mb` (`4}`, `S(255)==S(415)` verificado en C y `oracle_classic.py`) |
| **C1 / L=2 (hipótesis acotadas)** | (a) Parchear `HALT` en `quine_53562_m281.mb` sin restaurar las 64 celdas produce H3; (b) Existe una quine nativa recurrente de longitud 2 bytes | **REFUTED** (solo para estos dos alcances acotados) | **FAIL** | `e3_results/e3_part1_orch_and_c1.json`, `e3_results/scan_2byte_classic.json` (8,836/8,836 candidatos L=2, 0 quines) |
| **H3a / H3b** | Existe un candidato **Malbolge Classic nativo** que, sin reinicio/reinyección externa, emite su propia fuente `Q` en épocas sucesivas y alcanza frontera recurrente exacta (`H3a`) o periódica observable (`H3b`) | **NOT_DEMONSTRATED** | **INCONCLUSIVE / NO CANDIDATE FOUND** | No hallado dentro del presupuesto acotado; **NO se afirma imposibilidad matemática** |

## Diagnóstico Técnico para el Siguiente Ciclo (v1)

El resultado más valioso de E2+E3 es haber **acotado con precisión quirúrgica** la distancia entre `quine_53562_m281.mb` y una quine nativa **H3a**:
- `half2` (26,414 celdas) queda **100% intacta** al terminar una época.
- Entre `S_entry` y `S_halt`, solo **64 celdas** de las 59,049 cambian (**3 celdas de datos** + **61 celdas `pure_xlat`**).
- Por tanto, construir una quine nativa H3a en la familia Lutter/BolgeForge **no** requiere re-ejecutar el preámbulo de 25,947 celdas: requiere diseñar un **epílogo restaurador re-entrante** (con instrucciones normalizadas de ciclo cerrado en `xlat2` o valores `> 126` no cifrables) que restaure esas 3 celdas de datos (`26211`, `26240`, `26250`) y sincronice la fase `xlat2` de los landing pads antes de saltar de vuelta a `S_entry` — usando un `m` con holgura suficiente (p. ej. `m=284` o `m=287`).

## Integridad y Rollback
- Todos los artefactos generados viven aislados en `experiments/MALBOLGE_OUROBOROS_V0/` con manifiesto `SHA256SUMS.txt`.
- Ningún repositorio externo (`MALBOLGE-MB-DATABASE`, `BolgeForge`, `Kaleidoscope`, `ISyCompose`) fue modificado.
- Rollback limpio: retirar únicamente `experiments/MALBOLGE_OUROBOROS_V0/`.
