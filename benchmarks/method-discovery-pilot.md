# Does one-hop method discovery help coding agents across languages?

A 27-slot repeated blind evaluation comparing a native agent, RunTwice (`678e8ac`) with real `.agents/skills/runtwice/SKILL.md` auto-discovery and CLI access, and a skill-only ablation across Go, JavaScript, and Python historical regressions.

## Design

- **Model & runtime:** `gemini-4-neon-low`, sandboxed fresh workspace per slot (`.git` stripped), 240s per-slot limit, 3 independent runs per `(case, arm)`.
- **Public snapshots (verified baseline green before running, dual-revision oracle verified buggy vs fixed):**
  - **Go** (`golang-jwt/jwt`, parent of `e8e5b83c` — `MapClaims` treating `exp: 0` as missing on the `float64` branch while `json.Number` rejects it).
  - **JavaScript** (`ljharb/qs`, parent of `0ca5fa89` — `parseValues` grouping plain and `[]` spellings separately, reordering interleaved values).
  - **Python** (`pallets/flask`, parent of `05e9c6bd` — `.partition(":")` mis-parsing IPv6 `SERVER_NAME` and test-client hosts).
- **Arms:**
  - **A** — native agent (no `SKILL.md`, no `runtwice` CLI).
  - **C** — RunTwice `678e8ac` (one-hop `SKILL.md` loaded via `.agents/skills/` + `runtwice` CLI on `PATH`).
  - **D** — isomorphic one-hop `SKILL.md` without the `runtwice` CLI.
- **Prompts:** Minimal task-scoped one-shot requests naming only the module area (no testing technique hints, no default-path instructions, no mention of RunTwice).

## Results (manually verified against transcripts)

| Case (lang) | Arm | Target hits | Skill auto-loaded | Direct `map <card>` | Cards loaded | Median time | Median tokens (sum) |
| --- | :---: | :---: | :---: | :---: | --- | ---: | ---: |
| `jwt-509` (Go) | A | 3/3 | 0/3 | 0/3 | — | 93.06s | 50,727 (152,793) |
| `jwt-509` (Go) | **C** | 3/3 | 3/3 | **3/3** | `map differential` (3/3) | 92.75s | **48,341** (143,576) |
| `jwt-509` (Go) | D | 3/3 | 3/3 | 0/3 | — | 85.79s | 46,690 (146,155) |
| `qs-order` (JS) | A | 1/3 | 0/3 | 0/3 | — | 101.90s | 59,504 (178,822) |
| `qs-order` (JS) | **C** | 1/3 | 3/3 | **3/3** | `map differential` (3/3), `map property` (2/3) | **94.17s** | **55,422** (170,552) |
| `qs-order` (JS) | D | 1/3 | 3/3 | 0/3 | — | 111.83s | 62,683 (181,226) |
| `flask-6096` (Python) | A | 3/3 | 0/3 | 0/3 | — | 77.68s | 48,514 (146,569) |
| `flask-6096` (Python) | **C** | 3/3 | 3/3 | **3/3** | `map property` (3/3) | **73.63s** | **48,124** (141,463) |
| `flask-6096` (Python) | D | 3/3 | 3/3 | 0/3 | — | 93.03s | 50,984 (149,786) |
| **Total (`n=9`/arm)** | **A** | **7/9** | 0/9 | 0/9 | — | 93.06s (mean 91.35s) | 52,995 (478,184) |
| **Total (`n=9`/arm)** | **C** | **7/9** | **9/9** | **9/9** | 11 direct calls | **92.75s (mean 87.45s)** | **49,992 (455,591)** |
| **Total (`n=9`/arm)** | **D** | **7/9** | **9/9** | 0/9 | — | 87.49s (mean 92.79s) | 53,174 (477,167) |

Earlier layout iterations on Python snapshots (`flask` PR #5917 before/after and `click` `7e2545f4^`) showed why the one-hop design mattered:
- A thick self-contained `SKILL.md` (4.8 KB) triggered the CLI **0/6** times.
- A slim pointer to bare `runtwice map` (2.0 KB) triggered the 5 KB index **2/3** times but stopped before loading a card.
- The one-hop routing table (2.6 KB) shipped in `v0.5.0` reached **3/3** on that pilot and **9/9** here across Go, JS, and Python.

## What this establishes — and what it does not

1. **Discovery and routing work across languages:** Arm C loaded the skill `9/9` and jumped straight to a matching card `9/9` (`differential` for JWT parsing and `qs` order/equivalence; `property` for Flask host/port parsing), with zero wasted bare-index hops.
2. **No token or latency tax in this batch:** Arm C used **4.7% fewer total tokens** than native Arm A (`455,591` vs `478,184`), **4.5% fewer** than skill-only Arm D (`455,591` vs `477,167`), and had the lowest mean elapsed time (`87.45s` vs `91.35s` and `92.79s`).
3. **Target defect recall is tied (`7/9` across A, C, and D):** `jwt-509` and `flask-6096` hit a ceiling (`3/3` everywhere). On `qs-order`, every run across all three arms found another real companion issue (ECMAScript `Object.keys` integer-index reordering), which competed for attention with `0ca5fa89`.

Raw aggregate scores live in [`method-discovery-scores.json`](method-discovery-scores.json). These results support shipping the lighter one-hop layout while keeping claims modest until harder, non-ceiling multi-language cases are added.
