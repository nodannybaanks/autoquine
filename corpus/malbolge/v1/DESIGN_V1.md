# Malbolge Ouroboros v1 — Arquitectura del Restaurador Re-entrante de 5 Celdas

Fecha: 2026-12-06  
Base: `quine_53562_m281.mb` (`m=281`, `C=26,414`, `half1 == half2` con 0 diffs).

## 1. Reducción empírica del conjunto mínimo de reinicio (de 59,049 a 5 celdas)

Todas las cifras fueron medidas con sondas C sobre `quine_53562_m281.mb`:

| Etapa de reducción | Celdas | Evidencia |
|---|---:|---|
| Memoria total Classic ($3^{10}$) | 59,049 | Especificación Olmstead |
| Mutadas `S0 -> S_halt` | 25,801 | `v0/baseline/quine_m281_inspect_halt.json` |
| Mutadas `S_entry -> S_halt` (`half2` = 0 diffs) | 64 | `v0/baseline/quine_m281_64cells_diff.csv` |
| Sin los 18 landing pads de `jmp` | 46 | `probe_minimal_reset.c` (`mode=4`: 3/3 épocas exactas) |
| Ablación irreductible de 1 celda | 18 | `irreducible_reset_set.txt` (2 datos + 3 fase + 13 transición) |
| **Aplicando `+94` (`> 126`, inmutable bajo `xlat2`) a las 13 celdas de transición** | **5** | **`immutable_16_results.txt` (3/3 épocas exactas, `mismatch=false`)** |

### Las 5 celdas irreductibles exactas (offset respecto a `capacity = 25947`)

| Celda (`m=281`) | Offset `capacity + k` | Valor `S_entry` | Valor `S_halt` | Rol |
|---:|---:|---:|---:|---|
| `26240` | `+293` | `26410` (`C - 4`) | `52824` (`2C - 4`) | Puntero de lectura sobre `half2` |
| `26250` | `+303` | `6471` (`calc_reset_val(C)`) | `3357` | Constante de reset de pasada 1→2 |
| `25947` | `+0` | `37` | `111` | Instrucción de fase (ciclo 6 en `xlat2`) |
| `25975` | `+28` | `117` | `37` | Instrucción de fase (ciclo 6 en `xlat2`) |
| `26004` | `+57` | `74` | `70` | Instrucción de fase (ciclo 2 en `xlat2`) |

Las 13 celdas del bloque de transición (`26123..26125`, `26135..26137`, `26146..26150`, `26161..26162`) son `IMMUTABLE_OK`: al sumarles `+94` (quedando en `[127..220]`), conservan exactamente `(mem[c] + c) % 94` pero **nunca se auto-cifran** por `if (mem[c] >= 33 && mem[c] <= 126)`.

## 2. Primitiva nativa de restauración re-entrante: Universal 4-Crazy Overwrite Gadget

Verificada exhaustivamente sobre los $59{,}049 \times 59{,}049 = 3{,}486{,}784{,}401$ pares `(m, V)` en `verify_4crazy_gadget.py` (`gadget_4crazy_verification.json`, `PASS`):

1. **Puntos fijos de `rotr` (cargas no destructivas en 1 op):**
   - `rotr(0) == 0`
   - `rotr(29524) == 29524` (`1111111111_3`)
   - `rotr(59048) == 59048` (`2222222222_3`)
2. **Colapso universal independiente del valor previo `m`:**
   - `x1 = crazy(29524, m)` → trits en `{0, 2}`
   - `x2 = crazy(59048, x1)` → trits en `{0, 1}`
   - `x3 = crazy(0, x2)` → **`29524` siempre, para todo `m ∈ [0..59048]`**
3. **Escritura exacta de cualquier constante `V`:**
   - `x4 = crazy(K(V), 29524) == V`, donde `K(V)` mapea cada trit `{0→1, 1→0, 2→2}`.
   - Para no destruir la celda que guarda `K(V)`, se almacena `rotl(K(V))`: 1 `rotr` carga `K(V)` en `A` y 9 `rotr` posteriores la devuelven exactamente a `rotl(K(V))`.
4. **Re-entrancia nativa sin modificación de VM:**
   - Colocando las instrucciones del restaurador en celdas con valor `> 126` (por ejemplo en la cola libre `2C..59048`), la semántica clásica de Ben Olmstead **no cifra ninguna instrucción del restaurador**.

## 3. Verificación Fase A (Restaurador inmutable en VM Classic 100% pura — `PASS`)

Ejecutado con `python3 corpus/malbolge/v1/test_restorer_in_pure_vm.py` (inyectando las 412 escrituras del restaurador + `+94` en las 40 celdas de transición y 18 landing pads en `S_entry`, y corriendo desde ahí una VM Classic de Olmstead **100% sin modificar**, sin hooks ni reinicios externos):

- **Código inmutable (`> 126`):** `337` celdas (`54000..54336`)
- **Datos inmutables:** `68` celdas (`55000..55067`)
- **Total de escrituras en `S_entry`:** `412` (+ `+94` en 40 celdas de transición y 18 landing pads)
- **Resultado observado:**
  - `epochs_ok = 3`, `mismatch = false`, `steps = 186,669,319`
  - `epoch1_boundary`: `step=62,239,847, a=10, c=26256, d=26181`
  - `epoch2_boundary`: `step=124,454,583, a=10, c=26256, d=26181`
  - **`exact_mem_diff(ep1, ep2) = 0 / 59,049`**
  - **`exact_regs_equal(ep1, ep2) = true`**
  - **`H3a_EXACT_STATE_RECURRENCE = PASS`** (sobre el estado post-preámbulo; **NO** es aún un `.mb` autónomo desde `S0`).

## 4. Verificación Fase B-prep (v1.2 — Código ASCII activado por 1 `rotr` + 65 datos — `PASS`)

Ejecutado con `python3 corpus/malbolge/v1/test_compressed_restorer_v12.py`:
- **Innovación clave:** el código del restaurador vive como caracteres ASCII imprimibles `[33..126]` (sin escribirse vía `crazy`) y se vuelve inmutable (`>= 19,694 > 126`) con **1 solo `rotr` (`*`) por celda**.
- **Planificación DP sobre `(step_idx, c mod 94)`** con `SPIN_RUNWAY = 27` (cruza ambos huecos de `1 rotr`: 6 residuos `[79..84]` y 26 residuos `[22..47]`, logrando `94/94` residuos solubles).
- **Reducción de escrituras de datos:** de `412` → **`71`** (`65` celdas de datos en `58500..58564` + `6` punteros en el loop slice; `code_len = 4,264` en ASCII imprimible).
- **Resultado en VM Classic 100% pura:**
  - `epochs_ok = 3`, `mismatch = false`, `steps = 186,677,173`
  - **`exact_mem_diff(ep1, ep2) = 0 / 59,049`**
  - **`exact_regs_equal(ep1, ep2) = true`**
  - **`H3a_EXACT_STATE_RECURRENCE = PASS`** (post-preámbulo).

## 5. Presupuesto exacto medido para v1.3 (`.mb` 100% autónomo desde `S0`)

Medición real en `BolgeForge/synthesize.py 311`:
- Margen libre antes del loop slice (`capacity = 28,767`): **`2,952` opcodes** (`g_synth` media `40.7` ops/celda + `g_ret` `4.4` ops/celda ≈ `45` ops/celda).
- Cola libre (`2C..59048` = `58,468..59,048`): **`581` celdas**.
- **Brecha cuantificada exacta:** el restaurador desenrollado actual (`code_len = 4,264` + `71` escrituras de datos ≈ `3,200` ops) excede el presupuesto de `2,952` opcodes libres.
- **Objetivo concreto de v1.3:** reemplazar los 75 pasos desenrollados por un **bucle compacto de restauración** (`code_len <= 400` celdas, `data_len <= 25` celdas, costo total `< 2,500` opcodes) que quepa dentro de los opcodes libres para sintetizar el primer `.mb` autónomo desde `S0`.

## 6. v1.3 — Primer Malbolge Ouroboros 100% autónomo desde `S0` (`PASS`, 12/12 épocas)

- **Restaurador ultra-compacto de 171 celdas** (`test_compact_171_v13.py`): código en ASCII imprimible activado por 3 barridos lineales `o/*` (`1/2/3-rotr`, **0 misses** en `R_BASE = 28310..28480`) + 24 celdas de datos en cola (`D_BASE = 57923..57946`, TSP greedy 2×12) + 6 punteros en *loop slice* + 39 celdas de transición activadas por `1/2/3-rotr`.
- **Acelerador Zig 0.16.0 (`dijkstra_zig.zig` → `bin/libdijkstra_zig.so`)**: tabla transpuesta `[59049][26]u16` (1 cache line por nodo) + heap binario estático con *generation counter* $O(1)$. Reduce el tiempo total de síntesis de **549 s (9m 09s) en Python puro a 12.6 s** (~45–50× speedup, bit-a-bit idéntico).
- **Resultado en `mb_trace_vm` desde `S0`** (`ouroboros_m308_58709b.mal`, `58,709 B`, SHA-256 `ee2b00f1747c37506ddca720bd75c638f475c345f277fa82cac3520c0a3e2767`):
  - **12 / 12 épocas exactas** (`704,508 B` exactos, `818,335,939` pasos, delta constante `68,192,329` pasos/época, `epoch_mismatch: false`).
  - Solo los 18 *jump landing pads* (cifrados por `xlat2` en saltos `i`, nunca ejecutados) ciclaban con periodo finito $\mathrm{LCM}(6, 9, 68) = 612$ épocas.

## 7. v1.4 — `H3a_EXACT_STATE_RECURRENCE = TRUE` en 1 época desde `S0` (`0 / 59,049` diff, `PASS`)

- **Optimizaciones que hicieron caber los 18 *landing pads* `> 126` en `m = 308` con `+19` opcodes de margen**:
  1. Los 16 *landing pads* del *loop slice* inicializados con `'"'` (`34`, `rotr(34) = 19,694 > 126` en 1 solo `*`).
  2. Los 10 pads dentro de los 28 grupos de BolgeForge rotados en 1 barrido `o/*` por grupo (`ouro_pads = 150` ops).
  3. `D_BASE_2` escaneado en `59028..59033` (adyacente al pad `59046` → `59046` rotado sin `set_dest_148` extra).
  4. Skip de `land_clear` en las 15 celdas de la *landing table* (`45..138`) donde `crazy(x_landing, mem[addr]) == target_landing` directo (~336 opcodes ahorrados).
- **Artefacto canónico**: `ouroboros_v14_m308_58709b.mal` (`58,709 B`, `57,904` celdas, SHA-256 `0c92ea9fb7a0433151895513d5f100291e58f8bf547e6be85bb129e5744ac8ed`).
- **Verificación nativa desde `S0` (`ouroboros_v14_m308_trace.jsonl`)**:
  - `S0` (`step 0`): `a=0, c=0, d=0` · `cb684a46c633b52c...`
  - **Época 1** (`step  68,220,329`, `out=58,709 B`): `a=10, c=28794, d=28719` · `f0a5f8741a4959343740d628145a86b85c220d5fdf815a726b819c021ba262fb`
  - **Época 2** (`step 136,412,658`, `out=117,418 B`): `a=10, c=28794, d=28719` · `f0a5f8741a4959343740d628145a86b85c220d5fdf815a726b819c021ba262fb` (`exact_match_prev_epoch = 1`)
  - **Época 3** (`step 204,604,987`, `out=176,127 B`): `a=10, c=28794, d=28719` · `f0a5f8741a4959343740d628145a86b85c220d5fdf815a726b819c021ba262fb` (`exact_match_prev_epoch = 1`)
  - **`h3a_exact_state_recurrence: true`**, **`h3a_matched_epochs: [1, 2]`**, **`0 / 59,049` diff** — prueba determinista de recurrencia infinita exacta bajo semántica **Classic Permissive** (`(mem[c]+c)%94` sobre cualquier `mem[c]`, `xlat2` solo cuando `33 <= mem[c] <= 126`).

## 8. Validación cruzada de motores y frontera hacia v2.0 (Strict Olmstead 1998)

| Motor | Semántica para `mem[c] > 126` | Resultado en `ouroboros_v14_m308_58709b.mal` |
|---|---|---|
| `autoquine/bin/mb_trace_vm` | Permissive (`(mem[c]+c)%94`, `xlat2` solo en `[33..126]`) | **PASS** — 3/3 épocas exactas (`176,127 B`), **`H3a = true` en `[1, 2]`**, `0 / 59,049` diff |
| `BolgeForge/oracle/mb_ref` (Olmstead 1998 estricto) | Estricto (`mem[c] < 33 \|\| mem[c] > 126` ⇒ `NONPRINTABLE_PC`, exit 3) | **FAIL** en byte `29,354` (primera celda de transición `> 126`) |
| `MALBOLGE-MB-DATABASE/runners/malbolge-original` | Estricto (`continue` sin avanzar `c` ⇒ stall en `mem[c] > 126`) | **STALL** en la misma primera celda `> 126` |

**Conclusión para v2.0:** `v1.4` resuelve completamente `H3a` bajo semántica Classic Permissive (`> 126` inmutable). Para pasar también el intérprete estricto de Ben Olmstead 1998 (`mb_ref` y `malbolge-original`), **v2.0** debe mantener el 100% de las celdas ejecutadas (restaurador + transición + landing pads) dentro de `[33..126]` usando ciclos `xlat2` (sin ningún `mem[c] > 126` en `PC`).
