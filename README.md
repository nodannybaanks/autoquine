# autoquine

Corpus multi-lenguaje y laboratorio de investigación para **autoquines** (quines recurrentes / ouroboros con reproducción ejecutiva acotada o recurrencia nativa de estado).

## Distinción fundamental

En este repositorio nunca mezclamos categorías distintas:

1. **Quine textual clásica:** emite su fuente exacta `Q` por `stdout` y termina (`HALT`).
2. **Ouroboros `ORCHESTRATED` (runner externo):** un proceso/harness externo captura `stdout` y lo reejecuta como generación `n+1` (control positivo, análogo al anillo externo de Kaleidoscope).
3. **Autoquine en proceso único (`exec` / trampolín):** en lenguajes con evaluación dinámica (p. ej. Python), el propio programa genera su fuente `Q` y la ejecuta en el mismo PID con contador explícito y profundidad de stack constante `O(1)`.
4. **Autoquine nativa de VM (objetivo fuerte H3a/H3b en Malbolge Classic):** un único programa que, sin reinicio ni reinyección externa, emite `Q` en épocas sucesivas y alcanza una frontera recurrente de estado completo `S = (M, A, C, D)` (`H3a` fuerte) o recurrencia observable (`H3b` débil).

## Estructura del repositorio

- `corpus/python/`:
  - `quine_a_classic.py`: quine clásica (40 B).
  - `quine_b_single_process.py`: autoquine de proceso único con trampolín `exec`, 5 épocas byte-exactas y `stack_depth = [2]` constante (`H1 = DEMONSTRATED`).
- `corpus/malbolge/v1/`:
  - Sondas de ablación y reducción exacta del conjunto mínimo de reinicio sobre `quine_53562_m281.mb` (`59,049 → 5` celdas irreductibles).
  - Verificación del **Universal 4-Crazy Overwrite Gadget** y arquitectura de restaurador inmutable en celdas `> 126`.
  - **v1.3 / v1.4 (`ouroboros_v14_m308_58709b.mal`, `58,709 B`)**: primer **Malbolge Ouroboros 100% autónomo desde `S0`** (`a=0, c=0, d=0`, sin input externo ni inyección de memoria) con **`H3a = TRUE` en 1 época (`0 / 59,049` diff + registros idénticos)** bajo semántica **Classic Permissive** (`(mem[c]+c)%94` sobre todo `mem[c]`, `xlat2` solo en `[33..126]`: `mb_trace_vm`, `oracle_classic.py`), sintetizado y verificado en **13.2s** con el acelerador Dijkstra en Zig 0.16.0 (`dijkstra_zig.zig`).
  - **Validación cruzada en Olmstead 1998 estricto (`BolgeForge/oracle/mb_ref` y `malbolge-original`)**: `v1.4` falla en el byte `29,354` con `NONPRINTABLE_PC` porque la referencia original de 1998 prohíbe ejecutar `mem[c] > 126`. Esto define el alcance exacto de **v2.0** (restaurador 100% dentro de `[33..126]` usando ciclos `xlat2`).
- `vm/mb_trace_vm.c`: VM Malbolge Classic ($3^{10} = 59{,}049$ celdas) instrumentada con detección de fronteras de época, comparación completa de memoria+registros y recibos SHA-256.
- `v0/`: paquete completo y sellado (`SHA256SUMS.txt`, 43 archivos) del experimento baseline `malbolge-ouroboros-v0-20261206`.

## Estado actual por lenguaje

| Lenguaje | Quine clásica | Proceso único (`exec`) | Control `ORCHESTRATED` | Nativa VM (`H3a`) |
|---|---|---|---|---|
| **Python** | PASS (`40 B`) | **PASS** (`1,452 B`, 5 épocas, stack `[2]`) | PASS (5 épocas) | n/a |
| **Malbolge Classic (Permissive `>126`)** | PASS (`53,562 B`, m=281) | n/a (sin `exec`) | PASS (3 épocas, 2 motores C) | **PASS (`v1.4`: `58,709 B`, `m=308`, `H3a=true` en `[1, 2]`, `0/59,049` diff desde `S0`)** |
| **Malbolge Classic (Strict Olmstead 1998 `[33..126]`)** | PASS (`53,562 B`, m=281) | n/a (sin `exec`) | PASS | **Pendiente v2.0** (`v1.4` falla en byte `29,354` por `NONPRINTABLE_PC` en celdas `>126`) |

Consulta [GUIA.md](GUIA.md) para compilar, reproducir y correr la suite de verificación.
