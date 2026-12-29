<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../../assets/logo-dark.svg">
    <img alt="RunTwice" src="../../assets/logo-light.svg" width="184">
  </picture>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="../zh-CN/README.md">简体中文</a> ·
  <a href="../zh-TW/README.md">繁體中文</a> ·
  <a href="../ja/README.md">日本語</a> ·
  <a href="../ko/README.md">한국어</a> ·
  <strong>Español</strong> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# Detecta antes las regresiones con las pruebas que ya tienes.

**RunTwice** reúne herramientas de prueba para desarrolladores y agentes de programación. Combina el ejecutor de pruebas de tu proyecto con una guía instalable para el agente (skill), 16 fichas de métodos y comprobaciones específicas.

- **¿Tardas en ver los resultados?** Empieza por las pruebas que ya cubren el cambio.
- **¿Qué combinaciones te faltan?** Usa pruebas basadas en propiedades para generar entradas y comprobar que se cumple una regla documentada.
- **¿Pasan todas las pruebas?** Introduce un error concreto en una copia del código y comprueba si las pruebas lo detectan. Es una prueba de mutación dirigida.

Elige y ejecuta las pruebas con las herramientas del proyecto o pídele al agente que lo haga. RunTwice no selecciona pruebas automáticamente ni garantiza que terminen antes o que cubran todos los casos.

[Inicio rápido](https://runtwice.github.io/runtwice/es/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Guía para agentes](../../llms.txt)

<a id="quick-start"></a>

## Prepara tu agente

Abre una terminal en la raíz del proyecto. Necesitas Git, [uv](https://docs.astral.sh/uv/) y Python 3.10 o posterior.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@main
runtwice map --install-skill
```

El primer comando instala la versión de desarrollo de `main`. Puede diferir de la versión publicada [v0.3.0](https://github.com/RunTwice/runtwice/releases/tag/v0.3.0). El segundo comando guarda la guía en `.agents/skills/runtwice/SKILL.md`. Pídele a tu agente que la use para revisar el cambio.

> «En un máximo de 60 segundos, elige y ejecuta las pruebas existentes más relevantes para este cambio e indica cuáles ejecutaste y cuáles quedaron pendientes, sin quitar ninguna comprobación de CI.»

## ¿Detectarían tus pruebas un error en el descuento?

Los pedidos de 100 o más tienen un 10% de descuento. Si cambias `>= 100` por `> 100`, exactamente un total pierde el descuento. ¿Lo detectarían tus pruebas?

`runtwice patches` ejecuta primero tus pruebas en el código original, aplica el cambio que indicas en una copia temporal y vuelve a ejecutarlas.

| Totales probados | ¿Detectan el bug? | Resultado de `runtwice patches` |
| --- | --- | --- |
| 50 y 200 | No. Ambos resultados siguen pareciendo correctos. | `survived: 1` · salida 1 |
| 99, 100 y 200 | Sí. En 100 esperaba 90 y obtuvo 100. | `killed: 1` · salida 0 |

Compara las dos baterías de pruebas del ejemplo en un directorio temporal aislado.

```sh
runtwice patches --demo
```

La demo ejecuta ambas comparaciones y devuelve código 0 solo cuando la suite débil deja pasar el bug **y** la fuerte lo detecta. Solo valida el ejemplo incluido. [Inspecciona la mutación y ejecuta cada suite](../../examples/01-catch-a-real-bug/README.md).

## Usa RunTwice en tu proyecto

Si prefieres pip, instala RunTwice en un entorno virtual con `pip install git+https://github.com/RunTwice/runtwice.git@main`. La herramienta de línea de comandos solo usa la biblioteca estándar de Python. Tu proyecto sigue necesitando sus herramientas de compilación y pruebas.

| Pregunta | Comando | Qué aportas |
| --- | --- | --- |
| ¿Estas pruebas detectarían una regresión concreta? | [`runtwice patches`](../patches.md) | Una lista de parches, el directorio del proyecto y tu comando de prueba. |
| ¿Qué experimento, oráculo o trampa aplica a este riesgo? | `runtwice map` | Un [tema opcional de la guía](#verification-map). Revisa primero el CI del repo y luego busca en el ecosistema. |
| ¿Es válido y coherente un recibo de simulación? | [`runtwice audit`](../audit.md) | Verificador opcional de esquema JSON agnóstico al lenguaje (solo valida contadores declarados). |

### Trabajar con un agente de código

Pide al agente que compare los resultados con la regla documentada. Si una prueba del proyecto basta para resolver la duda, puede ejecutarla directamente.

**Verificar un cambio.** «Revisa el cambio de descuento en este PR. Comprueba el umbral exacto frente a la regla de precios. Muéstrame una prueba que falle al reintroducir el bug y pase con la corrección.»

**Evaluar la solidez de las pruebas.** «Elige las dos suposiciones más arriesgadas en nuestras pruebas en verde. Ejecuta fallos semánticos dirigidos para comprobar si los detectan e indica qué queda sin verificar.»

Usa `runtwice map --check` para comparar la skill instalada con la versión incluida en el CLI. Revisa cualquier cambio local antes de reinstalar. [Plantilla de PR y ejemplo](../agent-review.md) · [Migración desde 0.2](../migration-0.3.md)

### Opcional: comprobar recibos de simulación

El [segundo ejemplo](../../examples/02-reject-a-false-green/README.md) reporta 200 semillas aprobadas y 1.800 llamadas al sistema bajo prueba, pero cero comprobaciones independientes y cero fallos inyectados. Al exigir fallos, `audit` devuelve `false_green_rejected`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## Cómo interpretar los resultados

- Si sobrevive al menos un parche (`survived`), el lote falla (`fail`, salida 1). Sin supervivientes, cualquier parche sin probar, timeout, error de compilación o fallo no atribuido produce `inconclusive` (salida 2). `patches --check` solo valida las definiciones.
- Un parche detectado (`killed`) demuestra sensibilidad únicamente frente a ese cambio concreto. Verifica que falló la aserción esperada y revisa por separado timeouts, errores de compilación o elementos omitidos.
- Los archivos de código y pruebas se aíslan mediante reflink CoW cuando el sistema de archivos lo soporta o copias reales (nunca enlaces duros). Los directorios de dependencias (`node_modules`, `.venv`, `venv`) se mantienen enlazados simbólicamente. Usa `--test-report go-json|vitest-json|summary --require-execution` para rechazar ejecuciones con cero pruebas o saltadas, y `--cargo-cache run` para un directorio target de Rust exclusivo por ejecución.
- `audit` valida solo los contadores reportados por el runner; no puede demostrar de forma independiente que el SUT se ejecutó ni que el oráculo comprobó el contrato correcto. Para DST, [compara dos ejecuciones o reproduce un fallo](../audit.md).

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## Mapa de verificación

Usa `runtwice map` para explorar 16 tarjetas ligeras (`runtwice map <topic>` carga una bajo demanda). Cada tarjeta cubre disparador, experimento real mínimo, oráculo independiente, trampas de falsos verdes y pistas de búsqueda en lugar de una lista estática de herramientas.

| Nivel | Tema | Punto ciego que las pruebas comunes pasan por alto | Pistas de búsqueda |
| --- | --- | --- | --- |
| `entry` | `compose` | Revisión especulativa o alcance incorrecto | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | Sin pruebas o verificaciones basadas solo en mocks | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | Pruebas en verde que no protegen la lógica modificada | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | Casos límite en códecs, cálculo y APIs con estado | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | Desfase UI/backend, reintentos colgados, errores 5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | `--help` confuso, errores crípticos o fallos de accesibilidad | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | Caídas en parsers / APIs tras guardas profundas | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | Resultados erróneos silenciosos entre rutas equivalentes | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | Uniones demasiado mockeadas, idempotencia rota, fugas | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, bypass de autorización, inyección, secretos | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | Degradación severa por entradas sesgadas, N+1 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | Datos persistidos antiguos o incompatibilidad en upgrades | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | Codificaciones límite o fallos 429/503 del proveedor | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | Bloqueos, fugas de ACL o errores aritméticos | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | Condiciones de carrera de microsegundos | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | Corrupción de estado ante temporizadores, reintentos y caídas | `runtwice audit`, `deterministic simulation testing <lang>` |

[Documentación](../README.md) · [Migración desde 0.1.x](../migration-0.2.md)

## Cómo comprobamos RunTwice

[Ejecuta diez casos offline](../../benchmarks/README.md) que cubren regresiones omitidas, lotes incompletos y simulaciones repetidas. La evaluación opcional con agentes compara comprobaciones nativas, skill y evidencia del CLI. [Aporta un caso omitido](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
