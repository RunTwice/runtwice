<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../../assets/logo-dark.svg">
    <img alt="RunTwice" src="../../assets/logo-light.svg" width="184">
  </picture>
</p>

<p align="center">
  <a href="../../README.md">English</a> ·
  <a href="../zh-CN/README.md">简体中文</a> ·
  <strong>繁體中文</strong> ·
  <a href="../ja/README.md">日本語</a> ·
  <a href="../ko/README.md">한국어</a> ·
  <a href="../es/README.md">Español</a> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# 證明你的測試真能抓住關鍵 Bug。

AI 程式設計 Agent 幾分鐘就能同時寫好修改與測試。一旦兩者共用同一個錯誤假設，CI 依舊全綠，Bug 卻已跟著上線。

**RunTwice** 是一個輕量的跨語言 CLI，用來驗證當關鍵行為被破壞時，你的測試是否真的會失敗。旗艦指令 `runtwice patches` 會在隔離的暫存副本中執行定向語意故障檢查；`runtwice map` 按需提供精簡的驗證方法卡，引導你在現有儲存庫與生態系中檢索合適工具；`runtwice audit` 則是可選的語言中立模擬回執 JSON schema 驗證器。

[快速開始](https://runtwice.github.io/runtwice/zh-TW/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 指南](../../llms.txt)

<a id="quick-start"></a>

## 體驗定向變異測試

滿 100 折 10%。把 `>= 100` 改成 `> 100`，恰好只有金額為 100 的訂單會失去折扣。你的測試能發現嗎？

`runtwice patches` 會先在原始程式碼上執行測試，再於暫存副本中套用你提供的改動並重跑測試。

| 測試涵蓋的訂單金額 | 測試能否抓住這個 Bug？ | `runtwice patches` 結果 |
| --- | --- | --- |
| 50 與 200 | 不能，兩個金額的結果看起來仍然正確。 | `survived: 1` · 結束碼 1 |
| 99、100 與 200 | 能，金額 100 預期 90，實際回傳 100。 | `killed: 1` · 結束碼 0 |

只需 Git、[uv](https://docs.astral.sh/uv/) 與 Python 3.10+，就能在隔離暫存目錄中比較兩組測試。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

示範指令會同時執行兩組對照。只有弱測試漏掉 Bug **且**強測試抓住 Bug 時才回傳結束碼 0。此指令僅用於驗證範例本身。[檢視變異修補並手動重跑兩組測試](../../examples/01-catch-a-real-bug/README.md)。

## 在你的專案中使用 RunTwice

也可在虛擬環境中以 pip 安裝：`pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`。CLI 僅依賴 Python 標準程式庫，目標專案仍需自備對應的建置工具與測試相依套件。

| 問題 | 指令 | 你需要提供 |
| --- | --- | --- |
| 這組測試能否抓住特定回歸？ | [`runtwice patches`](../patches.md) | 修補清單、專案目錄與測試指令。 |
| 針對這類風險該做什麼實驗、用什麼 Oracle、避開哪些陷阱？ | `runtwice map` | 可選的[方法卡主題](#verification-map)。先查本倉 CI 與相依套件，有缺口再檢索開源生態系。 |
| 一份模擬回執的結構與計數是否一致？ | [`runtwice audit`](../audit.md) | 可選的語言中立 JSON 回執驗證器（僅核對上報 schema 與計數，不獨立證明受測程式碼正確性）。 |

### 搭配 AI 程式設計 Agent 使用

在專案根目錄執行 `runtwice map --install-skill`，即可將精簡版技能檔安裝至 `.agents/skills/runtwice/SKILL.md`。它鼓勵優先執行真實程式碼、使用獨立 Oracle，並在原生檢查更快更可靠時直接略過 RunTwice。

**驗證單次改動。**「審查這個 PR 的折扣修改，對照定價規則檢查精確閾值。提供一個在重新引入舊 Bug 時會失敗、在修復後通過的測試。」

**評估測試強度。**「挑出現有全綠測試中風險最高的兩個假設，注入定向語意故障驗證測試是否能抓住，並說明哪些範圍仍未驗證。」

執行 `runtwice map --check` 可比對已安裝技能與 CLI 內建版本；重新安裝前請先檢查本地修改。[PR 審查範本與完整範例](../agent-review.md) · [從 0.2 遷移](../migration-0.3.md)

### 可選：驗證模擬回執

[第二個範例](../../examples/02-reject-a-false-green/README.md)回報了 200 個通過的種子與 1,800 次受測系統呼叫，但獨立檢查次數與注入故障次數皆為 0。要求注入故障時，`audit` 會回傳 `false_green_rejected`。

```sh
bash examples/02-reject-a-false-green/run.sh
```

## 如何解讀結果

- 只要有任何修補存活（`survived`），整批判定即為 `fail`（結束碼 1）。沒有存活修補時，只要有未測項目、逾時、編譯錯誤或無法歸因的非零結束，判定即為 `inconclusive`（結束碼 2）。`patches --check` 僅驗證修補定義與精確匹配，不會執行測試。
- 被擊殺（`killed`）只證明測試對當前注入的那一處改動敏感，仍須確認失敗的是否為目標斷言，並另行檢視逾時、編譯錯誤或未測項目。
- 原始碼與測試檔在檔案系統支援時優先透過寫時複製（CoW reflink）隔離，否則使用真實檔案複製（絕不使用硬連結）；相依目錄（`node_modules`、`.venv`、`venv`）維持符號連結。使用 `--test-report go-json|vitest-json|summary --require-execution` 可攔截零測試或略過執行；使用 `--cargo-cache run` 可為單次執行配置獨佔的 Rust target 目錄。
- `audit` 僅驗證執行器回報的計數與一致性，無法獨立證明受測系統真的執行或 Oracle 檢驗了正確的業務契約。確定性模擬測試（DST）可搭配[雙跑比對或失敗重播](../audit.md)使用。

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## 驗證地圖

執行 `runtwice map` 瀏覽 16 張輕量方法卡（`runtwice map <topic>` 按需讀取單張）。每張卡片只聚焦觸發條件、最小實機實驗、獨立 Oracle、假綠／假陽陷阱與生態系檢索線索，不維護靜態工具大全。

| 層級 | 主題 | 一般測試容易漏掉的盲區 | 檢索線索 |
| --- | --- | --- | --- |
| `entry` | `compose` | 紙上談兵式審查或驗證範圍錯位 | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | 零測試或全 mock 冒煙檢查 | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | 改動邏輯上的假綠測試 | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | 編解碼、數學計算、有狀態 API 邊界 | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | 前後端漂移、重試卡死、5xx 異常 | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | 令人困惑的 `--help`、晦澀錯誤、無障礙缺口 | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | 深層守衛後的剖析器／API 崩潰 | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | 雙路徑／多實作間的靜默算錯 | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | 過度 mock 接縫、冪等破壞、資源外洩 | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR、越權繞過、注入、金鑰外洩 | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | 傾斜輸入效能懸崖、N+1 放大 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | 舊持久化資料／升級相容破壞 | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | 邊界編碼、上游 429/503 抖動 | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | 死結、ACL／算術邊界漏洞 | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | 微秒級執行緒／非同步競態視窗 | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | 多步計時器／重試／當機狀態損壞 | `runtwice audit`, `deterministic simulation testing <lang>` |

[文件目錄](../README.md) · [從 0.1.x 遷移](../migration-0.2.md)

## 我們如何驗證 RunTwice

[執行 10 個離線驗證案例](../../benchmarks/README.md)，涵蓋漏檢回歸、未完成批次與重複模擬等情境。可選的 Agent 評測會在同一批任務上對照原生檢查、技能引導與 CLI 證據。[回報一個被測試漏掉的案例](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml)。
