<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../../assets/logo-dark.svg">
    <img alt="RunTwice" src="../../assets/logo-light.svg" width="184">
  </picture>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <strong>简体中文</strong> ·
  <a href="../zh-TW/README.md">繁體中文</a> ·
  <a href="../ja/README.md">日本語</a> ·
  <a href="../ko/README.md">한국어</a> ·
  <a href="../es/README.md">Español</a> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# 证明你的测试真能抓住关键 Bug。

AI 编程 Agent 几分钟就能同时写好改动和测试。一旦两者共用了同一个错误假设，CI 依旧全绿，Bug 却已经跟着上线。

**RunTwice** 是一个轻量的跨语言 CLI，用来验证当关键行为被破坏时，你的测试是否真的会失败。旗舰命令 `runtwice patches` 会在隔离的临时副本中执行定向语义故障检查；`runtwice map` 按需提供精简的验证方法卡，引导你在现有仓库和生态中检索合适工具；`runtwice audit` 是可选的语言中立仿真回执 JSON schema 校验器。

[快速开始](https://runtwice.github.io/runtwice/zh-CN/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 指南](../../llms.txt)

<a id="quick-start"></a>

## 体验定向变异测试

满 100 减 10%。把 `>= 100` 改成 `> 100`，恰好只有金额为 100 的订单会丢失折扣。你的测试能发现吗？

`runtwice patches` 会先在原始代码上跑一遍测试，再在临时副本中注入你提供的改动并重跑测试。

| 测试覆盖的订单金额 | 测试能否抓住这个 Bug？ | `runtwice patches` 结果 |
| --- | --- | --- |
| 50 和 200 | 不能，两个金额的结果看起来仍然正确。 | `survived: 1` · 退出码 1 |
| 99、100 和 200 | 能，金额 100 预期 90，实际返回 100。 | `killed: 1` · 退出码 0 |

环境只需 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.10+，即可在隔离临时目录中对比两套测试。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

演示命令会同时运行两组对照。只有弱测试漏掉 Bug **且**强测试抓住 Bug 时才返回退出码 0。该命令仅用于验证示例本身。[查看变异补丁并手动复跑两组测试](../../examples/01-catch-a-real-bug/README.md)。

## 在你的项目中使用 RunTwice

也可以在虚拟环境中用 pip 安装：`pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`。CLI 仅依赖 Python 标准库，目标项目仍需自带对应的构建工具和测试依赖。

| 问题 | 命令 | 你需要提供 |
| --- | --- | --- |
| 这套测试能否抓住特定回归？ | [`runtwice patches`](../patches.md) | 补丁列表、项目目录和测试命令。 |
| 针对这类风险该做什么实验、用什么 Oracle、避开哪些陷阱？ | `runtwice map` | 可选的[方法卡主题](#verification-map)。先查本仓 CI 与依赖，有缺口再检索开源生态。 |
| 一份仿真回执的结构和计数是否自洽？ | [`runtwice audit`](../audit.md) | 可选的语言中立 JSON 回执校验器（仅核对上报 schema 与计数，不独立证明被测代码正确性）。 |

### 配合 AI 编程 Agent 使用

在项目根目录执行 `runtwice map --install-skill`，即可将精简版技能文件安装到 `.agents/skills/runtwice/SKILL.md`。它鼓励优先运行真实代码、使用独立 Oracle，并在原生检查更快更可靠时直接跳过 RunTwice。

**验证单次改动。**“审查这个 PR 里的折扣改动，对照定价规则检查精确阈值。给出一个在重新引入旧 Bug 时会失败、在修复后通过的测试。”

**评估测试强度。**“挑出现有全绿测试里风险最高的两个假设，注入定向语义故障验证测试是否能抓住，并说明哪些范围仍未验证。”

执行 `runtwice map --check` 可比对已安装技能与 CLI 内置版本；重新安装前请先检查本地修改。[PR 审查模板与完整示例](../agent-review.md) · [从 0.2 迁移](../migration-0.3.md)

### 可选：校验仿真回执

[第二个示例](../../examples/02-reject-a-false-green/README.md)上报了 200 个通过的种子和 1,800 次被测系统调用，但独立校验次数和注入故障次数都是 0。开启要求注入故障后，`audit` 会返回 `false_green_rejected`。

```sh
bash examples/02-reject-a-false-green/run.sh
```

## 如何解读结果

- 只要有任意补丁存活（`survived`），整批判定即为 `fail`（退出码 1）。没有存活补丁时，只要存在未测补丁、超时、编译错误或无法归因的非零退出，判定即为 `inconclusive`（退出码 2）。`patches --check` 仅校验补丁定义与精确匹配，不执行测试。
- 被击杀（`killed`）只证明测试对当前注入的那一处改动敏感，仍需核对失败的是否为目标断言，并单独检查超时、编译错误或未测项。
- 源码和测试文件在文件系统支持时优先通过写时复制（CoW reflink）隔离，否则使用真实文件拷贝（绝不使用硬链接）；依赖目录（`node_modules`、`.venv`、`venv`）保持软链接。使用 `--test-report go-json|vitest-json|summary --require-execution` 可拦截零测试或跳过运行；使用 `--cargo-cache run` 可为单次运行分配独占的 Rust target 目录。
- `audit` 仅校验运行器上报的计数与一致性，无法独立证明被测系统真的执行了或 Oracle 检验了正确的业务契约。确定性仿真测试（DST）可配合[双跑对比或失败回放](../audit.md)使用。

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## 验证地图

执行 `runtwice map` 浏览 16 张轻量方法卡（`runtwice map <topic>` 按需读取单张）。每张卡片只聚焦触发条件、最小实机实验、独立 Oracle、假绿/假阳陷阱和生态检索线索，不维护静态工具大全。

| 层级 | 主题 | 普通测试容易漏掉的盲区 | 检索线索 |
| --- | --- | --- | --- |
| `entry` | `compose` | 纸上谈兵式审查或验证范围错位 | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | 零测试或全 mock 冒烟检查 | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | 改动逻辑上的假绿测试 | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | 编解码、数学计算、有状态 API 边界 | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | 前后端漂移、重试卡死、5xx 异常 | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | 令人困惑的 `--help`、晦涩报错、无障碍缺口 | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | 深层守卫后的解析器 / API 崩溃 | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | 双路径 / 多实现间的静默算错 | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | 过度 mock 接缝、幂等破坏、资源泄漏 | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR、越权绕过、注入、密钥泄漏 | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | 倾斜输入性能悬崖、N+1 放大 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | 旧持久化数据 / 升级兼容破坏 | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | 边界编码、上游 429/503 抖动 | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | 死锁、ACL / 算术边界漏洞 | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | 微秒级线程 / 异步竞态窗口 | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | 多步定时器 / 重试 / 崩溃状态损坏 | `runtwice audit`, `deterministic simulation testing <lang>` |

[文档目录](../README.md) · [从 0.1.x 迁移](../migration-0.2.md)

## 我们如何验证 RunTwice

[运行 10 个离线验证用例](../../benchmarks/README.md)，覆盖漏检回归、未完成批次和重复仿真等场景。可选的 Agent 评测会在同一批任务上对照原生检查、技能引导和 CLI 证据。[提交一个被测试漏掉的案例](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml)。
