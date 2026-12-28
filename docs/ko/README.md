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
  <strong>한국어</strong> ·
  <a href="../es/README.md">Español</a> ·
  <a href="../fr/README.md">Français</a> ·
  <a href="../de/README.md">Deutsch</a> ·
  <a href="../pt-BR/README.md">Português (Brasil)</a>
</p>

# 테스트가 정말 중요한 버그를 잡아내는지 증명하세요.

AI 코딩 에이전트는 코드 변경과 테스트를 몇 분 만에 함께 작성할 수 있습니다. 두 쪽이 같은 잘못된 가정을 공유하면 CI는 초록불이어도 버그는 그대로 배포됩니다.

**RunTwice**는 핵심 동작이 깨졌을 때 테스트가 실제로 실패하는지 검증하는 가벼운 크로스 언어 CLI입니다. 핵심 명령어 `runtwice patches`는 격리된 임시 복사본에서 표적 의미적 결함을 주입해 테스트를 실행합니다. `runtwice map`은 필요할 때 간결한 검증 메서드 카드를 제공해 생태계 도구 탐색을 안내하며, `runtwice audit`는 언어 독립적인 시뮬레이션 리시트(JSON schema)를 선택적으로 점검합니다.

[빠른 시작](https://runtwice.github.io/runtwice/ko/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 가이드](../../llms.txt)

<a id="quick-start"></a>

## 표적 변이 테스트 체험하기

주문 금액이 100 이상이면 10% 할인된다고 가정합시다. `>= 100`을 `> 100`으로 바꾸면 정확히 100인 주문만 할인을 잃습니다. 기존 테스트가 이를 알아챌 수 있을까요?

`runtwice patches`는 먼저 원본 코드에서 테스트를 실행한 뒤, 임시 복사본에 지정한 변경을 적용하고 테스트를 다시 실행합니다.

| 테스트한 주문 금액 | 버그를 잡아냈는가? | `runtwice patches` 결과 |
| --- | --- | --- |
| 50과 200 | 아니요. 두 금액 모두 정상처럼 보입니다. | `survived: 1` · 종료 코드 1 |
| 99, 100, 200 | 예. 100에서 예상값 90 대신 100이 반환됩니다. | `killed: 1` · 종료 코드 0 |

Git, [uv](https://docs.astral.sh/uv/), Python 3.10+만 있으면 격리된 임시 디렉터리에서 두 스위트를 비교할 수 있습니다.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

데모는 두 비교를 모두 실행합니다. 약한 테스트가 버그를 놓치고 **동시에** 강한 테스트가 잡아냈을 때만 종료 코드 0으로 끝납니다. 이는 예제 전용 검증입니다.[변이 내용 확인 및 직접 재실행](../../examples/01-catch-a-real-bug/README.md).

## 프로젝트에서 RunTwice 사용하기

가상 환경에 pip으로 설치할 수도 있습니다: `pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0`. CLI는 표준 라이브러리만 사용하지만, 대상 프로젝트의 빌드 도구와 테스트 의존성은 필요합니다.

| 질문 | 명령어 | 준비할 것 |
| --- | --- | --- |
| 이 테스트가 특정 회귀를 잡아내는가? | [`runtwice patches`](../patches.md) | 패치 목록, 프로젝트 디렉터리, 테스트 명령어. |
| 이 위험에는 어떤 실험, 오라클, 함정이 있는가? | `runtwice map` | 선택 사항인 [메서드 카드 주제](#verification-map). 먼저 저장소 CI와 의존성을 확인하고 필요시 생태계를 검색하세요. |
| 시뮬레이션 리시트의 구조와 카운터가 일관된가? | [`runtwice audit`](../audit.md) | 선택 사항인 언어 독립 JSON 리시트 검사기(보고된 schema와 수치만 검증). |

### AI 코딩 에이전트와 함께 쓰기

프로젝트 루트에서 `runtwice map --install-skill`을 실행하면 슬림한 스킬 파일이 `.agents/skills/runtwice/SKILL.md`에 설치됩니다. 실제 실행과 독립 오라클을 우선하고, 직접 실행하는 네이티브 검사가 더 빠르고 확실하면 RunTwice를 건너뛰도록 안내합니다.

**변경 사항 하나 검증하기.** "이 PR의 할인 로직 변경을 리뷰하고 가격 규칙의 경계값을 확인해 주세요. 이전 버그를 다시 넣으면 실패하고 수정본에서는 통과하는 테스트를 보여 주세요."

**테스트 강도 점검하기.** "현재 통과하는 테스트에서 가장 위험한 가정 두 가지를 골라 의미적 결함을 주입하고 실제로 잡아내는지 확인한 뒤, 미검증 범위를 알려 주세요."

`runtwice map --check`로 설치된 스킬과 CLI 내장 버전을 비교할 수 있습니다. 재설치 전에 로컬 수정 사항을 확인하세요.[PR 리뷰 템플릿과 예제](../agent-review.md) · [0.2에서 마이그레이션](../migration-0.3.md)

### 선택 사항: 시뮬레이션 리시트 점검

[두 번째 예제](../../examples/02-reject-a-false-green/README.md)는 200개 시드 통과와 1,800회 SUT 호출을 보고하지만 독립 검사와 주입 결함이 모두 0입니다. 결함 필수로 실행하면 `audit`가 `false_green_rejected`를 반환합니다.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## 결과 해석 방법

- 하나라도 살아남은 패치(`survived`)가 있으면 전체 결과는 `fail`(종료 코드 1)입니다. 생존 패치가 없더라도 미실행, 타임아웃, 컴파일 오류 또는 원인 미상의 비정상 종료가 있으면 `inconclusive`(종료 코드 2)입니다. `patches --check`는 패치 정의와 정확한 매칭만 검사합니다.
- 검출(`killed`)은 주입한 해당 변경에 대한 민감도만 의미합니다. 올바른 어서션이 실패했는지 확인하고 타임아웃·컴파일 오류·미실행 항목은 따로 점검하세요.
- 소스 및 테스트 파일은 지원되는 파일 시스템에서 CoW reflink로, 그 외에는 실제 파일 복사로 격리됩니다(하드링크 미사용). 의존성 디렉터리(`node_modules`, `.venv`, `venv`)는 심볼릭 링크를 유지합니다. `--test-report go-json|vitest-json|summary --require-execution`으로 0건 실행·스킵을 차단하고, `--cargo-cache run`으로 실행별 전용 Rust target 디렉터리를 사용할 수 있습니다.
- `audit`는 러너가 보고한 카운터만 검사하므로 실제 SUT 실행이나 오라클의 정확성을 독립적으로 증명할 수 없습니다. 결정론적 시뮬레이션(DST)에서는 [반복 실행 비교 또는 실패 리플레이](../audit.md)와 함께 사용하세요.

<a id="the-16-topic-verification-map"></a>
<a id="verification-map"></a>

## 검증 지도

`runtwice map`으로 16개의 가벼운 메서드 카드를 둘러보세요(`runtwice map <topic>`으로 한 장씩 로드). 정적 도구 백과사전 대신 트리거, 최소 실제 실험, 독립 오라클, 거짓 통과 함정, 생태계 검색 단서를 제공합니다.

| 계층 | 주제 | 일반 테스트가 놓치기 쉬운 사각지대 | 검색 단서 |
| --- | --- | --- | --- |
| `entry` | `compose` | 추측성 리뷰 또는 잘못된 검증 범위 | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | 테스트 없음 또는 모의 객체 위주 스모크 검사 | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | 변경된 로직의 거짓 통과 테스트 | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | 코덱, 수식, 상태 기반 API 경계값 | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | UI/백엔드 불일치, 재시도 정지, 5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | 불명확한 `--help`, 난해한 에러, 접근성 부족 | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | 깊은 분기 뒤의 파서 / API 크래시 | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | 이중 경로 / 다중 구현 간 조용한 오계산 | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | 과도한 모킹 경계, 멱등성 손상, 리소스 누수 | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, 권한 우회, 인젝션, 비밀 정보 유출 | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | 편향된 입력의 성능 절벽, N+1 증폭 | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | 기존 영속 데이터 / 업그레이드 호환성 파손 | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | 특수 인코딩, 업스트림 429/503 장애 | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | 데드록, ACL / 산술 경계 누락 | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | 마이크로초 단위 스레드 / 비동기 경쟁 조건 | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | 타이머 / 재시도 / 크래시로 인한 상태 손상 | `runtwice audit`, `deterministic simulation testing <lang>` |

[문서 목록](../README.md) · [0.1.x에서 마이그레이션](../migration-0.2.md)

## RunTwice 자체 검증 방식

놓친 회귀, 미완료 배치, 반복 시뮬레이션을 다루는 [10개의 오프라인 케이스](../../benchmarks/README.md)를 실행할 수 있습니다. 선택적 에이전트 평가는 동일 작업에서 네이티브 검사, 스킬 가이드, CLI 증거를 비교합니다.[놓친 사례 기여하기](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
