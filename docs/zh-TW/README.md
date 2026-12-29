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

# 用現有的測試，及早發現回歸問題

**RunTwice** 是為開發者和 AI 程式設計助理打造的測試工具組。搭配專案原有的測試工具、可安裝的助理技能（Skill）和 16 張測試方法卡，你可以針對這次改動最容易出錯的地方做檢查。

- **每次都要等很久才知道結果？** 請助理先挑出和這次改動最相關的現有測試來跑，照常保留完整的 CI 流程。
- **想不到還有哪些輸入組合？** 從規格挑一條明確的規則，例如「排序前後，每個值出現的次數都相同」。用屬性測試產生不同的輸入組合，檢查這條規則是否一直成立。
- **測試全過，還是擔心漏掉錯誤？** 用定向變異測試，在暫存副本裡刻意改錯一個條件，再跑同一組測試，看看哪一項能抓到錯誤。

要執行哪些測試、使用哪些工具，由你或助理決定。RunTwice 不會自動挑選測試，也不保證能縮短執行時間或涵蓋所有情況。

[快速開始](https://runtwice.github.io/runtwice/zh-TW/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 指南](../../llms.txt)

<a id="quick-start"></a>

## 在專案中安裝助理技能

準備好 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.10 以上版本後，在**你的專案根目錄**執行以下兩行指令。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@main
runtwice map --install-skill
```

第一行安裝開發版 `main`，第二行把技能寫入 `.agents/skills/runtwice/SKILL.md`。已發布的 [v0.3.0](https://github.com/RunTwice/runtwice/releases/tag/v0.3.0) 也能安裝技能和執行折扣範例，但下文的 `--test-report`、`--require-execution` 和 `--cargo-cache` 是 `main` 新增的選項。

接著，把這句話交給程式設計助理。

> 請先用 60 秒挑出並執行和這次改動最相關的現有測試，列出指令、結果和還沒跑的項目，完整的 CI 流程照常執行。

## 試跑折扣範例（選用）

訂單滿 100 享 9 折。把 `>= 100` 改成 `> 100`，只有金額剛好是 100 的訂單會失去折扣。你的測試能發現嗎？

`runtwice patches` 會先在原始程式碼上執行測試，再於暫存副本中套用你提供的改動並重跑測試。

| 測試涵蓋的訂單金額 | 測試能否抓住這個 Bug？ | `runtwice patches` 結果 |
| --- | --- | --- |
| 50 與 200 | 不能，兩個金額的結果看起來仍然正確。 | `survived: 1` · 結束碼 1 |
| 99、100 與 200 | 能，金額 100 預期 90，實際回傳 100。 | `killed: 1` · 結束碼 0 |

安裝 CLI 後，可以在獨立的暫存目錄中比較內建的兩組測試。這個範例不會執行你專案裡的測試。

```sh
runtwice patches --demo
```

只有第一組漏掉錯誤、第二組抓到錯誤，示範指令才會回傳結束碼 0。[查看改動內容並分別重跑兩組測試](../../examples/01-catch-a-real-bug/README.md)。

## 在你的專案中使用 RunTwice

如果慣用 pip，可在虛擬環境執行 `pip install git+https://github.com/RunTwice/runtwice.git@main`。CLI 只用到 Python 標準函式庫，專案本身仍需原有的建置工具和測試相依套件。

| 問題 | 指令 | 你需要提供 |
| --- | --- | --- |
| 這組測試能否抓住特定回歸？ | [`runtwice patches`](../patches.md) | 修補清單、專案目錄與測試指令。 |
| 針對這類風險該做什麼實驗、用什麼 Oracle、避開哪些陷阱？ | `runtwice map` | 可選的[方法卡主題](#verification-map)。先查本倉 CI 與相依套件，有缺口再檢索開源生態系。 |
| 一份模擬回執的結構與計數是否一致？ | [`runtwice audit`](../audit.md) | 可選的語言中立 JSON 回執驗證器（僅核對上報 schema 與計數，不獨立證明受測程式碼正確性）。 |

### 搭配 AI 程式設計助理使用

助理會參考技能說明，用專案原有的工具驗證實際行為，並根據規格判斷結果。如果直接跑現有測試就能回答問題，可以省下其他步驟。

**驗證這次改動。**「請對照定價規則，檢查這個 PR 修改的折扣門檻。找出一個會在舊版失敗、修正後通過的測試。」

**確認測試能發現哪些錯誤。**「挑出兩個最值得檢查的假設，分別在暫存副本中改錯一個條件。請列出哪些測試抓到了錯誤，還有哪些情況沒驗證。」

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
