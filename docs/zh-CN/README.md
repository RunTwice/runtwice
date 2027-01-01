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

# 让现有测试更早发现回归问题

**RunTwice** 是给开发者和编程 Agent 用的测试工具包。它把可安装的 Skill、16 张测试方法卡和几种专项检查接到项目已有的测试流程里。你只要说明改了什么、担心什么，Agent 就可以判断先跑哪些测试，哪里值得换一种方法。

比如，库存扣减和订单回执改成了分两次提交。正常下单能通过，最后一次提交后丢失响应再重试也能通过。如果在**两次写入之间**断开连接，重试就会多扣一件库存。[用 SQLite 复跑这五种情况](../../examples/04-retry-after-commit/README.md)。

[快速开始](#quick-start) · [先跑哪条测试](https://runtwice.github.io/runtwice/zh-CN/test-prioritization/) · [网站](https://runtwice.github.io/runtwice/zh-CN/) · [版本](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 指南](../../llms.txt)

<a id="quick-start"></a>

## 在你的项目中试一次

准备好 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.10+ 后，在项目根目录运行以下两条命令。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.5.0
runtwice map --install-skill
```

第二条命令把 Skill 写入 `.agents/skills/runtwice/SKILL.md`。重新安装前请检查本地修改。接着把这句话交给编程 Agent。

> 用 RunTwice 看一下这次改动和现有测试。第一轮只有 60 秒，先跑最有可能及早发现严重问题的检查。告诉我选它的理由、实际结果和还需要 CI 验证的部分。

Agent 负责选择和执行测试。60 秒是给 Agent 的规划预算，CLI 不会自动调度测试或强制限时。项目原有的必跑 CI 保持不变。简单改动有时直接跑一条原生测试就够了。

以上命令安装 [v0.5.0](https://github.com/RunTwice/runtwice/releases/tag/v0.5.0)。[从 0.3 升级](../migration-0.5.md)时请留意方法卡的 JSON 字段变化，并更新项目 Skill。

## 从你遇到的问题开始

| 困扰 | 先尝试什么 | 入口 |
| --- | --- | --- |
| 每改一次代码，等回归测试都要很久 | 比较各项测试能独立发现什么问题、出错后影响多大、多久有结果。把规划、构建和准备环境的时间算进去。 | `runtwice map compose` · [数据库重试](../../examples/04-retry-after-commit/README.md) |
| 测试全绿，但担心跨事务或生命周期问题 | 现有的测试可能已经在执行没人检查过的行为。先挂载临时、贴合技术栈的旁路探针观测已有测试，再决定是否补夹具。 | `runtwice map invariants` · `runtwice map concurrency` |
| 输入组合太多，或两条路径应该等价 | 把生成器约束在合法业务域内，配上独立 oracle，交给现有测试引擎搜索和缩例。 | `runtwice map property` · `runtwice map differential` · [订单示例](../../examples/03-order-independence/README.md) |
| AI 写了很多单测，全部通过却仍然漏错 | 复跑真实旧错，或在副本里故意改错一处，看看哪条断言能发现。 | `runtwice patches --demo` |
| 恢复流程中的问题很难复现 | 先在小模型里找出能触发错误的步骤，再用同样的步骤验证真实实现。 | `runtwice map formal` · `runtwice map dst` |
| 数据一多，查询就突然变慢 | 在不同规模和分布的数据上，对比扫描行数和耗时。 | `runtwice map perf` |

运行 `runtwice map` 可以[浏览全部 16 种方法](#verification-map)。方法卡引导 Agent 选用项目已有的工具。专用运行器和求解器需要另行准备。

## 实战指南

- [LayerFS 靶场实战：5 条 FUSE 旅程全过后，10 个语义变异仍有 3 个存活](https://runtwice.github.io/runtwice/zh-CN/layerfs-field-test/)
- [一跳 SKILL.md 路由实证：调用从 0/6 到 9/9，命中率诚实打平 7/9](https://runtwice.github.io/runtwice/zh-CN/one-hop-skill/)
- [测试少等了 0.43 秒，排序却花了 25 秒](https://runtwice.github.io/runtwice/zh-CN/agent-test-order/)
- [AI 写的测试全绿，为什么仍然漏错？](https://runtwice.github.io/runtwice/zh-CN/stronger-tests/)
- [怎样通过实际回归验证修复？](https://runtwice.github.io/runtwice/zh-CN/verify-a-fix/)
- [用有界模型检查 SQLite 分页漏行和重复行](https://runtwice.github.io/runtwice/zh-CN/sqlite-pagination/)

## 试跑内置的折扣示例

这个例子里，订单满 100 打九折。把 `>= 100` 改成 `> 100`，恰好只有金额为 100 的订单会丢失折扣。你的测试能发现吗？

`runtwice patches` 会先在原始代码上跑一遍测试，再在临时副本中注入你提供的改动并重跑测试。

| 测试覆盖的订单金额 | 测试能否抓住这个 Bug？ | `runtwice patches` 结果 |
| --- | --- | --- |
| 50 和 200 | 不能，两个金额的结果看起来仍然正确。 | `survived: 1` · 退出码 1 |
| 99、100 和 200 | 能，金额 100 预期 90，实际返回 100。 | `killed: 1` · 退出码 0 |

安装 CLI 后即可体验，无需配置目标项目。

```sh
runtwice patches --demo
```

演示命令会同时运行两组对照。只有弱测试漏掉 Bug **且**强测试抓住 Bug 时才返回退出码 0。该命令仅用于验证示例本身。[查看变异补丁并手动复跑两组测试](../../examples/01-catch-a-real-bug/README.md)。

## 直接使用 CLI

也可以在虚拟环境中用 pip 安装，命令为 `pip install git+https://github.com/RunTwice/runtwice.git@v0.5.0`。CLI 仅依赖 Python 标准库，目标项目仍需自带对应的构建工具和测试依赖。

| 问题 | 命令 | 你需要提供 |
| --- | --- | --- |
| 这套测试能否抓住特定回归？ | [`runtwice patches`](../patches.md) | 补丁列表、项目目录和测试命令。 |
| 该做什么实验、用什么判断对错？ | `runtwice map` | 可选的[方法卡主题](#verification-map)。先查本仓 CI 与依赖，有缺口再检索开源生态。 |
| 一份仿真回执的结构和计数是否自洽？ | [`runtwice audit`](../audit.md) | 可选的语言中立 JSON 回执校验器（仅核对上报 schema 与计数，不独立证明被测代码正确性）。 |

### 配合编程 Agent 使用

执行 `runtwice map --check` 可比对项目内的 Skill 与 CLI 内置版本。个人安装时，可以在安装与检查命令后加上 `--client codex`、`--client claude` 或 `--client gemini`。[PR 审查模板与完整示例](../agent-review.md) · [从 0.2 迁移](../migration-0.3.md)

### 校验仿真回执（可选）

[第二个示例](../../examples/02-reject-a-false-green/README.md)上报了 200 个通过的种子和 1,800 次被测系统调用，但独立校验次数和注入故障次数都是 0。开启要求注入故障后，`audit` 会返回 `false_green_rejected`。

```sh
bash examples/02-reject-a-false-green/run.sh
```

## 如何解读结果

- 只要有任意补丁存活（`survived`），整批判定即为 `fail`（退出码 1）。没有存活补丁时，只要存在未测补丁、超时、编译错误或无法归因的非零退出，判定即为 `inconclusive`（退出码 2）。`patches --check` 仅校验补丁定义与精确匹配，不执行测试。
- 被击杀（`killed`）只证明测试对当前注入的那一处改动敏感，仍需核对失败的是否为目标断言，并单独检查超时、编译错误或未测项。
- 源码和测试文件在文件系统支持时优先通过写时复制（CoW reflink）隔离，否则使用真实文件拷贝（绝不使用硬链接）。依赖目录（`node_modules`、`.venv`、`venv`）保持软链接。使用 `--test-report go-json|vitest-json|summary --require-execution` 可拦截零测试或跳过运行。使用 `--cargo-cache run` 可为单次运行分配独占的 Rust target 目录。
- `audit` 仅校验运行器上报的计数与一致性，被测系统是否真的执行、断言是否符合业务规则，都需要单独核实。确定性仿真测试（DST）可配合[双跑对比或失败回放](../audit.md)使用。

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## 验证地图

执行 `runtwice map` 浏览 16 张轻量方法卡（`runtwice map <topic>` 按需读取单张）。每张卡片只聚焦触发条件、最小实机实验、独立判断依据、常见误判和工具检索线索。

| 层级 | 主题 | 普通测试容易漏掉的盲区 | 检索线索 |
| --- | --- | --- | --- |
| `entry` | `compose` | 反馈慢、回归范围不清楚 | `runtwice map`, `runtwice patches`, `project CI` |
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

## 给测试排序真的能省时间吗？

在[一轮小规模试验](../../benchmarks/prioritization.md)里，Agent 把 SQLite 示例中能发现问题的测试从第三项提前到第一项。看到失败的时间从 0.61 秒缩短到 0.18 秒，但单独调用 Agent 排序花了 25 秒。小套件直接跑更划算。对长流程，可以先[算算交换两个测试组能省多少时间](https://runtwice.github.io/runtwice/zh-CN/test-prioritization/#calculator)。

## 我们如何验证 RunTwice

[运行 10 个离线验证用例](../../benchmarks/README.md)，覆盖漏检回归、未完成批次和重复仿真等场景。可选的 Agent 评测会在同一批任务上对照原生检查、技能引导和 CLI 证据。[提交一个被测试漏掉的案例](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml)。
