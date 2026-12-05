#!/bin/sh

#
# Copyright 2025-2026 Scott Gigawatt
#
# SPDX-License-Identifier: Apache-2.0
#
# build.sh: Package the selection test with the same catalog used by the browser.
#
# Usage: .clusterfuzzlite/build.sh
#

set -eu

#
# The server reads its catalog relative to its module at import time. Preserve
# that layout inside the test executable without importing the HTTP service.
#
export PYTHONPATH="${SRC}/swatcharr${PYTHONPATH:+:${PYTHONPATH}}"
compile_python_fuzzer \
    "${SRC}/swatcharr/test/fuzz/selection_fuzzer.py" \
    --add-data "${SRC}/swatcharr/docker/swatcharr/app/catalog.js:docker/swatcharr/app"
