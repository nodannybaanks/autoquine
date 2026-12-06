# RESULTS — Malbolge Ouroboros v0 (`malbolge-ouroboros-v0-20261206`)

Fecha: 2026-12-06  
Directorio aislado: `experiments/MALBOLGE_OUROBOROS_V0/`  
Compose fuente: `COMPOSE.md` (copia verbatim de `docs/agent/memory/malbolge-ouroboros-v0-20261206.md`, rev1).

---

## 1. E0 — Inventario y Baseline (H2)

| Artefacto | Ruta | Bytes totales | Bytes programa (non-ws) | `\n` | SHA-256 | `mb_classic_indep` | `BolgeForge/mb_ref` | Gate H2 |
|---|---|---:|---:|---:|---|---|---|---|
| Quine local (`m=281`) | `MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb` | 53,562 | 52,828 | 734 | `96b670b825372a0f…` | PASS (0.271 s, 62,239,852 pasos, HALTED) | PASS (0.135 s) | **PASS** |
| Lutter 2015 | `BolgeForge/reference/malbolge_org/quine.mal` | 59,852 | 59,032 | 820 | `dca8476f8b70c846…` | PASS | PASS | **PASS** |
| Lutter 2012 | `BolgeForge/reference/malbolge_org/quine-2012.mal` | 59,032 | 59,032 | 0 | `419e274e3fa7f635…` | PASS | PASS | **PASS** |

- **Deltas verificados (`m=281` vs Lutter):** `−6,290 B` totales vs 2015 · `−5,470 B` totales vs 2012 · `−6,204 B` de programa puro.
- **Kaleidoscope (`ee07fab7`):** anillo externo `FLOW-B -> BEAT -> WAV -> detector -> intention -> FLOW-RG` — analogía para el control `ORCHESTRATED`, no para recurrencia nativa en una sola VM.
- **Nota sobre `MALBOLGE-MB-DATABASE/python/`:** verificado en `python/README.md` que **no** existe un traductor Malbolge→Python para `exec()`; `python.mb` (Python sobre Malbolge) está `NOT_DEMONSTRATED` y `classic_compiler.py` es un compilador host-side Python→Classic.
- Evidencia completa: `inventory.json` y `baseline/`.

---

## 2. E1 — Controles Python (A, B, C — H1)

| Control | Tipo | Tamaño fuente | Épocas | PID único | Stack depth | Byte-exacto | Gate |
|---|---|---:|---:|---|---|---|---|
| **A** (`quine_a_classic.py`) | Quine clásica (termina) | 40 B | 1 | n/a | n/a | Sí | **PASS** |
| **B** (`quine_b_single_process.py`) | Autoejecución `exec()` en proceso único (trampolín) | 1,452 B | 5 | **Sí** | **Constante (`[2]`)** | **Sí (5/5)** | **PASS (H1)** |
| **C** (`runner_c` sobre A) | Runner externo (`subprocess`, **`ORCHESTRATED`**) | 40 B (seed) | 5 | No (5 procesos) | n/a | **Sí (5/5)** | **PASS** |

- **Partición explícita de estado en B:**
  - *Conservado:* fuente `Q` byte-a-byte, `sha256(Q)`, `pid`, `stack_depth = 2` (sin crecimiento de stack).
  - *Variable (observador/contador explícito en proceso):* `S["gen"]` (`1..5`), `S["trace"]` (append-only), `S["next_src"]` (slot de entrega del trampolín).
- Evidencia: `python_controls/evidence/e1_python_controls.json` y `e1_trace.jsonl`.

---

## 3. E2 — Modelo Operacional de Malbolge Clásico y Anatomía de `quine_53562_m281.mb`

Estado completo verificado contra `mb_classic_indep.c` y `oracle_classic.py` (semántica Ben Olmstead, $N = 3^{10} = 59{,}049$):
$$S = (M \in \{0..59048\}^{59049},\; A,\; C,\; D,\; I,\; O,\; H)$$
Orden exacto por paso:
1. Decodificación: $\text{op} = (M[C] + C) \bmod 94$.
2. Ejecución (`4=jmp`, `5=out`, `23=in`, `39=rotr`, `40=mov d`, `62=crz`, `68=nop`, `81=halt`; resto `nop`). En `81=halt` termina sin encriptar ni avanzar.
3. Auto-cifrado post-ejecución sobre el $C$ **actual** (post-`jmp` si hubo salto): si $33 \le M[C] \le 126$, $M[C] \leftarrow \text{xlat2}[M[C]-33]$. Celdas fuera de `[33..126]` (e.g. cola `crazy`) **no se cifran**.
4. Avance: $C \leftarrow (C+1) \bmod 59049$, $D \leftarrow (D+1) \bmod 59049$.

### Hallazgo estructural al trazar `quine_53562_m281.mb`
- Simetría verificada: `half1 (0..26413) == half2 (26414..52827)` con **0 bytes de diferencia**.
- **Fase 1 (Preámbulo, pasos `1..25,453`):** `S0 -> S_entry` (`c=25976, d=26409, a=26407`) muta **25,742 celdas** (`25,521` en preámbulo, `216` en loop slice, `0` en `half2`, `5` en cola).
- **Fase 2 (Loop de impresión, pasos `25,453..62,239,852`):** `S_entry -> S_halt` (`c=26163, d=26185, a=10`) emite los **53,562 bytes** exactos imprimiendo `half2` dos veces y dejando `half2` con **0 celdas modificadas**.
- **Diferencia exacta `S_entry -> S_halt`:** **solo 64 celdas de las 59,049 (0.11%)** cambian durante toda la época de 62.2M pasos (`baseline/quine_m281_64cells_diff.csv`):
  - **3 celdas de datos** mutadas por `*`/`p`: `26211` (`29524 -> 20664`), `26240` (`26410 -> 52824`, puntero de lectura sobre `half2`), `26250` (`6471 -> 3357`, flag final).
  - **61 celdas `pure_xlat`:** 40 del epílogo lineal antes de `HALT` (`26123..26162`), 18 *landing pads* de `jmp` (muchos en ciclos `xlat2` de longitud 68), y 3 celdas del loop con fase no múltiplo de su ciclo (`25947`, `25975`, `26004`).

---

## 4. E3 — Experimento Acotado y Tests Negativos

| Carril | Descripción | Tamaño / Pasos / Tiempo | Clasificación | Gate |
|---|---|---:|---|---|
| **E3-1** | Runner externo N=3 sobre `quine_53562_m281.mb` (`mb_classic_indep` + `mb_ref`) | 53,562 B · 62.24M pasos/época · ~0.27 s / ~0.13 s | `ORCHESTRATED` (control, NO nativo) | **PASS** |
| **E3-2 (C1a)** | Parche `HALT(26163) -> NOP(68)` (y espejo `52577`) sin restaurador | 53,562 B · ≤65M pasos | Nativo (redirección simple) | **FAIL** (emite época 1, luego `epoch_mismatch=true` y `HALTED`) |
| **E3-2 (C1b)** | Parche `HALT(26163) -> JMP(4)` (y espejo `52577`) sin restaurador | 53,562 B · ≤65M pasos | Nativo (redirección simple) | **FAIL** (emite época 1, luego `HALTED` antes de época 2) |
| **E3-3 (C2)** | Witness nativo `4}` (`[52,125]`): ciclo exacto `S(255)==S(415)` (período 160, 2 B/época) | 2 B · 415 pasos · <0.01 s | Recurrencia exacta de VM (**NO quine**, `out != Q`) | **PASS** (VM cycle) / **FAIL** (quine H3a) |
| **E3-4 (Scan 2B)** | Escaneo exhaustivo 94×94 = 8,836 programas de 2 bytes (65,536 pasos/cand) | 2 B · 8,836 cand · ~1.5 s | Nativo (espacio acotado L=2) | 18 ciclos exactos (2 emisores, 15 silenciosos), **0 quines** |
| **Tests negativos** | 5/5 gates negativos + validación cruzada en `oracle_classic.py` | 6 pruebas · <1 s | Control de falsos positivos | **PASS (6/6)** |

### Overhead de scaffolding separado
- `quine_53562_m281.mb`: 53,562 B (0 B de scaffolding en el artefacto; el runner externo `E3-1` es scaffolding de control en Python).
- `quine_b_single_process.py`: 1,452 B total vs 40 B de la quine clásica A (`+1,412 B` de scaffolding para trampolín `exec`, contador explícito, SHA-256 y medición de stack).
- Witnesses C2 (`4}`) y C3 (`-o`): 2 B sin scaffolding; la instrumentación vive enteramente en `bin/mb_trace_vm` y `tests/test_ouroboros_v0.py`.
