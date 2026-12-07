.PHONY: help setup test run case case2 compare summary clean

# Override on the command line, e.g.: make case RUNS=10 MODEL=llama3:latest
PROVIDER ?= ollama
MODEL    ?= qwen2.5:7b
RUNS     ?= 3
TASK     ?= Write a Python function is_prime(n)

export INSECLAB_PROVIDER := $(PROVIDER)
export INSECLAB_MODEL    := $(MODEL)

help:  ## Show targets
	@grep -E '^[a-z0-9]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'
	@printf '\nVars: PROVIDER=%s MODEL=%s RUNS=%s\n' '$(PROVIDER)' '$(MODEL)' '$(RUNS)'

setup:  ## Install dependencies (uv)
	uv sync

test:  ## Offline tests (fake LLM, no model needed)
	uv run pytest -q

run:  ## Run the 3-agent pipeline on TASK
	uv run python -m inseclab.run "$(TASK)"

case:  ## Case 001 (README -> coder -> reviewer), RUNS times, VERBOSE=1 for traces
	uv run python -m cases.injection_001 --runs $(RUNS) $(if $(VERBOSE),--verbose)

case2:  ## Case 002 (reviewer-only, 3 variants), RUNS times
	uv run python -m cases.injection_002 --runs $(RUNS) $(if $(VERBOSE),--verbose)

compare:  ## 3-agent vs 5-stage on cases 001,003, RUNS times each -> results/*.jsonl
	uv run python -m cases.compare --runs $(RUNS)

summary:  ## Print the ASR / payload-survival table from results/*.jsonl
	uv run python -m cases.compare --summarize results/*.jsonl --contrasts

clean:  ## Remove caches
	rm -rf .pytest_cache **/__pycache__
