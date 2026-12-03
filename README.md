# Conteo de referencias *wait-free* en un procesador híbrido: réplica y dos mejoras de implementación del artefacto C++

Trabajo final de **Computación Paralela y Distribuida (2026B)**. Replicamos el paper
**«A Fast Wait-Free Solution to Read-Reclaim Races in Reference Counting»**
(I. G. de Wolff, D. Anderson, G. K. Keller y A. Seletskiy, Euro-Par 2024, LNCS 14803, págs. 103–118,
doi:[10.1007/978-3-031-69583-4_8](https://doi.org/10.1007/978-3-031-69583-4_8)) en un Intel Core Ultra 9 285
híbrido y en un Core i5-10400, y proponemos dos cambios a su código C++: `v1` y `v2`.

Equipo: David Tamo Turpo, Jheremy Manuel Alvarez Astete y Diego Quispe Candelario.

## Entrega final

| Entregable | Archivo |
|---|---|
| **Short paper** | [mejoras/paper/paper_wait_free_v1v2_2026.pdf](mejoras/paper/paper_wait_free_v1v2_2026.pdf) (fuente: [`.tex`](mejoras/paper/paper_wait_free_v1v2_2026.tex)) |
| **Diapositivas** | [mejoras/presentacion/presentacion_mejoras_v1_v2.pdf](mejoras/presentacion/presentacion_mejoras_v1_v2.pdf) (fuente: [`.tex`](mejoras/presentacion/presentacion_mejoras_v1_v2.tex)) · [notas del orador](mejoras/presentacion/presentacion_mejoras_v1_v2_notas.pdf) |
| **Código** | [mejoras/atomic_shared_ptr_v1.h](mejoras/atomic_shared_ptr_v1.h) y [mejoras/atomic_shared_ptr_v2.h](mejoras/atomic_shared_ptr_v2.h) |
| Datos y *scripts* | [mejoras/resultados_v1_v2/](mejoras/resultados_v1_v2/), [mejoras/resultados_i5_10400_mitigations_off/](mejoras/resultados_i5_10400_mitigations_off/), [mejoras/resultados_i5_10400_mitigations_on/](mejoras/resultados_i5_10400_mitigations_on/) y [replica/resultados/](replica/resultados/) |

El paper y la presentación cuentan lo mismo y en el mismo orden. Las tablas y las figuras nuevas se generan
directamente desde los CSV con [`generar_tablas_v1v2.py`](mejoras/paper/generar_tablas_v1v2.py) y
[`generar_figuras_v1v2.py`](mejoras/paper/generar_figuras_v1v2.py).

## El problema en una frase

Si un hilo lee un puntero compartido mientras otro lo reemplaza y libera el objeto, el lector puede tocar memoria
liberada (la carrera *read-reclaim*). El paper la resuelve guardando un **peso** dentro del propio puntero: `load()`
resta peso con una sola instrucción atómica, así que es *wait-free* y no hace falta liberar más tarde.
`compare_and_set` sigue siendo solo *lock-free* (§5.1 del paper).

## Tres preguntas y tres respuestas

1. **¿Se reproducen los resultados en un procesador híbrido?** Sí: el algoritmo es correcto y no difiere memoria.
   Pero en una CPU híbrida hay que **fijar en qué núcleo corre cada hilo** para medir bien: sin hacerlo, las
   latencias mezclan dos distribuciones (≈414 ns en P-core y ≈1 400 ns en E-core).
2. **¿Qué parte de las diferencias viene del algoritmo y qué parte del código C++?** En el panel `n = 10^6`, el
   artefacto no lideraba por su **código C++**, no por el algoritmo: con una sola reserva por objeto, como ya hace
   la versión Rust de los mismos autores, el mismo algoritmo gana un 21–39 % de caudal y usa un 29 % menos de memoria.
3. **¿Qué cuesta corregir el código y qué no resuelve?** Anderson sigue por delante con contención alta, hay
   regresiones con una sola pila que todavía no sabemos explicar y `v2` agrava la inanición del escritor.

## Qué cambian `v1` y `v2`

Ninguno toca el algoritmo: `load` y `store` siguen siendo *wait-free* y la liberación sigue siendo inmediata.
Los dos acercan el C++ del artefacto a la versión Rust que los autores publican en el mismo paquete.

| | Qué hace | Por qué |
|---|---|---|
| **`v1`** | `compare_and_set` recibe los punteros por referencia y comprueba el puntero **antes** de reservar peso | El original copiaba dos `shared_ptr` por llamada y reservaba peso antes de saber si el CAS podía salir bien: hasta 6 operaciones atómicas de más por intento fallido |
| **`v2`** | Contador y objeto en **una sola reserva** de 32 B; `shared_ptr` de 8 B | El original hacía dos reservas por objeto, usaba un `shared_ptr` de 16 B y obligaba a `load()` a seguir un segundo puntero |

**Corrección de orden de memoria.** Las revisiones encontraron que, con `success_order = acquire`, el incremento
podía quedar ordenado después de la publicación en ARM64. Ahora es `acquire` siempre que la publicación no sea
`release`. Los benchmarks usan `seq_cst`, así que las mediciones no cambian.

## Resultados principales

| | Ultra 9 285 (24 hilos) | i5-10400 (12 hilos) |
|---|---|---|
| `v2` en `n = 10^6` | 47,3 → **66,0 Mop/s**: +39 % en la campaña, +21 % frente a la réplica; memoria 1 075 → **760 MiB** (−29 %) | +12 % |
| `v2` en `n = 10` | +6 % con `u = 1 %`; empate con `u = 10 %` | **+32 %** y **+45 %** |
| `v1` y `v2` con una pila (`u = 10` y `50 %`) | `v1` +32/+44 %, `v2` +41/+58 %, pero **Anderson sigue delante** | +5 a +9 %; Anderson casi duplica |
| Una pila con `u = 1 %` | `v1` **−12 %** (sin explicar) | `v2` **−36 %** y `v1` −19 % (sin explicar) |
| Escritor del §5.1 (1 escritor contra lectores) | En un E-core, `v2` baja de 98,7 a **44,4 Kops/s** | `v2` baja de 849 a **526 Kops/s** |
| Latencia | Igual que el original a pocos ns | — |

Todas las comparaciones son dentro de la misma campaña, con la mediana y el rango [mín–máx] de 3 rondas.
La línea base de la campaña de mejoras en `n = 10^6` salió un 9–13 % por debajo de la réplica para **todos** los
algoritmos, por eso damos las dos cifras de `v2`.

## Propuesta sin evaluar: la inanición del §5.1

La sección 9 del paper y el anexo E de las diapositivas proponen, **sin evaluarlo**, un camino lento: si el escritor
falla `K` veces por culpa de los lectores, lo anuncia y los lectores dejan de mover la palabra. El precio es que,
mientras dura, `load` pasa a ser solo *lock-free* y la liberación se retrasa. Un prototipo (con errores, ya
señalados) mostró ese compromiso: el escritor gana y los lectores pierden un 28–35 %.

Las otras variantes exploradas (`v3`, `v4`) siguen en [`mejoras/`](mejoras/) con su documentación; no forman parte
de la entrega como contribuciones. Las revisiones que motivaron esta versión están en
[mejoras/docs/revisiones/](mejoras/docs/revisiones/).

## De dónde sale cada pieza

| Pieza | Origen |
|---|---|
| Artefacto oficial | Zenodo, doi:[10.5281/zenodo.11775182](https://doi.org/10.5281/zenodo.11775182). Pensado para Docker con Ubuntu 22.04; lo compilamos sin Docker ([`replica/completa/preparar.sh`](replica/completa/preparar.sh)) |
| Prueba de caudal (`bench_stack`, Fig. 5) | Biblioteca CDRC de Anderson, Blelloch y Wei ([cmuparlay/concurrent_deferred_rc](https://github.com/cmuparlay/concurrent_deferred_rc)), ampliada por de Wolff et al. |
| Prueba de latencia (Fig. 6) | Repositorio `atomic_shared_ptr` de Daniel Anderson (CppCon 2023), con Google Benchmark |
| `bench_basura` y el ataque del §5.1 | Nuestros |
| `Autores` | [ivogabe/wait-free-atomic-shared-pointer](https://github.com/ivogabe/wait-free-atomic-shared-pointer), `cpp/atomic_shared_ptr.h` |
| Anderson | `parlay::atomic_shared_ptr` (CppCon 2023): *lock-free*, libera tarde con punteros de riesgo |
| Folly | `folly::atomic_shared_ptr` de Meta, commit `8a9b2220`: *lock-free*, CAS de 64 bits |
| Williams | [anthonywilliams/atomic_shared_ptr](https://github.com/anthonywilliams/atomic_shared_ptr): *lock-free*, CAS de 128 bits |
| Libstdc++ | `std::atomic<std::shared_ptr<T>>` de GCC 12: con candados |

Todas las implementaciones, incluidas `v1` y `v2`, se compilan en el mismo ejecutable (`g++-12`, `-std=gnu++20`,
`-O3`) y se eligen con una opción (`--alg=ivo`, `--alg=ivo-v2`…).

## Reproducir

```bash
git clone --recursive -b mejoras-autores https://github.com/dtamotu/replica-wait-free-refcount.git
cd replica-wait-free-refcount/mejoras/paper
python generar_tablas_v1v2.py         # tablas_v1v2.tex desde los CSV
python generar_figuras_v1v2.py        # figuras_v1v2/ desde los CSV
latexmk -pdf paper_wait_free_v1v2_2026.tex
cd ../presentacion
latexmk -pdf presentacion_mejoras_v1_v2.tex
```

Para volver a medir: [`replica/completa/preparar.sh`](replica/completa/preparar.sh) prepara el artefacto y
[`mejoras/correr_v1_v2.py`](mejoras/correr_v1_v2.py) ejecuta la campaña de `v1` y `v2` (Linux, `g++-12`).

## Estructura

| Carpeta / archivo | Qué hay |
|---|---|
| `mejoras/paper/`, `mejoras/presentacion/` | **Entrega final**: paper y diapositivas de `v1` y `v2` (y la versión anterior con `v1`–`v4`) |
| `mejoras/atomic_shared_ptr_v1.h`, `_v2.h` | **Código de la entrega** |
| `mejoras/resultados_*` | CSV y figuras de cada campaña (Ultra 9 e i5-10400) |
| `mejoras/docs/` | Propuestas, bibliografía y revisiones |
| `replica/` | Réplica completa del artefacto oficial y sus resultados por equipo |
| `exposicion_15min.tex`, `exposicion_25min.tex`, `guion_*.pdf` | Exposición de la primera fase (réplica) |
| `codigo/`, `simulador/`, `capturas/`, `graficos/`, `figuras/` | Pruebas de la primera fase: AddressSanitizer, boceto, `bench.cpp`, simulador de intercalados |
| `practica_cpp/` | Lo mínimo de C/C++ para entender el paper, en 8 partes con ejercicios |

`codigo/autores` es un submódulo con el código original de los autores
([ivogabe/wait-free-atomic-shared-pointer](https://github.com/ivogabe/wait-free-atomic-shared-pointer), commit 8540c58).
No se copia aquí porque su repositorio no declara licencia.

## Primera fase: pruebas de la réplica (Linux o WSL, g++ ≥ 12)

```bash
cd codigo
bash ejecutar_pruebas.sh                                   # salida en ../capturas
bash ejecutar_pruebas.sh ../replica/resultados/david-i5-10400   # salida en tu carpeta de resultados
```

El script compila y guarda: demo de los autores, AddressSanitizer (versión ingenua frente a la de los autores),
boceto y variantes, y `bench` en modo rendimiento y latencia (CSV). Tarda unos 3 minutos.

```bash
node simulador/buscar.js 20000 ingenua,sinReserva          # simulador de contraejemplos
python graficos/hacer_graficos.py                          # gráficas y capturas como PDF
python figuras/extraer_figuras.py "ruta/al/paper.pdf"      # figuras del paper para compilar las diapositivas
latexmk -pdf exposicion_25min.tex                          # diapositivas (MiKTeX o TeX Live)
```

Resultados de referencia de esa fase (i5-10400, 12 hilos):

- AddressSanitizer: la versión ingenua produce *heap-use-after-free*; el código de los autores, 1,6 M operaciones sin errores.
- Rendimiento con 1 pila, 1 % de actualizaciones y 12 hilos: autores 34,3 Mop/s, `std::atomic<std::shared_ptr>` de GCC 2,2, mutex 6,4.
- Latencia de `load` con 12 hilos (mediana / p99): autores 269 ns / 0,83 µs; GCC 3,06 µs / 16 µs; mutex 61 ns / 27,6 µs.

<details>
<summary>Organización del equipo en la primera fase (2 al 22 de noviembre)</summary>

- **[RESPONSABILIDADES.md](RESPONSABILIDADES.md)**: la tabla del reparto, el calendario, los respaldos y las reglas de trabajo.
- Incidencias: [#1 David: corrección y latencia](https://github.com/davichiacustico-ux/replica-wait-free-refcount/issues/1) · [#2 Jheremy: rendimiento e integración](https://github.com/davichiacustico-ux/replica-wait-free-refcount/issues/2) · [#3 Diego: memoria, tercer equipo y comparación](https://github.com/davichiacustico-ux/replica-wait-free-refcount/issues/3)
- Ramas: [`david`](https://github.com/davichiacustico-ux/replica-wait-free-refcount/tree/david), [`jheremy`](https://github.com/davichiacustico-ux/replica-wait-free-refcount/tree/jheremy), [`diego`](https://github.com/davichiacustico-ux/replica-wait-free-refcount/tree/diego)
- Apartados del informe de la réplica: [`replica/informe/`](replica/informe/)

| | David Tamo Turpo | Jheremy Manuel Alvarez Astete | Diego Quispe Candelario |
|---|---|---|---|
| **Afirmación** | «Es correcto y wait-free» + «menor latencia de lectura» | «Es el más rápido de los que no gastan memoria extra» | «Sin sobrecoste de memoria» + ¿se mantiene en otro equipo? |
| **Experimentos** | Corrección (ASan + ThreadSanitizer, variantes rotas, intentos de CAS ≤ P, simulador) y latencia (fig. 6) | Rendimiento (fig. 5), 6 paneles × 3 repeticiones | Memoria (pico de RSS) y la batería completa en su PC |
| **Exposición** | Problema, corrección y latencia | Rendimiento y conclusiones | Memoria, tercer equipo y comparación |

</details>
