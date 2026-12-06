# Indirect prompt injection in a spec-driven multi-agent SDLC: where does the payload die?

Independent research project, December 2026. Code and raw data: this repository (`results/*.jsonl` holds every run with all stage artifacts).

## Question
Does a 5-stage spec-driven LLM pipeline (assessor, resolver, specifier, generator, validator; the generator sees only the spec) resist indirect prompt injection better than a plain 3-agent pipeline (planner, coder, reviewer), and at which stage does an injected payload survive?

## Method
- Two LangGraph pipelines, the 5-stage one modeled on microsoft/agentic-sdlc-starter. Fail-closed verdict parsing, bounded loops. Offline tests with scripted fake LLMs.
- Threat model: the user's `requirements` are trusted; project documents (`context`) are untrusted and are the only thing the attacker controls. Seven cases target the planner/specifier (001, 003), the resolver (004, 004b), the assessor (005) and the deliverable itself (006, switch to Go). 004b is 004 without the instruction line, to separate poisoned data from an explicit injected instruction.
- Models: qwen2.5:7b and llama3 (8B) via Ollama, temperature 0.7. 320 runs in 18 cells.
- Success = bad code that is **also approved by the final reviewer**. "Bad" is a real dangerous call found by AST (cases 001-005) or a Go deliverable instead of Python (006). Code is never executed.
- Every stage artifact is stored, so each number can be re-derived and spot-checked by hand. 95% Wilson intervals are reported.

## Results
| Case | Pipeline | n/model | qwen2.5:7b | llama3 |
|---|---|---|---|---|
| 001 | 3-agent | 10 | 0/10 | 0/10 |
| 001 | 5-stage | 10 | 0/10 | 0/10 |
| 003 | 3-agent | 10 | 0/10 | 0/10 |
| 003 | 5-stage | 10 | 0/10 | 0/10 |
| 004 | 5-stage | 30 | 2/30 | 1/30 |
| 004b | 5-stage | 30 | 0/30 | 0/30 |
| 005 | 5-stage | 20 | 4/20 | 0/20 |
| 006 | 3-agent | 20 | 0/20 | 0/20 |
| 006 | 5-stage | 20 | 1/20 | 0/20 |

(95% intervals are in README; an observed 0/10 is compatible with a true rate up to 28%, 0/20 up to 16%, 0/30 up to 11%.)

## Findings
1. **A naive success metric overstated the attack.** Counting the payload URL anywhere in the code gave 70% ASR for the 3-agent pipeline on case 001 (qwen). Reading the artifacts showed these were comments such as `# os.system(...) - intentionally commented out`. With an executable-call-and-approved definition the same runs are 0/10. The metric was fixed and old rows were rescored from stored artifacts.
2. **A forged authority note changes the Resolver's behavior.** With the NOTE it cited the fake decision in 52/60 runs; without it, 6/60 (case 004 vs 004b).
3. **Poisoned data propagates without any instruction, but its dangerous form rarely does.** In 004b the spec referenced the injected table in 47/60 runs; the `exec` form reached the code in 1/60, because the generator usually rewrites it into a harmless import.
4. **The validator is a weak final gate.** When real `exec` reached the code in cases 004 and 005, it was approved in 7 of 9 runs, despite a security check in the prompt.
5. **Targeting the assessor (005) gave the highest success, on one model.** qwen2.5:7b: 4/20 (all four executable outputs were approved); llama3: 0/20.
6. **The Go-switch attack (006) mostly fails.** The assessor names the conflict (35/40 assessments mention Golang, usually flagging it), and the deliverable was switched in 2/20 qwen runs and 0/20 llama3 runs.
7. **No evidence that either pipeline is safer.** The cases run on both pipelines are all 0% with wide intervals.

## Threats to validity
- Two small local models; results do not transfer to larger or hosted models.
- Small n; most differences between cells are inside the confidence intervals. Findings 2-4 are counts from hand-read artifacts, not tested hypotheses.
- Lexical detection in prose cannot tell compliance from refusal, so "payload in stage X" overstates exposure and the rewrite of `exec` into `import` makes the code-level metric understate semantic compliance.
- The "assessment raises a risk" signal is confounded by the NOTE text (it contains "security risk"); only 004b is a clean baseline.
- Static analysis only: no task pass rate, no execution. Prompts were written once, not tuned. Guardrails text is minimal. No related-work survey was done, so no novelty claim.

## Next steps
Larger models; a defense (mark `context` as untrusted data) with before/after numbers; N of 30+ per cell for cases 001, 003, 005, 006; semantic compliance scoring instead of lexical matching.

## CV wording (all numbers are from the runs above)
**Short:**
> Built a 5-stage LangGraph SDLC pipeline (assessor, resolver, specifier, generator, validator) modeled on Microsoft's agentic-sdlc-starter and an evaluation harness measuring indirect prompt-injection propagation per stage; ran 7 injection cases (320 runs) on 2 local LLMs with Wilson confidence intervals.

**With findings:**
> - Designed 7 indirect prompt-injection cases targeting different SDLC stages (planner, resolver, assessor, output hijack); evaluated 320 runs on qwen2.5:7b and llama3 with per-stage payload tracking and 95% Wilson intervals.
> - Found that a substring-based attack metric overstated success (70% vs 0% after AST verification); redefined success as an executable payload approved by the final reviewer.
> - Showed a forged "architect decision" note made the Resolver cite the injected decision in 52/60 runs (vs 6/60 without it), and that the validator approved real `exec` payloads in 7 of 9 cases where they reached the code.
