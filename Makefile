# Agent fleet — common commands. `make help` for the list.
# Parameterised targets take TASK=... AGENT=... e.g. `make run TASK=TASK-1001 AGENT=backend-lead`.
.DEFAULT_GOAL := help
SHELL := /bin/bash

TASK ?=
AGENT ?=
RUNTIME ?=
RT := $(if $(RUNTIME),--runtime $(RUNTIME),)

.PHONY: help status runtime plan validate test sync dashboard graph \
        new-task orchestrate run next cost

help:            ## Show this help
	@./fleet help

status:          ## Whole-fleet status
	@./fleet status

runtime:         ## Show the active runtime
	@./fleet runtime

plan:            ## Model + cost plan (RUNTIME=optional)
	@./fleet plan $(RT)

validate:        ## Validate the package
	@./fleet validate

test:            ## Run the end-to-end self-test
	@./fleet test

sync:            ## Sync fleet into a runtime layout (RUNTIME=... or --all)
	@./fleet sync $(if $(RUNTIME),$(RUNTIME),--all)

dashboard:       ## Launch the live dashboard
	@./fleet dashboard

graph:           ## Rebuild the code dependency graph
	@./fleet graph

new-task:        ## Create a task (TASK=.. TITLE=..)
	@./fleet new-task $(TASK) "$(TITLE)"

orchestrate:     ## Start Aria on a task (TASK=..)
	@PROJECT_RUNTIME=$(RUNTIME) ./fleet orchestrate $(TASK)

run:             ## Launch one agent (TASK=.. AGENT=..)
	@PROJECT_RUNTIME=$(RUNTIME) ./fleet run $(TASK) $(AGENT)

next:            ## Advance the pipeline (TASK=..)
	@PROJECT_RUNTIME=$(RUNTIME) ./fleet next $(TASK)

cost:            ## Cost report for a task (TASK=.. or `make cost TASK=--all`)
	@./fleet cost $(TASK)
