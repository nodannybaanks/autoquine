# GUIA — Cómo operar y reproducir `autoquine`

## Requisitos

- `python3` (probado con Python 3.12.3)
- `gcc` (probado con GCC 13.3.0)

## 1. Compilar la VM instrumentada

```bash
gcc -O2 -Wall -Wextra -o bin/mb_trace_vm vm/mb_trace_vm.c
```

## 2. Ejecutar los controles Python

```bash
# Quine clásica (40 B)
python3 corpus/python/quine_a_classic.py | cmp - corpus/python/quine_a_classic.py && echo "OK"

# Autoquine en un solo proceso (5 épocas, stack constante O(1))
python3 corpus/python/quine_b_single_process.py
```

## 3. Reproducir los resultados de v0 (evidencia sellada)

```bash
cd v0
sha256sum -c SHA256SUMS.txt
python3 tests/test_ouroboros_v0.py
```

## 4. Ejecutar las sondas de Malbolge v1

```bash
# Verificar el Universal 4-Crazy Overwrite Gadget sobre los 59,049 estados posibles
python3 corpus/malbolge/v1/verify_4crazy_gadget.py

# Compilar y correr la sonda de ablación del conjunto irreductible sobre quine_53562_m281.mb
gcc -O3 -o bin/probe_irreducible_set corpus/malbolge/v1/probe_irreducible_set.c
./bin/probe_irreducible_set "/home/danny/Development/ISyCo Git/MALBOLGE-MB-DATABASE/quine/quine_53562_m281.mb"
```

## Convenciones para añadir un nuevo lenguaje al corpus

1. Crea `corpus/<lenguaje>/`.
2. Incluye al menos:
   - `quine_classic.<ext>` (control base)
   - `autoquine.<ext>` (reproducción ejecutiva acotada con contador explícito)
   - Un test reproducible en `tests/` que verifique igualdad byte-a-byte y al menos 1 test negativo (output alterado o agotamiento de límite).
3. Etiqueta explícitamente si la recurrencia es `NATIVE_SINGLE_VM`, `SINGLE_PROCESS_EXEC`, o `ORCHESTRATED`.
