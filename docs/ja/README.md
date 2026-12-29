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

# 今あるテストで、デグレを早期に発見

**RunTwice** は、開発者とコーディングエージェントのためのテストツールキットです。プロジェクトで普段使っているテストランナーに、インストール可能なスキルと 16 枚のテスト手法カードを組み合わせ、今回の変更で影響を受けそうな箇所を重点的に確認できます。

- **結果が出るまで時間がかかる。** 変更に関係するテストをエージェントに選んでもらい、先に実行します。CI ではこれまでどおり全体を確認します。
- **入力の組み合わせを洗い出せない。** 「並べ替えても各値の出現回数は変わらない」など、仕様に明記されたルールを一つ選びます。プロパティベーステストでさまざまな入力を生成し、ルールが成り立つかを確かめます。
- **テストはすべて通ったが、見落としが気になる。** 一時コピーで条件を一つだけ意図的に変え、同じテストが誤りを検出できるかを調べます。これが対象を絞ったミューテーションテストです。

テストやツールを選んで実行するのは、開発者またはエージェントです。RunTwice はテストを自動選択しません。実行時間の短縮やすべてのケースの網羅を保証するものではありません。

[クイックスタート](https://runtwice.github.io/runtwice/ja/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent ガイド](../../llms.txt)

<a id="quick-start"></a>

## プロジェクトにスキルを追加する

Git、[uv](https://docs.astral.sh/uv/)、Python 3.10 以上を用意し、**テストしたいプロジェクトのルート**で次の 2 行を実行します。

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@main
runtwice map --install-skill
```

1 行目で開発版の `main` をインストールし、2 行目で `.agents/skills/runtwice/SKILL.md` にスキルを配置します。リリース版の [v0.3.0](https://github.com/RunTwice/runtwice/releases/tag/v0.3.0) でもスキルと割引のデモを利用できます。後述の `--test-report`、`--require-execution`、`--cargo-cache` は `main` で追加されたオプションです。

まずはエージェントにこんなふうに頼んでみてください。

> 最初の 60 秒で今回の変更に関係する既存のテストを選んで実行し、コマンドと結果、実行できなかった項目を報告してください。CI は省略せず、いつもどおりすべて実行してください。

## 割引の境界値で試すミューテーションテスト（任意）

注文金額が 100 以上なら 10% 引きになるとします。`>= 100` を `> 100` に変えると、ちょうど 100 の注文だけが割引の対象から外れます。既存のテストでこの違いを検出できるでしょうか。

`runtwice patches` はまず元のコードでテストを実行し、一時コピーに指定した変更を適用して再度テストを実行します。

| テストしている注文金額 | バグを検出できるか？ | `runtwice patches` の結果 |
| --- | --- | --- |
| 50 と 200 | いいえ。どちらも正しく見えてしまいます。 | `survived: 1` · 終了コード 1 |
| 99、100、200 | はい。100 のとき期待値 90 に対し 100 が返ります。 | `killed: 1` · 終了コード 0 |

CLI をインストールしたら、以下のコマンドで 2 組のテストを比較できます。一時ディレクトリで付属のサンプルだけを実行します。

```sh
runtwice patches --demo
```

最初のテストがバグを見逃し、次のテストが検出したときだけ、デモは終了コード 0 を返します。[変更箇所を確認して、各テストを個別に実行する](../../examples/01-catch-a-real-bug/README.md)。

## 自分のプロジェクトで使う

pip を使う場合は、仮想環境で `pip install git+https://github.com/RunTwice/runtwice.git@main` を実行します。CLI は Python の標準ライブラリだけで動作します。プロジェクトのビルドやテストに使うツールは別途用意してください。

| 知りたいこと | コマンド | 用意するもの |
| --- | --- | --- |
| このテストは特定のリグレッションを捕まえられるか？ | [`runtwice patches`](../patches.md) | パッチリスト、プロジェクトディレクトリ、テストコマンド。 |
| このリスクに合う実験・オラクル・落とし穴は？ | `runtwice map` | 任意の[メソッドカードトピック](#verification-map)。先に CI と依存関係を確認し、不足があれば検索します。 |
| シミュレーションレポートの構造と集計値は整合しているか？ | [`runtwice audit`](../audit.md) | 任意の言語非依存 JSON レポート検証ツール（報告された schema と数値のみ検証）。 |

### コーディングエージェントと連携する

スキルを読み込んだエージェントは、まずプロジェクトのツールで実際の動作を確かめ、仕様と照らし合わせます。既存のテストだけで判断できる場合は、追加の検証を省けます。

**1 つの変更を検証する。**「この PR の割引変更をレビューし、料金ルールに対して境界値を確認してください。元のバグを再導入すると失敗し、修正版では通るテストを示してください。」

**テストの有効性を確認する。**「今のテストが見落としそうな条件を 2 つ選び、一時コピーでそれぞれの条件を変えてください。どのテストが誤りを検出したか、未確認の点は何かを教えてください。」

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
