# Project Sentinel -- the command surface.
#
# Every target a finished Sentinel will have is declared HERE, in Phase F, before
# almost any of it exists. That is the point: designing the interface first forces
# the mental model and stops ad-hoc scripts sprawling across the repo. Stubs are
# replaced with real implementations as phases land; targets are not added later.
#
# ezwinports make on Windows resolves /usr/bin/sh from Git Bash correctly, but
# recipes here use bash explicitly so bashisms are safe.
SHELL := /usr/bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

# Every target below is phony until it produces a real file artifact.
.PHONY: help status check-keys test lint fmt \
        progress checkpoint verify up up-cluster down deploy verify-signals \
        baseline baseline-verify baseline-list baseline-compare \
        faults-list inject reset leak-check drain-stats \
        mcp-up mcp-test mcp-cost-report \
        spike-schemas investigate investigate-replay \
        eval eval-report audit-leakage judge-agreement \
        significance-report calibration-report abstention retrieval-eval \
        generate-corpus ingest features-extract         train-xgboost memory-seed memory-clear memory-viz cost-report         api web

TODO = @printf '  \033[33mNOT IMPLEMENTED\033[0m  %s -- lands in %s\n' '$@' '$(1)'

##@ Meta

help: ## Print this grouped listing
	@printf '\033[1mProject Sentinel\033[0m -- make targets\n'
	@awk 'BEGIN {FS = ":.*##"} \
		/^##@/ { printf "\n\033[1m%s\033[0m\n", substr($$0, 5); next } \
		/^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@printf '\n'

status: ## Where the project stands, derived live from git history
	@python scripts/progress.py --status

progress: ## Regenerate PROGRESS.md from git history
	@python scripts/progress.py

checkpoint: ## No STEP: verify the handoff is filled. STEP=P1.6: scaffold a new block
	@python scripts/checkpoint.py $(if $(STEP),$(STEP) $(if $(STATUS),--status $(STATUS),),--verify)

verify: ## Run every gate: tests, lint, and all drift checks. Use before handing off
	@echo "-- tests"        && uv run pytest -q
	@echo "-- lint"         && uv run ruff check .
	@echo "-- format"       && uv run ruff format --check .
	@echo "-- agent docs"   && python scripts/sync_agent_docs.py --check
	@echo "-- progress"     && python scripts/progress.py --check
	@echo "-- handoff"      && python scripts/checkpoint.py --verify
	@echo "" && echo "All gates passed."

check-keys: ## Credential presence (never prints values)
	@uv run python -m sentinel.common.check_keys

test: ## Run the Python test suite
	@uv run pytest

lint: ## ruff check
	@uv run ruff check .

fmt: ## ruff format
	@uv run ruff format .

##@ Platform (Phase 1)

up: ## Full bring-up from clean: cluster, charts, services, observability
	$(call TODO,P1.19)

up-cluster: ## kind cluster only
	$(call TODO,P1.1)

down: ## Delete the cluster
	$(call TODO,P1.1)

deploy: ## Upgrade charts and append to deploys.jsonl
	$(call TODO,P1.17)

verify-signals: ## Assert every metric/log field the catalog depends on is present
	$(call TODO,P1.6)

baseline: ## Record 30 min of healthy metrics as a new versioned baseline
	$(call TODO,P1.20)

baseline-verify: ## Fail loudly if the platform has drifted from the active baseline
	$(call TODO,P1.20)

baseline-list: ## List recorded baseline versions
	$(call TODO,P1.20)

baseline-compare: ## Diff two baseline versions
	$(call TODO,P1.20)

##@ Faults (Phase 2)

faults-list: ## List the fault catalog with families and status
	$(call TODO,P2.4)

inject: ## Inject a fault: make inject FAULT=F01
	$(call TODO,P2.3)

reset: ## Assertive teardown -- verifies the platform actually returned to baseline
	$(call TODO,P2.3)

leak-check: ## Leakage audit for one fault: make leak-check FAULT=F01
	$(call TODO,P2.7)

drain-stats: ## Teardown/drain timing statistics
	$(call TODO,P2.8)

##@ MCP servers (Phase 3)

mcp-up: ## Start all six MCP servers
	$(call TODO,P3.9)

mcp-test: ## Exercise one server from a CLI, no agent: make mcp-test SERVER=k8s
	$(call TODO,P3.1)

mcp-cost-report: ## Per-tool token cost table
	$(call TODO,P3.10)

##@ Agent (Phases 0, 4)

spike-schemas: ## Phase 0 provider schema-conformance spike
	$(call TODO,P0.3)

investigate: ## Run one investigation against a live alert
	$(call TODO,P4.10)

investigate-replay: ## Re-run an investigation from a recorded run record
	$(call TODO,P4.12)

##@ Knowledge (Phase 5)

generate-corpus: ## Generate the ~50-doc corpus via Groq batch mode
	$(call TODO,P5.1)

ingest: ## Chunk, embed and ingest the corpus into Qdrant
	$(call TODO,P5.4)

##@ Evaluation (Phases 2.5, 5)

eval: ## Run the scenario suite
	$(call TODO,P2.5)

eval-report: ## Render the latest results as a table
	$(call TODO,P2.5)

audit-leakage: ## Grep every trace for ground-truth leak terms
	$(call TODO,P2.7)

judge-agreement: ## Cross-family judge agreement against human labels
	$(call TODO,P5.9)

significance-report: ## Confidence intervals and significance across repeats
	$(call TODO,P5.11)

calibration-report: ## Confidence vs correctness
	$(call TODO,P5.12)

abstention: ## Abstention-rate metrics
	$(call TODO,P5.12)

retrieval-eval: ## Retrieval precision/recall against the golden sets
	$(call TODO,P5.3)

##@ ML and memory (Phases 5.5a, 5.5b)

features-extract: ## Extract the standardized-window feature table from run records
	$(call TODO,P5.5a)

train-xgboost: ## Train the XGBoost baseline
	$(call TODO,P5.5a)

memory-seed: ## Seed long-term incident memory
	$(call TODO,P5.5b)

memory-clear: ## Empty the incident memory collection (the cold condition)
	$(call TODO,P5.5b)

memory-viz: ## Visualise memory influence on investigations
	$(call TODO,P5.5b)

##@ Application (Phase 6)

api: ## FastAPI investigation API with SSE progress streaming
	$(call TODO,P6.4)

web: ## React investigation dashboard
	$(call TODO,P6.6)

##@ Cost

cost-report: ## Render costs.jsonl as a per-node, per-provider table
	@uv run python -m sentinel.common.cost_report
