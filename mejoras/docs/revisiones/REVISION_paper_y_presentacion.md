# Revisión del paper de mejoras y de la presentación v1–v4

Documentos revisados:

- `paper/paper_wait_free_hibrido_2026.tex` (y su PDF del 27/11)
- `presentacion/presentacion_mejoras_v1_v4.tex` (y su PDF del 30/11, 24 diapositivas)
- Contraste con el código (`atomic_shared_ptr_v1.h` a `v4.h`, `elimination_table_v3.h`) y con los CSV de `resultados_v1_v2`, `resultados_v3` y `resultados_v4`.

Las referencias a líneas (`paper:75`) son del `.tex` del paper; las de la presentación (`pres:393`) son del `.tex` de la presentación.

## 0. Veredicto en cinco líneas

1. **El trabajo experimental es bueno y abundante**, pero el texto lo vende como una serie de «victorias» y eso lo debilita: varias afirmaciones no las sostienen los propios datos.
2. **Hay contradicciones de fondo con v4**: el paper dice que no compromete el progreso wait-free ni la liberación inmediata, y el código muestra que, con el camino lento activo, `load()` deja de ser wait-free y vuelve la reclamación diferida.
3. **«0 % de sobrecosto», «ganancia universal» y «6 de 6» son falsos o mal atribuidos** según los CSV (v4 pierde hasta un 34 %; v2 pierde un 36 % en un panel del i5; 2 de los 6 paneles de v3 los gana v2 y otro es un empate).
4. **Las diferencias pequeñas están dentro del ruido**: 3 rondas por punto, dispersión entre rondas de hasta un 13 % y el mismo algoritmo varía hasta un 16 % entre campañas.
5. **Lo más valioso está enterrado**: «el artefacto C++ oficial subestima su propio algoritmo», «con una sola pila el cuello de botella es la pila, no el conteo» y «v4 es un compromiso escritor contra lectores» son hallazgos más fuertes y defendibles que las victorias que se anuncian.

---

## 1. Errores y contradicciones que hay que corregir sí o sí

### 1.1 v4 y la garantía wait-free (lo más grave)

**Qué dice el texto**

- `paper:227`: «Cada mejora ataca un cuello de botella medido **sin comprometer el progreso wait-free de load/store ni la liberación inmediata**».
- `paper:271`: «el CAS completa en O(P) pasos y ningún lector bloquea».
- El comentario del código (`atomic_shared_ptr_v4.h:497`) llama a v4 «Slow-Path **Wait-Free** CAS».
- Pero en `paper:457` se admite que `rc_try_increment_one()` «emplea un bucle CAS sin cota» y que v4 es «mitigación empírica más que garantía wait-free formal».

**Qué hace el código**

- `load()` (`v4.h:652`) lee primero `slow_writers`. Si hay un escritor lento, va a `load_slow_path()`, que llama a `rc_try_increment_one()` (`v4.h:335`). Ese es un **bucle CAS sobre el contador sin cota**: con muchos lectores sobre el mismo objeto es lock-free, no wait-free. Es decir, **mientras el camino lento está activo, `load()` pierde la propiedad central del paper original**.
- El camino lento usa un **registro global de punteros de riesgo** (`SlowHazardRegistry`, `v4.h:73`). Mientras `active_hp_readers > 0`, **cualquier** objeto que llegue a `rc = 0` en todo el programa, aunque no tenga nada que ver con el puntero atacado, recorre 128 ranuras (`is_protected`) y puede quedar en `local_retired` o en la lista global: **eso es reclamación diferida**.
- `bench_basura` (0 bloques diferidos) **no ejercita el camino lento**, así que no prueba que v4 mantenga la liberación inmediata bajo ataque.

**Qué cambiar**

- Corregir `paper:227`, `paper:271`, el resumen y el título interno del código: v4 **cambia** la garantía. En el caso común (`slow_writers == 0`), `load`/`store` siguen siendo wait-free y la liberación es inmediata. Con el camino lento activo, `load` es lock-free y la liberación puede diferirse.
- Medir la **memoria retenida durante el ataque adversarial** (contar bloques en `local_retired` y en la lista global durante `bench_adversarial_v4`) y reportarla.
- Decir que el registro es **global**: un escritor lento en un puntero afecta a la reclamación de todo el proceso. Si se mantiene, justificarlo; si no, hacer el registro por instancia.

### 1.2 «Coste cero» / «0 % de sobrecosto» de v4 es falso

Medianas de la campaña v4 (`resultados_v4/rendimiento_v4.csv`), 24 hilos, misma campaña:

| Panel | Autores | v2 | v4 | v4 frente a Autores |
|---|---|---|---|---|
| `n=1, u=1 %` | 19,65 | 18,45 | 15,66 | **−20 %** |
| `n=1, u=50 %` | 1,04 | 1,61 | 1,49 | +43 % (pero −7 % frente a v2) |
| `n=10, u=1 %` | 129,66 | 136,72 | 85,21 | **−34 %** |
| `n=10, u=10 %` | 55,44 | 55,32 | 47,98 | **−13 %** |
| `n=10^6, u=50 %` | 49,44 | 69,44 | 63,71 | +29 % (pero −8 % frente a v2) |

En la latencia (Fig. 6) del Ultra 9 solo la **mediana** queda igual. En la cola, `load` p99,95 a `p=24` empeora de 1 569 a 1 770 ns en P-core (+13 %) y de 3 561 a 4 592 ns en E-core (+29 %). En el i5-10400 empeora incluso la mediana de `load` (+15 % con mitigaciones desactivadas y +42 % con ellas activadas, frente a v2). Además, v4 queda por debajo de v2 en los seis paneles (en `n=1, u=10 %`: 5,48 frente a 6,91).

> *Corrección tras el contraste con Gemini:* en la primera versión de esta revisión comparé la «latencia máxima del escritor» de v4 con la de Autores y v2. Esa cifra es la mediana de 5 máximos, que dependen de las expropiaciones del sistema operativo, y v2 tuvo rondas con picos peores (1,45 y 4,27 ms). No sirve como argumento y la retiro.

El paper solo menciona el caso `n=10, u=1 %` (`paper:396`) y lo atribuye a `K = 4` sin haberlo medido.

**Qué cambiar**: quitar «coste cero» del título de la diapositiva 17 (`pres:732`), de `paper:396` y de la conclusión 4 (diapositiva 24). Presentar v4 como **compromiso**: «+113 % de caudal del escritor en E-core a cambio de −13 a −34 % de caudal en cargas de lectura y −31 a −43 % de caudal lector bajo ataque».

### 1.3 «v2: ganancia universal» es falso

En el i5-10400 (`paper:434`), en `n=1, u=1 %`, v2 cae de **37,1 a 23,6 Mop/s (−36 %)** con mitigaciones desactivadas. En el Ultra 9 también es ligeramente peor que Autores en ese panel (18,48 frente a 19,70). La diapositiva 19 lo atribuye a *false sharing*, pero el paper no lo menciona y la diapositiva 21 recomienda v2 como «ganancia universal».

**Hipótesis probable (verificarla):** con el bloque *in-place*, el contador `rc` comparte línea de caché con los datos del nodo. Además, con bloques de 32–40 B, jemalloc coloca dos nodos en la misma línea de 64 B, así que el `rc` de un nodo invalida la línea del vecino. En lecturas al 99 %, cada lector que suelta su `shared_ptr` escribe en `rc`.

**Cómo comprobarlo:** una variante de v2 con el bloque alineado a 64 B (`alignas(64)`) más `perf c2c`. Si se confirma, es un **hallazgo nuevo y honesto**: «una sola asignación gana en memoria y en `n=10^6`, pero crea *false sharing* en lecturas concentradas».

> *Corrección tras el contraste con Gemini:* la hipótesis queda **debilitada**. En ese mismo panel del i5, **v4, que usa exactamente el mismo bloque *in-place*, da 32,4 Mop/s**, y v1, que no lo usa, también cae (29,9, con rondas muy dispersas de 25 a 41). Además, en el benchmark el bloque mide 32 B, no 40 B; con 32 B sí caben dos bloques en una línea de 64 B. La caída de v2 (23,5–23,7 en las tres rondas) es estable y real, pero **su causa sigue sin explicar**: no basta con el *layout*.

### 1.4 «v3: 6 de 6» está mal atribuido

Campaña v3, 24 hilos, mediana [mín–máx] de 3 rondas:

| Panel | Autores | v2 | v3g (eliminación ciega) | v3 | ¿Quién explica la mejora? |
|---|---|---|---|---|---|
| `n=1, u=1 %` | 19,70 [18,86–20,79] | 18,48 | 19,03 | 19,80 [19,59–21,07] | **Empate**: los rangos se solapan |
| `n=1, u=10 %` | 4,16 | 6,40 | 7,42 | 9,55 | Eliminación + topología |
| `n=1, u=50 %` | 0,96 | 1,72 | 2,22 | 3,66 | Eliminación + topología |
| `n=10, u=1 %` | 130,03 | **138,99** | 138,32 | 137,17 | **v2** (v3 incluso queda por debajo de v2) |
| `n=10, u=10 %` | 51,39 | 55,54 | 70,57 | 73,83 | Sobre todo la eliminación (la topología solo añade +5 %) |
| `n=10^6, u=50 %` | 48,21 | **65,15** | 62,77 | 64,09 | **v2** (v3 queda por debajo de v2) |

Además:

- **v3 no es una mejora del `atomic_shared_ptr`**: es una capa de eliminación en la **pila** del benchmark (`atomic_shared_ptr_v3.h` lo dice: `atomic_stack` activa la eliminación por un rasgo). Los pares *push/pop* eliminados **no tocan el conteo de referencias**.
- `elimination_table_v3.h:34` exige `sizeof(T) <= 4` y `T` trivialmente copiable: **solo sirve para pilas de valores de 32 bits**. Hay que decirlo como limitación de generalidad.
- `Anderson-v3` gana a v3 en los dos paneles donde la eliminación más importa (12,57 y 5,09 frente a 9,55 y 3,66).
- El «3,81×» usa la mediana de Autores más baja de las tres campañas (0,96; en las otras dos campañas es 1,03–1,04). Lo honesto es dar el rango, **3,5–3,8×**.

**Qué cambiar**: sustituir «victoria 6 de 6» por: «la capa de eliminación consciente de L2 multiplica por 3,5–3,8 el caudal con una sola pila y beneficia también a otros algoritmos (`Anderson-v3`). En los paneles de baja contención, la ganancia viene del *layout* de v2».

### 1.5 Afirmaciones sin medir o inconsistentes

| Dónde | Problema | Corrección |
|---|---|---|
| Resumen (`paper:75`) frente a `paper:118`, `paper:232–255`, diapositiva 7 (`pres:393`) | El bloque de v2 mide **40 B** en el resumen y en la presentación, y **32 B** en el resto del paper | Resuelto con Gemini: en `bench_stack` el bloque mide **32 B** (rc 8 + nodo 16 + `is_inplace` 1 + relleno 7). Los 40 B son del nodo de prueba de los sanitizers (`sanitizers.log:2`) y se copiaron por error. Poner 32 B en todas partes |
| `paper:281` y diapositiva 18 | «Las cuatro mejoras mantienen 0 bloques diferidos», pero v3 no aparece en la tabla de `bench_basura` (la diapositiva 21 pone «—») | Medir v3 o decir «tres de las cuatro» |
| Resumen y diapositivas 7 y 9 | «+81 % a 1 h, +39 % a 24 h»: «h» se lee como **horas** | Escribir «1 hilo» y «24 hilos» |
| `paper:137` | «temperaturas en 72–85 °C», pero los CSV registran **66–88 °C** | Corregir y comentar la deriva térmica (en el Ultra 9 el gobernador es `powersave` con EPP `performance`; en el i5 era `performance`) |
| `paper:396`, `paper:480`, diapositiva 21 | «v4 lidera `load` con 410 ns» frente a 413–417 ns: es una diferencia del 1–2 %, dentro del ruido | Decir «igual que v2» |
| `paper:361` | «38× menor p99,95» se mide frente a v2, que es peor que el original | Dar también la cifra frente a Autores: **18×** (259 → 14,3 µs) |
| `paper:457`, diapositiva 20 | «58 456× menor cola» a `p = 56` en un procesador de 12 hilos: es **sobresuscripción ×4,7**, y las colas de milisegundos son esperas del planificador del sistema operativo | Explicar que mide la robustez frente a la expropiación, que es justo el valor del wait-free, sin dar la razón extrema como titular |
| Diapositiva 6 | v1 cae de 19,72 a **17,42** en `n=1, u=1 %` (−12 %; los rangos de las rondas no se solapan), y v1 solo cambia el CAS, que casi no se usa con `u = 1 %` | Investigar la causa o reportarla como no explicada |
| `v4.h:47–53` frente a `v2.h:40–53` | v4 cambia en silencio las constantes del algoritmo. v2 usa 19 bits de peso, `kMaxThreads = 65 536` y `kDangerZone = 458 751`; v4 usa 16 bits, `kMaxThreads = 64` y `kDangerZone = 32 767`. **v4 recarga el peso unas 14 veces más a menudo** (no el doble, como decía la primera versión de esta revisión) y su cota de seguridad solo vale hasta 64 hilos. «Idéntico a v2» es falso | Restaurar las constantes de v2 o declarar el cambio; si no, la comparación v4 frente a v2 mezcla dos efectos |
| `v1.h:286`, `v2.h:306`, `v4.h:593` | Corrección tras el contraste con Gemini: la regla «incremento `relaxed` si la publicación ya es `release` o más fuerte; `acquire` si es `relaxed`» es correcta (no está invertida). El **error real** está en el caso `success_order == acquire`: va al `else` y hace `fetch_add(relaxed)` seguido de un CAS `acquire`, sin nada que impida que el incremento se reordene después de publicar el puntero en ARM64 o en el modelo de C++ | Usar `release` (o una barrera) en ese caso; verificarlo con GenMC |

### 1.6 Referencias con autores incorrectos

Verificadas contra Crossref:

| Clave | Error en el `.bib` | Dato correcto |
|---|---|---|
| `liu2022libasl` | Autores inventados (Jiaxin Liu, Yanzhe Tang, Yubin Li) y DOI de arXiv | **Nian Liu, Jinyu Gu, Dahai Tang, Kenli Li, Binyu Zang, Haibo Chen**, «Asymmetry-aware scalable locking», PPoPP 2022, doi `10.1145/3503221.3508420` |
| `ouyang2022coreaware` | Autores inventados (Peng Ouyang, Wenhui Zhu) | **Xiangzhen Ouyang, Yian Zhu** |
| `kim2024epochs` | Nombres de pila inventados (Daehyeon, Ajitesh) | **Daewoo Kim, Trevor Brown, Ajay Singh** |
| `jung2024circ` | «Janggun Kim» | **Jeonghyeon Kim** |
| `lee2010fast` | «Hyon Lee» | **Hyonho Lee** |
| `chen2023uaf` | Sin DOI y con iniciales | Zeyu Chen, Daiping Liu, Jidong Xiao, Haining Wang; doi `10.1145/3607199.3607229` |

Hay además **atribuciones erróneas** en `paper:463`:

- «soluciones lock-free con asignadores a medida \cite{detlefs2001lockfree}»: el asignador a medida es de Valois y de Michael y Scott. Detlefs et al. usan **DCAS**.
- «esquemas wait-free de mayor coste espacial \cite{sundell2005waitfree}»: según el paper original, la pega de Sundell es que solo ofrece `load` y CAS, y que **cada CAS con éxito cuesta Θ(P)**, no que gaste más espacio.
- `paper:87` y la diapositiva 22 dicen que **Folly** usa `cmpxchg16b`. Según el paper original, Folly usa un **CAS de 64 bits** en `load` y una cuenta de 32 bits (`C = 8192`); el doble ancho es de Williams. Hay que verificarlo en el código de Folly.

---

## 2. Debilidades metodológicas (qué cambiar en los experimentos)

1. **Pocas repeticiones y sin dispersión.** Cada punto tiene 3 rondas de 2 s. En los CSV, la dispersión entre rondas tiene una mediana del 2,2 %, un percentil 90 del 8,3 % y un máximo del 13,3 %. Las tablas solo dan medianas.
   - Hacer al menos 10 rondas en los puntos que se usen para afirmar algo.
   - Reportar la mediana con su IQR o un intervalo de confianza del 95 % por *bootstrap*.
   - No llamar «ganancia» a nada por debajo de la dispersión.
2. **Comparaciones entre campañas.** El mismo algoritmo cambia entre las campañas v1v2, v3 y v4 hasta un 16 % (Anderson en `n=10^6`: 50,6 → 58,7) y un 8 % (Autores en `n=1, u=50 %`). La tabla resumen (`paper:477`) mezcla campañas. Hay que comparar siempre **dentro de una misma campaña** y, mejor, ejecutar todas las variantes intercaladas en **una sola campaña final**.
3. **Frecuencia y temperatura.** El gobernador era `powersave`, con temperaturas de hasta 88 °C y un solo módulo DDR5. Hay que fijar el gobernador `performance` (o la frecuencia), registrar la frecuencia real (`turbostat`) y decir que con un solo canal de memoria el panel `n=10^6` exagera los efectos de memoria.
4. **Causalidad.** La relación entre la latencia núcleo a núcleo y el rendimiento de v3 es una correlación. Para afirmar causa, añadir un control con la **topología mal asignada a propósito** (dominios barajados) además de `v3g`. Lo mismo para la «inversión frente al i5»: ahí también influyen la frecuencia y el SMT, porque los hermanos SMT comparten L1 y L2.
5. **El umbral K de v4.** La caída en `n=10, u=1 %` se atribuye a `K = 4` sin medirlo. Hay que barrer `K ∈ {1, 2, 4, 8, 16, ∞}` y dibujar la **curva caudal del escritor frente a caudal de los lectores**. Ese gráfico vale más que cualquier tabla.
6. **Caudal de los lectores y memoria bajo ataque.** *Corrección tras el contraste con Gemini:* el caudal de los lectores **ya está medido** en el Ultra 9 (columna `reader_mops` de `resultados_v4/adversarial_v4.csv`). v4 lo recorta un 27,7 % con el escritor en un P-core y un 34,5 % en un E-core (por debajo incluso de Anderson), pero esa columna se omitió en la tabla 4 del paper y en la diapositiva 16. Hay que publicarla. Lo que sí falta medir es la memoria retenida durante el ataque (sección 1.1).
7. **Nombres que exageran.**
   - «Paradoja de coherencia L2»: no es una paradoja. Que dos E-cores del mismo clúster se comuniquen por su L2 compartida y dos P-cores por el anillo L3 es lo esperado en esa topología.
   - «Inversión del clásico `_mm_pause()`»: que `PAUSE` tarde unos 140 ciclos desde Skylake está documentado en el manual de optimización de Intel. Mellor-Crummey y Scott recomiendan *backoff*, no `PAUSE` en concreto.
   - Presentar ambas cosas como **confirmaciones medidas**, no como descubrimientos.

---

## 3. Hallazgos que se pueden contar mucho mejor

Estos son los resultados más sólidos, y ahora están escondidos entre las «victorias»:

1. **«El artefacto C++ oficial subestima su propio algoritmo.»** El paper de Euro-Par no lidera en `n=10^6`. Con una sola asignación, como ya hacen su versión en Rust y los cuatro rivales, el mismo algoritmo pasa de 47–48 a 65–69 Mop/s y usa un 29 % menos de memoria. Es un hallazgo de reproducibilidad limpio: la conclusión del paper sobre ese panel dependía de un detalle de implementación (justo el aviso de Mytkowicz et al., que ya citan).
2. **«Con una sola pila, el cuello de botella es la pila, no el conteo.»** La eliminación acelera igual a Autores y a Anderson. Contado así, `Anderson-v3` deja de ser un control incómodo y pasa a ser la prueba del hallazgo.
3. **«En CPUs híbridas hay que fijar la afinidad para medir latencias.»** Sin afinidad se mezclan dos distribuciones (414 frente a 1 408 ns). Es una recomendación metodológica útil para cualquiera que replique en Alder Lake o Arrow Lake.
4. **«El wait-free se nota bajo expropiación.»** Con sobresuscripción (`p = 56` en 12 hilos), la cola del `load` de Autores se queda en cientos de ns, mientras las implementaciones con candado o con reintentos llegan a milisegundos. Es una demostración práctica del valor de la garantía, siempre que se explique que es sobresuscripción.
5. **«La inanición del §5.1 es real y la asimetría P/E la amplifica»** (v2 cae 16× con el escritor en un E-core), y **v4 muestra el precio de corregirla**: es una curva de compromiso, no una victoria.

---

## 4. Propuesta para el paper

### 4.1 Estructura

1. Introducción con **tres preguntas** y su respuesta en una frase cada una.
2. Fondo mínimo: la carrera read-reclaim, el conteo ponderado y el benchmark (`n`, `u`).
3. Metodología, incluida la estadística (rondas, IQR, una sola campaña final, frecuencia fija).
4. Réplica y hallazgos de hardware (sin «paradoja»).
5. Mejoras: v1+v2 (*layout*, con su coste de *false sharing*), v3 (capa de pila, con sus límites) y v4 (compromiso).
6. Amenazas a la validez, ampliadas con todo lo de la sección 2.
7. Conclusiones: tres frases, una por pregunta.

Hay que quitar los superlativos: «victoria», «liderazgo absoluto», «rompe el techo», «blinda», «coste cero», «causal» (salvo donde haya un control que lo justifique).

### 4.2 Borrador de resumen (unas 190 palabras, con pocas cifras)

> El algoritmo de de Wolff et al. (Euro-Par 2024) resuelve la carrera *read-reclaim* con `load` y `store` wait-free y sin reclamación diferida. Replicamos su artefacto en un procesador híbrido Intel Core Ultra 9 285 (8 P-cores y 16 E-cores en cuatro clústeres L2) y en un Core i5-10400 homogéneo, y evaluamos cuatro modificaciones. Tres resultados superan con margen el ruido de medición. (i) El artefacto C++ oficial hace dos asignaciones por objeto; unificarlas eleva el caudal en `n = 10^6` un 39 % y reduce la memoria residente un 29 %, lo que indica que la falta de liderazgo en ese panel se debe a la implementación y no al algoritmo; a cambio, aparece *false sharing* en lecturas concentradas. (ii) Bajo contención extrema sobre una sola pila, el cuello de botella es la estructura y no el conteo: una capa de eliminación consciente de los clústeres L2 multiplica el caudal por 3,5–3,8 y beneficia igualmente a otros algoritmos. (iii) El `compare_and_set` del paper sufre inanición cuando el escritor corre en un E-core; un esquema *fast-path/slow-path* duplica el caudal del escritor a costa de un 31–43 % del caudal lector y de que `load` sea solo lock-free mientras el camino lento está activo. Mostramos además que, en CPUs híbridas, medir latencias sin fijar la afinidad mezcla dos distribuciones.

---

## 5. Presentación

### 5.1 Problemas principales

1. **Falta el fondo.** No hay ninguna diapositiva que explique la carrera read-reclaim, el conteo ponderado ni qué miden `n` y `u`. La presentación empieza con la auditoría (diapositiva 2), así que quien no leyó el paper se pierde desde el principio.
2. **Demasiado texto por diapositiva.** Las diapositivas 2, 3, 4, 5, 15, 16 y 20 superan las 100 palabras y mezclan dos o tres mensajes cada una.
3. **Gráficos ilegibles al proyectar.** En las diapositivas 8, 12, 13, 16, 19 y 20 hay gráficos pequeños con etiquetas de unos 5 pt, y a veces dos o tres por diapositiva. Mejor un gráfico por diapositiva, a toda la anchura y con letra de al menos 14 pt.
4. **Titulares que los datos no sostienen:** «coste cero» (diapositiva 17), «victoria limpia 6 de 6» (12), «ganancia universal» (21) y «blinda» (21). Lo mejor es que cada título sea **la afirmación correcta**, por ejemplo «v4 protege al escritor a costa de los lectores».
5. **Contradicciones con el paper:** 40 B frente a 32 B (diapositiva 7) y «0 % sobrecosto» frente a las regresiones medidas.
6. **La portada elige las cifras más favorables** (6 de 6, 38×, 3,81×). Mejor una portada con la pregunta de investigación y sin cifras.

### 5.2 Guion propuesto (16 diapositivas + anexo)

| # | Título como afirmación | Contenido |
|---|---|---|
| 1 | ¿Sigue siendo rápido el conteo wait-free en una CPU híbrida? | Título, autores, repositorio |
| 2 | Leer y liberar a la vez rompe el conteo de referencias | Diagrama de la carrera read-reclaim |
| 3 | El paper lo resuelve con un peso en el puntero | Diagrama del peso (Fig. 2 del paper) |
| 4 | Medimos con una pila concurrente: `n` pilas y `u` % de escrituras | Qué es cada panel; las dos máquinas |
| 5 | La réplica confirma la corrección; dos ventajas no se reproducen | 9 / 2 / 3 / 1 en una frase cada una |
| 6 | En Arrow Lake, la topología cambia lo que medimos | Latencia núcleo a núcleo + bimodalidad P/E (un gráfico) |
| 7 | El artefacto oficial subestima su propio algoritmo | v2 en `n=10^6`: caudal y memoria (un gráfico) |
| 8 | …pero una sola asignación crea *false sharing* en lecturas | v2 en `n=1, u=1 %` (Ultra 9 e i5) |
| 9 | Con una sola pila, el cuello de botella es la pila | v2 → v3g → v3 → Anderson-v3 (un gráfico) |
| 10 | De dónde sale cada mejora en los seis paneles | Tabla de atribución (sección 1.4) |
| 11 | Un escritor en un E-core casi no puede hacer CAS | Ataque adversarial: Autores, v2 y Folly |
| 12 | v4: si el escritor falla K veces, los lectores dejan de molestar | Diagrama fast/slow |
| 13 | v4 protege al escritor a costa de los lectores | Curva escritor frente a lectores para varios K y regresiones |
| 14 | En el i5 homogéneo, el SMT reproduce el efecto de la L2 | Prueba SMT 6×1 frente a 3×2 (un gráfico) |
| 15 | Qué no podemos afirmar todavía | Ruido, campañas, frecuencia, v4 sin cota formal |
| 16 | Tres conclusiones | Una frase por pregunta y el repositorio |
| Anexo | — | Tablas completas, sanitizers, `bench_basura`, C++26 |

Para cada diapositiva conviene escribir **notas del orador** de 3–4 frases: ayudan a exponer sin leer la diapositiva.

---

## 5b. Lo que esta revisión no vio (aportado por Gemini 4 Carbon High)

La opinión completa está en `OPINION_gemini4_carbon_cli.md`. Estos son los problemas nuevos que encontró, ordenados por gravedad. Los marcados con ✔ los comprobé en el código o en los datos; los demás son razonables, pero no los he comprobado.

1. ✔ **No existe ninguna `vtable` en el original.** El paper (`paper:233–255`), la diapositiva 7 y el comentario de `v2.h` dicen que el bloque de control de Autores tenía clase base virtual; el `atomic_shared_ptr.h` de los autores no tiene ningún `virtual`. Hay que quitarlo de todas partes.
2. **v4 retiene memoria indefinidamente.** Cuando `active_hp_readers` vuelve a 0, `reclaim_or_retire()` (`v4.h:238–241`) libera y retorna sin vaciar `local_retired`. Lo que se retiró durante un ataque se queda ahí, con toda la cadena `next` de la pila, hasta que vuelva a haber lectores lentos o termine el hilo (`drain_all_retired()` nunca se llama).
3. **Posible *use-after-free* en arquitecturas de memoria débil** (ARM64, modelo de C++). El protocolo de punteros de riesgo de v4 necesita un orden `seq_cst` entre publicar el nuevo puntero y escanear las ranuras, y `store` y el CAS admiten `release` o `acq_rel` sin barrera. En x86 no se manifiesta.
4. **v4 activa el camino lento por fallos que no son de lectores.** `retries` cuenta cualquier fallo del CAS, incluidos los espurios y los cambios de puntero, y `active_hp_readers` es global, así que una pila afecta a las demás. Podría explicar la caída de `n=10, u=1 %`.
5. ✔ **`pe_topology.h` clasifica mal los P-cores con SMT.** Decide que una CPU es P-core si no comparte la L2, pero los hermanos SMT sí la comparten; en el i5 marca los 24 núcleos lógicos como E-cores (`sanitizers.log:33`). En Alder Lake o Raptor Lake fallaría igual.
6. **v3 frente a v3g cambia tres cosas a la vez:** la ranura por dominio, la ventana de espera (48/96 frente a 72 iteraciones) y un segundo sondeo oportunista que v3g no hace. El «+65 % por la topología L2» no está aislado; hace falta igualar ventana y sondeo.
7. **v2 empeora la inanición del CAS respecto a Autores** (en el Ultra 9, de 98,7 a 44,4 Kops/s y p99,95 de 259 a 549 µs; también en el i5), y el paper no lo comenta. Probablemente su `load()` más rápido cambia el peso con más frecuencia.
8. **«0 bytes extra en `n=10^6`» contradice la tabla 3** (v3 sube de 760 a 763 MiB). El paper también mezcla MB y MiB para la misma cifra.
9. **«`on` y `off` empatan en ±0,15 %» (diapositiva 20)** es cierto solo en `n=10^6`. En el ataque adversarial, v4 cambia un +40 % entre arranques, y en `n=1` hasta un +22 %.
10. **Folly con el escritor en un E-core completa unas 528 operaciones en 2 s.** Con tan pocas muestras, su p99,95 no es fiable. Además, el «700×» sale de dividir cifras redondeadas (en realidad es unas 808×).
11. **A `p = 56`, la ventaja de cola de Autores solo se da en `load`.** En `store` y `store-del`, Anderson tiene mejor p99,95 (478 frente a 614 ns).
12. **Otros detalles de v4:** `sizeof(atomic_shared_ptr)` pasa de 8 a 16 B, y desaparecen las comprobaciones de *underflow* del contador que tenían v1 y v2.
13. **La validación de 2 s frente a 10 s × 7** solo se reporta para Autores (−1,7 a +4,3 %); en la misma tabla de la réplica, Folly se desvía un +21 % y Libstdc++ un −15 %.

## 6. Lista de tareas para Antigravity (por prioridad)

> La lista **definitiva**, que une esta revisión con las dos de Gemini 4 Carbon High, está en `CONTRASTE_revisiones.md`, sección 6. La lista de abajo se conserva como referencia.

1. [ ] Corregir v4 en el paper, la presentación y el comentario del código: describirlo como compromiso, sin wait-free mientras el camino lento está activo y con reclamación diferida durante el ataque (sección 1.1). Publicar la columna `reader_mops` ya medida.
1. [ ] Arreglar el código de v4 (sección 5b):
   - vaciar `local_retired` también en el camino rápido;
   - poner la barrera `seq_cst` que exigen los punteros de riesgo;
   - restaurar las constantes de v2;
   - no contar como fallo de lectores los cambios de puntero ni los fallos espurios;
   - hacer el registro por instancia.

   Corregir también el caso `success_order == acquire` en v1, v2 y v4.
1. [ ] Quitar la `vtable` inexistente del original del paper, de la diapositiva 7 y del comentario de `v2.h`.
1. [ ] Corregir `pe_topology.h` para CPUs con SMT e igualar ventana y sondeo entre v3 y v3g antes de atribuir el +65 % a la L2.
2. [ ] Quitar «coste cero», «0 % sobrecosto», «ganancia universal» y «victoria 6 de 6», y poner en su lugar las frases de las secciones 1.2 a 1.4.
3. [ ] Corregir el `.bib` (sección 1.6) y las tres atribuciones de `paper:87` y `paper:463`.
4. [ ] Poner 32 B como tamaño del bloque de v2 en todas partes, usar MiB en lugar de MB, y escribir «hilos» en lugar de «h» donde se refiere a hilos.
5. [ ] Añadir a las tablas el rango o el IQR y dejar de comparar entre campañas.
6. [ ] Experimentos nuevos, en orden de valor:
   1. Barrido de `K` en v4 con la curva escritor frente a lectores.
   2. Memoria retenida durante el ataque.
   3. v2 con `alignas(64)` + `perf c2c` (*false sharing*).
   4. Investigar la regresión de v1 en `n=1, u=1 %`.
   5. `bench_basura` de v3.
   6. v3 con la topología barajada.
   7. Una campaña final única con al menos 10 rondas y frecuencia fija.
7. [ ] Reescribir el resumen (sección 4.2) y la estructura del paper (sección 4.1).
8. [ ] Rehacer la presentación con el guion de la sección 5.2, con un gráfico por diapositiva y notas del orador.
