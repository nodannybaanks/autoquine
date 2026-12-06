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
  - Sondas de ablación y reducción exacta del conjunto mínimo de reinicio sobre `quine_53562_m281.mb`.
  - Verificación del **Universal 4-Crazy Overwrite Gadget** y arquitectura de restaurador inmutable en celdas `> 126` (re-entrancia nativa sin modificar la semántica de Ben Olmstead).
- `vm/mb_trace_vm.c`: VM Malbolge Classic ($3^{10} = 59{,}049$ celdas) instrumentada con detección de fronteras de época, comparación completa de memoria+registros y recibos SHA-256.
- `v0/`: paquete completo y sellado (`SHA256SUMS.txt`, 43 archivos) del experimento baseline `malbolge-ouroboros-v0-20261206`.

## Estado actual por lenguaje

| Lenguaje | Quine clásica | Proceso único (`exec`) | Control `ORCHESTRATED` | Nativa VM (`H3a`) |
|---|---|---|---|---|
| **Python** | PASS (`40 B`) | **PASS** (`1,452 B`, 5 épocas, stack `[2]`) | PASS (5 épocas) | n/a |
| **Malbolge Classic** | PASS (`53,562 B`, m=281) | n/a (sin `exec`) | PASS (3 épocas, 2 motores C) | **En investigación v1** (v0: `NOT_DEMONSTRATED`; v1: gadget 4-crazy + conjunto irreductible medido) |

Consulta [GUIA.md](GUIA.md) para compilar, reproducir y correr la suite de verificación.
