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
  <strong>日本語</strong> ·
  <a href="../ko/README.md">한국어</a> ·
  <a href="../es/README.md">Español</a> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# 大切なバグをテストが本当に捕まえられるか証明する。

AI コーディングエージェントは、変更とテストを数分で同時に書けます。両方が同じ誤った前提を共有していると、CI が緑のままバグが本番に混入します。

**RunTwice** は、重要な振る舞いが壊れたときにテストが本当に失敗するかを検証するための軽量・多言語対応 CLI です。主力コマンド `runtwice patches` は隔離された一時コピーで対象を絞った意味的フォールトを実行します。`runtwice map` は必要なときに軽量な検証メソッドカードを提供してエコシステム検索を支援し、`runtwice audit` は言語非依存のシミュレーションレポート（JSON schema）を任意で検証します。

[クイックスタート](https://runtwice.github.io/runtwice/ja/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent ガイド](../../llms.txt)

<a id="quick-start"></a>

## 標的型ミューテーションテストを試す

100 以上の注文で 10% 割引とします。`>= 100` を `> 100` に変えると、ちょうど 100 の注文だけ割引が失われます。あなたのテストは気づけますか？

`runtwice patches` はまず元のコードでテストを実行し、一時コピーに指定した変更を適用して再度テストを実行します。

| テストしている注文金額 | バグを検出できるか？ | `runtwice patches` の結果 |
| --- | --- | --- |
| 50 と 200 | いいえ。どちらも正しく見えてしまいます。 | `survived: 1` · 終了コード 1 |
| 99、100、200 | はい。100 のとき期待値 90 に対し 100 が返ります。 | `killed: 1` · 終了コード 0 |

Git、[uv](https://docs.astral.sh/uv/)、Python 3.10+ があれば、隔離された一時ディレクトリで両方のスイートを比較できます。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

デモは両方の比較を実行し、弱いテストが見逃し**かつ**強いテストが検出したときに終了コード 0 を返します。これはサンプルの動作確認専用です。[ミューテーション内容の確認と手動再実行](../../examples/01-catch-a-real-bug/README.md)。

## 自分のプロジェクトで使う

仮想環境へ pip でインストールすることもできます：`pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`。CLI は標準ライブラリのみで動作しますが、対象プロジェクトのビルドツールとテスト依存関係は必要です。

| 知りたいこと | コマンド | 用意するもの |
| --- | --- | --- |
| このテストは特定のリグレッションを捕まえられるか？ | [`runtwice patches`](../patches.md) | パッチリスト、プロジェクトディレクトリ、テストコマンド。 |
| このリスクに合う実験・オラクル・落とし穴は？ | `runtwice map` | 任意の[メソッドカードトピック](#verification-map)。先に CI と依存関係を確認し、不足があれば検索します。 |
| シミュレーションレポートの構造と集計値は整合しているか？ | [`runtwice audit`](../audit.md) | 任意の言語非依存 JSON レポート検証ツール（報告された schema と数値のみ検証）。 |

### コーディングエージェントと連携する

プロジェクトルートで `runtwice map --install-skill` を実行すると、軽量なスキルファイルを `.agents/skills/runtwice/SKILL.md` にインストールします。実コードの実行と独立したオラクルを優先し、ネイティブのチェックの方が速くて確実な場合は RunTwice をスキップすることを推奨します。

**1 つの変更を検証する。**「この PR の割引変更をレビューし、料金ルールに対して境界値を確認してください。元のバグを再導入すると失敗し、修正版では通るテストを示してください。」

**テストの強さを確認する。**「現在の緑のテストで最もリスクの高い前提を 2 つ選び、意味的なフォールトを注入して検出できるか確かめ、未検証の範囲を明記してください。」

`runtwice map --check` でインストール済みスキルと CLI 同梱版を比較できます。再インストール前にローカル編集を確認してください。[PR レビューテンプレートと例](../agent-review.md) · [0.2 からの移行](../migration-0.3.md)

### オプション：シミュレーションレポートの検証

[2 つ目の例](../../examples/02-reject-a-false-green/README.md)では 200 シード成功・SUT 呼び出し 1,800 回と報告されていますが、独立検証と注入フォールトがどちらも 0 です。フォールト必須で実行すると `audit` は `false_green_rejected` を返します。

```sh
bash examples/02-reject-a-false-green/run.sh
```

## 結果の読み方

- 1 つでもパッチが生き残る（`survived`）とバッチ全体は `fail`（終了コード 1）です。生き残りがなくとも、未実行・タイムアウト・コンパイルエラー・原因不明の非ゼロ終了があれば `inconclusive`（終了コード 2）です。`patches --check` は定義と一意一致のみを検証します。
- 検出（`killed`）は注入した変更そのものに対する感度だけを示します。意図したアサーションが失敗したか確認し、タイムアウトや未実行パッチも個別に確認してください。
- ソースとテストファイルは対応環境では CoW reflink、非対応環境では実ファイルコピーで隔離します（ハードリンクは使いません）。依存ディレクトリ（`node_modules`、`.venv`、`venv`）はシンボリックリンクのままにします。`--test-report go-json|vitest-json|summary --require-execution` で 0 件実行・スキップを拒否し、`--cargo-cache run` で実行単位の専用 Rust target ディレクトリを利用できます。
- `audit` はランナーが報告したカウンターのみを検証するため、実コードの実行やオラクルの妥当性を独立に証明することはできません。決定論的シミュレーション（DST）では[再実行比較や失敗リプレイ](../audit.md)と組み合わせてください。

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## 検証マップ

`runtwice map` で 16 枚の軽量メソッドカードを確認できます（`runtwice map <topic>` で 1 枚ずつ読み込み）。静的なツール一覧ではなく、発火条件・最小の実機実験・独立オラクル・偽陽性／偽陰性の落とし穴・検索の手がかりをまとめています。

| 階層 | トピック | 通常のテストが見落としやすい盲点 | 検索の手がかり |
| --- | --- | --- | --- |
| `entry` | `compose` | 机上のレビューや検証スコープの取り違え | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | テストなし・モックだけのスモーク確認 | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | 変更ロジックに対する偽のグリーン | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | コーデック・計算・状態付き API の境界 | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | UI/API のズレ・再試行ハング・5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | 分かりにくい `--help`・難解なエラー・a11y | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | 深いガードを持つパーサー／API のクラッシュ | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | 二重経路・複数実装間のサイレント誤計算 | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | 過剰なモック・冪等性崩壊・リーク | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR・認可バイパス・注入・秘密情報漏洩 | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | 偏った入力による性能劣化・N+1 増幅 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | 古い永続データ・アップグレード互換割れ | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | エッジ符号化・429/503 上流障害 | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | デッドロック・ACL／算術境界の漏れ | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | マイクロ秒単位のスレッド／非同期競合 | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | タイマー／再試行／クラッシュによる状態破損 | `runtwice audit`, `deterministic simulation testing <lang>` |

[ドキュメント一覧](../README.md) · [0.1.x からの移行](../migration-0.2.md)

## RunTwice 自体の検証方法

見逃した回帰、未完了バッチ、繰り返しシミュレーションを扱う[10 個のオフラインケース](../../benchmarks/README.md)を実行できます。任意のエージェント評価ではネイティブ確認・スキル・CLI 証拠を比較します。[見逃されたケースを報告する](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml)。
