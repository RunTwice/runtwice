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
  <a href="../es/README.md">Español</a> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <strong>Português (Brasil)</strong>
</p>

# Detecte regressões mais cedo com os testes que você já tem.

O **RunTwice** é um conjunto de ferramentas de teste para desenvolvedores e agentes de programação. Ele combina o executor de testes do projeto com um guia instalável para o agente (skill), 16 fichas de métodos e verificações direcionadas.

- **Os resultados demoram?** Comece pelos testes existentes que verificam o trecho alterado.
- **Quais combinações faltam?** Use testes baseados em propriedades para gerar entradas variadas e conferir se uma regra documentada continua valendo.
- **Todos os testes passaram?** Introduza um erro específico em uma cópia do código e veja se os testes o detectam. Essa é a ideia do teste de mutação direcionado.

Você pode escolher os testes e executar as ferramentas ou deixar essas tarefas com o agente. O RunTwice não seleciona testes automaticamente nem garante ganho de tempo ou cobertura completa.

[Início rápido](https://runtwice.github.io/runtwice/pt-BR/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Guia para agentes](../../llms.txt)

<a id="quick-start"></a>

## Prepare seu agente

Abra um terminal na raiz do projeto. Você vai precisar de Git, [uv](https://docs.astral.sh/uv/) e Python 3.10 ou superior.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@main
runtwice map --install-skill
```

O primeiro comando instala a versão de desenvolvimento da branch `main`. Ela pode ser diferente da versão publicada [v0.3.0](https://github.com/RunTwice/runtwice/releases/tag/v0.3.0). O segundo comando salva o guia em `.agents/skills/runtwice/SKILL.md`. Peça ao agente que use esse guia para revisar a mudança.

> “Em até 60 segundos, escolha e rode os testes existentes mais relevantes para esta mudança e indique quais rodaram e quais ficaram de fora, sem desativar nenhuma verificação da CI.”

## Seus testes detectariam um erro no desconto?

Pedidos de 100 ou mais ganham 10% de desconto. Troque `>= 100` por `> 100` e apenas um valor perde o desconto. Seus testes perceberiam?

`runtwice patches` executa primeiro seus testes no código original, aplica a mudança fornecida em uma cópia temporária e roda os testes novamente.

| Totais testados | Os testes detectam o bug? | Resultado do `runtwice patches` |
| --- | --- | --- |
| 50 e 200 | Não. Ambos continuam parecendo corretos. | `survived: 1` · saída 1 |
| 99, 100 e 200 | Sim. Em 100 esperava 90 e recebeu 100. | `killed: 1` · saída 0 |

Compare as duas suítes de testes do exemplo em um diretório temporário isolado.

```sh
runtwice patches --demo
```

A demonstração roda as duas comparações e retorna código 0 apenas quando a suíte fraca deixa o bug passar **e** a forte o captura. Isso testa apenas o exemplo. [Veja a mutação e rode cada suíte](../../examples/01-catch-a-real-bug/README.md).

## Use o RunTwice no seu projeto

Se preferir usar o pip, instale o RunTwice em um ambiente virtual com `pip install git+https://github.com/RunTwice/runtwice.git@main`. A ferramenta de linha de comando usa apenas a biblioteca padrão do Python. Seu projeto continua precisando das ferramentas de compilação e teste de sempre.

| Pergunta | Comando | O que você fornece |
| --- | --- | --- |
| Esses testes detectariam uma regressão específica? | [`runtwice patches`](../patches.md) | Uma lista de patches, o diretório do projeto e seu comando de teste. |
| Qual experimento, oráculo ou armadilha cabe nesse risco? | `runtwice map` | Um [tópico opcional do mapa](#verification-map). Veja o CI do repositório primeiro e depois pesquise no ecossistema. |
| Um recibo de simulação é válido e consistente? | [`runtwice audit`](../audit.md) | Verificador opcional de esquema JSON agnóstico de linguagem (checa apenas os contadores reportados). |

### Trabalhando com um agente de código

Peça ao agente que compare o resultado com a regra documentada. Se um teste do projeto já responde à pergunta, o agente pode executá-lo diretamente.

**Verificar uma mudança.** “Revise a alteração de desconto neste PR. Confira o limite exato contra a regra de preço. Mostre um teste que falhe ao reintroduzir o bug antigo e passe com a correção.”

**Avaliar a força dos testes.** “Escolha as duas suposições mais arriscadas nos nossos testes verdes. Injete falhas semânticas direcionadas para provar se os testes as detectam e aponte o que ficou sem verificação.”

Use `runtwice map --check` para comparar a skill instalada com a versão embutida na CLI. Revise alterações locais antes de reinstalar. [Modelo de PR e exemplo](../agent-review.md) · [Migração da 0.2](../migration-0.3.md)

### Opcional: verificar recibos de simulação

O [segundo exemplo](../../examples/02-reject-a-false-green/README.md) relata 200 seeds aprovados e 1.800 chamadas ao sistema testado, mas zero checagens independentes e zero falhas injetadas. Exigindo falhas, `audit` retorna `false_green_rejected`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## O que os resultados significam

- Se algum patch sobreviver (`survived`), o lote falha (`fail`, saída 1). Sem sobreviventes, patches não testados, timeouts, erros de compilação ou falhas sem atribuição resultam em `inconclusive` (saída 2). `patches --check` valida apenas as definições.
- Uma mutação capturada (`killed`) prova sensibilidade somente àquela alteração específica. Confira se a asserção correta falhou e revise timeouts, erros de compilação ou itens pulados separadamente.
- Arquivos de código e teste são isolados por reflink CoW quando suportado ou cópia real (nunca hardlinks). Diretórios de dependências (`node_modules`, `.venv`, `venv`) permanecem como links simbólicos. Use `--test-report go-json|vitest-json|summary --require-execution` para rejeitar execuções vazias ou puladas, e `--cargo-cache run` para um diretório target do Rust exclusivo por execução.
- `audit` valida apenas os contadores reportados pelo runner; não prova de forma independente que o SUT rodou nem que o oráculo verificou o contrato correto. Para DST, [compare duas execuções ou reproduza uma falha](../audit.md).

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## Mapa de verificação

Use `runtwice map` para navegar por 16 cartões leves (`runtwice map <topic>` carrega um sob demanda). Cada cartão cobre gatilho, experimento real mínimo, oráculo independente, armadilhas de falso verde e pistas de busca no ecossistema em vez de uma lista estática de ferramentas.

| Nível | Tópico | Ponto cego que testes comuns deixam passar | Pistas de busca |
| --- | --- | --- | --- |
| `entry` | `compose` | Revisão especulativa ou escopo errado | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | Zero testes ou verificações só com mocks | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | Testes verdes que não protegem a lógica alterada | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | Casos de borda em codecs, cálculos e APIs com estado | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | Desvio UI/backend, retries travados, erros 5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | `--help` confuso, erros crípticos, acessibilidade | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | Quedas em parsers / APIs atrás de guardas profundas | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | Resultados errados silenciosos entre caminhos duplos | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | Integrações mockadas demais, idempotência quebrada, vazamentos | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, bypass de auth, injeção, segredos vazados | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | Queda severa de perf em entradas enviesadas, N+1 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | Dados persistidos antigos / quebra em upgrades | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | Codificações limite, falhas 429/503 do upstream | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | Deadlocks, brechas de ACL ou aritmética | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | Condições de corrida em microssegundos | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | Corrupção de estado com timers, retries e crashes | `runtwice audit`, `deterministic simulation testing <lang>` |

[Documentação](../README.md) · [Migração da 0.1.x](../migration-0.2.md)

## Como verificamos o RunTwice

[Rode dez casos offline](../../benchmarks/README.md) cobrindo regressões perdidas, lotes incompletos e simulações repetidas. A avaliação opcional com agentes compara checagens nativas, skill e evidências da CLI. [Compartilhe um caso não detectado](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
