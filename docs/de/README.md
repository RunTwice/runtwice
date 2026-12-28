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
  <strong>Deutsch</strong> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# Beweise, dass deine Tests die wichtigen Bugs finden.

Ein KI-Coding-Agent kann eine Änderung samt Tests in Minuten schreiben. Teilen beide dieselbe falsche Annahme, bleibt die CI grün, während der Bug ausgeliefert wird.

**RunTwice** ist ein schlankes, sprachunabhängiges CLI, um zu prüfen, ob deine Tests bei gebrochenem Verhalten wirklich fehlschlagen. Der Hauptbefehl `runtwice patches` führt gezielte semantische Fehlerprüfungen in einer isolierten temporären Kopie aus. `runtwice map` liefert bei Bedarf kompakte Methodenkarten zur Ökosystem-Suche, und `runtwice audit` prüft optional ein sprachunabhängiges JSON-Schema für Simulationsberichte.

[Schnellstart](https://runtwice.github.io/runtwice/de/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent-Leitfaden](../../llms.txt)

<a id="quick-start"></a>

## Gezielte Mutationstests ausprobieren

Bestellungen ab 100 erhalten 10 % Rabatt. Ändert man `>= 100` zu `> 100`, verliert genau eine Bestellsumme den Rabatt. Würden deine Tests das bemerken?

`runtwice patches` führt erst deine Tests auf dem Originalcode aus, wendet die gelieferte Änderung in einer temporären Kopie an und testet erneut.

| Getestete Summen | Finden die Tests den Bug? | Ergebnis von `runtwice patches` |
| --- | --- | --- |
| 50 und 200 | Nein. Beide Ergebnisse wirken weiter korrekt. | `survived: 1` · Exit 1 |
| 99, 100 und 200 | Ja. Bei 100 wird 90 erwartet und 100 geliefert. | `killed: 1` · Exit 0 |

Mit Git, [uv](https://docs.astral.sh/uv/) und Python 3.10+ kannst du beide Testsuiten isoliert vergleichen.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

Die Demo führt beide Vergleiche aus und liefert Exit 0 nur, wenn die schwache Suite den Bug übersieht **und** die starke ihn fängt. Dies prüft nur das Beispiel. [Mutation ansehen und selbst ausführen](../../examples/01-catch-a-real-bug/README.md).

## RunTwice im eigenen Projekt nutzen

Alternativ per pip in einer virtuellen Umgebung installieren: `pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`. Das CLI nutzt nur die Standardbibliothek; Build- und Test-Tools deines Projekts werden weiterhin benötigt.

| Frage | Befehl | Was du bereitstellst |
| --- | --- | --- |
| Würden diese Tests eine konkrete Regression erkennen? | [`runtwice patches`](../patches.md) | Eine Patch-Liste, das Projektverzeichnis und deinen Testbefehl. |
| Welches Experiment, Orakel oder Risiko passt hier? | `runtwice map` | Ein optionales [Methodenkarten-Thema](#verification-map). Erst Repo-CI prüfen, dann im Ökosystem suchen. |
| Ist ein Simulationsbericht strukturell gültig und konsistent? | [`runtwice audit`](../audit.md) | Optionaler sprachunabhängiger JSON-Schema-Prüfer (nur gemeldete Zähler). |

### Mit einem Coding-Agent arbeiten

Führe im Projektverzeichnis `runtwice map --install-skill` aus, um den kompakten Skill unter `.agents/skills/runtwice/SKILL.md` zu installieren. Er setzt auf echte Ausführung, unabhängige Orakel und das Überspringen von RunTwice, wenn ein nativer Check schneller ist.

**Eine Änderung prüfen.** „Prüfe die Rabattänderung in diesem PR. Vergleiche den exakten Schwellenwert mit der Preisregel. Zeige einen Test, der beim alten Bug fehlschlägt und mit dem Fix besteht.“

**Teststärke bewerten.** „Wähle die zwei riskantesten Annahmen unserer grünen Tests. Injiziere gezielte semantische Fehler, um zu prüfen, ob sie erkannt werden, und nenne offene Lücken.“

Mit `runtwice map --check` vergleichst du den installierten Skill mit der gebündelten CLI-Version. Prüfe lokale Änderungen vor einer Neuinstallation. [PR-Vorlage und Beispiel](../agent-review.md) · [Migration von 0.2](../migration-0.3.md)

### Optional: Simulationsberichte prüfen

Das [zweite Beispiel](../../examples/02-reject-a-false-green/README.md) meldet 200 bestandene Seeds und 1.800 Aufrufe des Systems unter Test, aber null unabhängige Prüfungen und null injizierte Fehler. Mit geforderten Fehlern liefert `audit` `false_green_rejected`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## Ergebnisse richtig lesen

- Schon ein überlebender Patch (`survived`) lässt den gesamten Lauf fehlschlagen (`fail`, Exit 1). Ohne Überlebende führen ungetestete Patches, Timeouts, Kompilierfehler oder ungeklärte Abbrüche zu `inconclusive` (Exit 2). `patches --check` prüft nur die Patch-Definitionen.
- Ein erkannter Fehler (`killed`) belegt nur Sensitivität gegenüber genau dieser Änderung. Prüfe, ob die richtige Assertion fehlschlug, und kontrolliere Timeouts, Build-Fehler und ausgelassene Patches separat.
- Quell- und Testdateien werden per CoW-Reflink (sofern unterstützt) oder durch echte Kopien isoliert (niemals Hardlinks). Abhängigkeitsverzeichnisse (`node_modules`, `.venv`, `venv`) bleiben per Symlink eingebunden. Nutze `--test-report go-json|vitest-json|summary --require-execution`, um 0-Test- oder übersprungene Läufe abzufangen, und `--cargo-cache run` für ein exklusives Rust-Target-Verzeichnis pro Lauf.
- `audit` prüft nur vom Runner gemeldete Zähler und kann weder echte SUT-Ausführung noch ein korrektes Orakel unabhängig beweisen. Für DST [zwei Läufe vergleichen oder Fehler reproduzieren](../audit.md).

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## Verifikationskarte

Mit `runtwice map` durchsuchst du 16 schlanke Methodenkarten (`runtwice map <topic>` lädt eine gezielt). Jede Karte beschreibt Auslöser, minimales reales Experiment, unabhängiges Orakel, False-Green-Fallen und Suchbegriffe statt einer statischen Tool-Liste.

| Stufe | Thema | Typischer blinder Fleck normaler Tests | Suchbegriffe |
| --- | --- | --- | --- |
| `entry` | `compose` | Spekulatives Review oder falscher Prüfumfang | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | Keine Tests oder reine Mock-Smoke-Checks | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | Grüne Tests ohne echten Schutz geänderter Logik | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | Grenzfälle in Codecs, Rechnungen und zustandsbehafteten APIs | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | UI/Backend-Drift, hängende Retries, 5xx-Fehler | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | Unklare `--help`, kryptische Fehler, Barrierefreiheit | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | Parser-/API-Abstürze hinter tiefen Guard-Bedingungen | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | Unbemerkte Abweichungen zwischen zwei Ausführungspfaden | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | Über-mockte Schnittstellen, gebrochene Idempotenz, Leaks | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, Auth-Bypass, Injection, geleakte Secrets | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | Leistungseinbrüche bei schiefen Eingaben, N+1 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | Alte gespeicherte Daten / gebrochene Upgrades | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | Spezielle Kodierungen, 429/503-Upstream-Störungen | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | Deadlocks, ACL- oder Arithmetik-Lücken | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | Mikrosekunden-Races zwischen Threads / Tasks | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | Zustandskorruption durch Timer, Retries und Abstürze | `runtwice audit`, `deterministic simulation testing <lang>` |

[Dokumentation](../README.md) · [Migration von 0.1.x](../migration-0.2.md)

## Wie wir RunTwice prüfen

[Zehn Offline-Fälle ausführen](../../benchmarks/README.md) für übersehene Regressionen, unvollständige Läufe und wiederholte Simulationen. Eine optionale Agent-Evaluation vergleicht native Checks, Skill und CLI-Belege. [Einen übersehenen Fall melden](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
