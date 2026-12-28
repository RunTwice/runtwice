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
  <strong>Français</strong> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# Prouvez que vos tests attrapent les bugs qui comptent.

Un agent de code IA peut écrire un correctif et ses tests en quelques minutes. Si les deux partagent la même hypothèse erronée, la CI reste verte alors que le bug part en production.

**RunTwice** est un petit CLI multi-langages pour vérifier que vos tests échouent réellement lorsqu'un comportement critique est cassé. Sa commande phare, `runtwice patches`, exécute des fautes sémantiques ciblées dans une copie temporaire isolée. Utilisez `runtwice map` à la demande pour consulter des fiches méthodologiques concises qui guident la découverte d'outils, ou `runtwice audit` pour contrôler un rapport JSON agnostique de simulation déterministe.

[Démarrage rapide](https://runtwice.github.io/runtwice/fr/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Guide agent](../../llms.txt)

<a id="quick-start"></a>

## Essayer la mutation ciblée

Les commandes de 100 ou plus bénéficient de 10 % de remise. Remplacez `>= 100` par `> 100` et un seul montant perd sa remise. Vos tests le verraient-ils ?

`runtwice patches` exécute d'abord vos tests sur le code d'origine, applique la modification fournie dans une copie temporaire, puis relance les tests.

| Montants testés | Les tests attrapent-ils le bug ? | Résultat de `runtwice patches` |
| --- | --- | --- |
| 50 et 200 | Non. Les deux totaux semblent encore corrects. | `survived: 1` · code 1 |
| 99, 100 et 200 | Oui. Pour 100, le test attendait 90 et obtient 100. | `killed: 1` · code 0 |

Avec Git, [uv](https://docs.astral.sh/uv/) et Python 3.10+, testez les deux suites dans un dossier temporaire isolé.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

La démo exécute les deux comparaisons et renvoie 0 uniquement si la suite faible rate le bug **et** que la suite forte l'attrape. Cela vérifie l'exemple uniquement. [Voir la mutation et relancer chaque suite](../../examples/01-catch-a-real-bug/README.md).

## Utiliser RunTwice sur votre projet

Vous pouvez aussi installer via pip dans un environnement virtuel : `pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`. Le CLI n'utilise que la bibliothèque standard ; votre projet conserve ses outils de build et de test habituels.

| Question | Commande | Ce que vous fournissez |
| --- | --- | --- |
| Ces tests attrapent-ils une régression précise ? | [`runtwice patches`](../patches.md) | Une liste de patchs, un dossier projet et votre commande de test. |
| Quelle expérience, oracle ou piège correspond à ce risque ? | `runtwice map` | Un [thème optionnel](#verification-map). Inspectez d'abord la CI du dépôt puis explorez l'écosystème. |
| Un rapport de simulation est-il valide et cohérent ? | [`runtwice audit`](../audit.md) | Vérificateur optionnel de schéma JSON agnostique au langage (contrôle uniquement les compteurs déclarés). |

### Travailler avec un agent de code

Depuis la racine du projet, lancez `runtwice map --install-skill` pour installer la fiche compacte dans `.agents/skills/runtwice/SKILL.md`. Elle encourage l'exécution réelle, les oracles indépendants et à ignorer RunTwice dès qu'un test natif répond plus vite.

**Vérifier un changement.** « Relis la modification de remise dans cette PR. Vérifie le seuil exact face à la règle tarifaire. Montre un test qui échoue si on réintroduit l'ancien bug et passe avec le correctif. »

**Évaluer la robustesse des tests.** « Choisis les deux hypothèses les plus risquées dans nos tests verts. Injecte des fautes sémantiques ciblées pour vérifier qu'elles sont détectées et indique ce qui reste non vérifié. »

Lancez `runtwice map --check` pour comparer la skill installée à celle fournie par le CLI. Vérifiez vos modifications locales avant de réinstaller. [Modèle de PR et exemple](../agent-review.md) · [Migration depuis 0.2](../migration-0.3.md)

### Optionnel : vérifier un rapport de simulation

Le [deuxième exemple](../../examples/02-reject-a-false-green/README.md) rapporte 200 graines réussies et 1 800 appels au système testé, mais zéro vérification indépendante et zéro faute injectée. Avec fautes requises, `audit` renvoie `false_green_rejected`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## Comprendre les résultats

- Un seul patch survivant (`survived`) met le lot en échec (`fail`, code 1). Sans survivant, tout patch non testé, timeout, erreur de compilation ou échec non attribué donne `inconclusive` (code 2). `patches --check` valide uniquement les définitions.
- Une mutation attrapée (`killed`) prouve uniquement la sensibilité à ce changement précis. Vérifiez que la bonne assertion a échoué et examinez séparément les timeouts, erreurs de compilation ou cas non exécutés.
- Les fichiers source et de test sont isolés par reflink CoW si disponible ou par vraie copie (jamais de liens durs). Les dossiers de dépendances (`node_modules`, `.venv`, `venv`) restent en liens symboliques. Utilisez `--test-report go-json|vitest-json|summary --require-execution` pour rejeter les exécutions vides ou ignorées, et `--cargo-cache run` pour un dossier target Rust exclusif par exécution.
- `audit` contrôle uniquement les compteurs rapportés par le runner ; il ne peut pas prouver indépendamment que le SUT a tourné ni que l'oracle est exact. Pour le DST, [comparez deux exécutions ou rejouez un échec](../audit.md).

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## Carte de vérification

Utilisez `runtwice map` pour parcourir 16 fiches légères (`runtwice map <topic>` en charge une à la demande). Chaque fiche couvre le déclencheur, l'expérience réelle minimale, l'oracle indépendant, les pièges de faux verts et des pistes de recherche plutôt qu'un catalogue statique d'outils.

| Niveau | Thème | Angle mort des tests ordinaires | Pistes de recherche |
| --- | --- | --- | --- |
| `entry` | `compose` | Revue spéculative ou périmètre mal choisi | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | Aucun test ou vérifications purement mockées | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | Tests verts ne protégeant pas la logique modifiée | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | Cas limites des codecs, calculs et API à état | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | Dérive UI/backend, retries bloqués, erreurs 5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | `--help` confus, erreurs opaques, accessibilité | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | Plantages parser / API derrière des gardes complexes | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | Calculs faux silencieux entre deux chemins | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | Coutures trop mockées, idempotence cassée, fuites | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, contournement d'auth, injection, secrets | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | Effondrement de perf sur entrées biaisées, N+1 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | Données persistées anciennes ou migrations cassées | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | Encodages limites, pannes amont 429/503 | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | Interblocages, failles ACL ou arithmétiques | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | Courses critiques à la microseconde | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | Corruption d'état sous timers, retries et crashs | `runtwice audit`, `deterministic simulation testing <lang>` |

[Documentation](../README.md) · [Migration depuis 0.1.x](../migration-0.2.md)

## Comment nous vérifions RunTwice

[Exécutez dix cas hors ligne](../../benchmarks/README.md) couvrant régressions manquées, lots incomplets et simulations répétées. L'évaluation optionnelle par agents compare contrôles natifs, skill et preuves CLI. [Proposer un cas manqué](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
