# Contraste de las tres revisiones del paper y la presentación v1–v4

| Revisión | Quién | Archivo |
|---|---|---|
| A | Claude (Opus) | `REVISION_paper_y_presentacion.md` (ya corregida con lo verificado de B) |
| B | Gemini 4 Carbon High, por terminal (`agy`) | `OPINION_gemini4_carbon_cli.md` |
| C | Gemini 4 Carbon High, en la app de Antigravity | `OPINION_gemini4_carbon_app.md` |

B y C son el mismo modelo en dos ejecuciones independientes. Las dos leyeron la versión **original** de A, antes de corregirla, así que algunas de sus críticas a A ya están resueltas.

La columna «✔» indica que lo comprobé yo en el código, los CSV o el log. Si está vacía, el hallazgo es plausible pero no lo he verificado.

---

## 1. Veredicto común

Las tres revisiones llegan a la misma conclusión: **la ingeniería experimental es muy superior a la media**, con una réplica masiva, dos arquitecturas, el control `Anderson-v3` y sanitizers. Pero **la narrativa de «escalera triunfal» contradice las garantías del código y varias cifras de los propios CSV**. C lo resume como «*Major revision / reject & resubmit*» en una conferencia del área; B dice que v4, tal como está, sería motivo de rechazo.

Las tres coinciden también en cuáles son los **tres hallazgos sólidos** sobre los que reconstruir el trabajo:

1. El artefacto C++ oficial subestima su propio algoritmo en `n = 10^6`; v2 lo corrige.
2. Con una sola pila, el cuello de botella es la pila y no el conteo; `Anderson-v3` lo demuestra.
3. v4 es un compromiso entre el escritor y los lectores, no una victoria.

## 2. Puntos en los que coinciden las tres (máxima confianza)

| Problema | ✔ |
|---|---|
| v4 deja de ser wait-free en `load` con el camino lento activo, y su registro global de punteros de riesgo difiere la reclamación en **todo** el proceso; `bench_basura` nunca activa ese camino | ✔ |
| «0 % sobrecosto» y «coste cero» de v4 son falsos: pierde frente a v2 en los **6 paneles** (−7 % a −38 %) y frente a Autores en 3 | ✔ |
| «v2: ganancia universal» es falso (−36 % en el i5 en `n=1, u=1 %`, con rondas estables) | ✔ |
| «v3: 6 de 6» está mal atribuido: un empate, dos paneles que gana v2 y `Anderson-v3` por delante en alta contención; v3 solo vale para `sizeof(T) <= 4` | ✔ |
| La bibliografía tiene **6 entradas con autores inventados** y hay 3 atribuciones erróneas (Detlefs, Sundell, Folly). B y C confirman en el código de Folly que usa `PackedSyncPtr` de 64 bits, **no `cmpxchg16b`** | ✔ |
| Pocas rondas (3 × 2 s), tablas sin dispersión, tablas que mezclan campañas con derivas de hasta el 16 % | ✔ |
| «Paradoja L2» e «inversión de `_mm_pause()`» son comportamientos documentados, no descubrimientos | — |
| La presentación empieza sin contexto (no explica la carrera, el peso ni `n` y `u`) y está sobrecargada | ✔ |

## 3. Errores de la revisión A que B y C corrigieron

Todos están ya corregidos en `REVISION_paper_y_presentacion.md`.

| Error de A | Corrección | Lo señala |
|---|---|---|
| «v4 recarga el peso el doble de veces» | **14 veces más**: v2 usa 19 bits y `kMaxThreads = 65 536`; v4 baja a 16 bits y `kMaxThreads = 64` | B y C ✔ |
| «El orden de memoria parece invertido» | La regla es correcta; el **bug real** está en `success_order == acquire` (v1, v2 y v4) | B y C |
| «Medir el caudal de los lectores en el Ultra 9» | **Ya estaba medido** (`reader_mops`): v4 lo recorta un 28–35 %. Se omitió en la tabla 4 y en la diapositiva 16 | B y C ✔ |
| Tabla de v4 sin el panel `n=1, u=10 %` | v4 cae un −20,7 % frente a v2 en ese panel | B y C ✔ |
| Temperaturas 68–88 °C | 66–88 °C | B y C ✔ |
| «Latencia máxima del escritor» como argumento | Es la mediana de 5 máximos que dependen de expropiaciones: no vale | B ✔ |
| Hipótesis de *false sharing* en v2 | **Debilitada** según B: v4, con el mismo bloque, da 32,4 Mop/s en ese panel. Según C, el experimento propuesto (`alignas(64)` en el bloque) **no aísla** la compartición dentro del nodo; habría que alinear `storage` | B y C |
| «Medir v3 en `bench_basura`» | Sería medir lo mismo que v2, porque `bench_basura` no usa pilas | C |

## 4. Hallazgos nuevos que A no tenía

### 4.1 Corrección del código (los más graves)

| Hallazgo | B | C | ✔ |
|---|---|---|---|
| **No hay `vtable` en el original**: el paper, la diapositiva 7 y `v2.h:9` la inventan | ● | ● | ✔ (0 `virtual`) |
| **v4 retiene memoria indefinidamente**: `reclaim_or_retire()` no vacía `local_retired` al volver al camino rápido | ● | ● | ✔ (`v4.h:238–241`) |
| **Posible *use-after-free* en ARM64 / modelo C++**: falta una barrera `seq_cst` entre desenlazar el puntero y escanear las ranuras de riesgo; en x86 no se ve | ● | ● | — |
| **Bug con `success_order == acquire`** en v1, v2 y v4: el incremento `relaxed` puede reordenarse tras publicar el puntero | ● | ● | — |
| **`pe_topology.h` clasifica todos los núcleos con SMT como E-cores** (en el i5: 0 P-cores) | ● | ● | ✔ (`sanitizers.log:33`) |
| v4 cuenta como «fallo por lectores» los fallos espurios y los cambios de puntero, y activa el camino lento de más | ● | | — |
| `slow_writers` en la misma línea que `tagged_pointer`: cada `load` hace dos transacciones de coherencia (S → M) incluso sin escritores lentos | | ● | — |
| v4 quita la extensión de signo de `unpack_ptr` y los `abort()` por *underflow*; `sizeof(atomic_shared_ptr)` pasa de 8 a 16 B | ● | ● | — |
| v2 reserva `sizeof(T)` en el bloque aun con punteros externos (`shared_ptr<T>(new T)`), así que duplica la memoria de `T` | ● | | — |
| v3: cada tabla de eliminación ocupa unos 2,2 KiB, se reserva al primer fallo de CAS y no se libera; con `10^6` pilas podría llegar a unos 2,5 GB. **«0 bytes extra» es falso** (760 → 763 MiB ya en 2 s) | ● | ● | ✔ (760 → 763) |
| v3: si un hilo es expropiado en `POP_GOT`, bloquea la única ranura de su clúster | | ● | — |
| v3a: su *backoff* no actúa ante la contención de lectores que dice atacar | ● | ● | — |
| v1p/v2p: hacen la pausa antes de comprobar si el puntero cambió | | ● | — |

### 4.2 Datos, tablas y diapositivas

| Hallazgo | B | C | ✔ |
|---|---|---|---|
| **v3 frente a v3g cambia tres cosas a la vez** (ranura, ventana de espera y sondeo secundario): el «+65 % por la L2» no está aislado | ● | ● | — |
| **v2 duplica la inanición del escritor** respecto a Autores (98,7 → 44,4 Kops/s) y no se comenta | ● | ● | ✔ |
| **Latencias en E-core contaminadas por el planificador**: muchas rondas de p99,95 valen unos 3 ms (el *slice* de EEVDF). El «1 006 204 ns» de v2 es un artefacto; la mediana en E-core sigue siendo bimodal (682–1 426 ns) | | ● | ✔ |
| La tabla 5 omite filas desfavorables (en `store p=1`, Anderson y Folly ganan) | | ● | — |
| **Diapositiva 21: v4 en el i5 aparece como «—», pero sí se midió** (1,77 / 1,66 Mop/s); v1 dice 1,78, pero son 1,76 / 1,70 | | ● | ✔ |
| La tabla 6 omite las columnas `Anderson-v3` y `v4`, que son desfavorables | | ● | — |
| A `p = 56`, Anderson tiene mejor p99,95 que Autores en `store` y `store-del` | ● | | — |
| «`on` y `off` empatan en ±0,15 %» solo vale en `n=10^6`; en el ataque, v4 cambia un +40 % | ● | ● | — |
| Atribuir la caída del primer arranque a Flex Mode no está probado | ● | ● | — |
| Folly con el escritor en E-core: unas 528 operaciones en 2 s, así que su p99,95 no tiene resolución; «700×» es en realidad unas 808× | ● | ● | — |
| La validación de 2 s frente a 10 s × 7 solo se reporta para Autores; Folly se desvía +21 % y Libstdc++ −15 % | ● | | — |
| El paper dice superar a Folly «a 1 hilo», pero en la campaña v3 no se ejecutó Folly a 1 hilo | | ● | — |
| Los CSV de la réplica nativa del i5 (`p=56`, SMT, IMC) no están dentro de `mejoras/` | | ● | — |
| Errores de compilación en la presentación: `\textmu` en modo matemático (línea 480) y un `Overfull \vbox` | | ● | ✔ |

## 5. Discrepancias que quedan abiertas

1. **La causa de la caída de v2 en el i5 (`n=1, u=1 %`).** A proponía *false sharing*; B lo debilita con el dato de v4; C mantiene la compartición dentro del nodo como plausible, pero exige otro experimento. **Nadie la ha explicado.** El experimento decisivo es comparar v2, v2 con `alignas(64)` en `storage` y v4 en una misma campaña, con `perf c2c`.
2. **La causa de la caída de v4 en `n=10, u=1 %`.** Hay cuatro hipótesis compatibles entre sí: falsos positivos de `K = 4` (A), recargas 14 veces más frecuentes (B y C), el registro global que acopla pilas distintas (B) y la línea de caché compartida con `slow_writers` (C). Se separan con un barrido de `K` que incluya `K = ∞`, con las constantes de v2 restauradas y con `slow_writers` en otra línea.
3. **La regresión de v1 en `n=1, u=1 %`** (−12 % en el Ultra 9 y −19 % en el i5). C la atribuye a que v1 quitó las operaciones atómicas que hacían de *backoff* accidental; B, a los cambios de `load` y de los contadores. Sin medir.
4. **Sundell.** A y C: su límite principal, según el paper original, es que cada CAS con éxito cuesta Θ(P). B añade que también tiene sobrecoste espacial. Conviene citar ambos.

## 6. Lista de tareas unificada (para Antigravity, por prioridad)

1. **Corregir el código antes de volver a medir:**
   - en v1, v2 y v4, publicar con `release` cuando `success_order == acquire`;
   - en v4: añadir la barrera `seq_cst` antes de `is_protected()`, vaciar `local_retired` también en el camino rápido, restaurar las constantes de v2, sacar `slow_writers` a otra línea, contar solo los fallos causados por lectores y hacer el registro por instancia;
   - en `pe_topology.h`: separar «dominio L2» de «tipo de núcleo» (`/sys/devices/cpu_core/cpus` y `cpu_atom/cpus`);
   - en v3: liberar la tabla de eliminación con la pila o acotar su memoria.
2. **Corregir las afirmaciones falsas:** la `vtable` inexistente; los 6 autores de la bibliografía (también en `informe_latex/referencias_mejoras.bib` y en `elimination_table_v3.h:18`); Detlefs, Sundell y Folly; 32 B; MiB; «hilos» en lugar de «h»; «0 bytes extra»; «±0,15 %»; Flex Mode como hipótesis; la diapositiva 21.
3. **Recuperar los datos omitidos:** `reader_mops` en la tabla 4; `Anderson-v3` y v4 en la tabla 6; las filas omitidas de la tabla 5; las latencias en E-core marcadas como contaminadas por el planificador (o medidas de nuevo).
4. **Hacer una campaña final única por máquina:** al menos 10–15 rondas intercaladas, frecuencia fija, mediana + IQR, y los controles nuevos:
   - barrido de `K ∈ {2, 4, 8, 16, 64, ∞}` en v4, con la memoria retenida durante el ataque;
   - v2 frente a v2 con `alignas(64)` en `storage` frente a v4 en `n=1, u=1 %`;
   - v3 con ventana y sondeo iguales a v3g, más un control con dominios barajados.
5. **Reescribir la narrativa** en torno a los tres hallazgos sólidos (sección 1) y rehacer la presentación con unas 16 diapositivas: 3 de contexto, un gráfico legible por diapositiva, títulos que digan lo que muestran los datos, y sin errores de LaTeX.

## 6b. La línea base de las mejoras frente a la réplica (no lo vio ninguna revisión)

Cada campaña de mejoras (v1v2, v3 y v4) vuelve a medir el código original («Autores») junto a las variantes, Anderson y Folly, y compara dentro de la misma campaña. Eso es correcto. Pero si se contrasta esa línea base con la **réplica nativa oficial** del mismo Ultra 9 (`replica/resultados/david-ultra9-285/nativo_oficial/rendimiento.csv`, experimento `fig5`, 24 hilos, 5 rondas):

| Panel | Autores en la réplica | Autores en las mejoras (v1v2 / v3 / v4) | Diferencia |
|---|---|---|---|
| `n=1, u=1 %` | 19,90 | 19,72 / 19,70 / 19,65 | −1 % |
| `n=1, u=10 %` | 4,54 | 4,63 / 4,16 / 4,46 | +2 / −8 / −2 % |
| `n=1, u=50 %` | 1,07 | 1,03 / 0,96 / 1,04 | −3 / −10 / −3 % |
| `n=10, u=1 %` | 126,70 | 128,61 / 130,03 / 129,66 | +2 / +3 / +2 % |
| `n=10, u=10 %` | 55,67 | 55,51 / 51,39 / 55,44 | 0 / −8 / 0 % |
| **`n=10^6, u=50 %`** | **54,66** | **47,31 / 48,21 / 49,44** | **−13 / −12 / −10 %** |

En cinco paneles la línea base coincide con la réplica (salvo la campaña v3, algo más baja). **En `n=10^6`, Autores mide un 10–13 % menos en las tres campañas de mejoras.** En la campaña v1v2, Anderson (−10 %) y Folly (−13 %) también bajan, lo que apunta a una causa del entorno (ubicación de la memoria al arrancar, `numactl -i all`, `jemalloc` por `LD_PRELOAD`…), como el caso de *Flex Mode* del i5. Aun así, la relación Autores/Anderson baja de 0,97 en la réplica a 0,84–0,93 en las mejoras.

**Consecuencia para el hallazgo principal de v2:** el «+39 %» se calcula contra una línea base deprimida. Frente a la medición de la réplica, v2 (65,98) mejora un **+21 %** al código original, y frente al Anderson de la réplica (56,21), un **+17 %** (no +30 %).

**Qué hacer:**
- reportar las dos cifras: el +39 % dentro de la misma campaña y el +21 % frente a la réplica;
- explicar o investigar por qué `n=10^6` sale más bajo en el entorno de las mejoras;
- en la campaña nueva del i5, medir también el **binario oficial de la réplica** en el mismo arranque, como ancla común.

El hallazgo «el artefacto oficial subestima su propio algoritmo» se mantiene, pero con un tamaño de efecto más prudente.

## 7. Plan sin acceso al Core Ultra 9

El Ultra 9 ya no está disponible, así que su campaña pasa a ser **histórica**: no se repite, pero se reporta con honestidad.

1. **Los datos del Ultra 9 se conservan.** Las mediciones son válidas como mediciones de ese código en x86: los bugs de memoria débil no se manifiestan en x86. Hay que volver a analizar los CSV que ya existen:
   - mediana con el rango `[mín–máx]` de las 3 rondas;
   - comparaciones solo dentro de una misma campaña;
   - marcar las latencias en E-core contaminadas por el planificador;
   - recuperar las columnas omitidas (`reader_mops`, `Anderson-v3`, v4).

   En «Amenazas a la validez» hay que decir que esa campaña tiene 3 rondas, que no pudo repetirse y que **v4 medido allí es la versión con los bugs**.
2. **Las correcciones de código y de texto no necesitan hardware** (secciones 6.1 y 6.2).
3. **La campaña nueva se hace en el i5-10400** (Kubuntu en esta PC), con el código corregido. Allí se hacen el barrido de `K`, v2 con `alignas(64)` en `storage`, v3 igualado a v3g y la campaña final de 10–15 rondas. Los pares SMT del i5 comparten L1 y L2, así que hacen el papel de los clústeres E: es el mismo efecto que ya mostró la prueba 6×1 frente a 3×2.
4. **Los resultados se separan en dos versiones:** «v4 (campaña Ultra 9, código original)» y «v4 corregido (i5)». Las afirmaciones sobre P/E se apoyan solo en los datos históricos del Ultra 9, y el paper debe decirlo así.
5. **No hay ninguna CPU híbrida disponible.** La laptop ivy es de 3.ª generación (Ivy Bridge), homogénea. Por eso, todo lo que se diga sobre P-cores y E-cores (la bimodalidad, la inanición amplificada, el particionado por clúster L2) queda como **resultado de una sola campaña en una sola máquina**, y el paper debe decirlo explícitamente. El i5 solo puede confirmar el mecanismo análogo con los pares SMT.
6. **ivy sirve como tercera plataforma x86 homogénea para pruebas de corrección** (sanitizers y tests de estrés del código corregido), no para rendimiento: tiene pocos núcleos y es una microarquitectura antigua.
7. **Los bugs de memoria débil se pueden comprobar sin hardware ARM** con un verificador de modelos como GenMC, que corre en Linux (Kubuntu o WSL). Sirve para el caso `success_order == acquire` y para la barrera de los punteros de riesgo de v4, y además es el trabajo futuro que ya promete el paper.

## 6c. Aplicado en la versión solo v1/v2 (2026-12-02)

Archivos: `paper/paper_wait_free_v1v2_2026.tex` (+ `referencias_v1v2.bib`, `tablas_v1v2.tex`, `figuras_v1v2/`) y `presentacion/presentacion_mejoras_v1_v2.tex` (+ `_notas.pdf`). Las tablas y las dos figuras nuevas se generan desde los CSV con `paper/generar_tablas_v1v2.py` y `paper/generar_figuras_v1v2.py`.

- Código: corregido `success_order == acquire` en `v1.h` y `v2.h` (incremento `acquire` si la publicación no es `release`); probado con ASan+UBSan y TSan en WSL. Comentario de la `vtable` corregido en `v2.h`. **v4.h sigue con el bug** (fuera de esta versión).
- Texto: sin `vtable`; 32 B; «hilos» en vez de «h»; MiB; 66–88 °C; Folly con CAS de 64 bits (el doble ancho es de Williams); Detlefs con DCAS; Sundell con CAS Θ(P); Flex Mode como hipótesis; «±0,15 %» solo en `n=10^6`; «paradoja» y «inversión de PAUSE» presentadas como confirmaciones; sin superlativos.
- Datos: medianas con [mín–máx]; solo comparaciones dentro de la campaña v1/v2; +39 % y +21 % (§6b); regresiones de v1 y v2 en `n=1, u=1 %` declaradas sin explicar; v2 agrava la inanición del escritor; latencias en E-core marcadas (†); fila `store p=1` recuperada; `p=56` con Anderson mejor en `store`/`store-del`; validación 2 s solo para Autores.
- Bibliografía: corregidos los 6 autores (Liu, Ouyang, Kim, Jung, Lee, Chen) en `referencias_v1v2.bib`.
- Pendiente (necesita máquina): campaña nueva en el i5, `perf c2c` con `storage` alineado, causa de la caída de v1, GenMC. El repositorio de GitHub y la copia del Kubuntu no tienen la corrección de código.
