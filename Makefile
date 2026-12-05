#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# Makefile: Build and validate Swatcharr using disposable fixtures.
#

SHELL := /bin/sh
.DEFAULT_GOAL := help
PYTHON ?= python3
TOOLS_IMAGE ?= ghcr.io/scottgigawatt/buccaneerr:2.5.0@sha256:e0ac8ce1704e64ea7d8df6d23beb54008349f8b3865371b600e095e5adaccecb
TOOLS := docker run --rm --network none --mount "type=bind,source=$(CURDIR),target=/repo,readonly" --workdir /repo -e RUFF_NO_CACHE=true $(TOOLS_IMAGE)
COMPOSE := docker compose --env-file example.env -f docker-compose.yml
PLATFORMS := linux/amd64,linux/arm64,linux/arm/v7

.PHONY: help test test-unit lint test-types build build-platforms config docs test-precommit test-image test-workflows spellcheck

#
# help: List the development commands without starting services.
#
help:
	@echo "make test | test-unit | lint | test-types | config | build | build-platforms | test-image | docs | test-precommit"

#
# test-unit: Exercise HTTP requests and local assets using temporary state.
#
test-unit:
	$(TOOLS) env PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s test/unit -v

#
# test-types: Check every project-owned Python source and test in strict mode.
#
test-types:
	$(TOOLS) pyright --project pyrightconfig.json

#
# lint: Check Python, shell, workflows, and Markdown with pinned tools.
#
lint: test-types
	$(TOOLS) ruff check docker test
	$(TOOLS) ruff format --check docker test
	$(TOOLS) sh -c 'find docker .github test -name "*.sh" -exec shellcheck {} +'
	$(TOOLS) actionlint
	$(TOOLS) markdownlint-cli2

#
# config: Validate the standalone deployment and local build overlay.
#
config:
	$(COMPOSE) config --quiet
	$(COMPOSE) -f docker-compose.build.yml config --quiet

#
# test: Validate project code, both charts, and the theme and HTTP contracts.
#
test: config test-unit lint spellcheck

#
# build: Build the local image without starting the service.
#
build:
	$(COMPOSE) -f docker-compose.build.yml build

#
# build-platforms: Validate the complete architecture matrix without publishing.
#
build-platforms:
	docker buildx build --platform $(PLATFORMS) --output=type=cacheonly docker

#
# test-image: Exercise a disposable container over its loopback interface.
#
test-image: build
	sh test/runtime/test-image.sh swatcharr:local

#
# docs: Render the operator and developer guides with the exact documentation toolchain.
#
docs:
	$(PYTHON) -m venv .venv-docs
	.venv-docs/bin/python -m pip install --require-hashes -r requirements-docs.txt
	.venv-docs/bin/mkdocs build --strict

#
# test-precommit: Run every configured hook against the checkout.
#
test-precommit:
	pre-commit run --all-files

#
# test-workflows: Check release ancestry, mirror digests, tag handling, and secret boundaries.
#
test-workflows:
	sh test/helpers/test-workflow-helpers.sh

#
# spellcheck: Check repository prose and source using the shared editor dictionary.
#
spellcheck:
	$(TOOLS) env GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/repo python3 test/policy/spellcheck.py
