# GUIA — Cómo operar y reproducir `autoquine`

## Requisitos

- `python3` (probado con Python 3.12.3)
- `gcc` (probado con GCC 13.3.0)
- `zig` `0.16.0` (opcional, acelera la síntesis de Dijkstra ~45–50×: de ~9 min a ~13 s)

## 1. Compilar la VM instrumentada y el acelerador Zig

```bash
gcc -O2 -Wall -Wextra -o bin/mb_trace_vm vm/mb_trace_vm.c
zig build-lib -dynamic -OReleaseFast -femit-bin=bin/libdijkstra_zig.so corpus/malbolge/v1/dijkstra_zig.zig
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
# Verificar el Ouroboros autónomo v1.4 desde S0 (3 épocas + H3a=true en [1, 2])
./bin/mb_trace_vm corpus/malbolge/v1/ouroboros_v14_m308_58709b.mal --max-steps 210000000 --max-epochs 3

# Re-sintetizar v1.4 desde cero (~13 s con libdijkstra_zig.so)
python3 corpus/malbolge/v1/build_v14_synthesizer.py
python3 corpus/malbolge/v1/synthesize_ouroboros_v14.py 308
```

## 5. Ejecutar y verificar Malbolge v2.0 (Strict Olmstead 1998 `[33..126]`)

```bash
# Verificar 3 épocas exactas en mb_trace_vm (permissive) y BolgeForge/oracle/mb_ref (estricto Olmstead 1998)
./bin/mb_trace_vm corpus/malbolge/v2/ouroboros_v2_m308_58709b.mal --max-steps 215000000 --max-epochs 3
"/home/danny/Development/ISyCo Git/BolgeForge/oracle/mb_ref" corpus/malbolge/v2/ouroboros_v2_m308_58709b.mal 215000000 | wc -c

# Verificar H3a=TRUE completo (época 613 === época 1, 0/59,049 diff, ~93 s) bajo Olmstead 1998 estricto
gcc -O3 -march=native -o bin/verify_v2_h3a_strict corpus/malbolge/v2/verify_v2_h3a_strict.c
./bin/verify_v2_h3a_strict corpus/malbolge/v2/ouroboros_v2_m308_58709b.mal 613

# Re-sintetizar v2.0 desde cero (~42 s con libdijkstra_zig.so; OURO_V2_H3A_PADS=1 por defecto)
python3 corpus/malbolge/v2/synthesize_ouroboros_v2.py 308
```

## Convenciones para añadir un nuevo lenguaje al corpus

1. Crea `corpus/<lenguaje>/`.
2. Incluye al menos:
   - `quine_classic.<ext>` (control base)
   - `autoquine.<ext>` (reproducción ejecutiva acotada con contador explícito)
   - Un test reproducible en `tests/` que verifique igualdad byte-a-byte y al menos 1 test negativo (output alterado o agotamiento de límite).
3. Etiqueta explícitamente si la recurrencia es `NATIVE_SINGLE_VM`, `SINGLE_PROCESS_EXEC`, o `ORCHESTRATED`.
