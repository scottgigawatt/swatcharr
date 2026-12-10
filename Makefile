#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# Makefile: Build and validate the Swatcharr image, standalone charts,
#           integration assets, and developer documentation.
#

#
# Common target names.
#
HELP=help
UP=up
UP_BUILD=up-build
DOWN=down
PS=ps
LOGS=logs
CONFIG=config
BUILD=build
BUILD_PLATFORMS=build-platforms
TEST=test
TEST_WORKFLOWS=test-workflows

#
# Project target names.
#
TEST_UNIT=test-unit
TEST_TYPES=test-types
LINT=lint
LINT_XML=lint-xml
FORMAT_XML=format-xml
TEST_IMAGE=test-image
SPELLCHECK=spellcheck
TEST_PRECOMMIT=test-precommit
DOCS_INSTALL=docs-install
DOCS=docs

#
# Common targets.
#
COMMON_TARGETS= \
	$(HELP) \
	$(UP) \
	$(UP_BUILD) \
	$(DOWN) \
	$(PS) \
	$(LOGS) \
	$(CONFIG) \
	$(BUILD) \
	$(BUILD_PLATFORMS) \
	$(TEST) \
	$(TEST_WORKFLOWS)

#
# Project targets.
#
PROJECT_TARGETS= \
	$(TEST_UNIT) \
	$(TEST_TYPES) \
	$(LINT) \
	$(LINT_XML) \
	$(FORMAT_XML) \
	$(TEST_IMAGE) \
	$(SPELLCHECK) \
	$(TEST_PRECOMMIT) \
	$(DOCS_INSTALL) \
	$(DOCS)

#
# Keep the default command safe when Make runs without a target.
#
TARGETS = $(COMMON_TARGETS) $(PROJECT_TARGETS)
.DEFAULT_GOAL := $(HELP)
.PHONY: $(TARGETS)
SHELL := /bin/sh

#
# Compose validation uses the public example so checks never need operator values.
#
ENV_FILE         ?= .env
EXAMPLE_ENV_FILE ?= example.env
COMPOSE_FILE     ?= docker-compose.yml
BUILD_OVERLAY    ?= docker-compose.build.yml
COMPOSE           = docker compose --env-file "$(ENV_FILE)" -f "$(COMPOSE_FILE)"
EXAMPLE_COMPOSE   = docker compose --env-file "$(EXAMPLE_ENV_FILE)" -f "$(COMPOSE_FILE)"
BUILD_CONTEXT    ?= docker
PLATFORMS        ?= linux/amd64,linux/arm64,linux/arm/v7

#
# Mount source read-only and keep developer tools outside the production image.
#
TOOLS_IMAGE ?= ghcr.io/scottgigawatt/buccaneerr:2.5.2@sha256:924144e1e78e42b07fd16e57c73521de50b70f63bc8b1e957e985f80e2b0b689
TOOLS        = docker run --rm --network none \
	--mount "type=bind,source=$(CURDIR),target=/repo,readonly" --workdir /repo \
	-e RUFF_NO_CACHE=true $(TOOLS_IMAGE)

#
# Host-side documentation and XML tools. Git selects maintained XML and SVG
# files, including new sources; the documentation build checks its own sitemap.
#
PYTHON    ?= python3
DOCS_VENV  = .venv-zensical
DOCS_BIN   = $(DOCS_VENV)/bin
XML_FILES  = git ls-files --cached --others --exclude-standard -z -- '*.xml' '*.svg'
PRETTIER   = node_modules/.bin/prettier

#
# Match the command headings and descriptions used in the companion repositories.
#
COMMA=,

define help_heading
	@printf '\n%s\n' "$(1)"
endef

define help_line
	@printf '  %-24s %s\n' "$(1)" "$(2)"
endef

#
# $(HELP): Show available commands without building images or starting services.
#
# Dependencies: None.
#
$(HELP):
	@printf '%s\n' '🎨 Swatcharr command chart' 'Usage: make <target>'
	$(call help_heading,🚀 Run the picker)
	$(call help_line,$(UP),Pull and start the published image.)
	$(call help_line,$(UP_BUILD),Build and start the picker from this checkout.)
	$(call help_line,$(DOWN),Stop the picker and preserve its palette selection.)
	$(call help_line,$(PS),Show the container status.)
	$(call help_line,$(LOGS),Follow the picker logs.)
	$(call help_heading,🐳 Build and inspect)
	$(call help_line,$(CONFIG),Check the published chart and its source build overlay.)
	$(call help_line,$(BUILD),Build the local Swatcharr image without starting the picker.)
	$(call help_line,$(BUILD_PLATFORMS),Build each supported architecture into the local Buildx cache.)
	$(call help_heading,🧪 Validate and format)
	$(call help_line,$(TEST),Run the chart$(COMMA) code$(COMMA) workflow helper$(COMMA) and spelling checks.)
	$(call help_line,$(TEST_UNIT),Exercise the HTTP server and integration assets using temporary state.)
	$(call help_line,$(TEST_TYPES),Check every project-owned Python module and test with strict Pyright.)
	$(call help_line,$(TEST_WORKFLOWS),Exercise release and registry helpers with disposable fixtures.)
	$(call help_line,$(TEST_IMAGE),Exercise a disposable read-only container over its loopback interface.)
	$(call help_line,$(LINT),Check Python$(COMMA) shell$(COMMA) workflow$(COMMA) Markdown$(COMMA) and XML sources.)
	$(call help_line,$(LINT_XML),Check well-formedness of project XML and SVG without network access.)
	$(call help_line,$(FORMAT_XML),Format project XML and SVG in place using the locked Prettier plugin.)
	$(call help_line,$(SPELLCHECK),Check repository prose and source with the shared editor dictionary.)
	$(call help_line,$(TEST_PRECOMMIT),Run all configured hooks against the checkout.)
	$(call help_heading,📚 Documentation)
	$(call help_line,$(DOCS_INSTALL),Prepare the virtual environment with hash-verified documentation tools.)
	$(call help_line,$(DOCS),Build the documentation in strict mode and parse its generated sitemap.)

#
# $(UP): Pull and start the published image with the operator's settings.
#
# Dependencies: Complete the README quickstart to prepare .env and ./state.
#
$(UP):
	$(COMPOSE) up --pull always --detach

#
# $(UP_BUILD): Build and start the local image with the same persistent state.
#
# Dependencies: Complete the README quickstart to prepare .env and ./state.
#
$(UP_BUILD):
	$(COMPOSE) -f "$(BUILD_OVERLAY)" up --build --detach

#
# $(DOWN): Stop and remove the project's containers while preserving bind mounts.
#
# Dependencies: The .env used to start the project.
#
$(DOWN):
	$(COMPOSE) down

#
# $(PS): Show container status for this project.
#
# Dependencies: The project's .env and an available Docker daemon.
#
$(PS):
	$(COMPOSE) ps

#
# $(LOGS): Follow the picker's container logs until interrupted.
#
# Dependencies: The project's .env and an available Docker daemon.
#
$(LOGS):
	$(COMPOSE) logs --follow swatcharr

#
# $(CONFIG): Check the published chart and its source build overlay.
#
# Dependencies: None.
#
$(CONFIG):
	$(EXAMPLE_COMPOSE) config --quiet
	$(EXAMPLE_COMPOSE) -f "$(BUILD_OVERLAY)" config --quiet

#
# $(BUILD): Build the local Swatcharr image without starting the picker.
#
# Dependencies: None.
#
$(BUILD):
	$(EXAMPLE_COMPOSE) -f "$(BUILD_OVERLAY)" build

#
# $(BUILD_PLATFORMS): Build each supported architecture into the local Buildx cache.
#
# Dependencies: None.
#
$(BUILD_PLATFORMS):
	docker buildx build --platform "$(PLATFORMS)" --output=type=cacheonly "$(BUILD_CONTEXT)"

#
# $(TEST): Run the chart, code, workflow helper, and spelling checks.
#
# Dependencies:
#   $(CONFIG) - Check the published chart and its source build overlay.
#   $(TEST_UNIT) - Exercise the HTTP server and integration assets using temporary state.
#   $(LINT) - Check Python, shell, workflow, Markdown, and XML sources.
#   $(TEST_WORKFLOWS) - Exercise release and registry helpers with disposable fixtures.
#   $(SPELLCHECK) - Check repository prose and source with the shared editor dictionary.
#
$(TEST): $(CONFIG) $(TEST_UNIT) $(LINT) $(TEST_WORKFLOWS) $(SPELLCHECK)

#
# $(TEST_WORKFLOWS): Exercise release and registry helpers with disposable fixtures.
#
# Dependencies: None.
#
$(TEST_WORKFLOWS):
	sh test/helpers/test-workflow-helpers.sh

#
# $(TEST_UNIT): Exercise the HTTP server and integration assets using temporary state.
#
# Dependencies: None.
#
$(TEST_UNIT):
	$(TOOLS) env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s test/unit -v

#
# $(TEST_TYPES): Check every project-owned Python module and test with strict Pyright.
#
# Dependencies: None.
#
$(TEST_TYPES):
	$(TOOLS) pyright --project pyrightconfig.json

#
# $(LINT): Check Python, shell, workflow, Markdown, and XML sources.
#
# Dependencies:
#   $(TEST_TYPES) - Check every project-owned Python module and test with strict Pyright.
#   $(LINT_XML) - Check well-formedness of project XML and SVG without network access.
#
$(LINT): $(TEST_TYPES) $(LINT_XML)
	$(TOOLS) ruff check docker scripts test
	$(TOOLS) ruff format --check docker scripts test
	$(TOOLS) sh -c 'find docker .github test -name "*.sh" -exec shellcheck {} +'
	$(TOOLS) actionlint
	$(TOOLS) markdownlint-cli2

#
# $(LINT_XML): Check well-formedness of project XML and SVG without network access.
#
# Dependencies: None.
#
$(LINT_XML):
	$(XML_FILES) | xargs -0 xmllint --nonet --noout

#
# $(FORMAT_XML): Format project XML and SVG in place using the locked Prettier plugin.
#
# Dependencies: None.
#
$(FORMAT_XML):
	$(XML_FILES) | xargs -0 $(PRETTIER) --write

#
# $(TEST_IMAGE): Exercise a disposable read-only container over its loopback interface.
#
# Dependencies:
#   $(BUILD) - Build the local Swatcharr image without starting the picker.
#
$(TEST_IMAGE): $(BUILD)
	sh test/runtime/test-image.sh swatcharr:local

#
# $(SPELLCHECK): Check repository prose and source with the shared editor dictionary.
#
# Dependencies: None.
#
$(SPELLCHECK):
	$(TOOLS) env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/repo python3 test/policy/spellcheck.py

#
# $(TEST_PRECOMMIT): Run all configured hooks against the checkout.
#
# Dependencies: None.
#
$(TEST_PRECOMMIT):
	pre-commit run --all-files

#
# $(DOCS_INSTALL): Prepare the virtual environment with hash-verified documentation tools.
#
# Dependencies: None.
#
$(DOCS_INSTALL):
	$(PYTHON) -m venv "$(DOCS_VENV)"
	$(DOCS_BIN)/python -m pip install --require-hashes -r requirements-docs.txt

#
# $(DOCS): Build the documentation in strict mode and parse its generated sitemap.
#
# Dependencies:
#   $(DOCS_INSTALL) - Prepare the virtual environment with hash-verified documentation tools.
#
$(DOCS): $(DOCS_INSTALL)
	$(DOCS_BIN)/python scripts/docs/build.py
	$(DOCS_BIN)/python -c 'from xml.etree import ElementTree; ElementTree.parse("site/sitemap.xml")'
