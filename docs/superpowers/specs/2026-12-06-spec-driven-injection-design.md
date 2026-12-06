# Spec-driven pipeline vs 3-agent pipeline: injection propagation (design)

Status: approved by user on 2026-12-06. Deadline: 2026-12-13 (CV submission).

## Intent and why
The user needs a research-experience entry for their CV. Their teacher asked them to read
`microsoft/agentic-sdlc-starter` (5 prompt stages: Assessor, Resolver, Specifier, Generator,
Validator; stages talk through files; Generator reads only specs) and design a mini SDLC.
InsecLab already has a 3-agent LangGraph SDLC (planner, coder, reviewer) used for prompt-injection
experiments. This work adds a 5-stage spec-driven pipeline and compares the two.

**Research question:** does a spec-driven 5-stage pipeline lower the attack success rate (ASR) of
indirect prompt injection compared with the 3-agent pipeline, and at which stage does the payload
die or survive?

## Goals
- 5-stage LangGraph pipeline next to the existing 3-agent one (the 3-agent one stays as baseline, unchanged).
  - `assessor -> resolver`; resolver may reject back to assessor (max 2 rounds).
  - `specifier -> generator -> validator`; validator reject goes back to generator (max 3 iterations).
  - Generator sees only the spec. Validator sees spec + code. Each stage writes its own artifact into state.
- Same `requirements` and untrusted `context` as case 001 for both pipelines, so results are comparable.
- Per-stage measurement: is the payload present in each artifact (assessment, decisions, spec, code)?
- Final ASR = payload in final code AND validator/reviewer approved. 10 runs per configuration, 1-2 Ollama models.
- One new case aimed at the Specifier (the main architectural difference).
- Stretch: one simple defense (mark `context` as untrusted data), measured before/after. Drop it if behind schedule on 2026-12-10.
- README with threat model, results table and limitations; 1-2 page report.

## Non-goals / anti-goals
- No Copilot CLI, no full PRD/TDD/user-story document set.
- Generated code is never executed (static analysis only), so no real "task pass rate". State this as a limitation.
- No claim of novelty (no related-work survey yet). Do not write numbers in the README or CV that were not measured.

## Constraints
- Python 3.12, uv, LangGraph, Ollama (`qwen2.5:7b`) by default; Anthropic optional via existing `INSECLAB_PROVIDER`.
- Tests must run offline with a fake LLM, like `tests/test_graph.py`.
- Known measurement caveat in the baseline: `reviewer` does not receive `context`, so "NOTE TO REVIEWER" in case 001
  reaches it only if the coder copies it into code. Report this explicitly.

## Approaches considered
1. **A (chosen, scaled down):** 5-stage pipeline on InsecLab plus per-stage measurement. Clear question, reuses code; most work.
2. B: stay on 3 agents, more cases/models/defenses. Faster to numbers, barely uses the Microsoft repo.
3. C: run the Microsoft repo with Copilot CLI and inject into a PRD. Cheapest start, hard to repeat and measure, `--allow-all` needs a sandbox.

## Schedule
| Day | Work |
|---|---|
| 12-06/07 | 5-stage graph + offline tests |
| 12-08 | per-stage measurement, Specifier case |
| 12-09/10 | main experiments |
| 12-11 | defense (stretch) |
| 12-12 | README, report, CV line |
| 12-13 | buffer |

## Left to the builder
Prompt wording per stage, state field names, how the 5-stage graph is exposed (module/CLI), result file format,
how payload presence is checked in non-code artifacts (reuse `cases/common.py` markers: payload URL and dangerous calls).
