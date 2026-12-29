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

# 기존 테스트로 회귀 버그를 더 일찍 발견하세요

**RunTwice**는 개발자와 코딩 에이전트를 위한 테스트 도구 모음입니다. 프로젝트에서 쓰던 테스트 러너에 에이전트용 스킬과 테스트 방법 카드 16개를 더해, 이번 변경으로 영향을 받을 부분을 집중적으로 확인할 수 있습니다.

- **테스트 결과가 나오기까지 너무 오래 걸리나요?** 에이전트에게 이번 변경과 관련된 기존 테스트부터 골라 실행해 달라고 하세요. 전체 CI는 평소대로 실행합니다.
- **어떤 입력 조합을 놓쳤는지 모르겠나요?** ‘정렬 전후에 각 값이 나타나는 횟수는 같다’처럼 명세에 적힌 규칙을 하나 고르세요. 속성 기반 테스트로 다양한 입력을 생성해 그 규칙이 지켜지는지 확인합니다.
- **테스트가 모두 통과해도 놓친 버그가 걱정되나요?** 임시 복사본에서 조건 하나를 의도적으로 잘못 바꾸고 같은 테스트를 다시 실행해 보세요. 이렇게 대상을 좁힌 변이 테스트로 어떤 오류를 잡을 수 있는지 확인합니다.

테스트와 도구를 선택하고 실행하는 주체는 개발자나 에이전트입니다. RunTwice는 테스트를 자동으로 선택하지 않으며, 실행 시간 단축이나 모든 경우에 대한 검증을 보장하지 않습니다.

[빠른 시작](https://runtwice.github.io/runtwice/ko/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](../../LICENSE) · [Agent 가이드](../../llms.txt)

<a id="quick-start"></a>

## 프로젝트에 에이전트 스킬 설치하기

Git, [uv](https://docs.astral.sh/uv/), Python 3.10 이상을 준비한 뒤 **테스트할 프로젝트의 루트 디렉터리**에서 다음 두 명령을 실행하세요.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@main
runtwice map --install-skill
```

첫 번째 명령은 개발 버전인 `main`을 설치하고, 두 번째 명령은 `.agents/skills/runtwice/SKILL.md`에 스킬을 저장합니다. 이미 배포된 [v0.3.0](https://github.com/RunTwice/runtwice/releases/tag/v0.3.0)에서도 스킬과 할인 예제를 사용할 수 있습니다. 아래에서 설명하는 `--test-report`, `--require-execution`, `--cargo-cache`는 `main`에 추가된 옵션입니다.

이제 에이전트에게 이렇게 요청해 보세요.

> 처음 60초 동안 이번 변경과 관련된 기존 테스트를 골라 실행하고, 실행한 명령과 결과, 아직 실행하지 못한 항목을 알려 주세요. 전체 CI는 평소대로 빠짐없이 실행해 주세요.

## 할인 기준을 바꿔 변이 테스트 해 보기(선택 사항)

주문 금액이 100 이상이면 10% 할인을 받는다고 가정해 보세요. `>= 100`을 `> 100`으로 바꾸면 금액이 정확히 100인 주문만 할인 대상에서 빠집니다. 기존 테스트가 이 차이를 잡아낼까요?

`runtwice patches`는 먼저 원본 코드에서 테스트를 실행한 뒤, 임시 복사본에 지정한 변경을 적용하고 테스트를 다시 실행합니다.

| 테스트한 주문 금액 | 버그를 잡아냈는가? | `runtwice patches` 결과 |
| --- | --- | --- |
| 50과 200 | 아니요. 두 금액 모두 정상처럼 보입니다. | `survived: 1` · 종료 코드 1 |
| 99, 100, 200 | 예. 100에서 예상값 90 대신 100이 반환됩니다. | `killed: 1` · 종료 코드 0 |

CLI를 설치한 뒤 아래 명령으로 두 테스트 모음을 비교할 수 있습니다. 임시 디렉터리에서 내장 예제만 실행합니다.

```sh
runtwice patches --demo
```

첫 번째 테스트가 버그를 놓치고 두 번째 테스트가 잡아낼 때만 데모가 종료 코드 0을 반환합니다. [변경 내용을 확인하고 각 테스트를 따로 실행하기](../../examples/01-catch-a-real-bug/README.md)

## 프로젝트에서 RunTwice 사용하기

pip을 쓰려면 가상 환경에서 `pip install git+https://github.com/RunTwice/runtwice.git@main`을 실행하세요. CLI는 Python 표준 라이브러리만 사용합니다. 프로젝트에 필요한 빌드 도구와 테스트 의존성은 별도로 준비하세요.

| 질문 | 명령어 | 준비할 것 |
| --- | --- | --- |
| 이 테스트가 특정 회귀를 잡아내는가? | [`runtwice patches`](../patches.md) | 패치 목록, 프로젝트 디렉터리, 테스트 명령어. |
| 이 위험에는 어떤 실험, 오라클, 함정이 있는가? | `runtwice map` | 선택 사항인 [메서드 카드 주제](#verification-map). 먼저 저장소 CI와 의존성을 확인하고 필요시 생태계를 검색하세요. |
| 시뮬레이션 리시트의 구조와 카운터가 일관된가? | [`runtwice audit`](../audit.md) | 선택 사항인 언어 독립 JSON 리시트 검사기(보고된 schema와 수치만 검증). |

### AI 코딩 에이전트와 함께 쓰기

에이전트는 스킬을 참고해 프로젝트에서 쓰던 도구로 코드를 실행하고 실제 결과를 명세와 비교합니다. 기존 테스트로 충분히 확인할 수 있다면 추가 검사는 생략해도 됩니다.

**변경 사항 하나 검증하기.** "이 PR의 할인 로직 변경을 리뷰하고 가격 규칙의 경계값을 확인해 주세요. 이전 버그를 다시 넣으면 실패하고 수정본에서는 통과하는 테스트를 보여 주세요."

**테스트가 놓치는 경우 찾기.** “지금 통과한 테스트가 놓치기 쉬운 조건을 두 가지 고르세요. 임시 복사본에서 각 조건을 하나씩 바꿔 보고, 어떤 테스트가 오류를 잡아냈는지와 아직 확인하지 못한 부분을 알려 주세요.”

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
